"""Modul Anggota 4: Transaksi Check-In Penitipan & Bukti Perhitungan Polymorphism."""

from datetime import date, datetime, timedelta

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from database import get_connection
from models.hewan import buat_model_hewan
from models.layanan import Kandang, Layanan
from models.transaksi import Transaksi
from routes.helpers import HARGA_DASAR_HARI, format_rupiah, staff_required

checkin_bp = Blueprint("checkin", __name__)


@checkin_bp.route("/api/hitung-biaya")
def api_hitung_biaya():
    """Endpoint OOP Polymorphism untuk preview biaya di Check-In, Booking Hotel, dan Landing Page."""
    pet_id = request.args.get("pet_id", "").strip()
    jenis = request.args.get("jenis", "").strip()
    berat_raw = request.args.get("berat_kg", "5").strip().replace(",", ".")
    service_id = request.args.get("service_id", "").strip()
    lama_raw = request.args.get("lama_hari", "").strip()
    tgl_masuk = request.args.get("tanggal_masuk", "").strip()
    tgl_keluar = request.args.get("tanggal_keluar", "").strip()

    try:
        if tgl_masuk and tgl_keluar:
            d1 = datetime.strptime(tgl_masuk, "%Y-%m-%d").date()
            d2 = datetime.strptime(tgl_keluar, "%Y-%m-%d").date()
            lama_hari = (d2 - d1).days
        else:
            lama_hari = int(lama_raw or 1)
        if lama_hari < 1:
            return jsonify({"ok": False, "error": "Lama menginap minimal 1 hari."}), 400
    except ValueError:
        return jsonify({"ok": False, "error": "Format tanggal harus YYYY-MM-DD."}), 400

    hewan = None
    if pet_id:
        try:
            pid = int(pet_id)
        except ValueError:
            return jsonify({"ok": False, "error": "ID hewan tidak valid."}), 400
        with get_connection() as koneksi:
            row = koneksi.execute("SELECT * FROM pets WHERE id = ?", (pid,)).fetchone()
        if not row:
            return jsonify({"ok": False, "error": "Hewan tidak ditemukan."}), 404
        hewan = buat_model_hewan(
            row["nama"], row["jenis"], row["ras"], row["umur"], row["berat_kg"], hewan_id=row["id"]
        )
    elif jenis:
        try:
            berat = float(berat_raw)
            if berat <= 0:
                raise ValueError
            hewan = buat_model_hewan("Simulasi", jenis, "Umum", 1, berat)
        except ValueError:
            return jsonify({"ok": False, "error": "Jenis atau berat hewan tidak valid."}), 400
    else:
        return jsonify({"ok": False, "error": "Pilih hewan atau jenis hewan."}), 400

    rincian = hewan.rincian_biaya(HARGA_DASAR_HARI, lama_hari)
    biaya_layanan = 0
    nama_layanan = "Tanpa layanan tambahan"
    if service_id:
        try:
            sid = int(service_id)
            with get_connection() as koneksi:
                srv = koneksi.execute("SELECT nama, harga FROM services WHERE id = ?", (sid,)).fetchone()
            if srv:
                biaya_layanan = int(srv["harga"])
                nama_layanan = srv["nama"]
        except ValueError:
            pass

    grand_total = rincian["total"] + biaya_layanan
    rincian.update(
        {
            "ok": True,
            "nama_hewan": hewan.get_nama(),
            "berat_kg": hewan.get_berat_kg(),
            "kelas_oop": hewan.__class__.__name__,
            "nama_layanan": nama_layanan,
            "biaya_layanan": biaya_layanan,
            "grand_total": grand_total,
            "tarif_dasar_fmt": format_rupiah(rincian["tarif_dasar"]),
            "tarif_per_hari_fmt": format_rupiah(rincian["tarif_per_hari"]),
            "biaya_menginap_fmt": format_rupiah(rincian["total"]),
            "biaya_layanan_fmt": format_rupiah(biaya_layanan),
            "grand_total_fmt": format_rupiah(grand_total),
        }
    )
    return jsonify(rincian)


