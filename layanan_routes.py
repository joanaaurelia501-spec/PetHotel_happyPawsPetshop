"""Modul Anggota 3: Katalog Paket Layanan & Status Kandang."""

import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, url_for

from database import get_connection
from models.layanan import Kandang, Layanan
from routes.helpers import staff_required

layanan_bp = Blueprint("layanan", __name__)


@layanan_bp.route("/admin/layanan")
@staff_required
def index():
    tab = request.args.get("tab", "layanan")
    with get_connection() as koneksi:
        layanan_list = koneksi.execute(
            "SELECT * FROM services ORDER BY harga ASC, nama ASC"
        ).fetchall()
        kandang_list = koneksi.execute(
            """SELECT c.*,
                      (SELECT p.nama FROM transactions t
                       JOIN pets p ON p.id = t.pet_id
                       WHERE t.cage_id = c.id AND t.status = 'Menginap'
                       LIMIT 1) AS penghuni
               FROM cages c
               ORDER BY c.nomor ASC"""
        ).fetchall()
    return render_template(
        "admin/layanan.html",
        layanan_list=layanan_list,
        kandang_list=kandang_list,
        tab=tab,
    )


# ---------- CRUD Paket Layanan ----------
@layanan_bp.route("/admin/layanan/tambah", methods=["POST"])
@staff_required
def tambah_layanan():
    nama = request.form.get("nama", "").strip()
    kategori = request.form.get("kategori", "").strip()
    harga_raw = request.form.get("harga", "").strip().replace(".", "").replace(",", "")
    deskripsi = request.form.get("deskripsi", "").strip()

    if not nama or not kategori or not harga_raw:
        flash("Nama, kategori, dan harga layanan wajib diisi.", "warning")
        return redirect(url_for("layanan.index", tab="layanan"))
    try:
        harga = int(harga_raw)
        if harga < 0:
            raise ValueError
        objek = Layanan(nama, kategori, harga, deskripsi)
    except ValueError:
        flash("Harga harus berupa angka nol atau lebih.", "warning")
        return redirect(url_for("layanan.index", tab="layanan"))

    with get_connection() as koneksi:
        koneksi.execute(
            "INSERT INTO services (nama, kategori, harga, deskripsi) VALUES (?, ?, ?, ?)",
            (objek.get_nama(), objek.get_kategori(), objek.get_harga(), objek.get_deskripsi()),
        )
    flash("Paket layanan '{}' berhasil ditambahkan.".format(objek.get_nama()), "success")
    return redirect(url_for("layanan.index", tab="layanan"))


@layanan_bp.route("/admin/layanan/<int:sid>/ubah", methods=["POST"])
@staff_required
def ubah_layanan(sid):
    nama = request.form.get("nama", "").strip()
    kategori = request.form.get("kategori", "").strip()
    harga_raw = request.form.get("harga", "").strip().replace(".", "").replace(",", "")
    deskripsi = request.form.get("deskripsi", "").strip()

    if not nama or not kategori or not harga_raw:
        flash("Nama, kategori, dan harga layanan wajib diisi.", "warning")
        return redirect(url_for("layanan.index", tab="layanan"))
    try:
        harga = int(harga_raw)
        if harga < 0:
            raise ValueError
        objek = Layanan(nama, kategori, harga, deskripsi, layanan_id=sid)
    except ValueError:
        flash("Harga harus berupa angka nol atau lebih.", "warning")
        return redirect(url_for("layanan.index", tab="layanan"))

    with get_connection() as koneksi:
        koneksi.execute(
            "UPDATE services SET nama = ?, kategori = ?, harga = ?, deskripsi = ? WHERE id = ?",
            (objek.get_nama(), objek.get_kategori(), objek.get_harga(), objek.get_deskripsi(), sid),
        )
    flash("Paket layanan '{}' berhasil diperbarui.".format(objek.get_nama()), "success")
    return redirect(url_for("layanan.index", tab="layanan"))


