"""Portal Customer: Dashboard, Hewan Saya, Booking Grooming, Booking Pet Hotel, Tracking & Profil."""

import re
import sqlite3
from datetime import date, datetime, timedelta

from flask import Blueprint, flash, redirect, render_template, request, url_for

from database import ambil_owner_id, get_connection, waktu_sekarang
from models.booking_hotel import BookingHotel
from models.hewan import buat_model_hewan
from models.pesanan import Pesanan
from routes.helpers import HARGA_DASAR_HARI, JAM_BUKA, customer_required, get_current_user
from security import hash_password

customer_bp = Blueprint("customer", __name__)


def _owner_aktif():
    user = get_current_user()
    owner_id = ambil_owner_id(user.get_id(), user.get_nama())
    return user, owner_id


@customer_bp.route("/customer")
@customer_required
def dashboard():
    user, owner_id = _owner_aktif()
    with get_connection() as koneksi:
        paket_list = koneksi.execute(
            "SELECT * FROM services ORDER BY harga ASC, nama ASC LIMIT 3"
        ).fetchall()
        pesanan_terbaru = koneksi.execute(
            """SELECT o.*, p.nama AS hewan, p.jenis
               FROM orders o JOIN pets p ON p.id = o.pet_id
               WHERE o.owner_id = ? ORDER BY o.id DESC LIMIT 4""",
            (owner_id,),
        ).fetchall()
        hotel_aktif = koneksi.execute(
            """SELECT b.*, p.nama AS hewan, p.jenis
               FROM boarding_requests b JOIN pets p ON p.id = b.pet_id
               WHERE b.owner_id = ? ORDER BY b.id DESC LIMIT 4""",
            (owner_id,),
        ).fetchall()
        jumlah_hewan = koneksi.execute(
            "SELECT COUNT(*) FROM pets WHERE owner_id = ?", (owner_id,)
        ).fetchone()[0]
    return render_template(
        "customer/dashboard.html",
        paket_list=paket_list,
        pesanan_terbaru=pesanan_terbaru,
        hotel_aktif=hotel_aktif,
        jumlah_hewan=jumlah_hewan,
    )


# ---------- Hewan Saya ----------
@customer_bp.route("/customer/hewan")
@customer_required
def hewan_saya():
    _, owner_id = _owner_aktif()
    with get_connection() as koneksi:
        pets = koneksi.execute(
            "SELECT * FROM pets WHERE owner_id = ? ORDER BY nama ASC", (owner_id,)
        ).fetchall()
    return render_template("customer/hewan.html", pets=pets)


@customer_bp.route("/customer/hewan/tambah", methods=["POST"])
@customer_required
def tambah_hewan():
    _, owner_id = _owner_aktif()
    nama = request.form.get("nama", "").strip()
    jenis = request.form.get("jenis", "").strip()
    ras = request.form.get("ras", "").strip()
    umur_raw = request.form.get("umur", "").strip()
    berat_raw = request.form.get("berat_kg", "").strip().replace(",", ".")

    if not nama or not jenis or not ras or not umur_raw or not berat_raw:
        flash("Seluruh data hewan wajib diisi.", "warning")
        return redirect(url_for("customer.hewan_saya"))
    try:
        umur = int(umur_raw)
        berat = float(berat_raw)
        if umur < 0 or berat <= 0:
            raise ValueError
        hewan = buat_model_hewan(nama, jenis, ras, umur, berat)
    except ValueError:
        flash("Umur harus >= 0 dan berat harus berupa angka > 0.", "warning")
        return redirect(url_for("customer.hewan_saya"))

    with get_connection() as koneksi:
        koneksi.execute(
            "INSERT INTO pets (owner_id, nama, jenis, ras, umur, berat_kg) VALUES (?, ?, ?, ?, ?, ?)",
            (
                owner_id,
                hewan.get_nama(),
                hewan.get_jenis(),
                hewan.get_ras(),
                hewan.get_umur(),
                hewan.get_berat_kg(),
            ),
        )
    flash("Data hewan '{}' berhasil ditambahkan.".format(hewan.get_nama()), "success")
    return redirect(url_for("customer.hewan_saya"))


