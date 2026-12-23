"""Modul Publik & Anggota 1: Landing Page, Login, Daftar Customer, Dashboard, dan Kelola Pegawai."""

import re
import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from database import get_connection
from models.user import User
from routes.helpers import (
    HARGA_DASAR_HARI,
    admin_required,
    get_current_user,
    staff_required,
)
from security import hash_password, verifikasi_password

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def landing():
    with get_connection() as koneksi:
        paket_layanan = koneksi.execute(
            "SELECT * FROM services ORDER BY harga ASC, nama ASC"
        ).fetchall()
        kandang_kosong = koneksi.execute(
            "SELECT jenis_hewan, COUNT(*) AS jumlah FROM cages "
            "WHERE status = 'Kosong' GROUP BY jenis_hewan"
        ).fetchall()
        total_kandang = koneksi.execute("SELECT COUNT(*) FROM cages").fetchone()[0]
    kandang_per_jenis = {row["jenis_hewan"]: row["jumlah"] for row in kandang_kosong}
    return render_template(
        "public/landing.html",
        paket_layanan=paket_layanan,
        kandang_per_jenis=kandang_per_jenis,
        total_kandang=total_kandang,
        harga_dasar=HARGA_DASAR_HARI,
    )


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    user = get_current_user()
    if user is not None and request.method == "GET":
        return redirect(
            url_for("customer.dashboard")
            if user.get_role() == "Customer"
            else url_for("auth.admin_dashboard")
        )

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Username dan password wajib diisi.", "warning")
            return render_template("public/login.html", username=username)

        with get_connection() as koneksi:
            row = koneksi.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE", (username,)
            ).fetchone()

        if row is None or not verifikasi_password(password, row["password"]):
            flash("Username atau password tidak sesuai.", "danger")
            return render_template("public/login.html", username=username)

        session.clear()
        session["user_id"] = row["id"]
        flash("Selamat datang kembali, {}!".format(row["nama"]), "success")
        if row["role"] == "Customer":
            return redirect(url_for("customer.dashboard"))
        return redirect(url_for("auth.admin_dashboard"))

    return render_template("public/login.html", username="")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        username = request.form.get("username", "").strip()
        telepon_raw = request.form.get("telepon", "").strip()
        telepon = re.sub(r"[\s-]", "", telepon_raw)
        alamat = request.form.get("alamat", "").strip()
        password = request.form.get("password", "")
        ulang = request.form.get("ulang_password", "")

        form_data = {
            "nama": nama,
            "username": username,
            "telepon": telepon_raw,
            "alamat": alamat,
        }

        if not nama or not username or not telepon or not password:
            flash("Nama, username, no. telepon, dan password wajib diisi.", "warning")
            return render_template("public/register.html", form=form_data)
        if not re.fullmatch(r"[A-Za-z0-9_.]{3,20}", username):
            flash("Username harus 3–20 karakter (huruf, angka, titik, atau underscore).", "warning")
            return render_template("public/register.html", form=form_data)
        if not re.fullmatch(r"\+?\d{8,15}", telepon):
            flash("Masukkan nomor telepon yang valid (8–15 digit).", "warning")
            return render_template("public/register.html", form=form_data)
        if len(password) < 6:
            flash("Password minimal 6 karakter.", "warning")
            return render_template("public/register.html", form=form_data)
        if password != ulang:
            flash("Konfirmasi password tidak cocok.", "warning")
            return render_template("public/register.html", form=form_data)

        try:
            with get_connection() as koneksi:
                if koneksi.execute(
                    "SELECT 1 FROM users WHERE username = ? COLLATE NOCASE", (username,)
                ).fetchone():
                    flash("Username sudah digunakan. Silakan pilih username lain.", "danger")
                    return render_template("public/register.html", form=form_data)

                hasil = koneksi.execute(
                    "INSERT INTO users (nama, username, password, role) VALUES (?, ?, ?, 'Customer')",
                    (nama, username, hash_password(password)),
                )
                koneksi.execute(
                    "INSERT INTO owners (nama, telepon, alamat, user_id) VALUES (?, ?, ?, ?)",
                    (nama, telepon, alamat, hasil.lastrowid),
                )
        except sqlite3.Error as error:
            flash("Gagal membuat akun: {}".format(error), "danger")
            return render_template("public/register.html", form=form_data)

        flash("Akun berhasil dibuat! Silakan masuk menggunakan username Anda.", "success")
        return redirect(url_for("auth.login"))

    return render_template("public/register.html", form={})


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    flash("Anda telah keluar dari sistem.", "info")
    return redirect(url_for("auth.landing"))


