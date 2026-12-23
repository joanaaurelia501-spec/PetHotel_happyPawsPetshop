"""Happy Paws Petshop — Entry Point Aplikasi Web (Flask + SQLite3 + OOP)."""

import os

from flask import Flask

from database import init_db
from routes.auth_routes import auth_bp
from routes.chat_routes import chat_bp
from routes.checkin_routes import checkin_bp
from routes.checkout_routes import checkout_bp
from routes.customer_routes import customer_bp
from routes.helpers import (
    HARGA_DASAR_HARI,
    buat_link_wa,
    format_rupiah,
    get_current_user,
    get_customer_badges,
    get_staff_badges,
    get_wa_config,
    pecah_deskripsi,
    tanggal_indonesia,
)
from routes.hewan_routes import hewan_bp
from routes.layanan_routes import layanan_bp
from routes.pesanan_routes import pesanan_bp


def create_app():
    app = Flask(__name__)
    app.secret_key = os.environ.get("HAPPYPAWS_SECRET", "happy-paws-petshop-uas-pbo-2026")

    init_db()

    # Filter Jinja2 untuk format Rupiah & uraian paket
    app.jinja_env.filters["rupiah"] = format_rupiah
    app.jinja_env.filters["pecah_deskripsi"] = pecah_deskripsi

    @app.context_processor
    def inject_globals():
        user = get_current_user()
        staff_badges = None
        customer_badges = None
        if user is not None:
            if user.get_role() == "Customer":
                customer_badges = get_customer_badges(user.get_id())
            else:
                staff_badges = get_staff_badges()
        return {
            "current_user": user,
            "nama_toko": "Happy Paws Petshop",
            "tagline": "Pet Hotel & Grooming",
            "tanggal_hari_ini": tanggal_indonesia(),
            "harga_dasar_hari": HARGA_DASAR_HARI,
            "staff_badges": staff_badges,
            "customer_badges": customer_badges,
            "wa_config": get_wa_config(),
            "buat_link_wa": buat_link_wa,
        }

    # Daftarkan seluruh Blueprint (dipisah per modul Anggota 1-5 + Customer)
    app.register_blueprint(auth_bp)
    app.register_blueprint(hewan_bp)
    app.register_blueprint(layanan_bp)
    app.register_blueprint(checkin_bp)
    app.register_blueprint(checkout_bp)
    app.register_blueprint(pesanan_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(customer_bp)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
