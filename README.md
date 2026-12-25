# 🐋 Whale Watch

[![Tes](https://github.com/Avalon2222/btc-whale-watch/actions/workflows/tes.yml/badge.svg)](https://github.com/Avalon2222/btc-whale-watch/actions/workflows/tes.yml) [![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://btc-whale-watch.streamlit.app)

> **Someone always moves first.**
> Dashboard yang memantau transaksi Bitcoin raksasa langsung dari blockchain publik, lalu bertanya dengan
> jujur: setelah paus bergerak, apakah harga ikut bergerak? Atau justru paus yang mengekor harga?
> Dibangun dengan Python, pandas, Plotly, dan Streamlit.

## 🇬🇧 In English

**Someone always moves first.** A dashboard that catches giant Bitcoin transactions ("whales") straight from the public blockchain, lines them up against 5-minute BTC-USD candles, and asks honestly: when a whale moves, does the price follow, or does the whale follow the price?

- **See** every whale as a bubble on the price timeline, with a link to the block explorer.
- **Measure** price moves 15 minutes, 1 hour, and 4 hours later, against an ordinary-moment baseline.
- **Classify** transaction patterns and test busy hours vs quiet hours with Spearman correlation.
- **Fresh every day:** a scheduled GitHub Actions job pulls new blocks and prices and keeps a rolling 7-day window.
- **Fetch** the latest blocks on demand, or run fully offline on the stored dataset.

**Built with:** Python, pandas, NumPy, Plotly, Streamlit  
**Data:** mempool.space and blockchain.info (on-chain), Coinbase 5-minute BTC-USD candles  
**Engineering:** pytest suite with CI on GitHub Actions, plus a learning mode with the concepts and code

*The rest of this README is in Indonesian.*

**🚀 Coba langsung di browser:** [btc-whale-watch.streamlit.app](https://btc-whale-watch.streamlit.app)

![Timeline](docs/screenshots/01_linimasa.png)

## Kenapa project ini ada?

Setiap hari ada cuitan "paus baru memindahkan 5.000 BTC ke bursa, siap-siap dump". Klaim seperti itu
hampir tidak pernah dicek balik. Project ini mencoba mengeceknya secara sistematis:

1. **Transaksi besar mana saja** yang terjadi dalam beberapa hari terakhir, dan bentuknya seperti apa?
2. **Berapa harga bergerak** 15 menit, 1 jam, dan 4 jam setelah tiap transaksi?
3. Apakah gerakan itu **lebih besar daripada gerakan di waktu-waktu biasa** (baseline)?
4. **Siapa yang bergerak duluan**: gejolak harga sebelum transaksi lebih besar, atau sesudahnya?

Ini pelengkap [btc-news-volatility](https://github.com/Avalon2222/btc-news-volatility): repo itu
mencari penyebab di berita, repo ini mencari penyebab di dalam blockchain sendiri.

## 🚀 Mulai dari sini

**Apa yang terjadi pada harga Bitcoin setelah paus memindahkan BTC dalam jumlah besar?** Buka aplikasinya, lalu coba tiga langkah ini:

1. **📈 Timeline**: Lihat transaksi besar sebagai gelembung. Makin besar gelembungnya, makin banyak BTC yang dipindah.
2. **📋 Whale list**: Cari transaksi terbesar lengkap dengan txid, alamat, dan biaya yang dibayar.
3. **📊 Price impact**: Bandingkan pergerakan harga setelah paus bergerak dengan pergerakan harga biasa (baseline).

Langkah yang sama juga tampil di aplikasi, di expander **🚀 Mulai dari sini** di atas deretan tab.

## Fitur

| Tab | Isi |
|---|---|
| 📈 Timeline | Harga BTC-USD per 5 menit + gelembung tiap transaksi paus (ukuran = BTC, warna = pola). Hover = ringkasan, klik = kartu detail dengan return sebelum/sesudah dan tautan ke mempool.space. Di bawahnya, BTC yang dipindahkan paus per jam |
| 📋 Whale list | Tabel semua transaksi sesuai filter, bisa diurutkan, tautan ke explorer, download CSV |
| 📊 Price impact | Rata-rata \|Δ harga\| setelah paus vs baseline per horizon, "siapa bergerak duluan", rata-rata return per pola, jam ramai vs jam sepi dengan korelasi Spearman |
| 🧭 How it works | Alur data, definisi, daftar keterbatasan |
| 🎓 Learning mode | Toggle di sidebar: tiap bagian mendapat penjelasan konsep + potongan kode |

Sidebar: ambang paus (50–2.000 BTC), rentang jam, filter pola, filter nilai bulat, dan tombol
**Fetch blok terbaru** yang mengambil ±1 jam blok terakhir dan melengkapi harga. Tanpa internet,
dashboard memakai dataset tersimpan di `data/`.

![Dampak ke harga](docs/screenshots/04_dampak_baseline.png)
![Kartu detail](docs/screenshots/02_klik_detail.png)

## Cara menjalankan

```bash
git clone https://github.com/Avalon2222/btc-whale-watch.git
cd btc-whale-watch
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Buka `http://localhost:8501`. Jalankan tes dengan `python -m pytest tests/ -v`. Tes yang sama otomatis jalan di GitHub Actions setiap push dan pull request.

Memperbarui data (butuh internet, tanpa API key):

```bash
python -m src.perbarui_harian        # semua sekaligus: blok baru, buang yang > 7 hari, lengkapi harga
python -m src.ambil_blok --jam 24    # atau satu per satu: unduh blok 24 jam terakhir yang belum ada
python -m src.ambil_harga            # lengkapi candle 5 menit sampai menutupi semua blok
```

Data di repo diperbarui otomatis setiap hari sekitar 05:23 WIB oleh workflow
[Perbarui data](.github/workflows/perbarui-data.yml). Workflow menyimpan jendela 7 hari terakhir supaya CSV
tidak terus membengkak, menjalankan tes, lalu meng-commit hasilnya. Streamlit Cloud ikut redeploy dari commit itu.
Workflow juga bisa dijalankan manual dari tab Actions (tombol *Run workflow*).

## Cara kerja (ringkas)

```mermaid
flowchart LR
    M[mempool.space<br/>daftar blok] --> B[blockchain.info<br/>isi blok lengkap]
    B -->|src/ambil_blok.py<br/>total output ≥ 50 BTC| P[data/transaksi_paus.csv]
    C[Coinbase<br/>candle 5 menit] -->|src/ambil_harga.py| H[data/btc_harga_5menit.csv]
    P --> A[src/analisis.py<br/>harga saat blok → return → baseline → per jam]
    H --> A
    A --> S[app.py<br/>Streamlit + Plotly]
```

Inti analisisnya:

```python
harga_saat = merge_asof(paus, harga, on="waktu", direction="backward")      # candle terakhir ≤ waktu blok
r_60m      = harga_pada(waktu + 60 menit) / harga_saat - 1                  # return 1 jam setelah paus
baseline   = harga["close"].shift(-12) / harga["close"] - 1                 # return 1 jam dari SETIAP candle
rasio      = r_60m.abs().mean() / baseline.abs().mean()                     # ≈ 1 berarti paus bukan sinyal
```

Kenapa harus ada baseline? Karena "harga bergerak 0,1% setelah paus" tidak berarti apa-apa kalau harga
memang bergerak 0,1% setiap jam. Penjelasan lengkap di [docs/BELAJAR.md](docs/BELAJAR.md).

## Temuan dari dataset tersimpan

Snapshot awal: 428 blok, 28–31 Oktober 2026 (72 jam), ambang default 500 BTC, harga turun sekitar 3,6% sepanjang
rentang itu.

- Ada **665 transaksi ≥ 500 BTC** dalam tiga hari (dan 4.570 kalau ambangnya 100 BTC, hampir 11 per blok).
  Totalnya 1,6 juta BTC "berpindah", tetapi angka itu menghitung koin yang sama berkali-kali: transaksi
  terbesar (**40.102 BTC, sekitar $3,1 miliar**) disusul 39.852 BTC dan 39.597 BTC dalam 45 menit
  berikutnya. Itu satu tumpukan yang sama yang membayar ±250 BTC tiap kali dan mengirim sisanya ke alamat
  baru, bukan tiga paus berbeda.
- **Harga satu jam setelah paus bergerak 0,40%, baseline 0,34%: rasio 1,19×.** Di 15 menit dan 4 jam rasionya
  1,21× dan 1,25×. Ada sedikit gejolak ekstra, tetapi jauh dari "paus bergerak, pasar guncang". Di ambang
  100 BTC rasionya turun ke sekitar 1,1×.
- **Siapa yang bergerak duluan?** Gejolak satu jam *sebelum* transaksi (0,44%) sedikit lebih besar daripada
  *sesudahnya* (0,40%). Kalau ada hubungan, arahnya lebih mirip paus bereaksi pada harga, bukan sebaliknya.
- Ketiga pola (konsolidasi, distribusi, transfer) sama-sama diikuti harga yang sedikit turun; hanya 40–43%
  kejadian diikuti kenaikan, persis seperti pasar secara umum di minggu yang sedang turun. Narasi "koin keluar
  bursa = bullish" tidak terlihat di data ini.
- **72 dari 73 jam** punya setidaknya satu transaksi ≥ 500 BTC. "Paus bergerak" bukan peristiwa langka; itu
  kondisi normal jaringan. Korelasi Spearman BTC paus per jam vs gejolak jam berikutnya: +0,15 (lemah).
- Hanya 5% transaksi memakai nilai bulat, dan porsinya tidak naik di ambang lebih tinggi (4% pada
  ≥ 1.000 BTC). Transfer tepat 1.000 BTC memang biasanya urusan internal kustodian, tetapi kustodian besar
  jelas tidak selalu memakai angka bulat. Filter "hanya nilai bulat" di sidebar ada untuk mengecek dugaan
  seperti ini, bukan untuk mempercayainya.

Angka di atas berasal dari snapshot awal. Sejak data diperbarui otomatis tiap hari, dashboard selalu memakai
7 hari terakhir, jadi angkanya berubah kalau slider digeser atau data diperbarui, dan memang itu tujuannya.

## Struktur folder

```
btc-whale-watch/
├── app.py                     # dashboard Streamlit (tampilan)
├── src/
│   ├── ambil_blok.py          # mempool.space + blockchain.info → transaksi paus
│   ├── ambil_harga.py         # Coinbase → candle 5 menit
│   ├── perbarui_harian.py     # dua skrip di atas + jendela 7 hari (dipakai workflow harian)
│   ├── muat_data.py           # baca + validasi CSV
│   └── analisis.py            # harga saat blok, return, baseline, per jam, Spearman
├── data/
│   ├── transaksi_paus.csv     # transaksi ≥ 50 BTC
│   ├── blok.csv               # ringkasan blok yang sudah diproses
│   ├── btc_harga_5menit.csv
│   └── SUMBER_DATA.md
├── tests/                     # pytest, tanpa internet
└── docs/
    ├── BELAJAR.md             # panduan 10 langkah
    ├── LATIHAN.md             # 9 latihan bertingkat
    └── screenshots/
```

## Keterbatasan

- **Korelasi bukan sebab-akibat.** Paus dan harga bisa sama-sama bereaksi pada berita yang sama.
- **Tidak ada label alamat.** Dashboard tidak tahu alamat mana milik bursa; pola konsolidasi/distribusi
  hanya tebakan dari bentuk transaksi. Satu transaksi besar sering kali bursa merapikan saldo internal.
- **Waktu transaksi = waktu blok.** Transaksi sudah terlihat di mempool beberapa menit sebelumnya.
- **Rentang data pendek.** Beberapa hari saja; minggu lain bisa bercerita lain. Latihan 9 di
  LATIHAN.md membahas versi waktu nyata.
- **Bukan saran investasi.** Ini alat belajar untuk menguji narasi dengan data.

## 📒 Kamus data

Setiap kolom di berkas CSV dan JSON folder `data/` dirangkum otomatis: jenis (angka bulat, angka desimal, tanggal,
boolean, kategori, atau teks), jumlah baris terisi, nilai unik, nilai terkecil dan terbesar, serta beberapa contoh.
Bagian **📒 Kamus data** di tab penjelasan menampilkannya per berkas dan bisa diunduh sebagai Markdown; salinan
yang sudah dibuat tersimpan di [`docs/KAMUS_DATA.md`](docs/KAMUS_DATA.md). Jenisnya ditebak dari isinya, jadi
kolom berisi `ya/tidak` tercatat sebagai boolean dan kolom tanggal berformat ISO 8601 tercatat sebagai tanggal.

Setelah data berubah, perbarui kamusnya:

```bash
python -m src.kamus_data          # tulis ulang docs/KAMUS_DATA.md
python -m src.kamus_data --cek    # pastikan berkas dan kolomnya masih sama (keluar 1 kalau beda)
```

## 🏆 Klasemen

Di tab penjelasan ada ekspander **🏆 Klasemen**. Pilih satu berkas data, kolom kategorinya (misalnya negara atau
provinsi), dan ukurannya: total, rata-rata, atau maksimum satu kolom angka, atau sekadar jumlah baris. Kategori lalu
diurutkan dari yang terbesar (atau terkecil) dalam grafik batang dan tabel, lengkap dengan pangsanya terhadap total;
kategori di luar daftar dilipat menjadi satu baris supaya totalnya tetap utuh.
Bawaannya berkas `transaksi_paus.csv` dengan kategori dan ukuran yang paling masuk akal dari isinya, sepuluh teratas.

Dari terminal:

```bash
python -m src.klasemen                       # berkas contoh, kategori dan ukuran bawaan, 10 teratas
python -m src.klasemen data/transaksi_paus.csv pola "jumlah baris" - 5 terbawah
```

Semua logikanya murni di `src/klasemen.py` dan diuji di `tests/test_klasemen.py`. Kolom kategori dikenali dari isinya
(teks dengan 2–500 nilai berbeda; tautan, pengenal, dan keterangan panjang dilewati), peringkat memakai aturan
kompetisi (nilai sama berbagi posisi dan posisi berikutnya dilompati), dan baris tanpa kategori dihitung lalu
dilaporkan, bukan dibuang diam-diam.

## 📆 Bandingkan dua periode

Di tab penjelasan ada ekspander **📆 Bandingkan dua periode**. Pilih satu berkas data, kolom waktunya, dan satuan
periode (tahun, bulan, minggu, hari, atau jam), lalu dua periode ditampilkan berdampingan: jumlah baris serta total
dan rata-rata tiap kolom angka, dengan selisih dan persentase perubahannya. Bawaannya dua periode terakhir yang ada
datanya; pada `transaksi_paus.csv` itu dua hari terbaru.

Dari terminal:

```bash
python -m src.dua_periode                      # berkas contoh, dua periode terakhir
python -m src.dua_periode data/transaksi_paus.csv waktu bulan <periode A> <periode B>
```

Semua logikanya murni di `src/dua_periode.py` dan diuji di `tests/test_dua_periode.py`. Kolom waktu dikenali dari
isinya (tanggal ISO, tahun, atau stempel waktu Unix), kolom pengenal seperti id, kode, IMO, dan MMSI serta koordinat
sengaja tidak dijumlahkan, dan periode yang kosong tidak ditawarkan supaya perbandingannya selalu punya isi.

## 🔍 Cari di semua data

Pertanyaan yang paling sering muncul saat membuka folder `data/` adalah "kata ini ada di berkas mana?". Bagian
**🔍 Cari di semua data** di tab penjelasan menjawabnya dengan satu kotak: ketik kata atau angka (minimal 2
karakter), lalu semua berkas CSV dan JSON di `data/` diperiksa sekaligus tanpa peka huruf besar maupun aksen.
Hasilnya berupa tabel berkas yang cocok (jumlah baris cocok, total baris, kolom tempat kata itu muncul) dan
beberapa contoh baris dengan kata kuncinya ditebalkan.

Logikanya ada di `src/pencarian.py` dan bisa dipakai langsung dari Python:

```python
from src import pencarian

for cocokan in pencarian.cari_di_data("konsolidasi"):
    print(cocokan.berkas, cocokan.baris_cocok, cocokan.nama_kolom)
```

## 🔄 Apa yang berubah sejak cuplikan terakhir

Berkas di `data/` bisa berubah tanpa terasa, apalagi yang diperbarui otomatis. `data/cuplikan_data.json`
menyimpan cuplikan setiap berkas data pada satu titik waktu: jumlah baris, daftar kolom, ukuran, dan sidik
SHA-256 isinya. Bagian **🔄 Apa yang berubah sejak cuplikan terakhir** di tab penjelasan membandingkan data
yang sedang dipakai aplikasi dengan cuplikan itu, lalu menandai berkas yang baru, hilang, bertambah atau
berkurang baris, dan kolom yang berubah.

Setelah data baru diperiksa, perbarui cuplikannya:

```bash
python -m src.cuplikan          # tulis cuplikan baru
python -m src.cuplikan --cek    # hanya tampilkan perbedaan (keluar 1 kalau ada yang berubah)
```

## 📚 Cara mengutip

Kalau angka, grafik, atau kode dari proyek ini kamu pakai di tulisan, presentasi, atau laporan, kutip seperti ini (gaya APA):

> Avalon2222. (2026). Whale Watch [Perangkat lunak]. GitHub. https://github.com/Avalon2222/btc-whale-watch. Aplikasi web: https://btc-whale-watch.streamlit.app.

Versi BibTeX, kutipan untuk setiap sumber data, dan tombol unduh `.bib` ada di aplikasi, bagian **📚 Cara mengutip** (satu tempat dengan glosarium). GitHub juga membaca [`CITATION.cff`](CITATION.cff), jadi tombol **Cite this repository** di sidebar repo langsung memberi format APA dan BibTeX.

Yang paling penting tetap sumber aslinya. Sebutkan juga:

- [mempool.space REST API](https://mempool.space/docs/api/rest), The Mempool Open Source Project
- [Blockchain Data API (rawblock)](https://www.blockchain.com/explorer/api/blockchain_api), Blockchain.com
- [Coinbase Exchange API: candle BTC-USD](https://docs.cdp.coinbase.com/exchange/), Coinbase

## Lisensi

MIT. Data blockchain bersifat publik; harga milik Coinbase Exchange.