@checkin_bp.route("/admin/checkin", methods=["GET", "POST"])
@staff_required
def index():
    if request.method == "POST":
        pet_id = request.form.get("pet_id", "").strip()
        cage_id = request.form.get("cage_id", "").strip()
        service_id = request.form.get("service_id", "").strip()
        masuk_str = request.form.get("tanggal_masuk", "").strip()
        keluar_str = request.form.get("tanggal_keluar", "").strip()
        booking_id = request.form.get("booking_id", "").strip()

        if not pet_id or not cage_id:
            flash("Pilih hewan dan kandang kosong terlebih dahulu.", "warning")
            return redirect(url_for("checkin.index"))

        try:
            masuk = datetime.strptime(masuk_str, "%Y-%m-%d").date()
            keluar = datetime.strptime(keluar_str, "%Y-%m-%d").date()
            lama_hari = (keluar - masuk).days
            if lama_hari < 1:
                raise ValueError
        except ValueError:
            flash("Tanggal keluar harus minimal 1 hari setelah tanggal masuk.", "warning")
            return redirect(url_for("checkin.index"))

        with get_connection() as koneksi:
            pet_row = koneksi.execute("SELECT * FROM pets WHERE id = ?", (int(pet_id),)).fetchone()
            cage_row = koneksi.execute("SELECT * FROM cages WHERE id = ?", (int(cage_id),)).fetchone()
            srv_row = (
                koneksi.execute("SELECT * FROM services WHERE id = ?", (int(service_id),)).fetchone()
                if service_id
                else None
            )

            if not pet_row or not cage_row:
                flash("Data hewan atau kandang tidak ditemukan.", "danger")
                return redirect(url_for("checkin.index"))

            if pet_row["jenis"] != cage_row["jenis_hewan"]:
                flash("Jenis kandang harus sesuai dengan jenis hewan ({}).".format(pet_row["jenis"]), "warning")
                return redirect(url_for("checkin.index"))

            aktif = koneksi.execute(
                "SELECT COUNT(*) FROM transactions WHERE pet_id = ? AND status = 'Menginap'",
                (pet_row["id"],),
            ).fetchone()[0]
            if aktif:
                flash("Hewan '{}' masih berstatus Menginap dan belum Check-Out.".format(pet_row["nama"]), "warning")
                return redirect(url_for("checkin.index"))

            hewan = buat_model_hewan(
                pet_row["nama"],
                pet_row["jenis"],
                pet_row["ras"],
                pet_row["umur"],
                pet_row["berat_kg"],
                hewan_id=pet_row["id"],
            )
            kandang = Kandang(
                cage_row["nomor"], cage_row["jenis_hewan"], cage_row["status"], kandang_id=cage_row["id"]
            )
            layanan = (
                Layanan(
                    srv_row["nama"],
                    srv_row["kategori"],
                    srv_row["harga"],
                    srv_row["deskripsi"],
                    layanan_id=srv_row["id"],
                )
                if srv_row
                else None
            )

            transaksi = Transaksi(
                pet_row["id"],
                cage_row["id"],
                masuk.isoformat(),
                keluar.isoformat(),
                lama_hari,
                hewan=hewan,
                kandang=kandang,
                layanan=layanan,
            )
            total = transaksi.hitung_total(HARGA_DASAR_HARI)

            hasil_kandang = koneksi.execute(
                "UPDATE cages SET status = 'Terisi' WHERE id = ? AND status = 'Kosong'",
                (cage_row["id"],),
            )
            if hasil_kandang.rowcount != 1:
                flash("Kandang {} sudah terisi. Silakan pilih kandang kosong lain.".format(cage_row["nomor"]), "warning")
                return redirect(url_for("checkin.index"))

            cursor_tx = koneksi.execute(
                """INSERT INTO transactions
                   (pet_id, cage_id, service_id, tanggal_masuk, tanggal_keluar, lama_hari,
                    biaya_menginap, biaya_layanan, total_biaya, status, status_layanan)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Menginap', ?)""",
                (
                    transaksi.get_hewan_id(),
                    transaksi.get_kandang_id(),
                    layanan.get_id() if layanan else None,
                    transaksi.get_tanggal_masuk(),
                    transaksi.get_tanggal_keluar(),
                    transaksi.get_lama_hari(),
                    transaksi.get_biaya_menginap(),
                    transaksi.get_biaya_layanan(),
                    total,
                    transaksi.get_status_layanan(),
                ),
            )
            if booking_id:
                koneksi.execute(
                    "UPDATE boarding_requests SET status = 'Check-In', transaction_id = ? WHERE id = ?",
                    (cursor_tx.lastrowid, int(booking_id)),
                )

        flash(
            "Check-In {} berhasil! Kandang {} kini Terisi. Total tagihan: {}.".format(
                hewan.get_nama(), kandang.get_nomor(), format_rupiah(total)
            ),
            "success",
        )
        return redirect(url_for("checkin.index"))

    # GET: Muat data form, prefill jika dari booking_id, antrean booking hotel, dan daftar menginap
    booking_id = request.args.get("booking_id", "").strip()
    prefill = None
    with get_connection() as koneksi:
        if booking_id.isdigit():
            prefill = koneksi.execute(
                """SELECT b.*, p.nama AS nama_hewan, p.jenis, ow.nama AS nama_pemilik
                   FROM boarding_requests b
                   JOIN pets p ON p.id = b.pet_id
                   JOIN owners ow ON ow.id = b.owner_id
                   WHERE b.id = ? AND b.status IN ('Menunggu', 'Dikonfirmasi')""",
                (int(booking_id),),
            ).fetchone()

        pets = koneksi.execute(
            """SELECT p.*, ow.nama AS pemilik
               FROM pets p JOIN owners ow ON ow.id = p.owner_id
               ORDER BY p.nama"""
        ).fetchall()
        cages = koneksi.execute(
            "SELECT * FROM cages WHERE status = 'Kosong' ORDER BY nomor"
        ).fetchall()
        services = koneksi.execute(
            "SELECT * FROM services ORDER BY harga ASC, nama ASC"
        ).fetchall()
        booking_antrean = koneksi.execute(
            """SELECT b.*, p.nama AS hewan, p.jenis, ow.nama AS customer, s.nama AS nama_layanan
               FROM boarding_requests b
               JOIN pets p ON p.id = b.pet_id
               JOIN owners ow ON ow.id = b.owner_id
               LEFT JOIN services s ON s.id = b.service_id
               WHERE b.status IN ('Menunggu', 'Dikonfirmasi')
               ORDER BY b.tanggal_masuk ASC, b.id ASC"""
        ).fetchall()
        transaksi_menginap = koneksi.execute(
            """SELECT t.*, p.nama AS hewan, p.jenis, p.berat_kg, ow.nama AS pemilik, c.nomor AS kandang
               FROM transactions t
               JOIN pets p ON p.id = t.pet_id
               JOIN owners ow ON ow.id = p.owner_id
               JOIN cages c ON c.id = t.cage_id
               WHERE t.status = 'Menginap'
               ORDER BY t.id DESC"""
        ).fetchall()

    hari_ini = date.today()
    default_masuk = prefill["tanggal_masuk"] if prefill else hari_ini.isoformat()
    default_keluar = prefill["tanggal_keluar"] if prefill else (hari_ini + timedelta(days=1)).isoformat()

    return render_template(
        "admin/checkin.html",
        pets=pets,
        cages=cages,
        services=services,
        booking_antrean=booking_antrean,
        transaksi_menginap=transaksi_menginap,
        prefill=prefill,
        default_masuk=default_masuk,
        default_keluar=default_keluar,
        harga_dasar=HARGA_DASAR_HARI,
    )