@customer_bp.route("/customer/hewan/<int:pid>/ubah", methods=["POST"])
@customer_required
def ubah_hewan(pid):
    _, owner_id = _owner_aktif()
    nama = request.form.get("nama", "").strip()
    jenis = request.form.get("jenis", "").strip()
    ras = request.form.get("ras", "").strip()
    umur_raw = request.form.get("umur", "").strip()
    berat_raw = request.form.get("berat_kg", "").strip().replace(",", ".")

    if not nama or not jenis or not ras or not umur_raw or not berat_raw:
        flash("Seluruh data hewan wajib diisi.", "warning")
        return redirect(url_for("customer.hewan_saya"))
    try:
        umur = int(umur_raw)
        berat = float(berat_raw)
        if umur < 0 or berat <= 0:
            raise ValueError
        hewan = buat_model_hewan(nama, jenis, ras, umur, berat)
    except ValueError:
        flash("Umur harus >= 0 dan berat harus berupa angka > 0.", "warning")
        return redirect(url_for("customer.hewan_saya"))

    with get_connection() as koneksi:
        koneksi.execute(
            """UPDATE pets SET nama = ?, jenis = ?, ras = ?, umur = ?, berat_kg = ?
               WHERE id = ? AND owner_id = ?""",
            (
                hewan.get_nama(),
                hewan.get_jenis(),
                hewan.get_ras(),
                hewan.get_umur(),
                hewan.get_berat_kg(),
                pid,
                owner_id,
            ),
        )
    flash("Data hewan '{}' berhasil diperbarui.".format(hewan.get_nama()), "success")
    return redirect(url_for("customer.hewan_saya"))


@customer_bp.route("/customer/hewan/<int:pid>/hapus", methods=["POST"])
@customer_required
def hapus_hewan(pid):
    _, owner_id = _owner_aktif()
    try:
        with get_connection() as koneksi:
            koneksi.execute("DELETE FROM pets WHERE id = ? AND owner_id = ?", (pid, owner_id))
    except sqlite3.IntegrityError:
        flash("Hewan tidak dapat dihapus karena sudah memiliki pesanan atau riwayat penitipan.", "danger")
        return redirect(url_for("customer.hewan_saya"))
    flash("Data hewan berhasil dihapus.", "success")
    return redirect(url_for("customer.hewan_saya"))


