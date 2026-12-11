# 📒 Kamus data · Whale Watch

Dibuat otomatis dari isi folder `data/` pada 11 Des 2026 20:03 WIB dengan `python -m src.kamus_data`. 3 berkas data, 24 kolom, 31.581 baris. Jenis kolom: 6 angka bulat, 10 angka desimal, 3 tanggal, 1 boolean, 1 kategori, 3 teks.

| Berkas | Baris | Kolom | Jenis kolom |
|---|---:|---:|---|
| `blok.csv` | 936 | 6 | 3 angka bulat, 1 angka desimal, 1 tanggal, 1 teks |
| `btc_harga_5menit.csv` | 2.046 | 6 | 5 angka desimal, 1 tanggal |
| `transaksi_paus.csv` | 28.599 | 12 | 3 angka bulat, 4 angka desimal, 1 tanggal, 1 boolean, 1 kategori, 2 teks |

## `blok.csv`

936 baris · 6 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `tinggi` | angka bulat | 936 | 936 | 978744 | 979679 | 978744 · 978745 · 978746 |
| `hash` | teks | 936 | 936 |  |  | 00000000000000000001a6e86fd8d073cb14b6b… · 000000000000000000012c27b7928f329044ebe… · 000000000000000000010b0f0c51d956c7734ff… |
| `waktu` | tanggal | 936 | 936 | 2026-12-04 11:46:12 | 2026-12-11 11:36:28 | 2026-12-04 11:46:12 · 2026-12-04 12:15:56 · 2026-12-04 12:21:55 |
| `jumlah_tx` | angka bulat | 936 | 841 | 1 | 10528 | 3705 · 3701 · 3421 |
| `jumlah_paus` | angka bulat | 936 | 102 | 0 | 142 | 98 · 99 · 32 |
| `btc_paus` | angka desimal | 936 | 916 | 0 | 194116.4 | 18046.08 · 19675.3 · 9939.6 |

## `btc_harga_5menit.csv`

2.046 baris · 6 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `waktu` | tanggal | 2.046 | 2.046 | 2026-12-04 09:50:00 | 2026-12-11 12:15:00 | 2026-12-04 09:50:00 · 2026-12-04 09:55:00 · 2026-12-04 10:00:00 |
| `open` | angka desimal | 2.046 | 2.042 | 41093.39 | 52444.2 | 50688.02 · 50545.9 · 50406.15 |
| `high` | angka desimal | 2.046 | 2.032 | 41619.02 | 52686.05 | 50695.63 · 50577.93 · 50553.13 |
| `low` | angka desimal | 2.046 | 2.036 | 40810.66 | 52311.36 | 50464.17 · 50330.05 · 50369.25 |
| `close` | angka desimal | 2.046 | 2.045 | 41092.56 | 52442.98 | 50542.49 · 50409.74 · 50536.11 |
| `volume` | angka desimal | 2.046 | 2.046 | 6.2 | 2585.95 | 51.72 · 84.14 · 66.64 |

## `transaksi_paus.csv`

28.599 baris · 12 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `txid` | teks | 28.599 | 28.599 |  |  | e3ed597bcf3e2ec565f6f86b7a59bb85beb6d59… · 3b7273632a61c8bf5ee036bc77d558c7c22c0c1… · 714a505969bf21d973b0bcaf08dd6184300b990… |
| `waktu` | tanggal | 28.599 | 915 | 2026-12-04 11:46:12 | 2026-12-11 11:36:28 | 2026-12-04 11:46:12 · 2026-12-04 12:15:56 · 2026-12-04 12:21:55 |
| `tinggi_blok` | angka bulat | 28.599 | 915 | 978744 | 979679 | 978744 · 978745 · 978746 |
| `jumlah_input` | angka bulat | 28.599 | 233 | 1 | 805 | 1 · 10 · 3 |
| `jumlah_output` | angka bulat | 28.599 | 159 | 1 | 1679 | 2 · 3 · 8 |
| `total_btc` | angka desimal | 28.599 | 28.153 | 50 | 66000 | 67.78 · 84.23 · 259.8 |
| `input_btc` | angka desimal | 28.599 | 26.932 | 50 | 66000 | 67.78 · 84.23 · 259.8 |
| `fee_btc` | angka desimal | 28.599 | 6.892 | 0 | 0.01 | 0.0001085 · 0.0001245 · 0.0002045 |
| `output_terbesar_btc` | angka desimal | 28.599 | 26.115 | 1 | 66000 | 64.28 · 50.96 · 56.27 |
| `alamat_terbesar` | teks | 28.599 | 5.448 |  |  | 324H9uyTV9bPgAVgmdJNxPKKKZmowk5CYq · bc1qjkmshg5uld03h0ys32f6h2v2x5f0d25r0cl… · bc1q0y356csjsefu3gtqe505he6p40a8dm7kd6a… |
| `pola` | kategori | 28.599 | 3 |  |  | distribusi · transfer · konsolidasi |
| `bulat` | boolean | 28.599 | 2 |  |  | False · True |
