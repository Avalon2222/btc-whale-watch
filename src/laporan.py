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


def laporan_markdown(reaksi: pd.DataFrame, pembanding: pd.DataFrame, ambang: float, jam_terakhir: int, n_teratas: int = 5) -> str:
    """Laporan Markdown: filter, angka utama, paus terbesar, dan reaksi harga per horizon vs baseline."""
    baris = [
        f"# BTC Whale Watch: ≥ {ambang:g} BTC dalam {jam_terakhir} jam terakhir",
        "",
        f"- Transaksi paus: **{len(reaksi):,}**",
    ]
    if reaksi.empty:
        baris += ["", "_Tidak ada transaksi yang lolos filter._"]
        return "\n".join(baris)
    btc = pd.to_numeric(reaksi["total_btc"], errors="coerce").fillna(0)
    baris.append(f"- Total BTC berpindah: **{btc.sum():,.0f} BTC**")
    if "nilai_usd" in reaksi.columns and reaksi["nilai_usd"].notna().any():
        baris.append(f"- Nilai saat transaksi: **${reaksi['nilai_usd'].fillna(0).sum():,.0f}**")
    pola = reaksi.groupby("pola")["total_btc"].sum().sort_values(ascending=False, kind="mergesort")
    baris.append(f"- Pola dominan: **{pola.index[0]}** ({pola.iloc[0] / btc.sum() * 100:.0f}% BTC)" if btc.sum() else "- Pola dominan: -")
    for kalimat in analisis.temuan_cepat(reaksi):
        baris.append(f"- {kalimat}")

    teratas = reaksi.sort_values("total_btc", ascending=False, kind="mergesort").head(n_teratas)
    baris += ["", f"## {len(teratas)} transaksi terbesar", "", "| Waktu (UTC) | BTC | Pola | txid |", "|---|---|---|---|"]
    for r in teratas.itertuples():
        waktu = pd.Timestamp(r.waktu).strftime("%d %b %H:%M")
        baris.append(f"| {waktu} | {r.total_btc:,.2f} | {r.pola} | `{analisis.singkat_txid(r.txid)}` |")

    ring = analisis.ringkasan_reaksi(reaksi, pembanding)
    baris += ["", "## Reaksi harga vs baseline", "", "| Horizon | Rata-rata |return| | Baseline | Rasio |", "|---|---|---|---|"]
    for r in ring.itertuples():
        rasio = f"{r.rasio_vs_baseline:.2f}×" if pd.notna(r.rasio_vs_baseline) else "-"
        baris.append(f"| +{r.horizon_menit} menit | {r.rata_abs_pct:.3f}% | {r.baseline_abs_pct:.3f}% | {rasio} |")
    baris += ["", "_Sumber: mempool.space dan Binance, diolah di BTC Whale Watch._"]
    return "\n".join(baris)


def teks_bagikan(reaksi: pd.DataFrame, ambang: float, jam_terakhir: int, batas: int = 280) -> str:
    """Satu paragraf pendek (maks. `batas` karakter) yang merangkum filter saat ini, siap ditempel ke media sosial."""
    if reaksi.empty:
        return f"BTC Whale Watch: tidak ada transaksi ≥ {ambang:g} BTC dalam {jam_terakhir} jam terakhir."
    btc = pd.to_numeric(reaksi["total_btc"], errors="coerce").fillna(0)
    terbesar = reaksi.loc[btc.idxmax()]
    teks = (
        f"BTC Whale Watch: {len(reaksi):,} transaksi ≥ {ambang:g} BTC dalam {jam_terakhir} jam terakhir, "
        f"total {btc.sum():,.0f} BTC berpindah. Terbesar {float(terbesar['total_btc']):,.0f} BTC ({terbesar['pola']}). "
    )
    if "r_60m_pct" in reaksi.columns:
        r = pd.to_numeric(reaksi["r_60m_pct"], errors="coerce").replace([float("inf"), float("-inf")], float("nan")).dropna()
        if len(r):
            teks += f"Harga 1 jam sesudahnya rata-rata {r.mean():+.2f}%. "
    teks += "#Bitcoin #onchain"
    if len(teks) > batas:
        teks = teks[: batas - 1].rstrip() + "…"
    return teks


KETERANGAN_KOLOM = {
    "txid": "ID transaksi (hash) di jaringan Bitcoin",
    "waktu": "Waktu blok tempat transaksi ditambang (UTC)",
    "tinggi_blok": "Nomor blok",
    "jumlah_input": "Banyak input transaksi", "jumlah_output": "Banyak output transaksi",
    "total_btc": "Total BTC pada output", "input_btc": "Total BTC pada input",
    "fee_btc": "Biaya transaksi dalam BTC",
    "output_terbesar_btc": "Output tunggal terbesar", "alamat_terbesar": "Alamat penerima output terbesar",
    "pola": "Klasifikasi: transfer, konsolidasi, distribusi, dsb.",
    "bulat": "Apakah nilainya bulat (sering transfer internal)",
    "nilai_usd": "Nilai USD pada harga saat transaksi",
    "harga_saat": "Harga BTC/USDT saat transaksi",
    "r_sebelum_pct": "Perubahan harga 1 jam sebelum transaksi (%)",
    "r_15m_pct": "Perubahan harga 15 menit sesudah (%)", "r_60m_pct": "Perubahan harga 1 jam sesudah (%)",
    "r_240m_pct": "Perubahan harga 4 jam sesudah (%)",
}


def kamus_kolom(df: pd.DataFrame, keterangan: dict[str, str] | None = None) -> pd.DataFrame:
    """Kamus kolom otomatis: nama, tipe data, persentase terisi, contoh nilai, dan keterangan."""
    keterangan = KETERANGAN_KOLOM if keterangan is None else keterangan
    baris = []
    for kolom in df.columns:
        seri = df[kolom]
        terisi = seri.notna() & ~seri.astype(str).str.strip().eq("")
        contoh = seri[terisi]
        baris.append({
            "kolom": kolom,
            "tipe": str(seri.dtype),
            "terisi_persen": round(float(terisi.mean() * 100), 1) if len(seri) else 0.0,
            "contoh": str(contoh.iloc[0]) if len(contoh) else "",
            "keterangan": keterangan.get(kolom, ""),
        })
    return pd.DataFrame(baris, columns=["kolom", "tipe", "terisi_persen", "contoh", "keterangan"])