# ---------- Booking Grooming ----------
@customer_bp.route("/customer/grooming", methods=["GET", "POST"])
@customer_required
def pesan_grooming():
    _, owner_id = _owner_aktif()
    if request.method == "POST":
        pet_id = request.form.get("pet_id", "").strip()
        service_id = request.form.get("service_id", "").strip()
        tanggal_str = request.form.get("tanggal", "").strip()
        jam = request.form.get("jam", "").strip()
        catatan = request.form.get("catatan", "").strip()

        if not pet_id or not service_id or jam not in JAM_BUKA:
            flash("Pilih hewan, paket grooming, dan jam yang valid.", "warning")
            return redirect(url_for("customer.pesan_grooming"))

        try:
            tanggal = datetime.strptime(tanggal_str, "%Y-%m-%d").date()
            if tanggal < date.today():
                raise ValueError
        except ValueError:
            flash("Tanggal harus valid dan tidak boleh tanggal yang sudah lewat.", "warning")
            return redirect(url_for("customer.pesan_grooming"))

        with get_connection() as koneksi:
            pet = koneksi.execute(
                "SELECT * FROM pets WHERE id = ? AND owner_id = ?", (int(pet_id), owner_id)
            ).fetchone()
            layanan = koneksi.execute(
                "SELECT * FROM services WHERE id = ?", (int(service_id),)
            ).fetchone()
            if not pet or not layanan:
                flash("Data hewan atau paket layanan tidak ditemukan.", "danger")
                return redirect(url_for("customer.pesan_grooming"))

            pesanan = Pesanan(
                owner_id,
                pet["id"],
                layanan["id"],
                layanan["nama"],
                layanan["harga"],
                tanggal.isoformat(),
                jam,
                catatan,
            )
            koneksi.execute(
                """INSERT INTO orders (owner_id, pet_id, service_id, nama_paket, harga,
                                       tanggal, jam, catatan, status, dibuat)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    pesanan.get_owner_id(),
                    pesanan.get_pet_id(),
                    pesanan.get_service_id(),
                    pesanan.get_nama_paket(),
                    pesanan.get_harga(),
                    pesanan.get_tanggal(),
                    pesanan.get_jam(),
                    pesanan.get_catatan(),
                    pesanan.get_status(),
                    waktu_sekarang(),
                ),
            )

        flash("Pesanan grooming untuk {} berhasil dikirim! Menunggu konfirmasi admin.".format(pet["nama"]), "success")
        return redirect(url_for("customer.pesanan_saya", tab="grooming"))

    with get_connection() as koneksi:
        pets = koneksi.execute(
            "SELECT * FROM pets WHERE owner_id = ? ORDER BY nama", (owner_id,)
        ).fetchall()
        paket_list = koneksi.execute(
            "SELECT * FROM services ORDER BY harga ASC, nama ASC"
        ).fetchall()
    default_tanggal = (date.today() + timedelta(days=1)).isoformat()
    return render_template(
        "customer/grooming.html",
        pets=pets,
        paket_list=paket_list,
        jam_buka=JAM_BUKA,
        default_tanggal=default_tanggal,
        min_tanggal=date.today().isoformat(),
    )


# ---------- Booking Penitipan Pet Hotel ----------
@customer_bp.route("/customer/hotel", methods=["GET", "POST"])
@customer_required
def pesan_hotel():
    _, owner_id = _owner_aktif()
    if request.method == "POST":
        pet_id = request.form.get("pet_id", "").strip()
        service_id = request.form.get("service_id", "").strip()
        masuk_str = request.form.get("tanggal_masuk", "").strip()
        keluar_str = request.form.get("tanggal_keluar", "").strip()
        catatan = request.form.get("catatan", "").strip()

        if not pet_id:
            flash("Pilih hewan yang akan dititipkan terlebih dahulu.", "warning")
            return redirect(url_for("customer.pesan_hotel"))

        try:
            masuk = datetime.strptime(masuk_str, "%Y-%m-%d").date()
            keluar = datetime.strptime(keluar_str, "%Y-%m-%d").date()
            lama_hari = (keluar - masuk).days
            if masuk < date.today() or lama_hari < 1:
                raise ValueError
        except ValueError:
            flash("Tanggal masuk minimal hari ini dan tanggal keluar minimal 1 hari setelah masuk.", "warning")
            return redirect(url_for("customer.pesan_hotel"))

        with get_connection() as koneksi:
            pet = koneksi.execute(
                "SELECT * FROM pets WHERE id = ? AND owner_id = ?", (int(pet_id), owner_id)
            ).fetchone()
            srv = (
                koneksi.execute("SELECT * FROM services WHERE id = ?", (int(service_id),)).fetchone()
                if service_id
                else None
            )
            if not pet:
                flash("Data hewan tidak ditemukan.", "danger")
                return redirect(url_for("customer.pesan_hotel"))

            hewan = buat_model_hewan(
                pet["nama"], pet["jenis"], pet["ras"], pet["umur"], pet["berat_kg"]
            )
            est_menginap = hewan.hitung_biaya(HARGA_DASAR_HARI, lama_hari)
            est_layanan = int(srv["harga"]) if srv else 0
            est_total = est_menginap + est_layanan

            booking = BookingHotel(
                owner_id,
                pet["id"],
                srv["id"] if srv else None,
                masuk.isoformat(),
                keluar.isoformat(),
                lama_hari,
                est_menginap,
                est_layanan,
                est_total,
                catatan,
            )
            koneksi.execute(
                """INSERT INTO boarding_requests
                   (owner_id, pet_id, service_id, tanggal_masuk, tanggal_keluar, lama_hari,
                    estimasi_menginap, estimasi_layanan, estimasi_total, catatan, status, dibuat)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    booking.get_owner_id(),
                    booking.get_pet_id(),
                    booking.get_service_id(),
                    booking.get_tanggal_masuk(),
                    booking.get_tanggal_keluar(),
                    booking.get_lama_hari(),
                    booking.get_estimasi_menginap(),
                    booking.get_estimasi_layanan(),
                    booking.get_estimasi_total(),
                    booking.get_catatan(),
                    booking.get_status(),
                    waktu_sekarang(),
                ),
            )

        flash("Permintaan booking Pet Hotel untuk {} berhasil dikirim! Admin akan memproses ke Check-In.".format(pet["nama"]), "success")
        return redirect(url_for("customer.pesanan_saya", tab="hotel"))

    with get_connection() as koneksi:
        pets = koneksi.execute(
            "SELECT * FROM pets WHERE owner_id = ? ORDER BY nama", (owner_id,)
        ).fetchall()
        paket_list = koneksi.execute(
            "SELECT * FROM services ORDER BY harga ASC, nama ASC"
        ).fetchall()
        kandang_kosong = koneksi.execute(
            "SELECT jenis_hewan, COUNT(*) AS jumlah FROM cages WHERE status = 'Kosong' GROUP BY jenis_hewan"
        ).fetchall()
    kandang_map = {r["jenis_hewan"]: r["jumlah"] for r in kandang_kosong}
    hari_ini = date.today()
    return render_template(
        "customer/hotel.html",
        pets=pets,
        paket_list=paket_list,
        kandang_map=kandang_map,
        default_masuk=hari_ini.isoformat(),
        default_keluar=(hari_ini + timedelta(days=2)).isoformat(),
        min_tanggal=hari_ini.isoformat(),
        harga_dasar=HARGA_DASAR_HARI,
    )


