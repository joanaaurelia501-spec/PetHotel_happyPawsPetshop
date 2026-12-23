"""Pengaturan database SQLite dan data awal aplikasi Happy Paws Petshop."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from security import hash_password, sudah_di_hash


DB_PATH = Path(__file__).resolve().parent / "pethotel.db"

# Paket grooming resmi petshop. Harga bisa diubah admin lewat menu Paket Layanan.
PAKET_GROOMING = [
    (
        "Paket A – Basic Grooming",
        "Grooming",
        50000,
        "Perawatan dasar yang berfokus pada kebersihan fisik dan kerapian rutin hewan peliharaan. "
        "Layanan: Grooming lengkap (mandi pembersihan menyeluruh, sampo khusus sesuai jenis bulu, "
        "pengeringan, dan penyisiran); Pemotongan serta perapian kuku (nail trimming)",
    ),
    (
        "Paket B – Fresh & Care Grooming",
        "Grooming",
        75000,
        "Perawatan menyeluruh dengan kebersihan optimal sekaligus kesegaran aroma yang tahan lama. "
        "Layanan: Seluruh layanan Paket A (grooming lengkap dan pemotongan kuku); "
        "Pemberian parfum khusus hewan peliharaan (pet cologne) yang aman bagi kulit dan bulu",
    ),
    (
        "Paket C – Full Set Complete Grooming",
        "Grooming",
        125000,
        "Perawatan premium dan terlengkap untuk kebersihan maksimal dari ujung kepala hingga ujung kaki. "
        "Layanan: Seluruh layanan Paket B (grooming lengkap, pemotongan kuku, dan parfum khusus); "
        "Pembersihan area telinga (ear cleaning); "
        "Pembersihan area mata dan perapian bulu di sekitar wajah serta telapak kaki (paw & sanitary trim); "
        "Perawatan ekstra untuk kesehatan kulit dan kilau bulu (conditioner / vitamin bulu)",
    ),
]

# Layanan contoh versi lama yang digantikan oleh Paket A/B/C.
_LAYANAN_LAMA = [
    ("Mandi & Sisir", "Mandi, pengeringan, dan sisir."),
    ("Potong Kuku", "Perawatan kuku hewan."),
    ("Paket Lengkap", "Mandi, sisir, dan potong kuku."),
]

# Akun contoh: (nama, username, password, role)
AKUN_CONTOH = [
    ("Administrator", "admin", "admin123", "Admin"),
    ("Pegawai Contoh", "pegawai", "pegawai123", "Pegawai"),
    ("Ayu Lestari", "ayu", "ayu123", "Customer"),
]


def waktu_sekarang():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def get_connection():
    """Membuka koneksi yang otomatis commit, rollback, dan ditutup."""
    koneksi = sqlite3.connect(DB_PATH)
    koneksi.row_factory = sqlite3.Row
    koneksi.execute("PRAGMA foreign_keys = ON")
    try:
        yield koneksi
        koneksi.commit()
    except Exception:
        koneksi.rollback()
        raise
    finally:
        koneksi.close()


def _kolom_ada(koneksi, tabel, kolom):
    return any(
        baris["name"] == kolom
        for baris in koneksi.execute("PRAGMA table_info({})".format(tabel))
    )


def init_db():
    """Membuat tabel, migrasi database lama, dan memasukkan data contoh."""
    with get_connection() as koneksi:
        koneksi.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'Pegawai'
            );
            CREATE TABLE IF NOT EXISTS owners (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL,
                telepon TEXT NOT NULL,
                alamat TEXT NOT NULL DEFAULT '',
                user_id INTEGER REFERENCES users(id) ON DELETE SET NULL
            );
            CREATE TABLE IF NOT EXISTS pets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                nama TEXT NOT NULL,
                jenis TEXT NOT NULL CHECK (jenis IN ('Kucing', 'Anjing', 'Kelinci')),
                ras TEXT NOT NULL,
                umur INTEGER NOT NULL CHECK (umur >= 0),
                berat_kg REAL NOT NULL CHECK (berat_kg > 0),
                FOREIGN KEY (owner_id) REFERENCES owners(id) ON DELETE RESTRICT
            );
            CREATE TABLE IF NOT EXISTS services (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL,
                kategori TEXT NOT NULL,
                harga INTEGER NOT NULL CHECK (harga >= 0),
                deskripsi TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS cages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nomor TEXT NOT NULL UNIQUE,
                jenis_hewan TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Kosong'
                    CHECK (status IN ('Kosong', 'Terisi'))
            );
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pet_id INTEGER NOT NULL,
                cage_id INTEGER NOT NULL,
                service_id INTEGER,
                tanggal_masuk TEXT NOT NULL,
                tanggal_keluar TEXT NOT NULL,
                lama_hari INTEGER NOT NULL CHECK (lama_hari > 0),
                biaya_menginap INTEGER NOT NULL,
                biaya_layanan INTEGER NOT NULL DEFAULT 0,
                total_biaya INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'Menginap'
                    CHECK (status IN ('Menginap', 'Selesai')),
                status_layanan TEXT NOT NULL DEFAULT 'Menunggu',
                jumlah_bayar INTEGER,
                kembalian INTEGER,
                FOREIGN KEY (pet_id) REFERENCES pets(id) ON DELETE RESTRICT,
                FOREIGN KEY (cage_id) REFERENCES cages(id) ON DELETE RESTRICT,
                FOREIGN KEY (service_id) REFERENCES services(id) ON DELETE SET NULL
            );
            CREATE TABLE IF NOT EXISTS boarding_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                pet_id INTEGER NOT NULL,
                service_id INTEGER,
                tanggal_masuk TEXT NOT NULL,
                tanggal_keluar TEXT NOT NULL,
                lama_hari INTEGER NOT NULL CHECK (lama_hari > 0),
                estimasi_menginap INTEGER NOT NULL DEFAULT 0,
                estimasi_layanan INTEGER NOT NULL DEFAULT 0,
                estimasi_total INTEGER NOT NULL DEFAULT 0,
                catatan TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Menunggu'
                    CHECK (status IN ('Menunggu', 'Dikonfirmasi', 'Check-In', 'Dibatalkan')),
                transaction_id INTEGER REFERENCES transactions(id) ON DELETE SET NULL,
                dibuat TEXT NOT NULL,
                FOREIGN KEY (owner_id) REFERENCES owners(id) ON DELETE RESTRICT,
                FOREIGN KEY (pet_id) REFERENCES pets(id) ON DELETE RESTRICT,
                FOREIGN KEY (service_id) REFERENCES services(id) ON DELETE SET NULL
            );
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                pet_id INTEGER NOT NULL,
                service_id INTEGER,
                nama_paket TEXT NOT NULL,
                harga INTEGER NOT NULL,
                tanggal TEXT NOT NULL,
                jam TEXT NOT NULL,
                catatan TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Menunggu'
                    CHECK (status IN ('Menunggu', 'Dikonfirmasi', 'Diproses', 'Selesai', 'Dibatalkan')),
                dibuat TEXT NOT NULL,
                FOREIGN KEY (owner_id) REFERENCES owners(id) ON DELETE RESTRICT,
                FOREIGN KEY (pet_id) REFERENCES pets(id) ON DELETE RESTRICT,
                FOREIGN KEY (service_id) REFERENCES services(id) ON DELETE SET NULL
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                pengirim_role TEXT NOT NULL CHECK (pengirim_role IN ('Customer', 'Admin')),
                pengirim_id INTEGER NOT NULL,
                isi TEXT NOT NULL,
                waktu TEXT NOT NULL,
                dibaca INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (customer_id) REFERENCES users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )

        # Migrasi database lama: kolom user_id pada owners untuk menghubungkan akun customer.
        if not _kolom_ada(koneksi, "owners", "user_id"):
            koneksi.execute(
                "ALTER TABLE owners ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE SET NULL"
            )

        # Selaraskan label status layanan dengan Rubrik PBO (Menunggu -> Dikerjakan -> Selesai).
        koneksi.execute(
            "UPDATE transactions SET status_layanan = 'Menunggu' WHERE status_layanan = 'Belum Diproses'"
        )
        koneksi.execute(
            "UPDATE transactions SET status_layanan = 'Dikerjakan' WHERE status_layanan = 'Dalam Proses'"
        )

        # Password lama (teks biasa) diubah menjadi hash.
        for baris in koneksi.execute("SELECT id, password FROM users").fetchall():
            if not sudah_di_hash(baris["password"]):
                koneksi.execute(
                    "UPDATE users SET password = ? WHERE id = ?",
                    (hash_password(baris["password"]), baris["id"]),
                )

        # Akun contoh dibuat hanya jika username-nya belum ada.
        akun_baru = set()
        for nama, username, password, role in AKUN_CONTOH:
            ada = koneksi.execute(
                "SELECT 1 FROM users WHERE username = ? COLLATE NOCASE", (username,)
            ).fetchone()
            if not ada:
                koneksi.execute(
                    "INSERT INTO users (nama, username, password, role) VALUES (?, ?, ?, ?)",
                    (nama, username, hash_password(password), role),
                )
                akun_baru.add(username)

        if koneksi.execute("SELECT COUNT(*) FROM owners").fetchone()[0] == 0:
            koneksi.executemany(
                "INSERT INTO owners (nama, telepon, alamat) VALUES (?, ?, ?)",
                [
                    ("Ayu Lestari", "081234567890", "Jl. Melati No. 10"),
                    ("Budi Santoso", "082233445566", "Jl. Kenanga No. 5"),
                ],
            )
        if koneksi.execute("SELECT COUNT(*) FROM pets").fetchone()[0] == 0:
            koneksi.executemany(
                "INSERT INTO pets (owner_id, nama, jenis, ras, umur, berat_kg) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                [
                    (1, "Milo", "Kucing", "Domestik", 2, 4.2),
                    (2, "Bruno", "Anjing", "Golden Retriever", 3, 18.0),
                    (1, "Mochi", "Kelinci", "Mini Rex", 1, 1.5),
                ],
            )

        # Hubungkan akun customer contoh (ayu) dengan data pemilik Ayu Lestari.
        if "ayu" in akun_baru:
            ayu = koneksi.execute(
                "SELECT id FROM users WHERE username = 'ayu' COLLATE NOCASE"
            ).fetchone()
            koneksi.execute(
                "UPDATE owners SET user_id = ? WHERE id = "
                "(SELECT id FROM owners WHERE nama = 'Ayu Lestari' AND user_id IS NULL LIMIT 1)",
                (ayu["id"],),
            )

        # Paket grooming A/B/C menggantikan layanan contoh lama.
        for nama, deskripsi in _LAYANAN_LAMA:
            koneksi.execute(
                "DELETE FROM services WHERE nama = ? AND deskripsi = ?", (nama, deskripsi)
            )
        for paket in PAKET_GROOMING:
            if not koneksi.execute(
                "SELECT 1 FROM services WHERE nama = ?", (paket[0],)
            ).fetchone():
                koneksi.execute(
                    "INSERT INTO services (nama, kategori, harga, deskripsi) VALUES (?, ?, ?, ?)",
                    paket,
                )

        if koneksi.execute("SELECT COUNT(*) FROM cages").fetchone()[0] == 0:
            koneksi.executemany(
                "INSERT INTO cages (nomor, jenis_hewan) VALUES (?, ?)",
                [
                    ("K-01", "Kucing"), ("K-02", "Kucing"),
                    ("A-01", "Anjing"), ("A-02", "Anjing"),
                    ("L-01", "Kelinci"), ("L-02", "Kelinci"),
                ],
            )

        pengaturan_awal = [
            ("wa_admin", "6281234567890"),
            ("wa_nama_admin", "Admin Happy Paws"),
            (
                "wa_pesan_default",
                "Halo Admin Happy Paws Petshop, saya ingin berkonsultasi mengenai perawatan atau penitipan anabul saya.",
            ),
        ]
        for kunci, nilai in pengaturan_awal:
            koneksi.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                (kunci, nilai),
            )


def ambil_owner_id(user_id, nama="Customer"):
    """Mengambil data pemilik milik akun customer; dibuat otomatis jika belum ada."""
    with get_connection() as koneksi:
        baris = koneksi.execute(
            "SELECT id FROM owners WHERE user_id = ?", (user_id,)
        ).fetchone()
        if baris:
            return baris["id"]
        hasil = koneksi.execute(
            "INSERT INTO owners (nama, telepon, alamat, user_id) VALUES (?, '-', '', ?)",
            (nama, user_id),
        )
        return hasil.lastrowid
