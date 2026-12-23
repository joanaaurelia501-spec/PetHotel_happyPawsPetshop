"""Modul Anggota 5: Check-Out, Status Layanan, Pembayaran, Struk & Rekap Pendapatan."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from database import get_connection
from models.hewan import buat_model_hewan
from models.transaksi import Transaksi
from routes.helpers import HARGA_DASAR_HARI, format_rupiah, staff_required

checkout_bp = Blueprint("checkout", __name__)


@checkout_bp.route("/admin/checkout")
@staff_required
def index():
    with get_connection() as koneksi:
        transaksi_aktif = koneksi.execute(
            """SELECT t.*, p.nama AS hewan, p.jenis, p.berat_kg,
                      ow.nama AS pemilik, ow.telepon, c.nomor AS kandang,
                      s.nama AS nama_layanan
               FROM transactions t
               JOIN pets p ON p.id = t.pet_id
               JOIN owners ow ON ow.id = p.owner_id
               JOIN cages c ON c.id = t.cage_id
               LEFT JOIN services s ON s.id = t.service_id
               WHERE t.status = 'Menginap'
               ORDER BY t.tanggal_keluar ASC, t.id ASC"""
        ).fetchall()
        transaksi_selesai = koneksi.execute(
            """SELECT t.*, p.nama AS hewan, p.jenis, ow.nama AS pemilik,
                      c.nomor AS kandang, s.nama AS nama_layanan
               FROM transactions t
               JOIN pets p ON p.id = t.pet_id
               JOIN owners ow ON ow.id = p.owner_id
               JOIN cages c ON c.id = t.cage_id
               LEFT JOIN services s ON s.id = t.service_id
               WHERE t.status = 'Selesai'
               ORDER BY t.id DESC LIMIT 20"""
        ).fetchall()
        pendapatan_hotel = koneksi.execute(
            "SELECT COALESCE(SUM(total_biaya), 0) FROM transactions WHERE status = 'Selesai'"
        ).fetchone()[0]
        jumlah_selesai = koneksi.execute(
            "SELECT COUNT(*) FROM transactions WHERE status = 'Selesai'"
        ).fetchone()[0]
        pendapatan_grooming = koneksi.execute(
            "SELECT COALESCE(SUM(harga), 0) FROM orders WHERE status = 'Selesai'"
        ).fetchone()[0]

    return render_template(
        "admin/checkout.html",
        transaksi_aktif=transaksi_aktif,
        transaksi_selesai=transaksi_selesai,
        pendapatan_hotel=pendapatan_hotel,
        pendapatan_grooming=pendapatan_grooming,
        pendapatan_total=pendapatan_hotel + pendapatan_grooming,
        jumlah_selesai=jumlah_selesai,
    )


@checkout_bp.route("/admin/checkout/<int:tid>/status", methods=["POST"])
@staff_required
def update_status_layanan(tid):
    status_baru = request.form.get("status_layanan", "").strip()
    if status_baru not in ("Menunggu", "Dikerjakan", "Selesai"):
        flash("Status layanan tidak valid.", "warning")
        return redirect(url_for("checkout.index"))

    with get_connection() as koneksi:
        row = koneksi.execute(
            "SELECT * FROM transactions WHERE id = ? AND status = 'Menginap'", (tid,)
        ).fetchone()
        if not row:
            flash("Transaksi aktif tidak ditemukan.", "danger")
            return redirect(url_for("checkout.index"))
        if not row["service_id"]:
            flash("Transaksi ini tidak memiliki paket layanan tambahan.", "warning")
            return redirect(url_for("checkout.index"))

        tx = Transaksi(
            row["pet_id"],
            row["cage_id"],
            row["tanggal_masuk"],
            row["tanggal_keluar"],
            row["lama_hari"],
            row["total_biaya"],
            transaksi_id=row["id"],
        )
        tx.set_status_layanan(status_baru)
        koneksi.execute(
            "UPDATE transactions SET status_layanan = ? WHERE id = ?",
            (tx.get_status_layanan(), tid),
        )

    flash("Status layanan transaksi #{} diperbarui menjadi '{}'.".format(tid, status_baru), "success")
    return redirect(url_for("checkout.index"))


@checkout_bp.route("/admin/checkout/<int:tid>/bayar", methods=["POST"])
@staff_required
def proses_checkout(tid):
    bayar_raw = request.form.get("jumlah_bayar", "").strip().replace(".", "").replace(",", "")
    try:
        jumlah_bayar = int(bayar_raw)
        if jumlah_bayar < 0:
            raise ValueError
    except ValueError:
        flash("Jumlah pembayaran harus berupa angka nol atau lebih.", "warning")
        return redirect(url_for("checkout.index"))

    with get_connection() as koneksi:
        row = koneksi.execute(
            "SELECT * FROM transactions WHERE id = ? AND status = 'Menginap'", (tid,)
        ).fetchone()
        if not row:
            flash("Transaksi tidak ditemukan atau sudah Check-Out.", "warning")
            return redirect(url_for("checkout.index"))

        tx = Transaksi(
            row["pet_id"],
            row["cage_id"],
            row["tanggal_masuk"],
            row["tanggal_keluar"],
            row["lama_hari"],
            row["total_biaya"],
            transaksi_id=row["id"],
        )
        try:
            kembalian = tx.proses_pembayaran(jumlah_bayar)
        except ValueError:
            flash(
                "Pembayaran kurang! Total tagihan adalah {}.".format(
                    format_rupiah(row["total_biaya"])
                ),
                "warning",
            )
            return redirect(url_for("checkout.index"))

        hasil = koneksi.execute(
            """UPDATE transactions
               SET status = 'Selesai', jumlah_bayar = ?, kembalian = ?
               WHERE id = ? AND status = 'Menginap'""",
            (tx.get_jumlah_bayar(), kembalian, tid),
        )
        if hasil.rowcount != 1:
            flash("Status transaksi berubah, silakan muat ulang halaman.", "warning")
            return redirect(url_for("checkout.index"))

        koneksi.execute(
            "UPDATE cages SET status = 'Kosong' WHERE id = ?", (row["cage_id"],)
        )

    flash(
        "Check-Out transaksi #{} berhasil! Kembalian: {}. Status kandang kembali Kosong.".format(
            tid, format_rupiah(kembalian)
        ),
        "success",
    )
    return redirect(url_for("checkout.index"))


@checkout_bp.route("/admin/checkout/<int:tid>/struk")
@staff_required
def struk(tid):
    with get_connection() as koneksi:
        row = koneksi.execute(
            """SELECT t.*, p.nama AS hewan, p.jenis, p.ras, p.umur, p.berat_kg,
                      ow.nama AS pemilik, ow.telepon, ow.alamat,
                      c.nomor AS kandang, s.nama AS nama_layanan
               FROM transactions t
               JOIN pets p ON p.id = t.pet_id
               JOIN owners ow ON ow.id = p.owner_id
               JOIN cages c ON c.id = t.cage_id
               LEFT JOIN services s ON s.id = t.service_id
               WHERE t.id = ?""",
            (tid,),
        ).fetchone()
    if not row:
        flash("Struk transaksi tidak ditemukan.", "danger")
        return redirect(url_for("checkout.index"))

    hewan = buat_model_hewan(
        row["hewan"], row["jenis"], row["ras"], row["umur"], row["berat_kg"]
    )
    rincian = hewan.rincian_biaya(HARGA_DASAR_HARI, row["lama_hari"])
    return render_template("admin/struk.html", tx=row, rincian=rincian)