# ---------- Pesanan & Penitipan Saya ----------
@customer_bp.route("/customer/pesanan")
@customer_required
def pesanan_saya():
    _, owner_id = _owner_aktif()
    tab = request.args.get("tab", "grooming")
    with get_connection() as koneksi:
        grooming_list = koneksi.execute(
            """SELECT o.*, p.nama AS hewan, p.jenis
               FROM orders o JOIN pets p ON p.id = o.pet_id
               WHERE o.owner_id = ? ORDER BY o.id DESC""",
            (owner_id,),
        ).fetchall()
        hotel_list = koneksi.execute(
            """SELECT b.*, p.nama AS hewan, p.jenis, s.nama AS nama_layanan,
                      t.status AS tx_status, t.status_layanan AS tx_status_layanan,
                      t.total_biaya AS tx_total, c.nomor AS kandang
               FROM boarding_requests b
               JOIN pets p ON p.id = b.pet_id
               LEFT JOIN services s ON s.id = b.service_id
               LEFT JOIN transactions t ON t.id = b.transaction_id
               LEFT JOIN cages c ON c.id = t.cage_id
               WHERE b.owner_id = ? ORDER BY b.id DESC""",
            (owner_id,),
        ).fetchall()
        walkin_stays = koneksi.execute(
            """SELECT t.*, p.nama AS hewan, p.jenis, c.nomor AS kandang, s.nama AS nama_layanan
               FROM transactions t
               JOIN pets p ON p.id = t.pet_id
               JOIN cages c ON c.id = t.cage_id
               LEFT JOIN services s ON s.id = t.service_id
               WHERE p.owner_id = ?
                 AND t.id NOT IN (SELECT COALESCE(transaction_id, 0) FROM boarding_requests WHERE owner_id = ?)
               ORDER BY t.id DESC""",
            (owner_id, owner_id),
        ).fetchall()
    return render_template(
        "customer/pesanan.html",
        grooming_list=grooming_list,
        hotel_list=hotel_list,
        walkin_stays=walkin_stays,
        tab=tab,
    )


@customer_bp.route("/customer/pesanan/grooming/<int:oid>/batal", methods=["POST"])
@customer_required
def batal_grooming(oid):
    _, owner_id = _owner_aktif()
    with get_connection() as koneksi:
        hasil = koneksi.execute(
            "UPDATE orders SET status = 'Dibatalkan' WHERE id = ? AND owner_id = ? AND status = 'Menunggu'",
            (oid, owner_id),
        )
    if hasil.rowcount == 1:
        flash("Pesanan grooming berhasil dibatalkan.", "success")
    else:
        flash("Pesanan sudah diproses admin. Hubungi admin lewat Chat Konsultasi.", "warning")
    return redirect(url_for("customer.pesanan_saya", tab="grooming"))


@customer_bp.route("/customer/pesanan/hotel/<int:bid>/batal", methods=["POST"])
@customer_required
def batal_hotel(bid):
    _, owner_id = _owner_aktif()
    with get_connection() as koneksi:
        hasil = koneksi.execute(
            "UPDATE boarding_requests SET status = 'Dibatalkan' WHERE id = ? AND owner_id = ? AND status = 'Menunggu'",
            (bid, owner_id),
        )
    if hasil.rowcount == 1:
        flash("Permintaan booking Pet Hotel berhasil dibatalkan.", "success")
    else:
        flash("Booking sudah dikonfirmasi atau Check-In oleh admin.", "warning")
    return redirect(url_for("customer.pesanan_saya", tab="hotel"))


# ---------- Profil Customer ----------
@customer_bp.route("/customer/profil", methods=["GET", "POST"])
@customer_required
def profil():
    user, owner_id = _owner_aktif()
    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        telepon_raw = request.form.get("telepon", "").strip()
        telepon = re.sub(r"[\s-]", "", telepon_raw)
        alamat = request.form.get("alamat", "").strip()
        password_baru = request.form.get("password_baru", "")

        if not nama or not telepon:
            flash("Nama dan nomor telepon wajib diisi.", "warning")
            return redirect(url_for("customer.profil"))
        if not re.fullmatch(r"\+?\d{8,15}", telepon):
            flash("Masukkan nomor telepon yang valid (8–15 digit).", "warning")
            return redirect(url_for("customer.profil"))
        if password_baru and len(password_baru) < 6:
            flash("Password baru minimal 6 karakter.", "warning")
            return redirect(url_for("customer.profil"))

        with get_connection() as koneksi:
            koneksi.execute("UPDATE users SET nama = ? WHERE id = ?", (nama, user.get_id()))
            if password_baru:
                koneksi.execute(
                    "UPDATE users SET password = ? WHERE id = ?",
                    (hash_password(password_baru), user.get_id()),
                )
            koneksi.execute(
                "UPDATE owners SET nama = ?, telepon = ?, alamat = ? WHERE id = ?",
                (nama, telepon, alamat, owner_id),
            )
        flash("Profil Anda berhasil diperbarui.", "success")
        return redirect(url_for("customer.profil"))

    with get_connection() as koneksi:
        owner = koneksi.execute("SELECT * FROM owners WHERE id = ?", (owner_id,)).fetchone()
    return render_template("customer/profil.html", owner=owner)
