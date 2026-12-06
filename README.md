<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:7F5AF0,50:2CB67D,100:FF8906&height=220&section=header&text=TradingView%20MCP&fontSize=58&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=Model%20Context%20Protocol%20Server%20for%20TradingView&descAlignY=58&descSize=16" width="100%" alt="TradingView MCP" />

<a href="https://github.com/floryid/TradingViewMCP">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1000&color=2CB67D&center=true&vCenter=true&width=680&lines=Analisis+teknikal+multi-indikator;Riwayat+OHLCV+%2B+Support%2FResistance;Screener+pasar+%2B+Pencarian+simbol;Pelacakan+sinyal+real-time" alt="Typing SVG" />
</a>

<br/>

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-Compatible-7F5AF0?style=for-the-badge)](https://modelcontextprotocol.io)
[![Tools](https://img.shields.io/badge/Tools-11-9D4EDD?style=for-the-badge)](#-referensi-tool)
[![Transport](https://img.shields.io/badge/Transport-stdio-2CB67D?style=for-the-badge)](#-cara-kerja)
[![Ruff](https://img.shields.io/badge/Lint-Ruff-D7FF00?style=for-the-badge&logo=ruff&logoColor=black)](https://github.com/astral-sh/ruff)
[![mypy](https://img.shields.io/badge/Types-mypy%20strict-FF5C8A?style=for-the-badge&logo=python&logoColor=white)](https://mypy-lang.org/)
[![License](https://img.shields.io/badge/License-MIT-FF8906?style=for-the-badge)](#-lisensi)

<br/>

**Hubungkan Claude ke data TradingView: analisis teknikal multi-indikator, riwayat OHLCV, support/resistance, screener pasar, pencarian simbol, ringkasan pasar, dan pelacakan sinyal &mdash; langsung dari percakapan.**

</div>

---

> [!IMPORTANT]
> **Disclaimer** &mdash; TradingView tidak menyediakan API publik resmi untuk data ini. Proyek ini memakai library komunitas `tradingview-ta`, endpoint scanner/pencarian simbol TradingView yang tidak terdokumentasi, dan `yfinance` untuk data OHLCV. Perilakunya dapat berubah sewaktu-waktu. Proyek ini tidak berafiliasi dengan TradingView. Seluruh keluaran bersifat **informasi**, **bukan saran investasi**. Anda bertanggung jawab atas kepatuhan terhadap ketentuan layanan masing-masing penyedia.

---

## :bookmark_tabs: Daftar Isi

- [:sparkles: Fitur](#-fitur)
- [:gear: Cara Kerja](#-cara-kerja)
- [:package: Instalasi](#-instalasi)
- [:electric_plug: Menghubungkan ke Claude Desktop](#-menghubungkan-ke-claude-desktop)
- [:wrench: Referensi Tool](#-referensi-tool)
- [:speech_balloon: Contoh Prompt](#-contoh-prompt)
- [:control_knobs: Konfigurasi](#-konfigurasi)
- [:hammer_and_wrench: Pengembangan](#-pengembangan)
- [:sos: Troubleshooting](#-troubleshooting)
- [:open_file_folder: Struktur Proyek](#-struktur-proyek)
- [:warning: Batasan](#-batasan)
- [:scroll: Lisensi](#-lisensi)

---

## :sparkles: Fitur

| Fitur | Deskripsi |
|:--|:--|
| **Analisis Teknikal** | Rekomendasi, osilator, moving average, dan indikator kunci (RSI, MACD, Stochastic, ADX, CCI, EMA/SMA 20/50/200, Bollinger Bands, ATR). |
| **Perbandingan Simbol** | Bandingkan banyak simbol sekaligus dalam satu permintaan. |
| **Multi-Timeframe** | Analisis satu simbol di beberapa timeframe, plus rekomendasi gabungan dan tingkat kesepakatan (`agreement`). |
| **Riwayat OHLCV** | Data candle historis via `yfinance`, dengan pemetaan simbol otomatis (crypto, IDX, dll). |
| **Support / Resistance** | Level otomatis dari pivot fraktal dan pivot indikator TradingView. |
| **Screener Lanjutan** | Filter harga, volume, RSI, exchange, sektor, market cap; sort, paging, dan kolom kustom. |
| **Pencarian Simbol** | Cari simbol berdasarkan nama atau kode dengan cepat. |
| **Ringkasan Pasar** | Top gainers, top losers, dan volume terbesar per pasar. |
| **Pelacakan Sinyal** | Deteksi perubahan sinyal antar-waktu dengan riwayat persisten. |
| **Non-Blocking** | Pemanggilan jaringan di thread terpisah sehingga event loop tetap responsif. |
| **Type-Safe & Teruji** | Dijaga dengan `mypy --strict`, `ruff`, dan `pytest` tanpa akses jaringan. |

---

## :gear: Cara Kerja

```mermaid
flowchart LR
    A[Claude Desktop] -- MCP via stdio --> B[tradingview-mcp]
    B --> C[tradingview-ta]
    B --> D[Scanner TradingView]
    B --> F[yfinance]
    C --> E[(Data TradingView)]
    D --> E
    F --> G[(Data OHLCV)]
```

Claude Desktop menjalankan server ini sebagai proses lokal dan berkomunikasi lewat stdio. Tidak ada server online, domain, atau port yang perlu dibuka. Data diambil langsung dari komputer Anda ke penyedia data.

---

## :package: Instalasi

**Prasyarat:** Python **3.10+**

```bash
git clone https://github.com/floryid/TradingViewMCP.git
cd TradingViewMCP

python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -e ".[dev]"
```

> [!TIP]
> Opsional: salin `.env.example` menjadi `.env` untuk mengubah pengaturan default.

Uji bahwa server bisa dimuat:

```bash
python -c "from tradingview_mcp.server import mcp; print('OK', mcp.name)"
```

---

## :electric_plug: Menghubungkan ke Claude Desktop

1. Buka Claude Desktop, lalu **Settings > Desktop app**.
2. Pada bagian **Local MCP servers**, klik **Edit config**. Gunakan tombol ini, bukan path manual, karena lokasi file berbeda antar jenis instalasi (misalnya versi Microsoft Store memakai folder `Claude-Data` di `%LOCALAPPDATA%`).
3. Tambahkan blok `mcpServers` berikut. Jika file sudah berisi pengaturan lain, jangan dihapus, cukup tambahkan blok ini di dalam objek yang sama dan pisahkan dengan koma.

```json
{
  "mcpServers": {
    "tradingview": {
      "command": "D:\\path\\ke\\TradingViewMCP\\.venv\\Scripts\\python.exe",
      "args": ["-m", "tradingview_mcp"]
    }
  }
}
```

Pada macOS/Linux, ganti `command` dengan path Python di virtualenv, misalnya `/home/user/TradingViewMCP/.venv/bin/python`.

> [!WARNING]
> Sesuaikan `command` dengan path virtualenv Anda, lalu **Quit** Claude Desktop sepenuhnya (dari system tray, bukan hanya menutup jendela) dan buka lagi.

4. Di **Settings > Desktop app**, server `tradingview` harus berstatus **Running**.

---

## :wrench: Referensi Tool

| Tool | Parameter | Deskripsi |
|------|-----------|-----------|
| `get_technical_analysis` | `symbol`, `exchange?`, `screener?`, `interval?` | Analisis teknikal lengkap satu simbol. |
| `get_multiple_technical_analysis` | `symbols`, `screener?`, `interval?` | Ringkasan banyak simbol berformat `EXCHANGE:SYMBOL`. Maksimal sesuai `TVMCP_MAX_SYMBOLS`. |
| `get_multi_timeframe_analysis` | `symbol`, `exchange?`, `screener?`, `intervals?` | Analisis satu simbol di beberapa timeframe + rekomendasi gabungan dan `agreement`. |
| `get_price_history` | `symbol`, `exchange?`, `screener?`, `interval?`, `period?`, `limit?` | Riwayat harga OHLCV (candle) via yfinance. |
| `get_support_resistance` | `symbol`, `exchange?`, `screener?`, `interval?`, `limit?` | Level support/resistance otomatis dari candle dan pivot indikator. |
| `run_screener` | `market?`, `min_price?`, `max_price?`, `min_volume?`, `min_rsi?`, `max_rsi?`, `limit?`, `exchange?`, `sector?`, `min_market_cap?`, `max_market_cap?`, `sort_by?`, `sort_order?`, `offset?`, `columns?` | Screener lanjutan: filter, sort, paging, kolom kustom. |
| `search_symbols` | `query`, `market?`, `limit?` | Cari simbol berdasarkan nama atau kode. |
| `get_market_overview` | `market?`, `limit?` | Top gainers, top losers, dan volume terbesar. |
| `track_signal` | `symbol`, `exchange?`, `screener?`, `interval?` | Catat sinyal terbaru dan laporkan jika berubah. |
| `get_signal_history` | - | Seluruh riwayat sinyal yang tercatat. |
| `list_supported_intervals` | - | Daftar interval yang didukung. |

> [!TIP]
> **Interval yang didukung:** `1m` `5m` `15m` `30m` `1h` `2h` `4h` `1d` `1W` `1M`

**Contoh nilai:**

| Pasar | `screener` | `exchange` | `symbol` |
|-------|-----------|------------|----------|
| Saham AS | `america` | `NASDAQ` | `AAPL` |
| Saham Indonesia | `indonesia` | `IDX` | `BBCA` |
| Kripto | `crypto` | `BINANCE` | `BTCUSDT` |

Jika terjadi kesalahan (simbol tidak ditemukan, interval tidak valid, jaringan gagal), tool mengembalikan objek `{"error": "..."}` sehingga Claude dapat menjelaskannya kepada Anda.

> [!NOTE]
> `track_signal` menyimpan riwayat ke `.tradingview_mcp_signal_history.json` di direktori kerja.

---

## :speech_balloon: Contoh Prompt

```text
Berikan analisis teknikal AAPL di NASDAQ interval 4h.
Bandingkan NASDAQ:AAPL, NASDAQ:MSFT, dan NASDAQ:NVDA pada interval harian.
Analisis AAPL multi-timeframe (4h, 1d, 1W).
Tampilkan riwayat harga BTCUSDT 4h, 100 candle terakhir.
Di mana support dan resistance terdekat untuk BBCA di IDX?
Cari saham america dengan RSI di bawah 30 dan volume di atas 1 juta.
Cari simbol 'apple'.
Ringkasan pasar america hari ini: top gainers dan losers.
Lacak sinyal AAPL 1d dan beri tahu jika berubah.
Apa saja interval waktu yang didukung?
```

---

## :control_knobs: Konfigurasi

Semua variabel berawalan `TVMCP_` dan dapat diatur lewat environment variable atau file `.env`.

| Variabel | Default | Keterangan |
|----------|---------|------------|
| `TVMCP_SERVER_NAME` | `tradingview-mcp` | Nama server MCP |
| `TVMCP_LOG_LEVEL` | `INFO` | Level logging (ditulis ke stderr) |
| `TVMCP_DEFAULT_SCREENER` | `america` | Pasar default |
| `TVMCP_DEFAULT_EXCHANGE` | `NASDAQ` | Exchange default |
| `TVMCP_DEFAULT_INTERVAL` | `1d` | Interval default |
| `TVMCP_REQUEST_TIMEOUT` | `15` | Timeout request (detik) |
| `TVMCP_MAX_SYMBOLS` | `25` | Maksimal simbol per request (1 sampai 100) |
| `TVMCP_SCREENER_LIMIT` | `50` | Batas atas baris hasil screener (1 sampai 500) |

Untuk server stdio, log selalu ke stderr karena stdout dipakai oleh protokol MCP.

---

## :hammer_and_wrench: Pengembangan

| Perintah | Fungsi |
|:--|:--|
| `pytest` | Menjalankan unit test (tanpa akses jaringan). |
| `ruff check .` | Lint kode. |
| `mypy src` | Type check (strict). |

Uji interaktif dengan [MCP Inspector](https://github.com/modelcontextprotocol/inspector):

```bash
npx @modelcontextprotocol/inspector python -m tradingview_mcp
```

Jalankan perintah di atas dengan Python dari virtualenv proyek.

---

## :sos: Troubleshooting

| Gejala | Penyebab umum | Solusi |
|--------|---------------|--------|
| `tradingview` tidak muncul di Local MCP servers | Claude belum dimuat ulang, atau file config yang diedit bukan yang dibaca Claude | Gunakan **Edit config**, simpan, lalu Quit penuh dan buka ulang Claude Desktop |
| Status **Failed** | Path Python salah atau paket belum terpasang | Pastikan `python.exe` di path itu ada, dan jalankan `pip install -e .` di virtualenv yang sama |
| `ModuleNotFoundError: mcp.server.fastmcp` | Terpasang `mcp` 2.x | Proyek ini mengunci `mcp<2`. Jalankan `pip install -e .` ulang |
| Config diabaikan | JSON tidak valid | Cek koma, kurung, dan backslash ganda (`\\`) pada path Windows |
| Hasil berisi `error` | Simbol, exchange, atau screener tidak cocok | Periksa kombinasi exchange dan screener, misalnya `NASDAQ` dengan `america` |
| Timeout atau gagal koneksi | Jaringan atau pembatasan dari TradingView | Naikkan `TVMCP_REQUEST_TIMEOUT` dan coba lagi nanti |

Log server dapat dilihat lewat tombol **View logs** di **Settings > Desktop app**.

---

## :open_file_folder: Struktur Proyek

```
TradingViewMCP/
|-- src/tradingview_mcp/
|   |-- __init__.py
|   |-- __main__.py     # python -m tradingview_mcp
|   |-- config.py       # pengaturan (pydantic-settings)
|   |-- services.py     # analisis, OHLCV, S/R, screener, search, overview, signal history
|   |-- server.py       # definisi tool MCP (FastMCP)
|   `-- py.typed
|-- tests/
|   `-- test_services.py
|-- .env.example
|-- pyproject.toml
`-- README.md
```

---

## :warning: Batasan

- Bergantung pada layanan tidak resmi, sehingga bisa rusak jika TradingView mengubah endpoint atau menerapkan pembatasan.
- Data bisa tertunda, tergantung exchange dan kebijakan TradingView.
- Hanya berjalan secara lokal lewat stdio. Tidak dapat dipakai dari claude.ai di browser tanpa transport HTTP dan hosting tersendiri.
- Bukan alat eksekusi order. Server ini hanya membaca data.

---

## :scroll: Lisensi

Dirilis di bawah lisensi **MIT**. Lihat [LICENSE](LICENSE) untuk detail.

---

## :shield: Disclaimer

Proyek ini disediakan apa adanya untuk tujuan informasi dan edukasi. Analisis teknikal bukan jaminan hasil, dan keluaran server ini bukan saran investasi, keuangan, atau hukum. Selalu lakukan riset sendiri dan kelola risiko Anda.

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:FF8906,50:2CB67D,100:7F5AF0&height=140&section=footer" width="100%" alt="footer" />

</div>