@layanan_bp.route("/admin/layanan/<int:sid>/hapus", methods=["POST"])
@staff_required
def hapus_layanan(sid):
    with get_connection() as koneksi:
        koneksi.execute("DELETE FROM services WHERE id = ?", (sid,))
    flash("Paket layanan berhasil dihapus.", "success")
    return redirect(url_for("layanan.index", tab="layanan"))


# ---------- CRUD Kandang ----------
@layanan_bp.route("/admin/kandang/tambah", methods=["POST"])
@staff_required
def tambah_kandang():
    nomor = request.form.get("nomor", "").strip()
    jenis = request.form.get("jenis_hewan", "").strip()
    status = request.form.get("status", "Kosong").strip()

    try:
        kandang = Kandang(nomor, jenis, status)
    except ValueError as err:
        flash(str(err), "warning")
        return redirect(url_for("layanan.index", tab="kandang"))

    try:
        with get_connection() as koneksi:
            koneksi.execute(
                "INSERT INTO cages (nomor, jenis_hewan, status) VALUES (?, ?, ?)",
                (kandang.get_nomor(), kandang.get_jenis_hewan(), kandang.get_status()),
            )
    except sqlite3.IntegrityError:
        flash("Nomor kandang '{}' sudah digunakan.".format(kandang.get_nomor()), "danger")
        return redirect(url_for("layanan.index", tab="kandang"))

    flash("Kandang '{}' berhasil ditambahkan.".format(kandang.get_nomor()), "success")
    return redirect(url_for("layanan.index", tab="kandang"))


@layanan_bp.route("/admin/kandang/<int:cid>/ubah", methods=["POST"])
@staff_required
def ubah_kandang(cid):
    nomor = request.form.get("nomor", "").strip()
    jenis = request.form.get("jenis_hewan", "").strip()
    status = request.form.get("status", "Kosong").strip()

    try:
        kandang = Kandang(nomor, jenis, status, kandang_id=cid)
    except ValueError as err:
        flash(str(err), "warning")
        return redirect(url_for("layanan.index", tab="kandang"))

    try:
        with get_connection() as koneksi:
            aktif = koneksi.execute(
                "SELECT COUNT(*) FROM transactions WHERE cage_id = ? AND status = 'Menginap'",
                (cid,),
            ).fetchone()[0]
            if aktif and kandang.get_status() == "Kosong":
                flash(
                    "Kandang masih ditempati hewan. Proses Check-Out terlebih dahulu sebelum mengosongkan.",
                    "warning",
                )
                return redirect(url_for("layanan.index", tab="kandang"))

            koneksi.execute(
                "UPDATE cages SET nomor = ?, jenis_hewan = ?, status = ? WHERE id = ?",
                (kandang.get_nomor(), kandang.get_jenis_hewan(), kandang.get_status(), cid),
            )
    except sqlite3.IntegrityError:
        flash("Nomor kandang '{}' sudah digunakan.".format(kandang.get_nomor()), "danger")
        return redirect(url_for("layanan.index", tab="kandang"))

    flash("Data kandang '{}' berhasil diperbarui.".format(kandang.get_nomor()), "success")
    return redirect(url_for("layanan.index", tab="kandang"))


@layanan_bp.route("/admin/kandang/<int:cid>/hapus", methods=["POST"])
@staff_required
def hapus_kandang(cid):
    try:
        with get_connection() as koneksi:
            koneksi.execute("DELETE FROM cages WHERE id = ?", (cid,))
    except sqlite3.IntegrityError:
        flash("Kandang tidak dapat dihapus karena sudah tercatat pada riwayat transaksi.", "danger")
        return redirect(url_for("layanan.index", tab="kandang"))

    flash("Data kandang berhasil dihapus.", "success")
    return redirect(url_for("layanan.index", tab="kandang"))
