"""Glosarium istilah transaksi whale Bitcoin.

APA: daftar istilah yang sering muncul di aplikasi beserta penjelasan singkatnya, plus pencarian yang
tidak peka huruf besar dan aksen. MENGAPA: banyak singkatan teknis di grafik dan tabel; pembaca baru
bisa langsung mencari artinya tanpa meninggalkan aplikasi.
"""
from __future__ import annotations

import unicodedata
from collections.abc import Mapping

GLOSARIUM: dict[str, str] = {
    'Whale': (
        'Transaksi Bitcoin bernilai sangat besar; di aplikasi ini ditandai dengan ambang jumlah BTC yang bisa diatur di sidebar.'
    ),
    'BTC': (
        'Satuan Bitcoin. 1 BTC = 100.000.000 satoshi.'
    ),
    'Satoshi (sat)': (
        'Satuan terkecil Bitcoin, 0,00000001 BTC. Biaya transaksi biasanya ditulis dalam satoshi.'
    ),
    'Blok': (
        'Kumpulan transaksi yang dikonfirmasi bersama, rata-rata setiap sekitar 10 menit.'
    ),
    'Mempool': (
        'Antrean transaksi yang sudah dikirim tetapi belum masuk blok.'
    ),
    'UTXO': (
        "Unspent Transaction Output, 'uang receh' yang belum dibelanjakan. Setiap transaksi menghabiskan UTXO lama dan membuat UTXO baru."
    ),
    'Fee': (
        'Biaya yang dibayar pengirim kepada penambang agar transaksinya cepat masuk blok.'
    ),
    'Konsolidasi': (
        'Pola transaksi yang menggabungkan banyak input kecil menjadi sedikit output, sering dilakukan bursa saat biaya murah.'
    ),
    'Pola transaksi': (
        'Bentuk transaksi berdasarkan jumlah input dan output, misalnya konsolidasi, pecah, atau transfer biasa.'
    ),
    'Horizon': (
        'Jarak waktu (dalam menit) setelah transaksi whale saat perubahan harga diukur.'
    ),
    'Return': (
        'Perubahan harga dalam persen antara saat transaksi dan akhir horizon.'
    ),
    'Ambang': (
        'Batas minimum BTC agar sebuah transaksi dihitung sebagai whale.'
    ),
}


def normalkan(teks: str) -> str:
    """Huruf kecil, tanpa aksen, spasi dirapikan: "  Café " -> "cafe"."""
    teks = unicodedata.normalize("NFKD", str(teks or ""))
    teks = "".join(c for c in teks if not unicodedata.combining(c))
    return " ".join(teks.casefold().split())


def cari_istilah(kueri: str, glosarium: Mapping[str, str] | None = None) -> list[tuple[str, str]]:
    """Istilah yang cocok dengan kueri, sebagai daftar (istilah, penjelasan).

    Cocok di nama istilah didahulukan, lalu cocok di penjelasan; masing-masing urut abjad.
    Kueri kosong mengembalikan seluruh glosarium dalam urutan abjad.
    """
    glosarium = GLOSARIUM if glosarium is None else glosarium
    urut = sorted(glosarium.items(), key=lambda kv: normalkan(kv[0]))
    k = normalkan(kueri)
    if not k:
        return urut
    di_nama = [kv for kv in urut if k in normalkan(kv[0])]
    di_arti = [kv for kv in urut if k not in normalkan(kv[0]) and k in normalkan(kv[1])]
    return di_nama + di_arti
