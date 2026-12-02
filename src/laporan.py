"""Laporan dan pemeriksaan kualitas data transaksi paus.

Fungsi murni (tanpa Streamlit) supaya mudah diuji: memeriksa kesehatan tabel transaksi, menyusun laporan
Markdown, dan membuat teks ringkas yang siap dibagikan.
"""
from __future__ import annotations

import pandas as pd

from src import analisis


def cek_kualitas(paus: pd.DataFrame) -> pd.DataFrame:
    """Pemeriksaan kualitas tabel transaksi paus: kolom pemeriksaan, nilai, status ("ok" / "perhatian")."""
    baris: list[tuple[str, str, str]] = []

    def catat(nama: str, nilai: int | float | str, bermasalah: bool) -> None:
        baris.append((nama, str(nilai), "perhatian" if bermasalah else "ok"))

    catat("Jumlah transaksi", len(paus), len(paus) == 0)
    if paus.empty:
        return pd.DataFrame(baris, columns=["pemeriksaan", "nilai", "status"])

    dobel = int(paus["txid"].duplicated().sum())
    catat("txid ganda", dobel, dobel > 0)

    btc = pd.to_numeric(paus["total_btc"], errors="coerce")
    tak_wajar = int((btc.isna() | (btc <= 0)).sum())
    catat("total_btc kosong atau ≤ 0", tak_wajar, tak_wajar > 0)

    fee = pd.to_numeric(paus["fee_btc"], errors="coerce")
    fee_negatif = int((fee < 0).sum())
    catat("Fee negatif", fee_negatif, fee_negatif > 0)

    waktu = pd.to_datetime(paus["waktu"], errors="coerce")
    waktu_kosong = int(waktu.isna().sum())
    catat("Waktu kosong", waktu_kosong, waktu_kosong > 0)

    terbesar = pd.to_numeric(paus["output_terbesar_btc"], errors="coerce")
    melebihi = int((terbesar > btc + 1e-9).sum())
    catat("Output terbesar melebihi total", melebihi, melebihi > 0)

    pola_kosong = int(paus["pola"].fillna("").astype(str).str.strip().eq("").sum())
    catat("Pola kosong", pola_kosong, pola_kosong > 0)

    return pd.DataFrame(baris, columns=["pemeriksaan", "nilai", "status"])
