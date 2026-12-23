"""Modul Anggota 2: Master Data Pemilik & Hewan Peliharaan."""

import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, url_for

from database import get_connection
from models.hewan import buat_model_hewan
from models.pemilik import Pemilik
from routes.helpers import staff_required

hewan_bp = Blueprint("hewan", __name__)


@hewan_bp.route("/admin/hewan")
@staff_required
def index():
    q = request.args.get("q", "").strip()
    jenis_filter = request.args.get("jenis", "").strip()
    tab = request.args.get("tab", "hewan")

    like = "%{}%".format(q)
    with get_connection() as koneksi:
        pemilik_list = koneksi.execute(
            """SELECT ow.*, (SELECT COUNT(*) FROM pets p WHERE p.owner_id = ow.id) AS jumlah_hewan
               FROM owners ow
               WHERE (? = '' OR ow.nama LIKE ? OR ow.telepon LIKE ? OR ow.alamat LIKE ?)
               ORDER BY ow.nama""",
            (q, like, like, like),
        ).fetchall()
        semua_pemilik = koneksi.execute(
            "SELECT id, nama, telepon FROM owners ORDER BY nama"
        ).fetchall()
        hewan_list = koneksi.execute(
            """SELECT p.*, ow.nama AS nama_pemilik, ow.telepon AS telepon_pemilik
               FROM pets p
               JOIN owners ow ON ow.id = p.owner_id
               WHERE (? = '' OR p.nama LIKE ? OR p.ras LIKE ? OR ow.nama LIKE ?)
                 AND (? = '' OR p.jenis = ?)
               ORDER BY p.nama""",
            (q, like, like, like, jenis_filter, jenis_filter),
        ).fetchall()

    return render_template(
        "admin/hewan.html",
        pemilik_list=pemilik_list,
        semua_pemilik=semua_pemilik,
        hewan_list=hewan_list,
        q=q,
        jenis_filter=jenis_filter,
        tab=tab,
    )


# ---------- CRUD Pemilik ----------
@hewan_bp.route("/admin/pemilik/tambah", methods=["POST"])
@staff_required
def tambah_pemilik():
    nama = request.form.get("nama", "").strip()
    telepon = request.form.get("telepon", "").strip()
    alamat = request.form.get("alamat", "").strip()
    if not nama or not telepon:
        flash("Nama dan nomor telepon pemilik wajib diisi.", "warning")
        return redirect(url_for("hewan.index", tab="pemilik"))

    pemilik = Pemilik(nama, telepon, alamat)
    with get_connection() as koneksi:
        koneksi.execute(
            "INSERT INTO owners (nama, telepon, alamat) VALUES (?, ?, ?)",
            (pemilik.get_nama(), pemilik.get_telepon(), pemilik.get_alamat()),
        )
    flash("Pemilik '{}' berhasil ditambahkan.".format(pemilik.get_nama()), "success")
    return redirect(url_for("hewan.index", tab="pemilik"))


@hewan_bp.route("/admin/pemilik/<int:oid>/ubah", methods=["POST"])
@staff_required
def ubah_pemilik(oid):
    nama = request.form.get("nama", "").strip()
    telepon = request.form.get("telepon", "").strip()
    alamat = request.form.get("alamat", "").strip()
    if not nama or not telepon:
        flash("Nama dan nomor telepon pemilik wajib diisi.", "warning")
        return redirect(url_for("hewan.index", tab="pemilik"))

    pemilik = Pemilik(nama, telepon, alamat, pemilik_id=oid)
    with get_connection() as koneksi:
        koneksi.execute(
            "UPDATE owners SET nama = ?, telepon = ?, alamat = ? WHERE id = ?",
            (pemilik.get_nama(), pemilik.get_telepon(), pemilik.get_alamat(), oid),
        )
    flash("Data pemilik '{}' berhasil diperbarui.".format(pemilik.get_nama()), "success")
    return redirect(url_for("hewan.index", tab="pemilik"))


@hewan_bp.route("/admin/pemilik/<int:oid>/hapus", methods=["POST"])
@staff_required
def hapus_pemilik(oid):
    try:
        with get_connection() as koneksi:
            koneksi.execute("DELETE FROM owners WHERE id = ?", (oid,))
    except sqlite3.IntegrityError:
        flash("Pemilik tidak dapat dihapus karena masih memiliki data hewan atau pesanan.", "danger")
        return redirect(url_for("hewan.index", tab="pemilik"))

    flash("Data pemilik berhasil dihapus.", "success")
    return redirect(url_for("hewan.index", tab="pemilik"))


# ---------- CRUD Hewan ----------
def _parse_hewan_form():
    owner_id = request.form.get("owner_id", "").strip()
    nama = request.form.get("nama", "").strip()
    jenis = request.form.get("jenis", "").strip()
    ras = request.form.get("ras", "").strip()
    umur_raw = request.form.get("umur", "").strip()
    berat_raw = request.form.get("berat_kg", "").strip().replace(",", ".")

    if not owner_id or not nama or not jenis or not ras or not umur_raw or not berat_raw:
        return None, "Pemilik dan seluruh data hewan wajib diisi."
    try:
        owner_id = int(owner_id)
        umur = int(umur_raw)
        berat = float(berat_raw)
        if umur < 0 or berat <= 0:
            raise ValueError
        objek = buat_model_hewan(nama, jenis, ras, umur, berat)
    except ValueError as err:
        return None, str(err) if "Jenis hewan" in str(err) else "Umur harus >= 0 dan berat harus angka > 0."
    return (owner_id, objek), None


@hewan_bp.route("/admin/hewan/tambah", methods=["POST"])
@staff_required
def tambah_hewan():
    data, error = _parse_hewan_form()
    if error:
        flash(error, "warning")
        return redirect(url_for("hewan.index", tab="hewan"))

    owner_id, hewan = data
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
    flash("Data hewan '{}' ({}) berhasil ditambahkan.".format(hewan.get_nama(), hewan.get_jenis()), "success")
    return redirect(url_for("hewan.index", tab="hewan"))


@hewan_bp.route("/admin/hewan/<int:pid>/ubah", methods=["POST"])
@staff_required
def ubah_hewan(pid):
    data, error = _parse_hewan_form()
    if error:
        flash(error, "warning")
        return redirect(url_for("hewan.index", tab="hewan"))

    owner_id, hewan = data
    with get_connection() as koneksi:
        koneksi.execute(
            """UPDATE pets SET owner_id = ?, nama = ?, jenis = ?, ras = ?, umur = ?, berat_kg = ?
               WHERE id = ?""",
            (
                owner_id,
                hewan.get_nama(),
                hewan.get_jenis(),
                hewan.get_ras(),
                hewan.get_umur(),
                hewan.get_berat_kg(),
                pid,
            ),
        )
    flash("Data hewan '{}' berhasil diperbarui.".format(hewan.get_nama()), "success")
    return redirect(url_for("hewan.index", tab="hewan"))


@hewan_bp.route("/admin/hewan/<int:pid>/hapus", methods=["POST"])
@staff_required
def hapus_hewan(pid):
    try:
        with get_connection() as koneksi:
            koneksi.execute("DELETE FROM pets WHERE id = ?", (pid,))
    except sqlite3.IntegrityError:
        flash("Hewan tidak dapat dihapus karena sudah memiliki pesanan atau riwayat penitipan.", "danger")
        return redirect(url_for("hewan.index", tab="hewan"))

    flash("Data hewan berhasil dihapus.", "success")
    return redirect(url_for("hewan.index", tab="hewan"))
