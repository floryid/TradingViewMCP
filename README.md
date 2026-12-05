<div align="center">

# TradingView MCP

**Model Context Protocol server** yang menghubungkan Claude (dan klien MCP lain) ke data **TradingView** â€” analisis teknikal, riwayat harga OHLCV, support/resistance otomatis, screener lanjutan, pencarian simbol, ringkasan pasar, dan pelacakan sinyal.

[![Python](https://img.shields.io/badge/python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-compatible-6f42c1)](https://modelcontextprotocol.io)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](#lisensi)
[![Tests](https://img.shields.io/badge/tests-14%20passed-brightgreen)](#pengembangan)
[![Ruff](https://img.shields.io/badge/lint-ruff-000000?logo=ruff)](https://github.com/astral-sh/ruff)
[![mypy](https://img.shields.io/badge/types-mypy%20strict-2a6db2)](https://mypy-lang.org/)

</div>

---

> **Disclaimer:** TradingView tidak menyediakan API publik resmi. Proyek ini memakai library komunitas `tradingview-ta`, endpoint scanner/symbol-search TradingView, dan `yfinance` untuk data OHLCV. Semua data bersifat **informasi**, **bukan saran investasi**. Penggunaan tunduk pada ketentuan layanan masing-masing penyedia.

---

## Daftar Isi

- [Fitur](#fitur)
- [Daftar Tool](#daftar-tool)
- [Arsitektur](#arsitektur)
- [Instalasi](#instalasi)
- [Menjalankan](#menjalankan)
- [Menghubungkan ke Claude Desktop](#menghubungkan-ke-claude-desktop)
- [Contoh Prompt](#contoh-prompt)
- [Konfigurasi](#konfigurasi)
- [Pengembangan](#pengembangan)
- [Struktur Proyek](#struktur-proyek)
- [Kontribusi](#kontribusi)
- [Lisensi](#lisensi)

---

## Fitur

- **Analisis teknikal** lengkap (rekomendasi, osilator, moving average, indikator kunci).
- **Multi-timeframe** â€” analisis satu simbol di beberapa timeframe sekaligus + rekomendasi gabungan dan tingkat kesepakatan.
- **Riwayat harga OHLCV** via `yfinance` dengan pemetaan simbol otomatis (crypto, IDX, dll).
- **Support/Resistance otomatis** â€” pivot fraktal, clustering level, dan pivot indikator TradingView.
- **Screener lanjutan** â€” filter harga, volume, RSI, exchange, sektor, market cap; sort, paging, dan kolom kustom.
- **Pencarian simbol** berdasarkan nama atau kode.
- **Ringkasan pasar** â€” top gainers, top losers, dan volume terbesar.
- **Pelacakan sinyal** â€” deteksi perubahan sinyal antar-waktu dengan riwayat persisten.
- **Caching & retry** bawaan untuk mengurangi rate-limit dan mempercepat respons.
- **Type-safe & teruji** â€” `mypy --strict`, `ruff`, dan `pytest`.

---

## Daftar Tool

| Tool | Deskripsi |
|------|-----------|
| `get_technical_analysis` | Analisis teknikal satu simbol (rekomendasi, osilator, moving average, indikator kunci). |
| `get_multiple_technical_analysis` | Ringkasan analisis banyak simbol sekaligus (format `EXCHANGE:SYMBOL`). |
| `get_multi_timeframe_analysis` | Analisis satu simbol di beberapa timeframe + rekomendasi gabungan & `agreement` (`strong`/`mixed`). |
| `get_price_history` | Riwayat harga OHLCV (candle) via yfinance. |
| `get_support_resistance` | Level support/resistance otomatis (fraktal pivot + clustering + pivot indikator). |
| `run_screener` | Screener lanjutan: filter harga/volume/RSI/exchange/sektor/market cap, sort, paging, kolom kustom. |
| `search_symbols` | Cari simbol berdasarkan nama atau kode. |
| `get_market_overview` | Top gainers, top losers, dan volume terbesar per pasar. |
| `track_signal` | Catat sinyal terbaru & laporkan jika berubah dari catatan sebelumnya. |
| `get_signal_history` | Ambil seluruh riwayat sinyal yang tercatat. |
| `list_supported_intervals` | Daftar interval waktu yang didukung. |

**Interval yang didukung:** `1m`, `5m`, `15m`, `30m`, `1h`, `2h`, `4h`, `1d`, `1W`, `1M`.

---

## Arsitektur

```
Claude Desktop / klien MCP
        |  (stdio)
        v
+-----------------------+
|  server.py (FastMCP)  |  -> definisi 11 tool
+----------+------------+
           | asyncio.to_thread
           v
+-----------------------+-----------------------+
|            services.py (cache - retry - I/O)  |
+----------+------------+-----------+-----------+
           |            |           |
           v            v           v
   tradingview-ta   scanner API   symbol-search   yfinance
    (analisis)      (screener)    (cari simbol)   (OHLCV)
```

**Catatan implementasi**

- **Caching & retry** â€” hasil analisis di-cache 30 detik (riwayat harga 60 detik); request jaringan di-retry otomatis 3x dengan backoff.
- **Signal history** â€” `track_signal` menyimpan catatan ke `.tradingview_mcp_signal_history.json` di direktori kerja.
- **OHLCV** â€” `BTCUSDT` -> `BTC-USD`, exchange `IDX` -> `.JK`, interval TradingView dipetakan ke interval yfinance terdekat (mis. `4h` -> `60m`).

---

## Instalasi

**Prasyarat:** Python **3.10+**.

```bash
git clone https://github.com/floryid/TradingViewMCP.git
cd TradingViewMCP

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -e ".[dev]"
```

Opsional: salin `.env.example` menjadi `.env` untuk mengubah pengaturan default.

```bash
cp .env.example .env   # Windows: copy .env.example .env
```

---

## Menjalankan

```bash
python -m tradingview_mcp
# atau
tradingview-mcp
```

Server memakai transport **stdio**, jadi biasanya dijalankan otomatis oleh Claude Desktop (bukan dijalankan manual).

---

## Menghubungkan ke Claude Desktop

Edit `claude_desktop_config.json` (Windows: `%APPDATA%\Claude\claude_desktop_config.json`), lalu tambahkan:

```json
{
  "mcpServers": {
    "tradingview": {
      "command": "D:\\wamserver64\\www\\TradingViewMCP\\.venv\\Scripts\\python.exe",
      "args": ["-m", "tradingview_mcp"]
    }
  }
}
```

Sesuaikan `command` dengan path virtualenv Anda, lalu **restart Claude Desktop**.

---

## Contoh Prompt

```text
Berikan analisis teknikal AAPL di NASDAQ interval 4h.
Analisis AAPL multi-timeframe (4h, 1d, 1W).
Tampilkan riwayat harga BTCUSDT 4h, 100 candle terakhir.
Di mana support dan resistance terdekat untuk BBCA di IDX?
Bandingkan NASDAQ:AAPL, NASDAQ:MSFT, dan NASDAQ:NVDA.
Cari saham america dengan RSI di bawah 30 dan volume di atas 1 juta, urutkan volume.
Screener crypto dengan market cap di atas 1 miliar.
Cari simbol 'apple'.
Ringkasan pasar america hari ini: top gainers dan losers.
Lacak sinyal AAPL 1d dan beri tahu jika berubah.
```

---

## Konfigurasi

Semua variabel berawalan `TVMCP_` (lihat `.env.example`):

| Variabel | Default | Keterangan |
|----------|---------|------------|
| `TVMCP_SERVER_NAME` | `tradingview-mcp` | Nama server MCP. |
| `TVMCP_LOG_LEVEL` | `INFO` | Level logging (ke stderr). |
| `TVMCP_DEFAULT_SCREENER` | `america` | Pasar default. |
| `TVMCP_DEFAULT_EXCHANGE` | `NASDAQ` | Exchange default. |
| `TVMCP_DEFAULT_INTERVAL` | `1d` | Interval default. |
| `TVMCP_REQUEST_TIMEOUT` | `15` | Timeout request (detik). |
| `TVMCP_MAX_SYMBOLS` | `25` | Maks simbol per request (1-100). |
| `TVMCP_SCREENER_LIMIT` | `50` | Maks baris hasil screener (1-500). |

---

## Pengembangan

```bash
pytest          # jalankan test
ruff check .    # lint
mypy src        # type check (strict)
```

Kualitas kode dijaga dengan `ruff` (lint), `mypy --strict` (type), dan `pytest` (unit test).

---

## Struktur Proyek

```
TradingViewMCP/
|-- src/tradingview_mcp/
|   |-- config.py      # pengaturan (pydantic-settings)
|   |-- services.py    # analisis, OHLCV, S/R, screener, search, overview, signal history
|   |-- server.py      # definisi tool MCP (FastMCP)
|   |-- __main__.py    # python -m tradingview_mcp
|   `-- __init__.py
|-- tests/
|   `-- test_services.py
|-- .env.example
|-- pyproject.toml
`-- README.md
```

---

## Kontribusi

Kontribusi terbuka untuk siapa saja.

1. Fork repo & buat branch fitur (`git checkout -b feat/nama-fitur`).
2. Pastikan `pytest`, `ruff check .`, dan `mypy src` lulus.
3. Commit dengan pesan jelas & buka Pull Request.

---

## Lisensi

Dirilis di bawah lisensi **MIT**. Lihat [pyproject.toml](pyproject.toml) untuk detail.

---

<div align="center">

Dibuat untuk komunitas MCP & trading.

Jika proyek ini bermanfaat, beri bintang di GitHub.

</div>
