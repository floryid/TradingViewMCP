"""Unit test untuk lapisan layanan (tanpa akses jaringan)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

import pytest

from tradingview_mcp import services
from tradingview_mcp.config import get_settings


def _fake_analysis() -> SimpleNamespace:
    return SimpleNamespace(
        summary={"RECOMMENDATION": "BUY", "BUY": 12, "SELL": 3, "NEUTRAL": 11},
        oscillators={"RECOMMENDATION": "NEUTRAL", "BUY": 1, "SELL": 1, "NEUTRAL": 9},
        moving_averages={"RECOMMENDATION": "BUY", "BUY": 11, "SELL": 2, "NEUTRAL": 2},
        indicators={"close": 190.5, "RSI": 55.2, "unused_key": 1},
    )


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> None:
    get_settings.cache_clear()
    services._CACHE.clear()


def test_validate_interval_ok() -> None:
    assert services._validate_interval("1d") == "1d"


def test_validate_interval_invalid() -> None:
    with pytest.raises(services.TradingViewError):
        services._validate_interval("7m")


def test_get_technical_analysis_success() -> None:
    with patch.object(services, "TA_Handler") as handler_cls:
        handler_cls.return_value.get_analysis.return_value = _fake_analysis()
        result = services.get_technical_analysis("aapl", "nasdaq", "america", "1d")

    assert result["symbol"] == "AAPL"
    assert result["exchange"] == "NASDAQ"
    assert result["recommendation"] == "BUY"
    assert result["summary"]["recommendation"] == "BUY"
    assert result["indicators"]["close"] == 190.5
    assert "unused_key" not in result["indicators"]


def test_get_technical_analysis_wraps_errors() -> None:
    with patch.object(services, "TA_Handler") as handler_cls:
        handler_cls.return_value.get_analysis.side_effect = Exception("boom")
        with pytest.raises(services.TradingViewError):
            services.get_technical_analysis("AAPL")


def test_get_multiple_requires_exchange_prefix() -> None:
    with pytest.raises(services.TradingViewError):
        services.get_multiple_technical_analysis(["AAPL"])


def test_get_multiple_empty_list() -> None:
    with pytest.raises(services.TradingViewError):
        services.get_multiple_technical_analysis([])


def test_get_multiple_success() -> None:
    fake = {"NASDAQ:AAPL": _fake_analysis(), "NASDAQ:XXXX": None}
    with patch.object(services, "get_multiple_analysis", return_value=fake):
        result = services.get_multiple_technical_analysis(["nasdaq:aapl", "nasdaq:xxxx"])

    assert result["results"]["NASDAQ:AAPL"]["close"] == 190.5
    assert "error" in result["results"]["NASDAQ:XXXX"]


def test_multi_timeframe_combines_recommendations() -> None:
    def fake_ta(symbol, exchange, screener, interval):
        rec = "BUY" if interval in ("4h", "1d") else "SELL"
        return {"recommendation": rec, "interval": interval}

    with patch.object(services, "get_technical_analysis", side_effect=fake_ta):
        result = services.get_multi_timeframe_analysis("aapl", intervals=["4h", "1d", "1W"])

    assert result["symbol"] == "AAPL"
    assert result["intervals"] == ["4h", "1d", "1W"]
    assert result["combined_recommendation"] == "BUY"
    assert result["votes"] == {"BUY": 2, "SELL": 1}


def test_multi_timeframe_dedupes_intervals() -> None:
    with patch.object(services, "get_technical_analysis", return_value={"summary": {}}):
        result = services.get_multi_timeframe_analysis("AAPL", intervals=["1d", "1d"])

    assert result["intervals"] == ["1d"]


def test_multi_timeframe_invalid_interval() -> None:
    with pytest.raises(services.TradingViewError):
        services.get_multi_timeframe_analysis("AAPL", intervals=["7m"])


def test_find_pivots_detects_extremes() -> None:
    values = [1, 2, 3, 5, 3, 2, 1, 2, 3, 1, 2]
    pivots = services._find_pivots(values, left=1, right=1)
    assert 5 in pivots
    assert 1 in pivots


def test_cluster_levels_groups_nearby() -> None:
    zones = services._cluster_levels([100.0, 100.5, 120.0], tolerance_pct=1.0)
    assert len(zones) == 2
    assert zones[0]["touches"] == 2


def test_yf_ticker_mapping() -> None:
    assert services._yf_ticker("BTCUSDT", "BINANCE", "crypto") == "BTC-USD"
    assert services._yf_ticker("BBCA", "IDX", "indonesia") == "BBCA.JK"
    assert services._yf_ticker("AAPL", "NASDAQ", "america") == "AAPL"


def test_signal_history_roundtrip(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(services, "_history_path", lambda: tmp_path / "hist.json")
    monkeypatch.setattr(
        services,
        "get_technical_analysis",
        lambda *a, **k: {
            "symbol": "AAPL",
            "exchange": "NASDAQ",
            "interval": "1d",
            "recommendation": "BUY",
            "indicators": {"close": 190.0},
        },
    )
    first = services.track_signal("AAPL")
    assert first["changed"] is False
    assert first["current_recommendation"] == "BUY"

    monkeypatch.setattr(
        services,
        "get_technical_analysis",
        lambda *a, **k: {
            "symbol": "AAPL",
            "exchange": "NASDAQ",
            "interval": "1d",
            "recommendation": "SELL",
            "indicators": {"close": 180.0},
        },
    )
    second = services.track_signal("AAPL")
    assert second["changed"] is True
    assert second["previous_recommendation"] == "BUY"

    history = services.get_signal_history()
    assert history["count"] == 1
    assert history["signals"]["NASDAQ:AAPL:1d"]["recommendation"] == "SELL"
