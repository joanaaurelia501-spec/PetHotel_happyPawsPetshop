"""Helper bersama untuk autentikasi, role guard, badge dashboard, dan format tampilan."""

import re
from datetime import datetime
from functools import wraps
from urllib.parse import quote

from flask import flash, redirect, session, url_for

from database import get_connection
from models.user import User

HARGA_DASAR_HARI = 30000
JAM_BUKA = ("09:00", "10:00", "11:00", "13:00", "14:00", "15:00", "16:00")
HARI_ID = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
BULAN_ID = (
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
)


def format_rupiah(jumlah):
    return "Rp {:,}".format(int(jumlah or 0)).replace(",", ".")


def normalisasi_wa(nomor):
    """Mengubah nomor HP Indonesia/umum menjadi format digit internasional (62...)."""
    digit = re.sub(r"\D", "", str(nomor or ""))
    if not digit:
        return ""
    if digit.startswith("0"):
        return "62" + digit[1:]
    if digit.startswith("8"):
        return "62" + digit
    return digit


def buat_link_wa(nomor, pesan=""):
    """Membuat tautan https://wa.me/<nomor>?text=<pesan> yang aman."""
    wa = normalisasi_wa(nomor)
    if len(wa) < 8:
        return ""
    if pesan:
        return "https://wa.me/{}?text={}".format(wa, quote(str(pesan)))
    return "https://wa.me/{}".format(wa)


def get_wa_config():
    """Mengambil konfigurasi WhatsApp admin toko dari tabel settings."""
    defaults = {
        "wa_admin": "6281234567890",
        "wa_nama_admin": "Admin Happy Paws",
        "wa_pesan_default": "Halo Admin Happy Paws Petshop, saya ingin berkonsultasi mengenai perawatan atau penitipan anabul saya.",
    }
    try:
        with get_connection() as koneksi:
            rows = koneksi.execute(
                "SELECT key, value FROM settings WHERE key IN ('wa_admin', 'wa_nama_admin', 'wa_pesan_default')"
            ).fetchall()
        for r in rows:
            if r["value"]:
                defaults[r["key"]] = r["value"]
    except Exception:
        pass
    return defaults


def pecah_deskripsi(deskripsi):
    """Memisahkan ringkasan dan daftar layanan dari teks 'ringkasan. Layanan: a; b; c'."""
    if not deskripsi:
        return "", []
    if "Layanan:" not in deskripsi:
        return deskripsi, []
    ringkasan, _, daftar = deskripsi.partition("Layanan:")
    return ringkasan.strip(), [item.strip() for item in daftar.split(";") if item.strip()]


def tanggal_indonesia():
    sekarang = datetime.now()
    return "{}, {} {} {}".format(
        HARI_ID[sekarang.weekday()],
        sekarang.day,
        BULAN_ID[sekarang.month - 1],
        sekarang.year,
    )


def get_current_user():
    """Mengembalikan objek User aktif dari session, atau None jika belum login."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    with get_connection() as koneksi:
        row = koneksi.execute(
            "SELECT id, nama, username, role FROM users WHERE id = ?", (user_id,)
        ).fetchone()
    if row is None:
        session.pop("user_id", None)
        return None
    return User(row["nama"], row["username"], "", row["role"], row["id"])


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if get_current_user() is None:
            flash("Silakan masuk terlebih dahulu untuk mengakses halaman ini.", "warning")
            return redirect(url_for("auth.login"))
        return fn(*args, **kwargs)
    return wrapper


def staff_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if user is None:
            flash("Silakan masuk sebagai staf terlebih dahulu.", "warning")
            return redirect(url_for("auth.login"))
        if user.get_role() == "Customer":
            flash("Halaman ini khusus untuk Admin dan Pegawai toko.", "warning")
            return redirect(url_for("customer.dashboard"))
        return fn(*args, **kwargs)
    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if user is None:
            return redirect(url_for("auth.login"))
        if user.get_role() != "Admin":
            flash("Hanya Admin yang dapat mengakses manajemen pegawai.", "warning")
            return redirect(url_for("auth.admin_dashboard"))
        return fn(*args, **kwargs)
    return wrapper


def customer_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if user is None:
            flash("Silakan masuk sebagai customer terlebih dahulu.", "warning")
            return redirect(url_for("auth.login"))
        if user.get_role() != "Customer":
            return redirect(url_for("auth.admin_dashboard"))
        return fn(*args, **kwargs)
    return wrapper


def get_staff_badges():
    with get_connection() as koneksi:
        pesanan = koneksi.execute(
            "SELECT COUNT(*) FROM orders WHERE status = 'Menunggu'"
        ).fetchone()[0]
        booking_hotel = koneksi.execute(
            "SELECT COUNT(*) FROM boarding_requests WHERE status = 'Menunggu'"
        ).fetchone()[0]
        chat = koneksi.execute(
            "SELECT COUNT(*) FROM messages WHERE pengirim_role = 'Customer' AND dibaca = 0"
        ).fetchone()[0]
        menginap = koneksi.execute(
            "SELECT COUNT(*) FROM transactions WHERE status = 'Menginap'"
        ).fetchone()[0]
        kandang_kosong = koneksi.execute(
            "SELECT COUNT(*) FROM cages WHERE status = 'Kosong'"
        ).fetchone()[0]
    return {
        "pesanan_menunggu": pesanan,
        "booking_hotel_menunggu": booking_hotel,
        "chat_unread": chat,
        "hewan_menginap": menginap,
        "kandang_kosong": kandang_kosong,
    }


def get_customer_badges(user_id):
    with get_connection() as koneksi:
        grooming_aktif = koneksi.execute(
            "SELECT COUNT(*) FROM orders o JOIN owners ow ON ow.id = o.owner_id "
            "WHERE ow.user_id = ? AND o.status IN ('Menunggu', 'Dikonfirmasi', 'Diproses')",
            (user_id,),
        ).fetchone()[0]
        hotel_aktif = koneksi.execute(
            "SELECT COUNT(*) FROM boarding_requests b JOIN owners ow ON ow.id = b.owner_id "
            "WHERE ow.user_id = ? AND b.status IN ('Menunggu', 'Dikonfirmasi')",
            (user_id,),
        ).fetchone()[0]
        menginap_aktif = koneksi.execute(
            "SELECT COUNT(*) FROM transactions t JOIN pets p ON p.id = t.pet_id "
            "JOIN owners ow ON ow.id = p.owner_id "
            "WHERE ow.user_id = ? AND t.status = 'Menginap'",
            (user_id,),
        ).fetchone()[0]
        chat_unread = koneksi.execute(
            "SELECT COUNT(*) FROM messages WHERE customer_id = ? "
            "AND pengirim_role = 'Admin' AND dibaca = 0",
            (user_id,),
        ).fetchone()[0]
    return {
        "pesanan_aktif": grooming_aktif + hotel_aktif,
        "menginap_aktif": menginap_aktif,
        "chat_unread": chat_unread,
    }
