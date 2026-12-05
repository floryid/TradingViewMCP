"""Server MCP TradingView (transport stdio untuk Claude Desktop)."""

from __future__ import annotations

import asyncio
import logging
import sys
from typing import Any

from mcp.server.fastmcp import FastMCP

from . import services
from .config import get_settings

settings = get_settings()

# Log harus ke stderr: stdout dipakai oleh protokol MCP (stdio).
logging.basicConfig(
    level=settings.log_level.upper(),
    stream=sys.stderr,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

mcp = FastMCP(settings.server_name)


def _error(exc: Exception) -> dict[str, Any]:
    return {"error": str(exc)}


@mcp.tool()
async def get_technical_analysis(
    symbol: str,
    exchange: str | None = None,
    screener: str | None = None,
    interval: str | None = None,
) -> dict[str, Any]:
    """Analisis teknikal satu simbol dari TradingView.

    Args:
        symbol: Kode simbol, contoh "AAPL" atau "BTCUSDT".
        exchange: Exchange, contoh "NASDAQ", "BINANCE", "IDX".
        screener: Pasar, contoh "america", "crypto", "indonesia".
        interval: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d, 1W, 1M.
    """
    try:
        return await asyncio.to_thread(
            services.get_technical_analysis, symbol, exchange, screener, interval
        )
    except services.TradingViewError as exc:
        return _error(exc)


@mcp.tool()
async def get_multiple_technical_analysis(
    symbols: list[str],
    screener: str | None = None,
    interval: str | None = None,
) -> dict[str, Any]:
    """Ringkasan analisis teknikal banyak simbol sekaligus.

    Args:
        symbols: Daftar berformat EXCHANGE:SYMBOL, contoh ["NASDAQ:AAPL", "NASDAQ:MSFT"].
        screener: Pasar, contoh "america", "crypto", "indonesia".
        interval: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d, 1W, 1M.
    """
    try:
        return await asyncio.to_thread(
            services.get_multiple_technical_analysis, symbols, screener, interval
        )
    except services.TradingViewError as exc:
        return _error(exc)


@mcp.tool()
async def get_multi_timeframe_analysis(
    symbol: str,
    exchange: str | None = None,
    screener: str | None = None,
    intervals: list[str] | None = None,
) -> dict[str, Any]:
    """Analisis satu simbol di beberapa timeframe sekaligus + rekomendasi gabungan.

    Args:
        symbol: Kode simbol, contoh "AAPL" atau "BTCUSDT".
        exchange: Exchange, contoh "NASDAQ", "BINANCE", "IDX".
        screener: Pasar, contoh "america", "crypto", "indonesia".
        intervals: Daftar interval, contoh ["4h", "1d", "1W"]. Default 4h,1d,1W.
    """
    try:
        return await asyncio.to_thread(
            services.get_multi_timeframe_analysis, symbol, exchange, screener, intervals
        )
    except services.TradingViewError as exc:
        return _error(exc)


@mcp.tool()
async def get_price_history(
    symbol: str,
    exchange: str | None = None,
    screener: str | None = None,
    interval: str | None = None,
    period: str | None = None,
    limit: int = 120,
) -> dict[str, Any]:
    """Riwayat harga OHLCV (candle) via yfinance.

    Args:
        symbol: Kode simbol, contoh "AAPL" atau "BTCUSDT".
        exchange: Exchange, contoh "NASDAQ", "BINANCE", "IDX".
        screener: Pasar, contoh "america", "crypto", "indonesia".
        interval: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d, 1W, 1M.
        period: Periode yfinance (1d, 5d, 1mo, 3mo, 6mo, 1y, 5y, 10y).
        limit: Jumlah candle terakhir.
    """
    try:
        return await asyncio.to_thread(
            services.get_price_history, symbol, exchange, screener, interval, period, limit
        )
    except services.TradingViewError as exc:
        return _error(exc)


@mcp.tool()
async def get_support_resistance(
    symbol: str,
    exchange: str | None = None,
    screener: str | None = None,
    interval: str | None = None,
    limit: int = 200,
) -> dict[str, Any]:
    """Level support/resistance otomatis dari candle + pivot indikator.

    Args:
        symbol: Kode simbol, contoh "AAPL" atau "BTCUSDT".
        exchange: Exchange, contoh "NASDAQ", "BINANCE", "IDX".
        screener: Pasar, contoh "america", "crypto", "indonesia".
        interval: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d, 1W, 1M.
        limit: Jumlah candle yang dipakai untuk deteksi pivot.
    """
    try:
        return await asyncio.to_thread(
            services.get_support_resistance, symbol, exchange, screener, interval, limit
        )
    except services.TradingViewError as exc:
        return _error(exc)


@mcp.tool()
async def run_screener(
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
    """Screener TradingView lanjutan: filter dinamis, sort, paging, kolom kustom.

    Args:
        market: Pasar, contoh "america", "crypto", "indonesia".
        min_price: Harga penutupan minimum.
        max_price: Harga penutupan maksimum.
        min_volume: Volume minimum.
        min_rsi: RSI minimum.
        max_rsi: RSI maksimum.
        limit: Jumlah baris hasil.
        exchange: Filter exchange, contoh "NASDAQ".
        sector: Filter sektor, contoh "Technology Services".
        min_market_cap: Kapitalisasi pasar minimum.
        max_market_cap: Kapitalisasi pasar maksimum.
        sort_by: Kolom sortir (volume, close, change, market_cap_basic, RSI).
        sort_order: "asc" atau "desc".
        offset: Offset paging.
        columns: Kolom kustom yang ingin dikembalikan.
    """
    try:
        return await asyncio.to_thread(
            services.run_screener,
            market,
            min_price,
            max_price,
            min_volume,
            min_rsi,
            max_rsi,
            limit,
            exchange,
            sector,
            min_market_cap,
            max_market_cap,
            sort_by,
            sort_order,
            offset,
            columns,
        )
    except services.TradingViewError as exc:
        return _error(exc)


@mcp.tool()
async def search_symbols(
    query: str,
    market: str | None = None,
    limit: int = 15,
) -> dict[str, Any]:
    """Cari simbol TradingView berdasarkan nama atau kode.

    Args:
        query: Kata kunci pencarian, contoh "apple" atau "BTC".
        market: Filter exchange opsional, contoh "NASDAQ".
        limit: Jumlah hasil maksimum.
    """
    try:
        return await asyncio.to_thread(services.search_symbols, query, market, limit)
    except services.TradingViewError as exc:
        return _error(exc)


@mcp.tool()
async def get_market_overview(
    market: str | None = None,
    limit: int = 10,
) -> dict[str, Any]:
    """Ringkasan pasar: top gainers, top losers, dan volume terbesar.

    Args:
        market: Pasar, contoh "america", "crypto", "indonesia".
        limit: Jumlah baris per kategori.
    """
    try:
        return await asyncio.to_thread(services.get_market_overview, market, limit)
    except services.TradingViewError as exc:
        return _error(exc)


@mcp.tool()
async def track_signal(
    symbol: str,
    exchange: str | None = None,
    screener: str | None = None,
    interval: str | None = None,
) -> dict[str, Any]:
    """Catat sinyal terbaru & laporkan jika berubah dari catatan sebelumnya.

    Args:
        symbol: Kode simbol, contoh "AAPL".
        exchange: Exchange, contoh "NASDAQ".
        screener: Pasar, contoh "america".
        interval: Interval analisis.
    """
    try:
        return await asyncio.to_thread(
            services.track_signal, symbol, exchange, screener, interval
        )
    except services.TradingViewError as exc:
        return _error(exc)


@mcp.tool()
async def get_signal_history() -> dict[str, Any]:
    """Ambil seluruh riwayat sinyal yang tercatat."""
    return await asyncio.to_thread(services.get_signal_history)


@mcp.tool()
async def list_supported_intervals() -> dict[str, Any]:
    """Daftar interval waktu yang didukung."""
    return {"intervals": list(services.VALID_INTERVALS)}


def main() -> None:
    """Entry point: jalankan server lewat stdio."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