# ---------- Dashboard Satu Pintu Admin / Pegawai ----------
@auth_bp.route("/admin")
@staff_required
def admin_dashboard():
    with get_connection() as koneksi:
        pendapatan_hotel = koneksi.execute(
            "SELECT COALESCE(SUM(total_biaya), 0) FROM transactions WHERE status = 'Selesai'"
        ).fetchone()[0]
        pendapatan_grooming = koneksi.execute(
            "SELECT COALESCE(SUM(harga), 0) FROM orders WHERE status = 'Selesai'"
        ).fetchone()[0]
        pesanan_terbaru = koneksi.execute(
            """SELECT o.id, ow.nama AS customer, p.nama AS hewan, p.jenis,
                      o.nama_paket, o.tanggal, o.jam, o.status
               FROM orders o
               JOIN owners ow ON ow.id = o.owner_id
               JOIN pets p ON p.id = o.pet_id
               ORDER BY o.id DESC LIMIT 6"""
        ).fetchall()
        booking_hotel_terbaru = koneksi.execute(
            """SELECT b.id, ow.nama AS customer, p.nama AS hewan, p.jenis,
                      b.tanggal_masuk, b.tanggal_keluar, b.lama_hari, b.estimasi_total, b.status
               FROM boarding_requests b
               JOIN owners ow ON ow.id = b.owner_id
               JOIN pets p ON p.id = b.pet_id
               WHERE b.status IN ('Menunggu', 'Dikonfirmasi')
               ORDER BY b.id DESC LIMIT 5"""
        ).fetchall()
        sedang_menginap = koneksi.execute(
            """SELECT t.id, p.nama AS hewan, p.jenis, ow.nama AS pemilik,
                      c.nomor AS kandang, t.tanggal_keluar, t.status_layanan, t.total_biaya
               FROM transactions t
               JOIN pets p ON p.id = t.pet_id
               JOIN owners ow ON ow.id = p.owner_id
               JOIN cages c ON c.id = t.cage_id
               WHERE t.status = 'Menginap'
               ORDER BY t.tanggal_keluar ASC LIMIT 5"""
        ).fetchall()
    return render_template(
        "admin/dashboard.html",
        pendapatan_total=pendapatan_hotel + pendapatan_grooming,
        pendapatan_hotel=pendapatan_hotel,
        pendapatan_grooming=pendapatan_grooming,
        pesanan_terbaru=pesanan_terbaru,
        booking_hotel_terbaru=booking_hotel_terbaru,
        sedang_menginap=sedang_menginap,
    )


# ---------- Modul Anggota 1: Manajemen Pegawai (Khusus Admin) ----------
@auth_bp.route("/admin/pegawai")
@admin_required
def kelola_pegawai():
    with get_connection() as koneksi:
        pegawai_list = koneksi.execute(
            "SELECT id, nama, username, role FROM users WHERE role != 'Customer' ORDER BY nama"
        ).fetchall()
    return render_template("admin/pegawai.html", pegawai_list=pegawai_list)


@auth_bp.route("/admin/pegawai/tambah", methods=["POST"])
@admin_required
def tambah_pegawai():
    nama = request.form.get("nama", "").strip()
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()
    role = request.form.get("role", "Pegawai").strip()
    if role not in ("Admin", "Pegawai", "Groomer"):
        role = "Pegawai"

    if not nama or not username or not password:
        flash("Nama, username, dan password wajib diisi.", "warning")
        return redirect(url_for("auth.kelola_pegawai"))
    if len(password) < 6:
        flash("Password minimal 6 karakter.", "warning")
        return redirect(url_for("auth.kelola_pegawai"))

    user = User(nama, username, password, role=role)
    try:
        with get_connection() as koneksi:
            koneksi.execute(
                "INSERT INTO users (nama, username, password, role) VALUES (?, ?, ?, ?)",
                (
                    user.get_nama(),
                    user.get_username(),
                    hash_password(user.get_password()),
                    user.get_role(),
                ),
            )
    except sqlite3.IntegrityError:
        flash("Username '{}' sudah digunakan.".format(username), "danger")
        return redirect(url_for("auth.kelola_pegawai"))

    flash("Akun {} '{}' berhasil ditambahkan.".format(role, nama), "success")
    return redirect(url_for("auth.kelola_pegawai"))


@auth_bp.route("/admin/pegawai/<int:uid>/ubah", methods=["POST"])
@admin_required
def ubah_pegawai(uid):
    nama = request.form.get("nama", "").strip()
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()
    role = request.form.get("role", "Pegawai").strip()
    if role not in ("Admin", "Pegawai", "Groomer"):
        role = "Pegawai"

    if not nama or not username:
        flash("Nama dan username wajib diisi.", "warning")
        return redirect(url_for("auth.kelola_pegawai"))
    if password and len(password) < 6:
        flash("Password baru minimal 6 karakter.", "warning")
        return redirect(url_for("auth.kelola_pegawai"))

    user = User(nama, username, password, role=role, user_id=uid)
    try:
        with get_connection() as koneksi:
            if password:
                koneksi.execute(
                    "UPDATE users SET nama = ?, username = ?, password = ?, role = ? WHERE id = ? AND role != 'Customer'",
                    (
                        user.get_nama(),
                        user.get_username(),
                        hash_password(user.get_password()),
                        user.get_role(),
                        uid,
                    ),
                )
            else:
                koneksi.execute(
                    "UPDATE users SET nama = ?, username = ?, role = ? WHERE id = ? AND role != 'Customer'",
                    (user.get_nama(), user.get_username(), user.get_role(), uid),
                )
    except sqlite3.IntegrityError:
        flash("Username '{}' sudah digunakan.".format(username), "danger")
        return redirect(url_for("auth.kelola_pegawai"))

    flash("Data pegawai '{}' berhasil diperbarui.".format(nama), "success")
    return redirect(url_for("auth.kelola_pegawai"))


@auth_bp.route("/admin/pegawai/<int:uid>/hapus", methods=["POST"])
@admin_required
def hapus_pegawai(uid):
    aktif = get_current_user()
    if aktif and aktif.get_id() == uid:
        flash("Akun Admin yang sedang login tidak dapat dihapus.", "warning")
        return redirect(url_for("auth.kelola_pegawai"))

    with get_connection() as koneksi:
        koneksi.execute("DELETE FROM users WHERE id = ? AND role != 'Customer'", (uid,))
    flash("Akun pegawai berhasil dihapus.", "success")
    return redirect(url_for("auth.kelola_pegawai"))
