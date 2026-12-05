"""
perbarui_harian.py - Satu perintah untuk menyegarkan semua data dengan jendela bergeser.

Dijalankan otomatis oleh GitHub Actions setiap hari (.github/workflows/perbarui-data.yml),
tetapi bisa juga dari terminal:
    python -m src.perbarui_harian            # simpan 7 hari terakhir
    python -m src.perbarui_harian --hari 3   # jendela lebih pendek

Langkahnya:
  1. Unduh blok dalam jendela yang belum ada di blok.csv (src/ambil_blok.py), paling banyak
     300 blok terbaru sekali jalan supaya job tidak kena batas waktu.
  2. Buang blok dan transaksi paus yang sudah keluar dari jendela, supaya CSV tidak
     terus membengkak (7 hari kira-kira 1.000 blok dan 4-5 MB transaksi paus).
  3. Buang candle harga yang terlalu tua, lalu lengkapi harga (src/ambil_harga.py).
  4. Blok yang lebih baru dari candle terakhir dilepas dulu. Harganya belum ada,
     jadi reaksi tidak bisa dihitung; blok itu otomatis diunduh lagi besok.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime, timedelta

import pandas as pd

from src import ambil_blok, ambil_harga

HARI_BAWAAN = 7
# blockchain.info butuh 5-10 detik per blok. 300 blok (±2 hari) muat dalam batas waktu job;
# hari biasa cuma ±144 blok baru, jadi sisa unduhan yang tertunda cepat terkejar.
MAKS_BLOK_BAWAAN = 300
# Harga disimpan mulai 2 jam sebelum blok pertama (sama seperti ambil_harga.perbarui_csv),
# supaya return "1 jam sebelum paus" tetap bisa dihitung untuk blok paling awal.
JEDA_HARGA_SEBELUM_BLOK = timedelta(hours=2)
# Candle 5 menit: blok sampai 5 menit setelah awal candle terakhir masih tertutup harga.
TOLERANSI_CANDLE = timedelta(minutes=ambil_harga.MENIT)


# ---------------------------------------------------------------------------
# Logika murni (tanpa internet), mudah diuji
# ---------------------------------------------------------------------------

def pangkas_sebelum(df: pd.DataFrame, batas: datetime, kolom: str = "waktu") -> pd.DataFrame:
    """Simpan hanya baris dengan waktu >= batas. Waktu yang rusak ikut dibuang."""
    if df.empty:
        return df.reset_index(drop=True)
    waktu = pd.to_datetime(df[kolom], errors="coerce")
    return df[waktu >= pd.Timestamp(batas)].reset_index(drop=True)


def pangkas_sesudah(df: pd.DataFrame, batas: datetime, kolom: str = "waktu") -> pd.DataFrame:
    """Simpan hanya baris dengan waktu <= batas. Waktu yang rusak ikut dibuang."""
    if df.empty:
        return df.reset_index(drop=True)
    waktu = pd.to_datetime(df[kolom], errors="coerce")
    return df[waktu <= pd.Timestamp(batas)].reset_index(drop=True)


def batas_jendela(sekarang: datetime, hari: float) -> datetime:
    """Waktu paling tua yang masih disimpan."""
    if hari <= 0:
        raise ValueError(f"hari harus lebih dari 0, bukan {hari}")
    return sekarang - timedelta(days=hari)


# ---------------------------------------------------------------------------
# Rangkaian lengkap (pakai internet)
# ---------------------------------------------------------------------------

def _baca(path, kolom: list[str]) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=kolom)
    return pd.read_csv(path, parse_dates=["waktu"])


def perbarui(hari: float = HARI_BAWAAN, laporkan=print, maks_blok: int | None = MAKS_BLOK_BAWAAN) -> dict:
    sekarang = datetime.now(tz=UTC).replace(tzinfo=None, microsecond=0)
    batas = batas_jendela(sekarang, hari)

    # 1. Blok baru. Blok yang sudah tercatat di blok.csv dilewati, jadi aman diulang.
    ambil_blok.perbarui_data(jam=hari * 24, laporkan=laporkan, maks_blok=maks_blok)

    # 2. Jendela bergeser untuk blok dan transaksi paus.
    blok = pangkas_sebelum(_baca(ambil_blok.PATH_BLOK, ambil_blok.KOLOM_BLOK), batas)
    paus = pangkas_sebelum(_baca(ambil_blok.PATH_PAUS, ambil_blok.KOLOM_PAUS), batas)
    if blok.empty:
        raise RuntimeError("Tidak ada blok dalam jendela; data lama tidak ditimpa.")

    # 3. Harga: buang yang terlalu tua dulu supaya celah panjang tidak ikut diunduh.
    harga = _baca(ambil_harga.PATH_HARGA, ambil_harga.KOLOM)
    harga = pangkas_sebelum(harga, blok["waktu"].min() - JEDA_HARGA_SEBELUM_BLOK)
    blok.to_csv(ambil_blok.PATH_BLOK, index=False)
    paus.to_csv(ambil_blok.PATH_PAUS, index=False)
    harga.to_csv(ambil_harga.PATH_HARGA, index=False)
    harga = ambil_harga.perbarui_csv(path=ambil_harga.PATH_HARGA)
    if harga.empty:
        raise RuntimeError("Harga kosong setelah diunduh; periksa koneksi ke Coinbase.")

    # 4. Blok di ujung yang belum punya candle dilepas; besok diunduh lagi.
    ujung = harga["waktu"].max() + TOLERANSI_CANDLE
    blok = pangkas_sesudah(blok, ujung)
    paus = pangkas_sesudah(paus, ujung)
    blok.to_csv(ambil_blok.PATH_BLOK, index=False)
    paus.to_csv(ambil_blok.PATH_PAUS, index=False)

    ringkasan = {
        "blok": len(blok),
        "paus": len(paus),
        "candle": len(harga),
        "mulai": blok["waktu"].min(),
        "sampai": blok["waktu"].max(),
    }
    laporkan(f"OK: {ringkasan['blok']} blok, {ringkasan['paus']} transaksi paus, "
             f"{ringkasan['candle']} candle, {ringkasan['mulai']} s.d. {ringkasan['sampai']} UTC")
    return ringkasan


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Segarkan blok, transaksi paus, dan harga dengan jendela bergeser.")
    parser.add_argument("--hari", type=float, default=HARI_BAWAAN,
                        help=f"berapa hari terakhir yang disimpan (default {HARI_BAWAAN})")
    parser.add_argument("--maks-blok", type=int, default=MAKS_BLOK_BAWAAN,
                        help=f"batas blok yang diunduh sekali jalan (default {MAKS_BLOK_BAWAAN})")
    args = parser.parse_args()
    perbarui(hari=args.hari, maks_blok=args.maks_blok)
