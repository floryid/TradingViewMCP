"""Lapisan layanan: membungkus TradingView (tradingview-ta, scanner, yfinance).

Fungsi di sini bersifat sinkron (blocking). Server MCP menjalankannya lewat
``asyncio.to_thread`` agar event loop tidak terblokir.

Fitur:
- Analisis teknikal (tunggal, banyak simbol, multi-timeframe)
- Riwayat harga OHLCV (via yfinance)
- Support/Resistance otomatis (pivot fraktal + indikator)
- Screener lanjutan (filter dinamis, sort, paging)
- Symbol search & market overview
- Signal history persisten + caching & retry
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TypeVar, cast

from tradingview_ta import TA_Handler, get_multiple_analysis

from .config import get_settings

logger = logging.getLogger(__name__)

VALID_INTERVALS = ("1m", "5m", "15m", "30m", "1h", "2h", "4h", "1d", "1W", "1M")

KEY_INDICATORS = (
    "close",
    "open",
    "high",
    "low",
    "volume",
    "change",
    "RSI",
    "MACD.macd",
    "MACD.signal",
    "Stoch.K",
    "Stoch.D",
    "ADX",
    "CCI20",
    "EMA20",
    "EMA50",
    "EMA200",
    "SMA20",
    "SMA50",
    "SMA200",
    "BB.upper",
    "BB.lower",
    "ATR",
    "Pivot.M.Classic.Middle",
    "Pivot.M.Classic.R1",
    "Pivot.M.Classic.S1",
)

# Pemetaan interval TradingView -> yfinance (yang tidak ada dipetakan terdekat).
_YF_INTERVAL = {
    "1m": "1m",
    "5m": "5m",
    "15m": "15m",
    "30m": "30m",
    "1h": "60m",
    "2h": "60m",
    "4h": "60m",
    "1d": "1d",
    "1W": "1wk",
    "1M": "1mo",
}

_YF_PERIOD = {
    "1m": "1d",
    "5m": "5d",
    "15m": "5d",
    "30m": "1mo",
    "1h": "3mo",
    "2h": "6mo",
    "4h": "1y",
    "1d": "1y",
    "1W": "5y",
    "1M": "10y",
}

_SCREENER_SORT_FIELDS = {
    "volume",
    "close",
    "change",
    "market_cap_basic",
    "RSI",
    "name",
    "Recommend.All",
}

# ---------------------------------------------------------------------------
# Infrastruktur: error, cache, retry
# ---------------------------------------------------------------------------


class TradingViewError(RuntimeError):
    """Error saat mengambil data dari TradingView."""


_T = TypeVar("_T")

_CACHE: dict[str, tuple[float, Any]] = {}
_CACHE_TTL = 30.0  # detik


def _cached(key: str, factory: Callable[[], _T], ttl: float = _CACHE_TTL) -> _T:
    """Cache in-memory sederhana berbasis TTL."""
    now = time.time()
    hit = _CACHE.get(key)
    if hit and now - hit[0] < ttl:
        return cast(_T, hit[1])
    value = factory()
    _CACHE[key] = (now, value)
    return value


def _with_retry(fn: Callable[[], _T], attempts: int = 3, delay: float = 0.8) -> _T:
    """Jalankan ``fn`` dengan retry sederhana untuk error jaringan."""
    last: Exception | None = None
    for i in range(attempts):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - retry luas untuk error jaringan
            last = exc
            if i < attempts - 1:
                time.sleep(delay * (i + 1))
    assert last is not None
    raise last


def _validate_interval(interval: str) -> str:
    if interval not in VALID_INTERVALS:
        raise TradingViewError(
            f"Interval tidak valid: {interval!r}. Pilihan: {', '.join(VALID_INTERVALS)}"
        )
    return interval


def _round(value: Any, digits: int = 4) -> Any:
    try:
        return round(float(value), digits)
    except (TypeError, ValueError):
        return value


# ---------------------------------------------------------------------------
# Analisis teknikal
# ---------------------------------------------------------------------------


def _format_analysis(analysis: Any, symbol: str, exchange: str, interval: str) -> dict[str, Any]:
    indicators = analysis.indicators or {}
    summary = analysis.summary or {}
    return {
        "symbol": symbol,
        "exchange": exchange,
        "interval": interval,
        "recommendation": summary.get("RECOMMENDATION"),
        "summary": {
            "buy": summary.get("BUY"),
            "sell": summary.get("SELL"),
            "neutral": summary.get("NEUTRAL"),
            "recommendation": summary.get("RECOMMENDATION"),
        },
        "oscillators": {
            "recommendation": analysis.oscillators.get("RECOMMENDATION"),
            "buy": analysis.oscillators.get("BUY"),
            "sell": analysis.oscillators.get("SELL"),
            "neutral": analysis.oscillators.get("NEUTRAL"),
        },
        "moving_averages": {
            "recommendation": analysis.moving_averages.get("RECOMMENDATION"),
            "buy": analysis.moving_averages.get("BUY"),
            "sell": analysis.moving_averages.get("SELL"),
            "neutral": analysis.moving_averages.get("NEUTRAL"),
        },
        "indicators": {k: indicators.get(k) for k in KEY_INDICATORS if k in indicators},
    }


def get_technical_analysis(
    symbol: str,
    exchange: str | None = None,
    screener: str | None = None,
    interval: str | None = None,
) -> dict[str, Any]:
    """Ambil analisis teknikal satu simbol."""
    settings = get_settings()
    exchange = (exchange or settings.default_exchange).upper()
    screener = (screener or settings.default_screener).lower()
    interval = _validate_interval(interval or settings.default_interval)
    symbol = symbol.strip().upper()

    def _fetch() -> Any:
        handler = TA_Handler(
            symbol=symbol,
            exchange=exchange,
            screener=screener,
            interval=interval,
            timeout=settings.request_timeout,
        )
        return handler.get_analysis()

    try:
        analysis = _cached(
            f"ta:{exchange}:{symbol}:{interval}",
            lambda: _with_retry(_fetch),
        )
    except Exception as exc:  # library melempar berbagai tipe exception
        logger.exception("Gagal mengambil analisis %s:%s", exchange, symbol)
        raise TradingViewError(f"Gagal mengambil analisis {exchange}:{symbol}: {exc}") from exc

    return _format_analysis(analysis, symbol, exchange, interval)


def get_multiple_technical_analysis(
    symbols: list[str],
    screener: str | None = None,
    interval: str | None = None,
) -> dict[str, Any]:
    """Ambil ringkasan analisis untuk banyak simbol berformat ``EXCHANGE:SYMBOL``."""
    settings = get_settings()
    screener = (screener or settings.default_screener).lower()
    interval = _validate_interval(interval or settings.default_interval)

    cleaned = [s.strip().upper() for s in symbols if s.strip()]
    if not cleaned:
        raise TradingViewError("Daftar simbol kosong.")
    if len(cleaned) > settings.max_symbols:
        raise TradingViewError(f"Maksimal {settings.max_symbols} simbol per request.")
    bad = [s for s in cleaned if ":" not in s]
    if bad:
        raise TradingViewError(f"Gunakan format EXCHANGE:SYMBOL. Tidak valid: {', '.join(bad)}")

    def _fetch() -> Any:
        return get_multiple_analysis(
            symbols=cleaned,
            screener=screener,
            interval=interval,
            timeout=settings.request_timeout,
        )

    try:
        results = _cached(
            f"multi:{screener}:{interval}:{','.join(cleaned)}",
            lambda: _with_retry(_fetch),
        )
    except Exception as exc:
        logger.exception("Gagal mengambil analisis banyak simbol")
        raise TradingViewError(f"Gagal mengambil analisis: {exc}") from exc

    output: dict[str, Any] = {}
    for key, analysis in results.items():
        if analysis is None:
            output[key] = {"error": "Simbol tidak ditemukan atau tidak ada data."}
            continue
        ind = analysis.indicators or {}
        summary = analysis.summary or {}
        exch, _, sym = key.partition(":")
        output[key] = {
            "symbol": sym,
            "exchange": exch,
            "recommendation": summary.get("RECOMMENDATION"),
            "summary": summary,
            "close": ind.get("close"),
            "change": ind.get("change"),
            "RSI": ind.get("RSI"),
            "ADX": ind.get("ADX"),
        }
    return {"interval": interval, "screener": screener, "count": len(output), "results": output}


def get_multi_timeframe_analysis(
    symbol: str,
    exchange: str | None = None,
    screener: str | None = None,
    intervals: list[str] | None = None,
) -> dict[str, Any]:
    """Analisis satu simbol di beberapa timeframe sekaligus."""
    settings = get_settings()
    requested = intervals or ["4h", "1d", "1W"]
    cleaned: list[str] = []
    for iv in requested:
        iv_clean = _validate_interval(iv)
        if iv_clean not in cleaned:
            cleaned.append(iv_clean)
    if not cleaned:
        raise TradingViewError("Daftar interval kosong.")

    results: dict[str, Any] = {}
    for iv in cleaned:
        try:
            results[iv] = get_technical_analysis(symbol, exchange, screener, iv)
        except TradingViewError as exc:
            results[iv] = {"error": str(exc)}

    votes: dict[str, int] = {}
    per_interval_rec: dict[str, Any] = {}
    for iv, res in results.items():
        if "error" in res:
            continue
        rec = res.get("recommendation")
        per_interval_rec[iv] = rec
        if rec:
            votes[rec] = votes.get(rec, 0) + 1
    combined = max(votes, key=lambda k: votes[k]) if votes else None

    agreement = "unknown"
    if votes:
        top = max(votes.values())
        agreement = "strong" if top == len(cleaned) else "mixed"

    return {
        "symbol": symbol.strip().upper(),
        "exchange": (exchange or settings.default_exchange).upper(),
        "screener": (screener or settings.default_screener).lower(),
        "intervals": cleaned,
        "combined_recommendation": combined,
        "agreement": agreement,
        "votes": votes,
        "per_interval_recommendation": per_interval_rec,
        "per_interval": results,
    }


# ---------------------------------------------------------------------------
# Riwayat harga OHLCV (yfinance)
# ---------------------------------------------------------------------------


def _yf_ticker(symbol: str, exchange: str, screener: str) -> str:
    """Terjemahkan simbol TradingView ke ticker yfinance."""
    sym = symbol.strip().upper()
    exch = exchange.upper()
    mkt = screener.lower()
    if mkt == "crypto" or exch in {"BINANCE", "COINBASE", "CRYPTO", "BITFINEX", "KRAKEN"}:
        base = sym.replace("USDT", "").replace("USD", "")
        return f"{base}-USD"
    if exch == "IDX":
        return f"{sym}.JK"
    return sym


def get_price_history(
    symbol: str,
    exchange: str | None = None,
    screener: str | None = None,
    interval: str | None = None,
    period: str | None = None,
    limit: int = 120,
) -> dict[str, Any]:
    """Riwayat harga OHLCV via yfinance (fallback untuk candle TradingView)."""
    settings = get_settings()
    exchange = (exchange or settings.default_exchange).upper()
    screener = (screener or settings.default_screener).lower()
    interval = _validate_interval(interval or settings.default_interval)
    yf_interval = _YF_INTERVAL.get(interval, "1d")
    yf_period = period or _YF_PERIOD.get(interval, "1y")
    ticker = _yf_ticker(symbol, exchange, screener)
    limit = max(1, min(limit, 500))

    def _fetch() -> Any:
        import yfinance as yf

        return yf.Ticker(ticker).history(
            period=yf_period,
            interval=yf_interval,
            auto_adjust=False,
        )

    try:
        df = _cached(
            f"hist:{ticker}:{yf_interval}:{yf_period}:{limit}",
            lambda: _with_retry(_fetch),
            ttl=60.0,
        )
    except Exception as exc:
        logger.exception("Gagal mengambil riwayat harga %s", ticker)
        raise TradingViewError(f"Gagal mengambil riwayat harga {ticker}: {exc}") from exc

    if df is None or getattr(df, "empty", True):
        raise TradingViewError(f"Tidak ada data harga untuk {ticker}.")

    df = df.tail(limit)
    candles: list[dict[str, Any]] = []
    for idx, row in df.iterrows():
        ts = idx.isoformat() if hasattr(idx, "isoformat") else str(idx)
        candles.append(
            {
                "time": ts,
                "open": _round(row.get("Open")),
                "high": _round(row.get("High")),
                "low": _round(row.get("Low")),
                "close": _round(row.get("Close")),
                "volume": _round(row.get("Volume"), 2),
            }
        )

    closes = [c["close"] for c in candles if isinstance(c["close"], (int, float))]
    last = closes[-1] if closes else None
    first = closes[0] if closes else None
    change_pct = None
    if first and last and first != 0:
        change_pct = round((last - first) / first * 100, 2)

    return {
        "symbol": symbol.strip().upper(),
        "ticker": ticker,
        "exchange": exchange,
        "interval": interval,
        "yf_interval": yf_interval,
        "period": yf_period,
        "count": len(candles),
        "last_close": last,
        "period_change_pct": change_pct,
        "high_period": max(
            (c["high"] for c in candles if isinstance(c["high"], (int, float))),
            default=None,
        ),
        "low_period": min(
            (c["low"] for c in candles if isinstance(c["low"], (int, float))),
            default=None,
        ),
        "candles": candles,
    }


# ---------------------------------------------------------------------------
# Support / Resistance otomatis
# ---------------------------------------------------------------------------


def _find_pivots(values: list[float], left: int = 3, right: int = 3) -> list[float]:
    """Deteksi pivot fraktal lokal (high/low bergantian)."""
    pivots: list[float] = []
    n = len(values)
    for i in range(left, n - right):
        window = values[i - left : i + right + 1]
        v = values[i]
        if v == max(window) or v == min(window):
            pivots.append(v)
    return pivots


def _cluster_levels(levels: list[float], tolerance_pct: float = 1.0) -> list[dict[str, Any]]:
    """Kelompokkan level berdekatan menjadi zona support/resistance."""
    if not levels:
        return []
    levels = sorted(levels)
    clusters: list[list[float]] = [[levels[0]]]
    for lv in levels[1:]:
        prev = clusters[-1][-1]
        if prev != 0 and abs(lv - prev) / abs(prev) * 100 <= tolerance_pct:
            clusters[-1].append(lv)
        else:
            clusters.append([lv])
    return [
        {
            "level": round(sum(c) / len(c), 4),
            "min": round(min(c), 4),
            "max": round(max(c), 4),
            "touches": len(c),
        }
        for c in clusters
    ]


def get_support_resistance(
    symbol: str,
    exchange: str | None = None,
    screener: str | None = None,
    interval: str | None = None,
    limit: int = 200,
) -> dict[str, Any]:
    """Hitung level support/resistance dari candle + pivot indikator."""
    history = get_price_history(symbol, exchange, screener, interval, limit=limit)
    candles = history["candles"]
    highs = [c["high"] for c in candles if isinstance(c["high"], (int, float))]
    lows = [c["low"] for c in candles if isinstance(c["low"], (int, float))]
    last_close = history["last_close"]

    high_pivots = _find_pivots(highs)
    low_pivots = _find_pivots(lows)
    resistance = _cluster_levels(high_pivots)
    support = _cluster_levels(low_pivots)

    # Pivot indikator TradingView (jika ada).
    pivot_meta: dict[str, Any] = {}
    try:
        ta = get_technical_analysis(symbol, exchange, screener, interval)
        ind = ta.get("indicators", {})
        pivot_meta = {
            "pivot_middle": ind.get("Pivot.M.Classic.Middle"),
            "r1": ind.get("Pivot.M.Classic.R1"),
            "s1": ind.get("Pivot.M.Classic.S1"),
        }
    except TradingViewError:
        pass

    def _nearest(levels: list[dict[str, Any]], ref: float | None, below: bool) -> Any:
        if ref is None or not levels:
            return None
        candidates = [
            lv["level"] for lv in levels if (lv["level"] <= ref if below else lv["level"] >= ref)
        ]
        if not candidates:
            return None
        return max(candidates) if below else min(candidates)

    return {
        "symbol": history["symbol"],
        "interval": history["interval"],
        "last_close": last_close,
        "support_zones": support,
        "resistance_zones": resistance,
        "nearest_support": _nearest(support, last_close, below=True),
        "nearest_resistance": _nearest(resistance, last_close, below=False),
        "pivot_indicators": pivot_meta,
        "basis": {
            "candles_used": len(candles),
            "method": "fraktal pivot + clustering 1% + pivot indikator",
        },
    }


# ---------------------------------------------------------------------------
# Screener lanjutan
# ---------------------------------------------------------------------------


def run_screener(
    market: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    min_volume: float | None = None,
    min_rsi: float | None = None,
    max_rsi: float | None = None,
    limit: int | None = None,
    exchange: str | None = None,
    sector: str | None = None,
    min_market_cap: float | None = None,
    max_market_cap: float | None = None,
    sort_by: str | None = None,
    sort_order: str | None = None,
    offset: int = 0,
    columns: list[str] | None = None,
) -> dict[str, Any]:
    """Screener TradingView lanjutan: filter dinamis, sort, paging, kolom kustom."""
    import httpx

    settings = get_settings()
    market = (market or settings.default_screener).lower()
    limit = max(1, min(limit or 20, settings.screener_limit))
    offset = max(0, offset)
    sort_by = sort_by or "volume"
    sort_order = (sort_order or "desc").lower()
    if sort_order not in {"asc", "desc"}:
        sort_order = "desc"

    default_columns = ["name", "close", "change", "volume", "market_cap_basic", "RSI"]
    col_list = columns if columns else default_columns

    filters: list[dict[str, Any]] = []
    if min_price is not None:
        filters.append({"left": "close", "operation": "egreater", "right": min_price})
    if max_price is not None:
        filters.append({"left": "close", "operation": "eless", "right": max_price})
    if min_volume is not None:
        filters.append({"left": "volume", "operation": "egreater", "right": min_volume})
    if min_rsi is not None:
        filters.append({"left": "RSI", "operation": "egreater", "right": min_rsi})
    if max_rsi is not None:
        filters.append({"left": "RSI", "operation": "eless", "right": max_rsi})
    if exchange:
        filters.append({"left": "exchange", "operation": "equal", "right": exchange.upper()})
    if sector:
        filters.append({"left": "sector", "operation": "equal", "right": sector})
    if min_market_cap is not None:
        filters.append(
            {"left": "market_cap_basic", "operation": "egreater", "right": min_market_cap}
        )
    if max_market_cap is not None:
        filters.append(
            {"left": "market_cap_basic", "operation": "eless", "right": max_market_cap}
        )

    payload: dict[str, Any] = {
        "filter": filters,
        "options": {"lang": "en"},
        "markets": [market],
        "symbols": {"query": {"types": []}, "tickers": []},
        "columns": col_list,
        "sort": {"sortBy": sort_by, "sortOrder": sort_order},
        "range": [offset, offset + limit],
    }

    def _fetch() -> Any:
        response = httpx.post(
            f"https://scanner.tradingview.com/{market}/scan",
            json=payload,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=settings.request_timeout,
        )
        response.raise_for_status()
        return response.json()

    try:
        data = _with_retry(_fetch)
    except Exception as exc:
        logger.exception("Gagal menjalankan screener")
        raise TradingViewError(f"Gagal menjalankan screener: {exc}") from exc

    rows: list[dict[str, Any]] = []
    for item in data.get("data", []):
        row: dict[str, Any] = {"symbol": item.get("s")}
        row.update(dict(zip(col_list, item.get("d", []), strict=False)))
        rows.append(row)

    total = int(data.get("totalCount", len(rows)))
    return {
        "market": market,
        "filters_applied": len(filters),
        "sort": {"by": sort_by, "order": sort_order},
        "paging": {"offset": offset, "limit": limit, "returned": len(rows), "total_matches": total},
        "columns": col_list,
        "rows": rows,
    }


# ---------------------------------------------------------------------------
# Symbol search & market overview
# ---------------------------------------------------------------------------


def search_symbols(query: str, market: str | None = None, limit: int = 15) -> dict[str, Any]:
    """Cari simbol TradingView berdasarkan nama/kode."""
    import httpx

    settings = get_settings()
    query = (query or "").strip()
    if not query:
        raise TradingViewError("Query pencarian kosong.")
    limit = max(1, min(limit, 50))

    params = {
        "text": query,
        "hl": "1",
        "exchange": "",
        "lang": "en",
        "search_type": "undefined",
        "domain": "production",
    }

    def _fetch() -> Any:
        resp = httpx.get(
            "https://symbol-search.tradingview.com/symbol_search/v3/",
            params=params,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=settings.request_timeout,
        )
        resp.raise_for_status()
        return resp.json()

    try:
        data = _with_retry(_fetch)
    except Exception as exc:
        logger.exception("Gagal mencari simbol")
        raise TradingViewError(f"Gagal mencari simbol: {exc}") from exc

    items = data.get("symbols") or data.get("data") or []
    results: list[dict[str, Any]] = []
    for it in items[:limit]:
        if not isinstance(it, dict):
            continue
        results.append(
            {
                "symbol": it.get("symbol"),
                "exchange": it.get("exchange") or it.get("prefix"),
                "description": it.get("description") or it.get("name"),
                "type": it.get("type"),
                "full_name": f"{it.get('exchange') or it.get('prefix')}:{it.get('symbol')}",
            }
        )

    if market:
        results = [r for r in results if (r.get("exchange") or "").lower() == market.lower()]

    return {"query": query, "count": len(results), "results": results}


def get_market_overview(
    market: str | None = None,
    limit: int = 10,
) -> dict[str, Any]:
    """Ringkasan pasar: top gainers, top losers, dan volume terbesar."""
    limit = max(1, min(limit, 25))

    gainers = run_screener(market=market, sort_by="change", sort_order="desc", limit=limit)
    losers = run_screener(market=market, sort_by="change", sort_order="asc", limit=limit)
    active = run_screener(market=market, sort_by="volume", sort_order="desc", limit=limit)

    return {
        "market": gainers["market"],
        "top_gainers": gainers["rows"],
        "top_losers": losers["rows"],
        "most_active": active["rows"],
    }


# ---------------------------------------------------------------------------
# Signal history (persisten)
# ---------------------------------------------------------------------------


def _history_path() -> Path:
    path = Path(".tradingview_mcp_signal_history.json")
    return path


def _load_history() -> dict[str, Any]:
    path = _history_path()
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return cast(dict[str, Any], data)
    except (json.JSONDecodeError, OSError):
        return {}


def _save_history(data: dict[str, Any]) -> None:
    try:
        _history_path().write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        logger.warning("Tidak dapat menyimpan signal history")


def track_signal(
    symbol: str,
    exchange: str | None = None,
    screener: str | None = None,
    interval: str | None = None,
) -> dict[str, Any]:
    """Catat sinyal terbaru & laporkan jika berubah dari catatan sebelumnya."""
    analysis = get_technical_analysis(symbol, exchange, screener, interval)
    key = f"{analysis['exchange']}:{analysis['symbol']}:{analysis['interval']}"
    new_rec = analysis["recommendation"]
    now = datetime.now(timezone.utc).isoformat()

    history = _load_history()
    prev = history.get(key)
    changed = prev is not None and prev.get("recommendation") != new_rec

    history[key] = {
        "recommendation": new_rec,
        "close": analysis["indicators"].get("close"),
        "updated_at": now,
    }
    _save_history(history)

    return {
        "key": key,
        "symbol": analysis["symbol"],
        "interval": analysis["interval"],
        "current_recommendation": new_rec,
        "previous_recommendation": prev.get("recommendation") if prev else None,
        "changed": changed,
        "change_note": (
            f"Sinyal berubah dari {prev.get('recommendation')} menjadi {new_rec}"
            if changed and prev
            else "Tidak ada perubahan sinyal"
        ),
        "updated_at": now,
    }


def get_signal_history() -> dict[str, Any]:
    """Ambil seluruh riwayat sinyal yang tercatat."""
    history = _load_history()
    return {"count": len(history), "signals": history}
