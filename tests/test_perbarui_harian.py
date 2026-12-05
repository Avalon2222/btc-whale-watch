"""Tes untuk src/perbarui_harian.py tanpa internet: pengunduh diganti data palsu."""

from datetime import UTC, datetime, timedelta

import pandas as pd
import pytest

from src import ambil_blok, ambil_harga, perbarui_harian


def _df(waktu):
    return pd.DataFrame({"waktu": waktu, "nilai": range(len(waktu))})


def test_pangkas_sebelum_membuang_yang_tua_dan_rusak():
    df = _df(["2026-12-01 00:00:00", "2026-12-03 00:00:00", "bukan waktu"])
    hasil = perbarui_harian.pangkas_sebelum(df, datetime(2026, 12, 2))
    assert list(hasil["nilai"]) == [1]


def test_pangkas_sesudah_menyimpan_batas_itu_sendiri():
    df = _df(["2026-12-01 00:00:00", "2026-12-02 00:00:00", "2026-12-03 00:00:00"])
    hasil = perbarui_harian.pangkas_sesudah(df, datetime(2026, 12, 2))
    assert list(hasil["nilai"]) == [0, 1]


def test_pangkas_dataframe_kosong_tetap_kosong():
    kosong = pd.DataFrame(columns=["waktu", "nilai"])
    assert perbarui_harian.pangkas_sebelum(kosong, datetime(2026, 1, 1)).empty
    assert perbarui_harian.pangkas_sesudah(kosong, datetime(2026, 1, 1)).empty


def test_batas_jendela():
    sekarang = datetime(2026, 12, 8, 12, 0)
    assert perbarui_harian.batas_jendela(sekarang, 7) == datetime(2026, 12, 1, 12, 0)
    with pytest.raises(ValueError):
        perbarui_harian.batas_jendela(sekarang, 0)


@pytest.fixture
def data_palsu(tmp_path, monkeypatch):
    """Folder data sementara: blok 10 hari lalu (harus dibuang), 1 hari lalu, dan 1 menit lalu."""
    sekarang = datetime.now(tz=UTC).replace(tzinfo=None, second=0, microsecond=0)
    paths = {"blok": tmp_path / "blok.csv", "paus": tmp_path / "paus.csv", "harga": tmp_path / "harga.csv"}
    monkeypatch.setattr(ambil_blok, "PATH_BLOK", paths["blok"])
    monkeypatch.setattr(ambil_blok, "PATH_PAUS", paths["paus"])
    monkeypatch.setattr(ambil_harga, "PATH_BLOK", paths["blok"])
    monkeypatch.setattr(ambil_harga, "PATH_HARGA", paths["harga"])

    waktu_blok = [sekarang - timedelta(days=10), sekarang - timedelta(days=1), sekarang - timedelta(minutes=1)]

    def unduh_palsu(jam, laporkan, maks_blok=None):
        pd.DataFrame({"tinggi": [1, 2, 3], "hash": ["a", "b", "c"], "waktu": waktu_blok,
                      "jumlah_tx": 10, "jumlah_paus": 1, "btc_paus": 100.0}).to_csv(paths["blok"], index=False)
        pd.DataFrame({k: [0, 0, 0] for k in ambil_blok.KOLOM_PAUS}).assign(
            txid=["x", "y", "z"], waktu=waktu_blok, pola="transfer").to_csv(paths["paus"], index=False)

    # Candle lama 10 hari lalu (harus dibuang) dan candle sampai 15 menit lalu.
    pd.DataFrame({"waktu": [sekarang - timedelta(days=10)], "open": 1.0, "high": 1.0, "low": 1.0,
                  "close": 1.0, "volume": 1.0}).to_csv(paths["harga"], index=False)

    def candle_palsu(mulai, sampai):
        waktu = pd.date_range(pd.Timestamp(mulai).ceil("5min"), sekarang - timedelta(minutes=15), freq="5min")
        return pd.DataFrame({"waktu": waktu, "open": 2.0, "high": 2.0, "low": 2.0, "close": 2.0, "volume": 1.0})

    monkeypatch.setattr(ambil_blok, "perbarui_data", unduh_palsu)
    monkeypatch.setattr(ambil_harga, "ambil_candle", candle_palsu)
    return paths, sekarang


def test_perbarui_jendela_bergeser(data_palsu):
    paths, sekarang = data_palsu
    hasil = perbarui_harian.perbarui(hari=7, laporkan=lambda *_: None)
    blok = pd.read_csv(paths["blok"], parse_dates=["waktu"])
    paus = pd.read_csv(paths["paus"], parse_dates=["waktu"])
    harga = pd.read_csv(paths["harga"], parse_dates=["waktu"])
    # Blok 10 hari lalu keluar jendela; blok 1 menit lalu belum punya candle, jadi dilepas dulu.
    assert list(blok["tinggi"]) == [2]
    assert list(paus["txid"]) == ["y"]
    assert hasil == {"blok": 1, "paus": 1, "candle": len(harga),
                     "mulai": blok["waktu"].min(), "sampai": blok["waktu"].max()}
    # Candle 10 hari lalu ikut dibuang; harga menutupi blok yang tersisa.
    assert harga["waktu"].min() >= blok["waktu"].min() - perbarui_harian.JEDA_HARGA_SEBELUM_BLOK
    assert harga["waktu"].min() <= blok["waktu"].min()
    assert (harga["close"] == 2.0).all()


def test_perbarui_tanpa_blok_dalam_jendela_tidak_menimpa(data_palsu, monkeypatch):
    paths, _ = data_palsu
    monkeypatch.setattr(ambil_blok, "perbarui_data", lambda jam, laporkan, maks_blok=None: None)
    pd.DataFrame({"tinggi": [1], "hash": ["a"], "waktu": ["2020-01-01 00:00:00"], "jumlah_tx": 1,
                  "jumlah_paus": 0, "btc_paus": 0.0}).to_csv(paths["blok"], index=False)
    sebelum = paths["blok"].read_text()
    with pytest.raises(RuntimeError, match="Tidak ada blok"):
        perbarui_harian.perbarui(hari=7, laporkan=lambda *_: None)
    assert paths["blok"].read_text() == sebelum
