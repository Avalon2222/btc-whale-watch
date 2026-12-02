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


def _reaksi_kecil():
    from src import analisis
    harga = buat_harga()
    paus = buat_paus(["2026-01-01 02:00", "2026-01-01 03:00"], total_btc=[100.0, 300.0], pola=["transfer", "konsolidasi"])
    reaksi = analisis.hitung_reaksi(paus, harga)
    return reaksi, analisis.baseline(harga)


def test_laporan_markdown_lengkap():
    reaksi, pembanding = _reaksi_kecil()
    teks = laporan.laporan_markdown(reaksi, pembanding, 100, 24)
    assert teks.startswith("# BTC Whale Watch: ≥ 100 BTC dalam 24 jam terakhir")
    assert "Transaksi paus: **2**" in teks
    assert "Total BTC berpindah: **400 BTC**" in teks
    assert "Pola dominan: **konsolidasi** (75% BTC)" in teks
    assert "| 01 Jan 03:00 | 300.00 | konsolidasi |" in teks
    assert "| +60 menit |" in teks


def test_laporan_markdown_kosong():
    reaksi, pembanding = _reaksi_kecil()
    teks = laporan.laporan_markdown(reaksi.iloc[0:0], pembanding, 500, 6)
    assert "Transaksi paus: **0**" in teks and "Tidak ada transaksi" in teks


def test_teks_bagikan_lengkap():
    reaksi, _ = _reaksi_kecil()
    teks = laporan.teks_bagikan(reaksi, 100, 24)
    assert teks.startswith("BTC Whale Watch: 2 transaksi ≥ 100 BTC dalam 24 jam terakhir, total 400 BTC berpindah.")
    assert "Terbesar 300 BTC (konsolidasi)" in teks
    assert "Harga 1 jam sesudahnya rata-rata +" in teks
    assert teks.endswith("#Bitcoin #onchain") and len(teks) <= 280


def test_teks_bagikan_dipotong_dan_kosong():
    reaksi, _ = _reaksi_kecil()
    pendek = laporan.teks_bagikan(reaksi, 100, 24, batas=50)
    assert len(pendek) == 50 and pendek.endswith("…")
    assert "tidak ada transaksi ≥ 500 BTC" in laporan.teks_bagikan(reaksi.iloc[0:0], 500, 6)
