"""Happy Paws Petshop — login, dashboard admin/pegawai, dan dashboard customer."""

import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import ttk

from database import get_connection, init_db
from theme import NAMA_TOKO, TAGLINE, WARNA, atur_jendela, buat_banner, terapkan_tema
from views.auth_view import LoginFrame
from views.chat_view import ChatAdminView, ChatCustomerView
from views.checkin_view import CheckinView
from views.checkout_view import CheckoutView
from views.common import buat_area_gulir, buat_tabel, format_rupiah, kosongkan_tabel
from views.customer_view import HewanSayaView, PesanView
from views.hewan_view import HewanView
from views.layanan_view import LayananView
from views.pegawai_view import PegawaiView
from views.pesanan_view import PesananAdminView
from widgets import BIRU, HIJAU, UNGU, KartuMenu, KartuStat

SEGAR_MS = 5000
HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
         "September", "Oktober", "November", "Desember")


def tanggal_indonesia():
    sekarang = datetime.now()
    return "{}, {} {} {}".format(HARI[sekarang.weekday()], sekarang.day,
                                 BULAN[sekarang.month - 1], sekarang.year)


class AplikasiPetshop:
    """Mengatur alur: login -> dashboard sesuai peran (Admin/Pegawai atau Customer)."""

    def __init__(self, root):
        self.root = root
        self.root.title(NAMA_TOKO)
        terapkan_tema(self.root)
        atur_jendela(self.root, 1100, 760, minsize=(820, 560))
        self.pengguna = None
        self.frame = None
        self.after_id = None
        self.statistik = {}
        self.badge = {}
        self.tabel_terbaru = None
        self.tampilkan_login()

    # ---------- Navigasi ----------
    def _bersihkan(self):
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        for anak in self.root.winfo_children():
            if isinstance(anak, tk.Toplevel):
                anak.destroy()
        if self.frame is not None:
            self.frame.destroy()
            self.frame = None
        self.statistik = {}
        self.badge = {}
        self.tabel_terbaru = None

    def tampilkan_login(self):
        self._bersihkan()
        self.pengguna = None
        self.frame = LoginFrame(self.root, self.masuk)
        self.frame.pack(fill="both", expand=True)

    def masuk(self, pengguna):
        self.pengguna = pengguna
        if pengguna.get_role() == "Customer":
            self._dashboard_customer()
        else:
            self._dashboard_staff()

    # ---------- Komponen bersama ----------
    def _kerangka(self, subjudul):
        """Banner + area isi yang bisa digulir. Mengembalikan frame konten."""
        self.frame = ttk.Frame(self.root)
        self.frame.pack(fill="both", expand=True)
        buat_banner(self.frame, "🐾 {}".format(NAMA_TOKO), subjudul,
                    aksi=[("Keluar", self.tampilkan_login)])
        luar, isi = buat_area_gulir(self.frame)
        luar.pack(fill="both", expand=True)
        konten = ttk.Frame(isi, padding=(28, 20))
        konten.pack(fill="x")
        return konten

    def _seksi(self, parent, judul, keterangan=""):
        baris = ttk.Frame(parent)
        baris.pack(fill="x", pady=(18, 6))
        ttk.Label(baris, text=judul, font=("Segoe UI", 13, "bold")).pack(side="left")
        if keterangan:
            ttk.Label(baris, text=keterangan, style="Redup.TLabel").pack(side="left", padx=10)

    def _baris_stat(self, parent, daftar):
        baris = ttk.Frame(parent)
        baris.pack(fill="x")
        for kolom, (kunci, ikon, label, warna) in enumerate(daftar):
            kartu = KartuStat(baris, ikon, label, warna)
            kartu.grid(row=0, column=kolom, sticky="ew", padx=6)
            baris.columnconfigure(kolom, weight=1, uniform="stat")
            self.statistik[kunci] = kartu

    def _grid_menu(self, parent, daftar, kolom):
        """daftar: (kunci, ikon, judul, keterangan, perintah, warna)."""
        grid = ttk.Frame(parent)
        grid.pack(fill="x")
        for indeks, (kunci, ikon, judul, ket, perintah, warna) in enumerate(daftar):
            kartu = KartuMenu(grid, ikon, judul, ket, perintah, warna)
            kartu.grid(row=indeks // kolom, column=indeks % kolom, sticky="ew", padx=6, pady=6)
            self.badge[kunci] = kartu
        for k in range(kolom):
            grid.columnconfigure(k, weight=1, uniform="menu")

    def _tabel_ringkas(self, parent, kolom, lebar, tinggi, saat_dobel_klik=None):
        wadah = ttk.Frame(parent)
        wadah.pack(fill="x", padx=6)
        tabel = buat_tabel(wadah, kolom, lebar, tinggi=tinggi)
        if saat_dobel_klik:
            tabel.bind("<Double-1>", lambda _e: saat_dobel_klik())
        return tabel

    def _hitung(self, sql, parameter=()):
        try:
            with get_connection() as koneksi:
                return koneksi.execute(sql, parameter).fetchone()[0]
        except sqlite3.Error:
            return 0

    def _ambil(self, sql, parameter=()):
        try:
            with get_connection() as koneksi:
                return koneksi.execute(sql, parameter).fetchall()
        except sqlite3.Error:
            return []

    def _jadwalkan_segar(self, fungsi):
        self.after_id = self.root.after(SEGAR_MS, lambda: self._ulang(fungsi))

    def _ulang(self, fungsi):
        self.after_id = None
        if self.pengguna is None:
            return
        fungsi()
        self._jadwalkan_segar(fungsi)

    # ---------- Admin / Pegawai ----------
    def _dashboard_staff(self):
        self._bersihkan()
        p = self.pengguna
        konten = self._kerangka("Panel {}  •  {}".format(p.get_role(), p.get_nama()))

        ttk.Label(konten, text="Selamat datang, {}! 👋".format(p.get_nama()),
                  style="Judul.TLabel").pack(anchor="w")
        ttk.Label(konten, text="{}  •  Ringkasan operasional petshop hari ini".format(tanggal_indonesia()),
                  style="Redup.TLabel").pack(anchor="w", pady=(2, 14))

        self._baris_stat(konten, [
            ("pesanan", "📥", "Pesanan menunggu konfirmasi", WARNA["utama"]),
            ("chat", "💬", "Chat belum dibaca", WARNA["aksen"]),
            ("menginap", "🏨", "Hewan sedang menginap", BIRU),
            ("kandang", "🏠", "Kandang kosong", HIJAU),
        ])

        self._seksi(konten, "Menu utama")
        daftar = [
            ("pesanan", "📥", "Pesanan Masuk", "Konfirmasi & proses pesanan customer",
             lambda: PesananAdminView(self.root), WARNA["utama"]),
            ("chat", "💬", "Chat Konsultasi", "Balas pertanyaan customer",
             lambda: ChatAdminView(self.root, p), WARNA["aksen"]),
            ("hewan", "🐶", "Pemilik & Hewan", "Data pemilik dan hewan",
             lambda: HewanView(self.root), BIRU),
            ("layanan", "✂️", "Paket & Kandang", "Atur paket grooming dan kandang",
             lambda: LayananView(self.root), UNGU),
            ("checkin", "🏨", "Check-In Penitipan", "Transaksi penitipan hewan",
             lambda: CheckinView(self.root), HIJAU),
            ("checkout", "💰", "Check-Out & Pendapatan", "Pembayaran dan rekap pendapatan",
             lambda: CheckoutView(self.root), WARNA["utama_gelap"]),
        ]
        if p.get_role() == "Admin":
            daftar.append(("pegawai", "👤", "Kelola Pegawai", "Tambah, ubah, hapus akun pegawai",
                           lambda: PegawaiView(self.root, p), WARNA["cokelat"]))
        self._grid_menu(konten, daftar, 3)

        self._seksi(konten, "Pesanan terbaru", "klik dua kali untuk membuka Pesanan Masuk")
        self.tabel_terbaru = self._tabel_ringkas(
            konten, ("Customer", "Hewan", "Paket", "Jadwal", "Status"),
            (160, 130, 300, 150, 110), 6, lambda: PesananAdminView(self.root),
        )
        self._segarkan_staff()
        self._jadwalkan_segar(self._segarkan_staff)

    def _segarkan_staff(self):
        if not self.statistik:
            return
        self.statistik["pesanan"].set(
            self._hitung("SELECT COUNT(*) FROM orders WHERE status = 'Menunggu'"))
        self.statistik["chat"].set(self._hitung(
            "SELECT COUNT(*) FROM messages WHERE pengirim_role = 'Customer' AND dibaca = 0"))
        self.statistik["menginap"].set(
            self._hitung("SELECT COUNT(*) FROM transactions WHERE status = 'Menginap'"))
        self.statistik["kandang"].set(
            self._hitung("SELECT COUNT(*) FROM cages WHERE status = 'Kosong'"))
        self.badge["pesanan"].set_badge(self.statistik_nilai("pesanan"))
        self.badge["chat"].set_badge(self.statistik_nilai("chat"))
        rows = self._ambil(
            """SELECT ow.nama AS customer, p.nama AS hewan, o.nama_paket, o.tanggal, o.jam, o.status
               FROM orders o JOIN owners ow ON ow.id = o.owner_id JOIN pets p ON p.id = o.pet_id
               ORDER BY o.id DESC LIMIT 6""")
        kosongkan_tabel(self.tabel_terbaru)
        for r in rows:
            self.tabel_terbaru.insert("", "end", values=(
                r["customer"], r["hewan"], r["nama_paket"],
                "{} {}".format(r["tanggal"], r["jam"]), r["status"]))

    def statistik_nilai(self, kunci):
        """Nilai angka yang sedang tampil pada kartu statistik."""
        try:
            return int(self.statistik[kunci]._angka.cget("text"))
        except (KeyError, ValueError, AttributeError, TypeError):
            return 0

    # ---------- Customer ----------
    def _dashboard_customer(self):
        self._bersihkan()
        p = self.pengguna
        konten = self._kerangka("Customer  •  {}".format(p.get_nama()))

        hero = ttk.Frame(konten, style="Kartu.TFrame", padding=22)
        hero.pack(fill="x", padx=6)
        ttk.Label(hero, text="Halo, {}! 🐾".format(p.get_nama()), style="KartuJudul.TLabel",
                  font=("Segoe UI", 18, "bold")).pack(anchor="w")
        ttk.Label(hero, text="{}  •  Mau grooming hari ini? Pilih paket favoritmu, atau tanya admin dulu."
                  .format(tanggal_indonesia()), style="KartuRedup.TLabel").pack(anchor="w", pady=(2, 12))
        tombol = ttk.Frame(hero, style="Kartu.TFrame")
        tombol.pack(anchor="w")
        ttk.Button(tombol, text="✂  Pesan Grooming",
                   command=lambda: PesanView(self.root, p, tab=0)).pack(side="left")
        ttk.Button(tombol, text="💬  Tanya Admin", style="Sekunder.TButton",
                   command=lambda: ChatCustomerView(self.root, p)).pack(side="left", padx=10)

        self._seksi(konten, "Ringkasan")
        self._baris_stat(konten, [
            ("aktif", "📋", "Pesanan aktif", WARNA["utama"]),
            ("balasan", "💬", "Balasan admin belum dibaca", WARNA["aksen"]),
        ])

        self._seksi(konten, "Menu")
        self._grid_menu(konten, [
            ("pesan", "✂️", "Paket Grooming & Pesan", "Lihat Paket A / B / C lalu pesan",
             lambda: PesanView(self.root, p, tab=0), WARNA["utama"]),
            ("riwayat", "📋", "Pesanan Saya", "Pantau status pesanan Anda",
             lambda: PesanView(self.root, p, tab=1), BIRU),
            ("hewan", "🐶", "Hewan Saya", "Kelola data hewan peliharaan",
             lambda: HewanSayaView(self.root, p), HIJAU),
            ("chat", "💬", "Chat Konsultasi", "Tanya langsung ke admin",
             lambda: ChatCustomerView(self.root, p), WARNA["aksen"]),
        ], 2)

        self._seksi(konten, "Paket kami", "harga dapat berubah sewaktu-waktu")
        baris_paket = ttk.Frame(konten)
        baris_paket.pack(fill="x")
        paket = self._ambil("SELECT nama, harga FROM services ORDER BY harga, nama LIMIT 3")
        for kolom, row in enumerate(paket):
            judul, _, sub = row["nama"].partition(" – ")
            kartu = ttk.Frame(baris_paket, style="Kartu.TFrame", padding=14)
            kartu.grid(row=0, column=kolom, sticky="nsew", padx=6)
            ttk.Label(kartu, text=judul, style="KartuJudul.TLabel").pack(anchor="w")
            ttk.Label(kartu, text=sub or " ", style="KartuRedup.TLabel",
                      wraplength=260, justify="left").pack(anchor="w")
            ttk.Label(kartu, text=format_rupiah(row["harga"]), style="Harga.TLabel").pack(
                anchor="w", pady=(6, 8))
            ttk.Button(kartu, text="Lihat & Pesan",
                       command=lambda: PesanView(self.root, p, tab=0)).pack(anchor="w")
            baris_paket.columnconfigure(kolom, weight=1, uniform="paket")

        self._seksi(konten, "Pesanan terakhir", "klik dua kali untuk membuka Pesanan Saya")
        self.tabel_terbaru = self._tabel_ringkas(
            konten, ("Paket", "Hewan", "Jadwal", "Status"), (320, 140, 170, 120), 4,
            lambda: PesanView(self.root, p, tab=1),
        )
        self._segarkan_customer()
        self._jadwalkan_segar(self._segarkan_customer)

    def _segarkan_customer(self):
        if not self.statistik:
            return
        uid = self.pengguna.get_id()
        aktif = self._hitung(
            "SELECT COUNT(*) FROM orders o JOIN owners ow ON ow.id = o.owner_id "
            "WHERE ow.user_id = ? AND o.status IN ('Menunggu', 'Dikonfirmasi', 'Diproses')", (uid,))
        balasan = self._hitung(
            "SELECT COUNT(*) FROM messages WHERE customer_id = ? "
            "AND pengirim_role = 'Admin' AND dibaca = 0", (uid,))
        self.statistik["aktif"].set(aktif)
        self.statistik["balasan"].set(balasan)
        self.badge["riwayat"].set_badge(aktif)
        self.badge["chat"].set_badge(balasan)
        rows = self._ambil(
            """SELECT o.nama_paket, p.nama AS hewan, o.tanggal, o.jam, o.status
               FROM orders o JOIN owners ow ON ow.id = o.owner_id JOIN pets p ON p.id = o.pet_id
               WHERE ow.user_id = ? ORDER BY o.id DESC LIMIT 4""", (uid,))
        kosongkan_tabel(self.tabel_terbaru)
        for r in rows:
            self.tabel_terbaru.insert("", "end", values=(
                r["nama_paket"], r["hewan"], "{} {}".format(r["tanggal"], r["jam"]), r["status"]))


if __name__ == "__main__":
    init_db()
    root = tk.Tk()
    AplikasiPetshop(root)
    root.mainloop()
