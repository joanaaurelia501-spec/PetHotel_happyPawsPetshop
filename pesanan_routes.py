"""Kelola Pesanan Grooming & Permintaan Booking Penitipan oleh Admin/Pegawai."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from database import get_connection
from models.booking_hotel import BookingHotel
from models.pesanan import Pesanan
from routes.helpers import staff_required

pesanan_bp = Blueprint("pesanan", __name__)


@pesanan_bp.route("/admin/pesanan")
@staff_required
def index():
    tab = request.args.get("tab", "grooming")
    status_filter = request.args.get("status", "Semua")

    urutan_grooming = (
        "CASE o.status WHEN 'Menunggu' THEN 0 WHEN 'Dikonfirmasi' THEN 1 "
        "WHEN 'Diproses' THEN 2 WHEN 'Selesai' THEN 3 ELSE 4 END"
    )
    urutan_hotel = (
        "CASE b.status WHEN 'Menunggu' THEN 0 WHEN 'Dikonfirmasi' THEN 1 "
        "WHEN 'Check-In' THEN 2 ELSE 3 END"
    )

    with get_connection() as koneksi:
        grooming_list = koneksi.execute(
            """SELECT o.*, ow.nama AS customer, ow.telepon, ow.alamat,
                      p.nama AS hewan, p.jenis, p.ras, p.berat_kg
               FROM orders o
               JOIN owners ow ON ow.id = o.owner_id
               JOIN pets p ON p.id = o.pet_id
               WHERE (? = 'Semua' OR o.status = ?)
               ORDER BY {}, o.tanggal ASC, o.jam ASC, o.id DESC""".format(urutan_grooming),
            (status_filter, status_filter),
        ).fetchall()

        hotel_list = koneksi.execute(
            """SELECT b.*, ow.nama AS customer, ow.telepon,
                      p.nama AS hewan, p.jenis, p.ras, p.berat_kg,
                      s.nama AS nama_layanan
               FROM boarding_requests b
               JOIN owners ow ON ow.id = b.owner_id
               JOIN pets p ON p.id = b.pet_id
               LEFT JOIN services s ON s.id = b.service_id
               WHERE (? = 'Semua' OR b.status = ?)
               ORDER BY {}, b.tanggal_masuk ASC, b.id DESC""".format(urutan_hotel),
            (status_filter, status_filter),
        ).fetchall()

    return render_template(
        "admin/pesanan.html",
        grooming_list=grooming_list,
        hotel_list=hotel_list,
        tab=tab,
        status_filter=status_filter,
    )


@pesanan_bp.route("/admin/pesanan/grooming/<int:oid>/status", methods=["POST"])
@staff_required
def update_grooming_status(oid):
    status_baru = request.form.get("status", "").strip()
    try:
        dummy = Pesanan(0, 0, None, "", 0, "", "", status="Menunggu")
        dummy.set_status(status_baru)
    except ValueError:
        flash("Status pesanan grooming tidak valid.", "warning")
        return redirect(url_for("pesanan.index", tab="grooming"))

    with get_connection() as koneksi:
        hasil = koneksi.execute(
            "UPDATE orders SET status = ? WHERE id = ? AND status NOT IN ('Selesai', 'Dibatalkan')",
            (dummy.get_status(), oid),
        )
    if hasil.rowcount == 1:
        flash("Status pesanan grooming #{} diubah menjadi '{}'.".format(oid, status_baru), "success")
    else:
        flash("Pesanan sudah Selesai atau Dibatalkan sehingga tidak dapat diubah.", "warning")
    return redirect(url_for("pesanan.index", tab="grooming"))


@pesanan_bp.route("/admin/pesanan/hotel/<int:bid>/status", methods=["POST"])
@staff_required
def update_hotel_status(bid):
    status_baru = request.form.get("status", "").strip()
    try:
        dummy = BookingHotel(0, 0, None, "", "", 1, 0, 0, 0)
        dummy.set_status(status_baru)
    except ValueError:
        flash("Status booking Pet Hotel tidak valid.", "warning")
        return redirect(url_for("pesanan.index", tab="hotel"))

    with get_connection() as koneksi:
        hasil = koneksi.execute(
            "UPDATE boarding_requests SET status = ? WHERE id = ? AND status NOT IN ('Check-In', 'Dibatalkan')",
            (dummy.get_status(), bid),
        )
    if hasil.rowcount == 1:
        flash("Status booking Pet Hotel #{} diubah menjadi '{}'.".format(bid, status_baru), "success")
    else:
        flash("Booking ini sudah Check-In atau Dibatalkan.", "warning")
    return redirect(url_for("pesanan.index", tab="hotel"))
