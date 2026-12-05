<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:7F5AF0,50:2CB67D,100:FF8906&height=200&section=header&text=TradingView%20MCP&fontSize=56&fontColor=ffffff&animation=fadeIn&fontAlignY=40&desc=Model%20Context%20Protocol%20Server%20for%20TradingView&descAlignY=60&descSize=16" width="100%" alt="TradingView MCP" />

<br/>

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-Compatible-7F5AF0?style=for-the-badge)](https://modelcontextprotocol.io)
[![Tools](https://img.shields.io/badge/Tools-11-9D4EDD?style=for-the-badge)](#daftar-tool)
[![Tests](https://img.shields.io/badge/Tests-14%20Passed-2CB67D?style=for-the-badge&logo=pytest&logoColor=white)](#pengembangan)
[![Ruff](https://img.shields.io/badge/Lint-Ruff-D7FF00?style=for-the-badge&logo=ruff&logoColor=black)](https://github.com/astral-sh/ruff)
[![mypy](https://img.shields.io/badge/Types-mypy%20strict-FF5C8A?style=for-the-badge&logo=python&logoColor=white)](https://mypy-lang.org/)
[![License](https://img.shields.io/badge/License-MIT-FF8906?style=for-the-badge)](#lisensi)

<br/>

**Server MCP** yang menghubungkan Claude dan klien MCP lain ke data **TradingView** â€” analisis teknikal, riwayat harga OHLCV, support/resistance otomatis, screener lanjutan, pencarian simbol, ringkasan pasar, dan pelacakan sinyal.

</div>

---

> [!IMPORTANT]
> **Disclaimer** â€” TradingView tidak menyediakan API publik resmi. Proyek ini memakai library komunitas `tradingview-ta`, endpoint scanner/symbol-search TradingView, dan `yfinance` untuk data OHLCV. Semua data bersifat **informasi**, **bukan saran investasi**. Penggunaan tunduk pada ketentuan layanan masing-masing penyedia.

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

| Fitur | Deskripsi |
|:--|:--|
| **Analisis Teknikal** | Rekomendasi, osilator, moving average, dan indikator kunci langsung dari TradingView. |
| **Multi-Timeframe** | Analisis satu simbol di beberapa timeframe sekaligus, plus rekomendasi gabungan dan tingkat kesepakatan. |
| **Riwayat OHLCV** | Data candle historis via `yfinance`, dengan pemetaan simbol otomatis (crypto, IDX, dll). |
| **Support / Resistance** | Level otomatis dari pivot fraktal, clustering, dan pivot indikator TradingView. |
| **Screener Lanjutan** | Filter harga, volume, RSI, exchange, sektor, market cap; sort, paging, dan kolom kustom. |
| **Pencarian Simbol** | Cari simbol berdasarkan nama atau kode dengan cepat. |
| **Ringkasan Pasar** | Top gainers, top losers, dan volume terbesar per pasar. |
| **Pelacakan Sinyal** | Deteksi perubahan sinyal antar-waktu dengan riwayat persisten. |
| **Caching & Retry** | Cache TTL dan retry otomatis untuk mengurangi rate-limit dan mempercepat respons. |
| **Type-Safe & Teruji** | Dijaga dengan `mypy --strict`, `ruff`, dan `pytest`. |

---

## Daftar Tool

| Kategori | Tool | Deskripsi |
|:--|:--|:--|
| **Analisis** | `get_technical_analysis` | Analisis teknikal satu simbol. |
| **Analisis** | `get_multiple_technical_analysis` | Ringkasan banyak simbol (`EXCHANGE:SYMBOL`). |
| **Analisis** | `get_multi_timeframe_analysis` | Beberapa timeframe + rekomendasi gabungan & `agreement`. |
| **Pasar** | `get_price_history` | Riwayat harga OHLCV (candle). |
| **Pasar** | `get_support_resistance` | Level support/resistance otomatis. |
| **Pasar** | `get_market_overview` | Top gainers, top losers, most active. |
| **Screener** | `run_screener` | Screener lanjutan dengan filter, sort, paging, kolom kustom. |
| **Screener** | `search_symbols` | Cari simbol berdasarkan nama atau kode. |
| **Pelacakan** | `track_signal` | Catat sinyal & laporkan jika berubah. |
| **Pelacakan** | `get_signal_history` | Seluruh riwayat sinyal yang tercatat. |
| **Utilitas** | `list_supported_intervals` | Daftar interval yang didukung. |

> [!TIP]
> **Interval yang didukung:** `1m` `5m` `15m` `30m` `1h` `2h` `4h` `1d` `1W` `1M`

---

## Arsitektur

```text
Claude Desktop / MCP Client
        |  stdio
        v
  server.py (FastMCP)  --  11 tools
        |  asyncio.to_thread
        v
  services.py  --  cache . retry . I/O
        |
   +----+-------------+--------------+
   v    v             v              v
 tradingview-ta   scanner API   symbol-search   yfinance
  (analisis)      (screener)    (cari simbol)   (OHLCV)
```

> [!NOTE]
> **Caching & retry** â€” analisis di-cache 30 detik (riwayat harga 60 detik); request jaringan di-retry otomatis 3x dengan backoff.
>
> **Signal history** â€” `track_signal` menyimpan catatan ke `.tradingview_mcp_signal_history.json` di direktori kerja.
>
> **OHLCV** â€” `BTCUSDT` -> `BTC-USD`, exchange `IDX` -> `.JK`, interval TradingView dipetakan ke interval yfinance terdekat (mis. `4h` -> `60m`).

---

## Instalasi

**Prasyarat:** Python **3.10+**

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

> [!TIP]
> Opsional: salin `.env.example` menjadi `.env` untuk mengubah pengaturan default.
>
> `cp .env.example .env` &nbsp; (Windows: `copy .env.example .env`)

---

## Menjalankan

```bash
python -m tradingview_mcp
# atau
tradingview-mcp
```

> [!NOTE]
> Server memakai transport **stdio**, sehingga umumnya dijalankan otomatis oleh Claude Desktop, bukan manual.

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

> [!WARNING]
> Sesuaikan `command` dengan path virtualenv Anda, lalu **restart Claude Desktop** agar server termuat ulang.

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
|:--|:--|:--|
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

| Perintah | Fungsi |
|:--|:--|
| `pytest` | Menjalankan unit test. |
| `ruff check .` | Lint kode. |
| `mypy src` | Type check (strict). |

> [!TIP]
> Kualitas kode dijaga dengan `ruff` (lint), `mypy --strict` (type), dan `pytest` (unit test).

---

## Struktur Proyek

```text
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

1. Fork repo dan buat branch fitur (`git checkout -b feat/nama-fitur`).
2. Pastikan `pytest`, `ruff check .`, dan `mypy src` lulus.
3. Commit dengan pesan jelas dan buka Pull Request.

---

## Lisensi

Dirilis di bawah lisensi **MIT**. Lihat [LICENSE](LICENSE) untuk detail.

---

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:FF8906,50:2CB67D,100:7F5AF0&height=140&section=footer" width="100%" alt="footer" />

</div>
