"""Tes src/laporan.py: cek kualitas, laporan Markdown, teks bagikan, kamus kolom."""
from __future__ import annotations

import pandas as pd

from src import laporan
from tests.test_analisis import buat_harga, buat_paus


def _idx(hasil: pd.DataFrame) -> pd.DataFrame:
    return hasil.set_index("pemeriksaan")


def test_cek_kualitas_bersih():
    paus = buat_paus(["2026-01-01 01:00", "2026-01-01 02:00"], total_btc=[100.0, 250.0])
    hasil = _idx(laporan.cek_kualitas(paus))
    assert list(hasil.columns) == ["nilai", "status"]
    assert (hasil["status"] == "ok").all()
    assert hasil.loc["Jumlah transaksi", "nilai"] == "2"


def test_cek_kualitas_menangkap_masalah():
    paus = buat_paus(["2026-01-01 01:00", "2026-01-01 02:00", "2026-01-01 03:00"], total_btc=[100.0, 0.0, 50.0])
    paus.loc[1, "txid"] = "tx0"
    paus.loc[2, "fee_btc"] = -0.1
    paus.loc[2, "output_terbesar_btc"] = 90.0  # > total 50
    paus.loc[0, "pola"] = ""
    hasil = _idx(laporan.cek_kualitas(paus))
    assert hasil.loc["txid ganda", "nilai"] == "1"
    assert hasil.loc["total_btc kosong atau ≤ 0", "status"] == "perhatian"
    assert hasil.loc["Fee negatif", "nilai"] == "1"
    assert hasil.loc["Output terbesar melebihi total", "nilai"] == "2"  # baris 1 (total 0) dan baris 2
    assert hasil.loc["Pola kosong", "status"] == "perhatian"


def test_cek_kualitas_kosong():
    hasil = laporan.cek_kualitas(buat_paus([]))
    assert len(hasil) == 1 and hasil.iloc[0]["status"] == "perhatian"
