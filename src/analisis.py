"""
analisis.py - Logika inti: menyandingkan transaksi paus dengan harga dan mengukur reaksinya.

Tidak ada akses file atau internet di sini. Semua fungsi menerima DataFrame
dan mengembalikan DataFrame/dict, sehingga mudah diuji dengan data mini.

Pertanyaan yang dijawab modul ini:
  1. Berapa harga saat paus bergerak, dan berapa persen harga berubah
     15 menit, 1 jam, 4 jam SETELAHNYA?                      -> hitung_reaksi
  2. Apakah gerakan setelah paus lebih besar daripada gerakan
     di waktu-waktu biasa (baseline)?                        -> ringkasan_reaksi
  3. Apakah jam-jam dengan banyak paus lebih bergejolak
     daripada jam tanpa paus?                                -> agregasi_per_jam, bandingkan_jam
"""

from __future__ import annotations

import pandas as pd

HORIZON_MENIT = (15, 60, 240)
SEBELUM_MENIT = 60


# ---------------------------------------------------------------------------
# 1. Harga pada waktu tertentu dan reaksi setelahnya
# ---------------------------------------------------------------------------

def _naif_utc(waktu: pd.Series) -> pd.Series:
    """Samakan zona waktu: waktu ber-zona diubah ke UTC tanpa zona, waktu naif dibiarkan.

    merge_asof menolak gabungan kolom ber-zona dan naif, dan `.values` diam-diam membuang zona,
    sehingga paus ber-zona dan harga ber-zona pun dulu gagal digabung.
    """
    waktu = pd.to_datetime(waktu)
    if getattr(waktu.dt, "tz", None) is not None:
        waktu = waktu.dt.tz_convert("UTC").dt.tz_localize(None)
    # Resolusi juga disamakan: merge_asof menolak gabungan datetime64[s] dengan [us]/[ns],
    # padahal CSV, datetime Python, dan date_range bisa menghasilkan resolusi berbeda.
    return waktu.dt.as_unit("us")


def harga_pada(harga: pd.DataFrame, waktu: pd.Series) -> pd.Series:
    """Harga close dari candle terakhir yang <= tiap waktu (merge_asof).

    Kalau sebuah waktu berada sebelum candle pertama atau setelah candle
    terakhir, hasilnya NaN. Waktu yang kosong (NaT) juga menghasilkan NaN.
    Candle yang waktunya atau harganya kosong dilewati.
    Index hasil mengikuti index `waktu`.
    """
    kiri = pd.DataFrame({"waktu": _naif_utc(waktu).to_numpy()}, index=waktu.index)
    kiri["_urut"] = range(len(kiri))
    # merge_asof menolak kunci kosong, jadi waktu NaT disisihkan dulu.
    ada_waktu = kiri["waktu"].notna()
    kiri = kiri[ada_waktu].sort_values("waktu")
    # Candle tanpa waktu membuat merge_asof gagal, dan candle tanpa harga akan "menutupi"
    # harga valid sebelumnya; keduanya dibuang di sini, tidak hanya di muat_harga.
    kanan = harga[["waktu", "close"]].dropna()
    kanan = kanan.assign(waktu=_naif_utc(kanan["waktu"])).sort_values("waktu")
    hasil = pd.merge_asof(kiri, kanan, on="waktu", direction="backward")
    # Waktu yang melewati candle terakhir dianggap tidak diketahui.
    hasil.loc[hasil["waktu"] > kanan["waktu"].max(), "close"] = float("nan")
    keluaran = pd.Series(float("nan"), index=range(len(waktu)))
    keluaran[hasil["_urut"].to_numpy()] = hasil["close"].to_numpy()
    return pd.Series(keluaran.to_numpy(), index=waktu.index)


