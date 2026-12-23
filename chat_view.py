"""Chat konsultasi antara customer dan admin."""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from database import get_connection, waktu_sekarang
from models.pesan_chat import PesanChat
from theme import FONT, WARNA, buat_banner
from views.common import buat_jendela

SEGAR_MS = 3000


def buat_area_chat(parent):
    """Membuat area percakapan (hanya baca) beserta gaya gelembung pesan."""
    wadah = ttk.Frame(parent)
    teks = tk.Text(
        wadah, wrap="word", state="disabled", bg=WARNA["bg"], relief="flat",
        padx=12, pady=10, font=(FONT, 10), cursor="arrow", highlightthickness=1,
        highlightbackground=WARNA["garis"],
    )
    gulir = ttk.Scrollbar(wadah, orient="vertical", command=teks.yview)
    teks.configure(yscrollcommand=gulir.set)
    teks.pack(side="left", fill="both", expand=True)
    gulir.pack(side="right", fill="y")
    teks.tag_configure("saya", background=WARNA["pesan_saya"], justify="right",
                       lmargin1=140, lmargin2=140, rmargin=8, spacing1=2, spacing3=2)
    teks.tag_configure("lain", background=WARNA["pesan_lain"], justify="left",
                       lmargin1=8, lmargin2=8, rmargin=140, spacing1=2, spacing3=2)
    teks.tag_configure("meta_saya", foreground=WARNA["redup"], justify="right",
                       font=(FONT, 8), rmargin=8, lmargin1=140, lmargin2=140)
    teks.tag_configure("meta_lain", foreground=WARNA["redup"], justify="left",
                       font=(FONT, 8), lmargin1=8, lmargin2=8)
    teks.tag_configure("kosong", foreground=WARNA["redup"], justify="center",
                       font=(FONT, 10, "italic"), spacing1=30)
    return wadah, teks


def tampilkan_pesan(teks, rows, peran_saya, nama_lawan, pesan_kosong):
    """Menggambar ulang percakapan lalu menggulir ke pesan terbaru."""
    teks.configure(state="normal")
    teks.delete("1.0", "end")
    if not rows:
        teks.insert("end", pesan_kosong, "kosong")
    for row in rows:
        saya = row["pengirim_role"] == peran_saya
        pengirim = "Anda" if saya else nama_lawan
        teks.insert("end", "{} • {}\n".format(pengirim, row["waktu"][5:16]),
                    "meta_saya" if saya else "meta_lain")
        teks.insert("end", " {} \n".format(row["isi"]), "saya" if saya else "lain")
    teks.configure(state="disabled")
    teks.see("end")


def buat_kotak_kirim(parent, saat_kirim):
    """Entry + tombol Kirim. Mengembalikan (frame, StringVar)."""
    bingkai = ttk.Frame(parent)
    variabel = tk.StringVar()
    entry = ttk.Entry(bingkai, textvariable=variabel)
    entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
    ttk.Button(bingkai, text="Kirim ➤", command=saat_kirim).pack(side="right")
    entry.bind("<Return>", lambda _e: saat_kirim())
    entry.focus_set()
    return bingkai, variabel


class ChatCustomerView:
    """Customer berkonsultasi langsung dengan admin."""

    def __init__(self, parent, pengguna):
        self.pengguna = pengguna
        self.id_terakhir = None
        self.jendela = buat_jendela(parent, "Chat Konsultasi", "720x640", minsize=(560, 480))
        buat_banner(self.jendela, "💬 Chat dengan Admin",
                    "Tanya seputar perawatan, paket, atau kondisi hewan Anda")
        isi = ttk.Frame(self.jendela, padding=14)
        isi.pack(fill="both", expand=True)
        area, self.teks = buat_area_chat(isi)
        area.pack(fill="both", expand=True)
        kotak, self.pesan_var = buat_kotak_kirim(isi, self._kirim)
        kotak.pack(fill="x", pady=(10, 0))
        self._muat()
        self._jadwalkan()

    def _jadwalkan(self):
        if self.jendela.winfo_exists():
            self.jendela.after(SEGAR_MS, self._segarkan)

    def _segarkan(self):
        if not self.jendela.winfo_exists():
            return
        self._muat()
        self._jadwalkan()

    def _muat(self):
        try:
            with get_connection() as koneksi:
                koneksi.execute(
                    "UPDATE messages SET dibaca = 1 "
                    "WHERE customer_id = ? AND pengirim_role = 'Admin' AND dibaca = 0",
                    (self.pengguna.get_id(),),
                )
                rows = koneksi.execute(
                    "SELECT * FROM messages WHERE customer_id = ? ORDER BY id",
                    (self.pengguna.get_id(),),
                ).fetchall()
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal memuat chat:\n{}".format(error))
            return
        terakhir = rows[-1]["id"] if rows else 0
        if terakhir == self.id_terakhir:
            return
        self.id_terakhir = terakhir
        tampilkan_pesan(self.teks, rows, "Customer", "Admin",
                        "Belum ada pesan. Tulis pertanyaan Anda di bawah, admin akan membalas.")

    def _kirim(self):
        try:
            pesan = PesanChat(self.pengguna.get_id(), "Customer", self.pengguna.get_id(),
                              self.pesan_var.get())
        except ValueError as error:
            if self.pesan_var.get().strip():
                messagebox.showwarning("Validasi", str(error))
            return
        try:
            with get_connection() as koneksi:
                koneksi.execute(
                    "INSERT INTO messages (customer_id, pengirim_role, pengirim_id, isi, waktu) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (pesan.get_customer_id(), pesan.get_pengirim_role(), pesan.get_pengirim_id(),
                     pesan.get_isi(), waktu_sekarang()),
                )
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal mengirim pesan:\n{}".format(error))
            return
        self.pesan_var.set("")
        self._muat()


