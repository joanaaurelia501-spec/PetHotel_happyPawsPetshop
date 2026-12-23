"""Chat Konsultasi antara Customer dan Admin/Pegawai (Web + JSON API)."""

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from database import ambil_owner_id, get_connection, waktu_sekarang
from models.pesan_chat import PesanChat
from routes.helpers import (
    customer_required,
    get_current_user,
    login_required,
    normalisasi_wa,
    staff_required,
)

chat_bp = Blueprint("chat", __name__)


@chat_bp.route("/admin/chat")
@staff_required
def admin_chat():
    cid = request.args.get("customer_id", type=int)
    with get_connection() as koneksi:
        customers = koneksi.execute(
            """SELECT u.id, u.nama, u.username,
                      (SELECT ow.telepon FROM owners ow WHERE ow.user_id = u.id LIMIT 1) AS telepon,
                      (SELECT COUNT(*) FROM messages m WHERE m.customer_id = u.id
                       AND m.pengirim_role = 'Customer' AND m.dibaca = 0) AS baru,
                      (SELECT MAX(m.id) FROM messages m WHERE m.customer_id = u.id) AS terakhir,
                      (SELECT m.isi FROM messages m WHERE m.customer_id = u.id
                       ORDER BY m.id DESC LIMIT 1) AS cuplikan
               FROM users u WHERE u.role = 'Customer'
               ORDER BY (terakhir IS NULL), terakhir DESC, u.nama"""
        ).fetchall()
    if cid is None and customers:
        cid = customers[0]["id"]
    selected_customer = next((c for c in customers if c["id"] == cid), None)
    return render_template(
        "admin/chat.html",
        customers=customers,
        selected_customer=selected_customer,
        selected_id=cid,
    )


@chat_bp.route("/admin/chat/whatsapp-config", methods=["POST"])
@staff_required
def update_whatsapp_config():
    nomor_raw = request.form.get("wa_admin", "").strip()
    nama_admin = request.form.get("wa_nama_admin", "").strip() or "Admin Happy Paws"
    pesan_default = request.form.get("wa_pesan_default", "").strip()

    wa_clean = normalisasi_wa(nomor_raw)
    if len(wa_clean) < 8 or len(wa_clean) > 15:
        flash("Nomor WhatsApp Admin harus 8–15 digit angka yang valid (contoh: 081234567890).", "warning")
        return redirect(url_for("chat.admin_chat"))

    if not pesan_default:
        pesan_default = "Halo Admin Happy Paws Petshop, saya ingin berkonsultasi mengenai perawatan anabul saya."

    with get_connection() as koneksi:
        for k, v in (
            ("wa_admin", wa_clean),
            ("wa_nama_admin", nama_admin),
            ("wa_pesan_default", pesan_default),
        ):
            koneksi.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (k, v),
            )
    flash("Pengaturan WhatsApp toko (+{}) berhasil diperbarui.".format(wa_clean), "success")
    return redirect(url_for("chat.admin_chat"))


@chat_bp.route("/customer/chat")
@customer_required
def customer_chat():
    user = get_current_user()
    owner_id = ambil_owner_id(user.get_id(), user.get_nama())
    with get_connection() as koneksi:
        pets = koneksi.execute(
            "SELECT nama, jenis FROM pets WHERE owner_id = ? ORDER BY nama",
            (owner_id,),
        ).fetchall()
    return render_template("customer/chat.html", customer_pets=pets)


@chat_bp.route("/api/chat/customers")
@staff_required
def api_chat_customers():
    with get_connection() as koneksi:
        rows = koneksi.execute(
            """SELECT u.id, u.nama, u.username,
                      (SELECT COUNT(*) FROM messages m WHERE m.customer_id = u.id
                       AND m.pengirim_role = 'Customer' AND m.dibaca = 0) AS baru,
                      (SELECT m.isi FROM messages m WHERE m.customer_id = u.id
                       ORDER BY m.id DESC LIMIT 1) AS cuplikan
               FROM users u WHERE u.role = 'Customer'
               ORDER BY (SELECT MAX(m.id) FROM messages m WHERE m.customer_id = u.id) DESC, u.nama"""
        ).fetchall()
    return jsonify({"ok": True, "customers": [dict(r) for r in rows]})


@chat_bp.route("/api/chat/messages")
@login_required
def api_chat_messages():
    user = get_current_user()
    if user.get_role() == "Customer":
        customer_id = user.get_id()
        role_lawan = "Admin"
    else:
        customer_id = request.args.get("customer_id", type=int)
        if not customer_id:
            return jsonify({"ok": True, "messages": []})
        role_lawan = "Customer"

    with get_connection() as koneksi:
        koneksi.execute(
            "UPDATE messages SET dibaca = 1 WHERE customer_id = ? AND pengirim_role = ? AND dibaca = 0",
            (customer_id, role_lawan),
        )
        rows = koneksi.execute(
            "SELECT id, customer_id, pengirim_role, pengirim_id, isi, waktu FROM messages "
            "WHERE customer_id = ? ORDER BY id ASC",
            (customer_id,),
        ).fetchall()

    return jsonify({"ok": True, "messages": [dict(r) for r in rows]})


@chat_bp.route("/api/chat/send", methods=["POST"])
@login_required
def api_chat_send():
    user = get_current_user()
    data = request.get_json(silent=True) or request.form
    isi = data.get("isi", "")

    if user.get_role() == "Customer":
        customer_id = user.get_id()
        pengirim_role = "Customer"
    else:
        try:
            customer_id = int(data.get("customer_id", 0))
        except (TypeError, ValueError):
            customer_id = 0
        if not customer_id:
            return jsonify({"ok": False, "error": "Pilih customer tujuan terlebih dahulu."}), 400
        pengirim_role = "Admin"

    try:
        pesan = PesanChat(customer_id, pengirim_role, user.get_id(), isi)
    except ValueError as err:
        return jsonify({"ok": False, "error": str(err)}), 400

    waktu = waktu_sekarang()
    with get_connection() as koneksi:
        cursor = koneksi.execute(
            "INSERT INTO messages (customer_id, pengirim_role, pengirim_id, isi, waktu) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                pesan.get_customer_id(),
                pesan.get_pengirim_role(),
                pesan.get_pengirim_id(),
                pesan.get_isi(),
                waktu,
            ),
        )
    return jsonify(
        {
            "ok": True,
            "message": {
                "id": cursor.lastrowid,
                "customer_id": customer_id,
                "pengirim_role": pengirim_role,
                "isi": pesan.get_isi(),
                "waktu": waktu,
            },
        }
    )