def hitung_reaksi(
    paus: pd.DataFrame,
    harga: pd.DataFrame,
    horizon: tuple[int, ...] = HORIZON_MENIT,
    sebelum_menit: int = SEBELUM_MENIT,
) -> pd.DataFrame:
    """Tambahkan kolom harga dan return (persen) di sekitar tiap transaksi.

    Kolom baru:
      harga_saat       : harga close saat blok ditambang
      nilai_usd        : total_btc x harga_saat
      r_sebelum_pct    : perubahan harga dari `sebelum_menit` sebelum sampai saat blok
      r_{h}m_pct       : perubahan harga dari saat blok ke h menit setelahnya
    """
    df = paus.copy()
    if df.empty:
        for kolom in ["harga_saat", "nilai_usd", "r_sebelum_pct"] + [f"r_{h}m_pct" for h in horizon]:
            df[kolom] = pd.Series(dtype=float)
        return df
    df["harga_saat"] = harga_pada(harga, df["waktu"])
    df["nilai_usd"] = df["total_btc"] * df["harga_saat"]
    sebelum = harga_pada(harga, df["waktu"] - pd.Timedelta(minutes=sebelum_menit))
    df["r_sebelum_pct"] = (df["harga_saat"] / sebelum - 1) * 100
    for h in horizon:
        sesudah = harga_pada(harga, df["waktu"] + pd.Timedelta(minutes=h))
        df[f"r_{h}m_pct"] = (sesudah / df["harga_saat"] - 1) * 100
    return df


def baseline(harga: pd.DataFrame, horizon: tuple[int, ...] = HORIZON_MENIT) -> pd.DataFrame:
    """Return h menit ke depan dari SETIAP candle: pembanding untuk reaksi paus.

    Kalau return setelah paus tidak berbeda dari return setelah candle acak,
    paus itu tidak "menggerakkan" apa-apa.
    """
    df = harga[["waktu", "close"]].copy()
    for h in horizon:
        sesudah = harga_pada(harga, df["waktu"] + pd.Timedelta(minutes=h))
        df[f"r_{h}m_pct"] = (sesudah / df["close"] - 1) * 100
    return df


def ringkasan_reaksi(
    reaksi: pd.DataFrame,
    pembanding: pd.DataFrame,
    horizon: tuple[int, ...] = HORIZON_MENIT,
) -> pd.DataFrame:
    """Satu baris per horizon: rata-rata, median, persen naik, dan |return| vs baseline."""
    baris = []
    for h in horizon:
        kol = f"r_{h}m_pct"
        # Return inf (harga pembagi 0) dibuang; satu saja sudah membuat rata-rata dan rasio jadi inf.
        r = reaksi[kol].replace([float("inf"), float("-inf")], float("nan")).dropna()
        b = pembanding[kol].replace([float("inf"), float("-inf")], float("nan")).dropna()
        rata_abs = r.abs().mean() if len(r) else float("nan")
        base_abs = b.abs().mean() if len(b) else float("nan")
        baris.append({
            "horizon_menit": h,
            "jumlah": len(r),
            "rata_rata_pct": r.mean() if len(r) else float("nan"),
            "median_pct": r.median() if len(r) else float("nan"),
            "persen_naik": (r > 0).mean() * 100 if len(r) else float("nan"),
            "rata_abs_pct": rata_abs,
            "baseline_abs_pct": base_abs,
            "rasio_vs_baseline": rata_abs / base_abs if base_abs else float("nan"),
        })
    return pd.DataFrame(baris)


