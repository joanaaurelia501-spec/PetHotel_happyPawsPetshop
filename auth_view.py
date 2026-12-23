"""Halaman pertama aplikasi: login memakai username dan pendaftaran customer."""

import re
import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from database import get_connection
from models.user import User
from security import hash_password, verifikasi_password
from theme import NAMA_TOKO, TAGLINE, WARNA, buat_banner


class LoginFrame(ttk.Frame):
    """Layar login dengan tab Masuk dan Daftar (khusus customer)."""

    def __init__(self, parent, saat_login):
        super().__init__(parent)
        self.saat_login = saat_login
        buat_banner(self, "🐾 {}".format(NAMA_TOKO), TAGLINE)

        tengah = ttk.Frame(self)
        tengah.pack(fill="both", expand=True)
        kartu = ttk.Frame(tengah, style="Kartu.TFrame", padding=24)
        kartu.place(relx=0.5, rely=0.46, anchor="center")

        ttk.Label(kartu, text="Selamat datang!", style="KartuJudul.TLabel",
                  font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(
            kartu,
            text="Masuk untuk memesan grooming atau berkonsultasi dengan admin.",
            style="KartuRedup.TLabel",
        ).pack(anchor="w", pady=(2, 12))

        tabs = ttk.Notebook(kartu)
        tabs.pack(fill="both", expand=True)
        self.tab_masuk = ttk.Frame(tabs, padding=16)
        self.tab_daftar = ttk.Frame(tabs, padding=16)
        tabs.add(self.tab_masuk, text="Masuk")
        tabs.add(self.tab_daftar, text="Daftar Customer")
        self.tabs = tabs
        self._buat_masuk()
        self._buat_daftar()

        ttk.Label(
            tengah,
            text="Akun contoh  •  Admin: admin / admin123   •   Customer: ayu / ayu123",
            style="Redup.TLabel",
        ).place(relx=0.5, rely=0.96, anchor="center")

    # ---------- Masuk ----------
    def _buat_masuk(self):
        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()
        f = self.tab_masuk
        ttk.Label(f, text="Username").grid(row=0, column=0, sticky="w")
        entry_user = ttk.Entry(f, textvariable=self.username_var, width=36)
        entry_user.grid(row=1, column=0, pady=(2, 10), sticky="ew")
        ttk.Label(f, text="Password").grid(row=2, column=0, sticky="w")
        entry_pass = ttk.Entry(f, textvariable=self.password_var, show="•", width=36)
        entry_pass.grid(row=3, column=0, pady=(2, 14), sticky="ew")
        ttk.Button(f, text="Masuk", command=self._masuk).grid(row=4, column=0, sticky="ew")
        entry_user.bind("<Return>", lambda _e: entry_pass.focus_set())
        entry_pass.bind("<Return>", lambda _e: self._masuk())
        entry_user.focus_set()

    def _masuk(self):
        username = self.username_var.get().strip()
        password = self.password_var.get()
        if not username or not password:
            messagebox.showwarning("Validasi", "Username dan password wajib diisi.")
            return
        try:
            with get_connection() as koneksi:
                row = koneksi.execute(
                    "SELECT * FROM users WHERE username = ? COLLATE NOCASE", (username,)
                ).fetchone()
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal memeriksa login:\n{}".format(error))
            return
        if row is None or not verifikasi_password(password, row["password"]):
            messagebox.showerror("Login gagal", "Username atau password tidak sesuai.")
            return
        self.password_var.set("")
        self.saat_login(User(row["nama"], row["username"], "", row["role"], row["id"]))

    # ---------- Daftar ----------
    def _buat_daftar(self):
        f = self.tab_daftar
        self.daftar_vars = {k: tk.StringVar() for k in
                            ("nama", "username", "telepon", "alamat", "password", "ulang")}
        spesifikasi = (
            ("nama", "Nama lengkap", ""), ("username", "Username", ""),
            ("telepon", "No. telepon / WhatsApp", ""), ("alamat", "Alamat (opsional)", ""),
            ("password", "Password (min. 6 karakter)", "•"),
            ("ulang", "Ulangi password", "•"),
        )
        for indeks, (kunci, label, tutup) in enumerate(spesifikasi):
            baris, kolom = divmod(indeks, 2)
            ttk.Label(f, text=label).grid(row=baris * 2, column=kolom, sticky="w", padx=(0, 10))
            ttk.Entry(f, textvariable=self.daftar_vars[kunci], show=tutup, width=26).grid(
                row=baris * 2 + 1, column=kolom, sticky="ew", padx=(0, 10), pady=(2, 10)
            )
        ttk.Button(f, text="Buat Akun", command=self._daftar).grid(
            row=6, column=0, columnspan=2, sticky="ew", pady=(4, 0)
        )

    def _daftar(self):
        data = {k: v.get().strip() for k, v in self.daftar_vars.items()}
        password = self.daftar_vars["password"].get()
        ulang = self.daftar_vars["ulang"].get()
        telepon = re.sub(r"[\s-]", "", data["telepon"])
        if not data["nama"] or not data["username"] or not data["telepon"] or not password:
            messagebox.showwarning("Validasi", "Nama, username, telepon, dan password wajib diisi.")
            return
        if not re.fullmatch(r"[A-Za-z0-9_.]{3,20}", data["username"]):
            messagebox.showwarning(
                "Username tidak valid",
                "Username 3-20 karakter: huruf, angka, titik, atau underscore (tanpa spasi).",
            )
            return
        if not re.fullmatch(r"\+?\d{8,15}", telepon):
            messagebox.showwarning("Telepon tidak valid", "Masukkan nomor telepon 8-15 digit.")
            return
        if len(password) < 6:
            messagebox.showwarning("Password lemah", "Password minimal 6 karakter.")
            return
        if password != ulang:
            messagebox.showwarning("Password tidak sama", "Konfirmasi password tidak cocok.")
            return
        try:
            with get_connection() as koneksi:
                if koneksi.execute(
                    "SELECT 1 FROM users WHERE username = ? COLLATE NOCASE", (data["username"],)
                ).fetchone():
                    messagebox.showerror("Data duplikat", "Username sudah digunakan.")
                    return
                hasil = koneksi.execute(
                    "INSERT INTO users (nama, username, password, role) VALUES (?, ?, ?, 'Customer')",
                    (data["nama"], data["username"], hash_password(password)),
                )
                koneksi.execute(
                    "INSERT INTO owners (nama, telepon, alamat, user_id) VALUES (?, ?, ?, ?)",
                    (data["nama"], telepon, data["alamat"], hasil.lastrowid),
                )
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal membuat akun:\n{}".format(error))
            return
        messagebox.showinfo("Berhasil", "Akun dibuat. Silakan masuk dengan username Anda.")
        self.username_var.set(data["username"])
        self.password_var.set("")
        for variabel in self.daftar_vars.values():
            variabel.set("")
        self.tabs.select(self.tab_masuk)