class ChatAdminView:
    """Admin/pegawai membalas konsultasi dari banyak customer."""

    def __init__(self, parent, pengguna):
        self.pengguna = pengguna
        self.customer_id = None
        self.nama_customer = ""
        self.id_terakhir = None
        self.tanda_daftar = None
        self.jendela = buat_jendela(parent, "Chat Konsultasi Customer", "1000x660", minsize=(800, 520))
        buat_banner(self.jendela, "💬 Konsultasi Customer", "Balas pertanyaan customer — diperbarui otomatis")
        isi = ttk.Frame(self.jendela, padding=14)
        isi.pack(fill="both", expand=True)

        kiri = ttk.Frame(isi)
        kiri.pack(side="left", fill="y", padx=(0, 12))
        ttk.Label(kiri, text="Customer", font=(FONT, 11, "bold")).pack(anchor="w", pady=(0, 6))
        self.daftar = ttk.Treeview(kiri, columns=("nama", "baru"), show="headings", height=18)
        self.daftar.heading("nama", text="Nama")
        self.daftar.heading("baru", text="Baru")
        self.daftar.column("nama", width=210, anchor="w")
        self.daftar.column("baru", width=60, anchor="center")
        self.daftar.pack(fill="y", expand=True)
        self.daftar.bind("<<TreeviewSelect>>", self._pilih_customer)

        kanan = ttk.Frame(isi)
        kanan.pack(side="left", fill="both", expand=True)
        self.judul_var = tk.StringVar(value="Pilih customer di sebelah kiri.")
        ttk.Label(kanan, textvariable=self.judul_var, font=(FONT, 11, "bold")).pack(anchor="w", pady=(0, 6))
        area, self.teks = buat_area_chat(kanan)
        area.pack(fill="both", expand=True)
        kotak, self.pesan_var = buat_kotak_kirim(kanan, self._kirim)
        kotak.pack(fill="x", pady=(10, 0))

        self._muat_daftar()
        self._jadwalkan()

    def _jadwalkan(self):
        if self.jendela.winfo_exists():
            self.jendela.after(SEGAR_MS, self._segarkan)

    def _segarkan(self):
        if not self.jendela.winfo_exists():
            return
        self._muat_daftar()
        self._muat_percakapan()
        self._jadwalkan()

    def _muat_daftar(self):
        try:
            with get_connection() as koneksi:
                rows = koneksi.execute(
                    """SELECT u.id, u.nama, u.username,
                              (SELECT COUNT(*) FROM messages m WHERE m.customer_id = u.id
                                 AND m.pengirim_role = 'Customer' AND m.dibaca = 0) AS baru,
                              (SELECT MAX(m.id) FROM messages m WHERE m.customer_id = u.id) AS terakhir
                       FROM users u WHERE u.role = 'Customer'
                       ORDER BY (terakhir IS NULL), terakhir DESC, u.nama"""
                ).fetchall()
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal memuat daftar customer:\n{}".format(error))
            return
        tanda = tuple((r["id"], r["baru"], r["terakhir"]) for r in rows)
        if tanda == self.tanda_daftar:
            return
        self.tanda_daftar = tanda
        for item in self.daftar.get_children():
            self.daftar.delete(item)
        for r in rows:
            self.daftar.insert(
                "", "end", iid=str(r["id"]),
                values=("{} (@{})".format(r["nama"], r["username"]), r["baru"] or ""),
            )
        if self.customer_id is not None and self.daftar.exists(str(self.customer_id)):
            self.daftar.selection_set(str(self.customer_id))

    def _pilih_customer(self, _event):
        pilihan = self.daftar.selection()
        if not pilihan:
            return
        baru_id = int(pilihan[0])
        if baru_id != self.customer_id:
            self.customer_id = baru_id
            self.id_terakhir = None
            self.nama_customer = self.daftar.item(pilihan[0], "values")[0]
            self.judul_var.set("Percakapan dengan {}".format(self.nama_customer))
        self._muat_percakapan()

    def _muat_percakapan(self):
        if self.customer_id is None:
            return
        try:
            with get_connection() as koneksi:
                koneksi.execute(
                    "UPDATE messages SET dibaca = 1 "
                    "WHERE customer_id = ? AND pengirim_role = 'Customer' AND dibaca = 0",
                    (self.customer_id,),
                )
                rows = koneksi.execute(
                    "SELECT * FROM messages WHERE customer_id = ? ORDER BY id", (self.customer_id,)
                ).fetchall()
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal memuat chat:\n{}".format(error))
            return
        terakhir = rows[-1]["id"] if rows else 0
        if terakhir == self.id_terakhir:
            return
        self.id_terakhir = terakhir
        tampilkan_pesan(self.teks, rows, "Admin", self.nama_customer.split(" (@")[0],
                        "Belum ada pesan dari customer ini.")

    def _kirim(self):
        if self.customer_id is None:
            messagebox.showwarning("Pilih customer", "Pilih customer yang akan dibalas.")
            return
        try:
            pesan = PesanChat(self.customer_id, "Admin", self.pengguna.get_id(), self.pesan_var.get())
        except ValueError as error:
            if self.pesan_var.get().strip():
                messagebox.showwarning("Validasi", str(error))
            return
        try:
            with get_connection() as koneksi:
                koneksi.execute(
                    "INSERT INTO messages (customer_id, pengirim_role, pengirim_id, isi, waktu) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (pesan.get_customer_id(), pesan.get_pengirim_role(), pesan.get_pengirim_id(),
                     pesan.get_isi(), waktu_sekarang()),
                )
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal mengirim balasan:\n{}".format(error))
            return
        self.pesan_var.set("")
        self.id_terakhir = None
        self._muat_percakapan()
        self._muat_daftar()