def ringkasan_per_pola(reaksi: pd.DataFrame, horizon_menit: int = 60) -> pd.DataFrame:
    """Per pola transaksi: jumlah, total BTC, rata-rata return dan persen naik."""
    kol = f"r_{horizon_menit}m_pct"
    if reaksi.empty:
        return pd.DataFrame(columns=["pola", "jumlah", "total_btc", "rata_rata_pct", "persen_naik"])
    # Return inf (harga pembagi 0) dibuang seperti di ringkasan_reaksi, supaya rata-rata pola tidak jadi inf.
    reaksi = reaksi.assign(**{kol: reaksi[kol].replace([float("inf"), float("-inf")], float("nan"))})
    g = reaksi.groupby("pola")
    hasil = pd.DataFrame({
        "jumlah": g.size(),
        "total_btc": g["total_btc"].sum(),
        "rata_rata_pct": g[kol].mean(),
        "persen_naik": g[kol].apply(lambda s: (s.dropna() > 0).mean() * 100 if s.notna().any() else float("nan")),
    })
    return hasil.reset_index().sort_values("total_btc", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------
# 2. Agregasi per jam: jam ramai paus vs jam sepi
# ---------------------------------------------------------------------------

def agregasi_per_jam(paus: pd.DataFrame, harga: pd.DataFrame) -> pd.DataFrame:
    """Satu baris per jam: aktivitas paus di jam itu dan return di jam BERIKUTNYA.

    Return jam berikutnya dipakai (bukan jam yang sama) supaya urutan sebabnya
    jelas: paus bergerak dulu, baru harga dilihat.
    """
    # Jam tanpa candle tetap disimpan (NaN) saat menggeser, supaya "jam berikutnya" benar-benar
    # satu jam kemudian dan tidak melompati celah data. Baris kosong dibuang setelahnya.
    # Zona waktu disamakan dulu, kalau tidak merge paus (ber-zona) dengan harga (naif) gagal.
    harga = harga.assign(waktu=_naif_utc(harga["waktu"]))
    per_jam = harga.set_index("waktu")["close"].resample("h").last()
    df = pd.DataFrame({"jam": per_jam.index, "close": per_jam.values})
    df["ret_jam_ini_pct"] = (df["close"] / df["close"].shift(1) - 1) * 100
    df["ret_jam_berikut_pct"] = (df["close"].shift(-1) / df["close"] - 1) * 100
    df = df.dropna(subset=["close"])
    df["abs_ret_berikut_pct"] = df["ret_jam_berikut_pct"].abs()

    if len(paus):
        p = paus.assign(jam=_naif_utc(paus["waktu"]).dt.floor("h"))
        agg = p.groupby("jam").agg(jumlah_paus=("txid", "size"), btc_paus=("total_btc", "sum"))
        df = df.merge(agg, left_on="jam", right_index=True, how="left")
    else:
        df["jumlah_paus"] = 0
        df["btc_paus"] = 0.0
    df["jumlah_paus"] = df["jumlah_paus"].fillna(0).astype(int)
    df["btc_paus"] = df["btc_paus"].fillna(0.0)
    # Jam pertama dan terakhir tidak punya return lengkap; buang supaya adil.
    df = df.dropna(subset=["ret_jam_berikut_pct"])
    return df.reset_index(drop=True)


def bandingkan_jam(agg: pd.DataFrame) -> dict:
    """Bandingkan gejolak jam berikutnya: ada paus vs tidak ada paus.

    Korelasi memakai Spearman (korelasi peringkat) supaya satu transaksi
    raksasa tidak mendominasi hasil.
    """
    ada = agg[agg["jumlah_paus"] > 0]
    tidak = agg[agg["jumlah_paus"] == 0]
    if len(agg) >= 3 and agg["btc_paus"].nunique() > 1:
        korelasi = agg["btc_paus"].rank().corr(agg["abs_ret_berikut_pct"].rank())
    else:
        korelasi = float("nan")
    return {
        "jam_ada_paus": len(ada),
        "jam_tanpa_paus": len(tidak),
        "abs_ret_ada_paus": ada["abs_ret_berikut_pct"].mean() if len(ada) else float("nan"),
        "abs_ret_tanpa_paus": tidak["abs_ret_berikut_pct"].mean() if len(tidak) else float("nan"),
        "korelasi_spearman": korelasi,
    }


# ---------------------------------------------------------------------------
# 3. Pembantu kecil
# ---------------------------------------------------------------------------

def paus_teratas(reaksi: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    # head(-n) justru mengembalikan hampir semua paus; batas negatif dianggap nol.
    # mergesort menjaga urutan asal (waktu) untuk paus dengan total BTC yang sama.
    urut = reaksi.sort_values("total_btc", ascending=False, kind="mergesort")
    return urut.head(max(n, 0)).reset_index(drop=True)


def singkat_txid(txid: str, panjang: int = 8) -> str:
    """Potong txid panjang jadi `abcd1234…wxyz` supaya muat di tabel."""
    if not isinstance(txid, str):
        return "-"
    # Spasi di ujung (CSV diedit tangan) ikut terpotong ke dalam label dan membuat ekornya "…xyz ".
    txid = txid.strip()
    if not txid:
        return "-"
    # Panjang nol/negatif lewat slicing [:panjang] memotong dari belakang dan hasilnya kacau.
    panjang = max(panjang, 1)
    return f"{txid[:panjang]}…{txid[-4:]}" if len(txid) > panjang + 5 else txid


def paus_per_jam_hari(paus: pd.DataFrame) -> pd.DataFrame:
    """Jumlah transaksi paus dan BTC yang dipindahkan per jam UTC (0-23), dari semua hari dalam rentang.

    Selalu 24 baris; jam tanpa paus tetap muncul dengan nilai 0 supaya pola sepi juga kelihatan.
    """
    jam = _naif_utc(pd.to_datetime(paus["waktu"], errors="coerce")).dt.hour
    btc = pd.to_numeric(paus["total_btc"], errors="coerce").fillna(0)
    grup = pd.DataFrame({"jam": jam, "btc": btc}).dropna(subset=["jam"]).astype({"jam": int}).groupby("jam")
    hasil = pd.DataFrame({"jam": range(24)})
    hasil["jumlah"] = hasil["jam"].map(grup.size()).fillna(0).astype(int)
    hasil["total_btc"] = hasil["jam"].map(grup["btc"].sum()).fillna(0.0)
    return hasil


def alamat_teratas(paus: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Alamat penerima output terbesar yang paling sering muncul: kandidat dompet bursa atau kustodian.

    Alamat kosong dilewati; urut menurut jumlah transaksi, lalu total BTC yang diterima.
    """
    kolom = ["alamat", "jumlah", "total_btc", "terakhir"]
    alamat = paus["alamat_terbesar"].fillna("").astype(str).str.strip()
    kerja = paus.assign(alamat=alamat, btc=pd.to_numeric(paus["output_terbesar_btc"], errors="coerce").fillna(0))
    kerja = kerja[kerja["alamat"] != ""]
    if kerja.empty:
        return pd.DataFrame(columns=kolom)
    hasil = kerja.groupby("alamat").agg(jumlah=("alamat", "size"), total_btc=("btc", "sum"), terakhir=("waktu", "max")).reset_index()
    hasil = hasil.sort_values(["jumlah", "total_btc", "alamat"], ascending=[False, False, True], kind="mergesort")
    return hasil.head(max(n, 0)).reset_index(drop=True)[kolom]


def cari_transaksi(tabel: pd.DataFrame, teks: str) -> pd.DataFrame:
    """Saring tabel paus menurut potongan txid atau alamat (tidak peka huruf besar-kecil).

    Teks kosong mengembalikan semua baris; spasi di ujung teks yang ditempel diabaikan.
    """
    kunci = str(teks or "").strip().lower()
    if not kunci:
        return tabel.copy()
    topeng = pd.Series(False, index=tabel.index)
    for kolom in ("txid", "alamat_terbesar"):
        if kolom in tabel.columns:
            topeng |= tabel[kolom].fillna("").astype(str).str.lower().str.contains(kunci, regex=False)
    return tabel[topeng].copy()


KELAS_UKURAN = [(0, 500, "< 500 BTC"), (500, 1_000, "500–1.000 BTC"), (1_000, 5_000, "1.000–5.000 BTC"),
                (5_000, float("inf"), "≥ 5.000 BTC")]


def sebaran_ukuran(paus: pd.DataFrame) -> pd.DataFrame:
    """Jumlah transaksi dan total BTC per kelas ukuran (< 500, 500–1.000, 1.000–5.000, ≥ 5.000 BTC).

    Selalu 4 baris berurutan dari kecil ke besar; kelas tanpa transaksi tetap muncul dengan nilai 0.
    Batas bawah ikut kelasnya (tepat 1.000 BTC masuk kelas 1.000–5.000).
    """
    btc = pd.to_numeric(paus["total_btc"], errors="coerce")
    baris = []
    for bawah, atas, label in KELAS_UKURAN:
        topeng = (btc >= bawah) & (btc < atas)
        baris.append({"kelas": label, "jumlah": int(topeng.sum()), "total_btc": float(btc[topeng].sum())})
    hasil = pd.DataFrame(baris)
    total = hasil["total_btc"].sum()
    hasil["persen_btc"] = (hasil["total_btc"] / total * 100).round(1) if total > 0 else 0.0
    return hasil


def blok_tersibuk(blok: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """n blok yang memuat BTC paus paling banyak, lengkap dengan porsi transaksi paus di blok itu.

    `porsi_paus_pct` = jumlah_paus / jumlah_tx * 100; blok dengan jumlah_tx 0 atau kosong diberi NaN.
    """
    kolom = ["tinggi", "waktu", "jumlah_tx", "jumlah_paus", "btc_paus", "porsi_paus_pct"]
    if blok.empty:
        return pd.DataFrame(columns=kolom)
    kerja = blok.copy()
    kerja["btc_paus"] = pd.to_numeric(kerja["btc_paus"], errors="coerce").fillna(0.0)
    tx = pd.to_numeric(kerja["jumlah_tx"], errors="coerce")
    kerja["porsi_paus_pct"] = (pd.to_numeric(kerja["jumlah_paus"], errors="coerce") / tx.where(tx > 0) * 100).round(2)
    kerja = kerja.sort_values(["btc_paus", "tinggi"], ascending=[False, True], kind="mergesort")
    return kerja.head(max(n, 0)).reset_index(drop=True)[kolom]


def fee_per_pola(paus: pd.DataFrame) -> pd.DataFrame:
    """Median dan maksimum fee (dalam satoshi) per pola transaksi, plus fee per BTC yang dipindahkan.

    Konsolidasi (banyak input) biasanya membayar fee lebih mahal karena transaksinya lebih besar dalam byte.
    Fee kosong/negatif dilewati.
    """
    kolom = ["pola", "jumlah", "fee_median_sat", "fee_maks_sat", "sat_per_btc"]
    fee = pd.to_numeric(paus["fee_btc"], errors="coerce")
    btc = pd.to_numeric(paus["total_btc"], errors="coerce")
    kerja = pd.DataFrame({"pola": paus["pola"], "fee_sat": fee * 1e8, "btc": btc})
    kerja = kerja[kerja["fee_sat"].notna() & (kerja["fee_sat"] >= 0) & kerja["pola"].notna()]
    if kerja.empty:
        return pd.DataFrame(columns=kolom)
    grup = kerja.groupby("pola")
    hasil = pd.DataFrame({
        "jumlah": grup.size(),
        "fee_median_sat": grup["fee_sat"].median().round(0),
        "fee_maks_sat": grup["fee_sat"].max().round(0),
        "sat_per_btc": (grup["fee_sat"].sum() / grup["btc"].sum()).round(2),
    }).reset_index()
    return hasil.sort_values(["fee_median_sat", "pola"], ascending=[False, True], kind="mergesort").reset_index(drop=True)[kolom]


def temuan_cepat(paus: pd.DataFrame) -> list[str]:
    """Kalimat temuan singkat dari transaksi paus yang lolos filter (jam tersibuk, pola dominan, nilai bulat).

    Mengembalikan list kosong jika tidak ada transaksi.
    """
    if paus.empty:
        return []
    kalimat = []
    btc = pd.to_numeric(paus["total_btc"], errors="coerce").fillna(0)
    per_jam = paus_per_jam_hari(paus)
    if per_jam["jumlah"].sum():
        puncak = per_jam.sort_values(["jumlah", "jam"], ascending=[False, True], kind="mergesort").iloc[0]
        jam_wib = (int(puncak["jam"]) + 7) % 24
        kalimat.append(f"Jam tersibuk: {int(puncak['jam']):02d}:00 UTC ({jam_wib:02d}:00 WIB) dengan {int(puncak['jumlah'])} transaksi.")
    pola = paus.assign(btc=btc).groupby("pola")["btc"].sum().sort_values(ascending=False, kind="mergesort")
    if len(pola) and btc.sum() > 0:
        kalimat.append(f"Pola {pola.index[0]} memindahkan {pola.iloc[0] / btc.sum() * 100:.0f}% dari total BTC.")
    if "bulat" in paus.columns:
        bulat = paus["bulat"].fillna(False).astype(bool)
        kalimat.append(f"{int(bulat.sum())} dari {len(paus)} transaksi bernilai bulat (sering tanda transfer antar dompet milik sendiri).")
    return kalimat
