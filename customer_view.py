"""Tampilan customer: katalog paket + pemesanan, riwayat pesanan, dan data hewan."""

import sqlite3
import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import messagebox, ttk

from database import ambil_owner_id, get_connection, waktu_sekarang
from models.hewan import buat_model_hewan
from models.pesanan import Pesanan
from theme import buat_banner
from views.common import (buat_area_gulir, buat_jendela, buat_tabel, format_rupiah,
                          kosongkan_tabel)

JAM_BUKA = ("09:00", "10:00", "11:00", "13:00", "14:00", "15:00", "16:00")


def pecah_deskripsi(deskripsi):
    """Memisahkan ringkasan dan daftar layanan dari teks 'ringkasan. Layanan: a; b; c'."""
    if "Layanan:" not in deskripsi:
        return deskripsi, []
    ringkasan, _, daftar = deskripsi.partition("Layanan:")
    return ringkasan.strip(), [item.strip() for item in daftar.split(";") if item.strip()]


class PesanView:
    """Katalog Paket A/B/C, form pemesanan, dan riwayat pesanan milik customer."""

    def __init__(self, parent, pengguna, tab=0):
        self.pengguna = pengguna
        self.owner_id = ambil_owner_id(pengguna.get_id(), pengguna.get_nama())
        self.jendela = buat_jendela(
            parent, "Pesan Grooming", "1120x760", minsize=(760, 520)
        )
        buat_banner(self.jendela, "✂️ Grooming & Perawatan",
                    "Pilih paket, isi jadwal, lalu admin akan mengonfirmasi pesanan Anda")
        self.tabs = ttk.Notebook(self.jendela)
        self.tabs.pack(fill="both", expand=True, padx=14, pady=14)
        self.pet_map = {}
        self.layanan_map = {}
        self._buat_tab_pesan()
        self._buat_tab_riwayat()
        self._muat_pilihan()
        self._muat_riwayat()
        self.tabs.select(tab)

    # ---------- Tab: Paket & Pesan ----------
    def _buat_tab_pesan(self):
        tab = ttk.Frame(self.tabs)
        self.tabs.add(tab, text="Paket & Pesan")
        luar, isi = buat_area_gulir(tab)
        luar.pack(fill="both", expand=True)
        konten = ttk.Frame(isi, padding=12)
        konten.pack(fill="both", expand=True)
        self.frame_kartu = ttk.Frame(konten)
        self.frame_kartu.pack(fill="x")

        form = ttk.LabelFrame(konten, text="Form pemesanan", padding=12)
        form.pack(fill="x", pady=(14, 0))
        self.pet_combo = ttk.Combobox(form, state="readonly", width=30)
        self.paket_combo = ttk.Combobox(form, state="readonly", width=40)
        self.tanggal_var = tk.StringVar(value=(date.today() + timedelta(days=1)).isoformat())
        self.jam_combo = ttk.Combobox(form, state="readonly", values=JAM_BUKA, width=10)
        self.jam_combo.current(0)
        self.catatan_var = tk.StringVar()
        isian = (
            ("Hewan Anda", self.pet_combo, 0, 0), ("Paket", self.paket_combo, 0, 1),
            ("Tanggal (YYYY-MM-DD)", ttk.Entry(form, textvariable=self.tanggal_var, width=18), 0, 2),
            ("Jam", self.jam_combo, 0, 3),
        )
        for label, widget, baris, kolom in isian:
            ttk.Label(form, text=label).grid(row=baris, column=kolom, sticky="w", padx=6)
            widget.grid(row=baris + 1, column=kolom, sticky="ew", padx=6, pady=(2, 8))
        ttk.Label(form, text="Catatan untuk admin (opsional)").grid(
            row=2, column=0, columnspan=2, sticky="w", padx=6
        )
        ttk.Entry(form, textvariable=self.catatan_var).grid(
            row=3, column=0, columnspan=3, sticky="ew", padx=6, pady=(2, 4)
        )
        ttk.Button(form, text="Kirim Pesanan", command=self._kirim_pesanan).grid(
            row=3, column=3, sticky="ew", padx=6
        )
        ttk.Button(form, text="Muat Ulang", style="Sekunder.TButton",
                   command=self._muat_pilihan).grid(row=2, column=3, sticky="e", padx=6)
        for kolom in range(4):
            form.columnconfigure(kolom, weight=1)

    def _gambar_kartu(self, layanan):
        for anak in self.frame_kartu.winfo_children():
            anak.destroy()
        for indeks, row in enumerate(layanan):
            ringkasan, daftar = pecah_deskripsi(row["deskripsi"])
            kartu = ttk.Frame(self.frame_kartu, style="Kartu.TFrame", padding=14)
            kartu.grid(row=indeks // 3, column=indeks % 3, sticky="nsew", padx=6, pady=6)
            ttk.Label(kartu, text=row["nama"], style="KartuJudul.TLabel", wraplength=270,
                      justify="left").pack(anchor="w")
            ttk.Label(kartu, text=format_rupiah(row["harga"]), style="Harga.TLabel").pack(
                anchor="w", pady=(2, 6))
            ttk.Label(kartu, text=ringkasan, style="KartuRedup.TLabel", wraplength=270,
                      justify="left").pack(anchor="w")
            for item in daftar:
                ttk.Label(kartu, text="🐾 " + item, style="Kartu.TLabel", wraplength=270,
                          justify="left").pack(anchor="w", pady=(4, 0))
            ttk.Button(
                kartu, text="Pilih paket ini",
                command=lambda nama=row["nama"]: self._pilih_paket(nama),
            ).pack(anchor="w", pady=(12, 0))
        for kolom in range(3):
            self.frame_kartu.columnconfigure(kolom, weight=1, uniform="kartu")

    def _pilih_paket(self, nama):
        for label in self.layanan_map:
            if label.startswith(nama):
                self.paket_combo.set(label)
                return

    def _muat_pilihan(self):
        try:
            with get_connection() as koneksi:
                pets = koneksi.execute(
                    "SELECT * FROM pets WHERE owner_id = ? ORDER BY nama", (self.owner_id,)
                ).fetchall()
                layanan = koneksi.execute("SELECT * FROM services ORDER BY harga, nama").fetchall()
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal memuat data:\n{}".format(error))
            return
        self.pet_map = {"{} — {}".format(r["nama"], r["jenis"]): dict(r) for r in pets}
        self.pet_combo["values"] = list(self.pet_map)
        if self.pet_map and self.pet_combo.get() not in self.pet_map:
            self.pet_combo.current(0)
        self.layanan_map = {
            "{} — {}".format(r["nama"], format_rupiah(r["harga"])): dict(r) for r in layanan
        }
        self.paket_combo["values"] = list(self.layanan_map)
        if self.layanan_map and self.paket_combo.get() not in self.layanan_map:
            self.paket_combo.current(0)
        self._gambar_kartu(layanan)

    def _kirim_pesanan(self):
        pet = self.pet_map.get(self.pet_combo.get())
        layanan = self.layanan_map.get(self.paket_combo.get())
        if not pet:
            messagebox.showwarning(
                "Belum ada hewan",
                "Tambahkan data hewan Anda dulu lewat menu 'Hewan Saya', lalu klik Muat Ulang.",
            )
            return
        if not layanan:
            messagebox.showwarning("Validasi", "Pilih paket grooming terlebih dahulu.")
            return
        try:
            tanggal = datetime.strptime(self.tanggal_var.get().strip(), "%Y-%m-%d").date()
            if tanggal < date.today():
                raise ValueError
        except ValueError:
            messagebox.showwarning(
                "Tanggal tidak valid", "Gunakan format YYYY-MM-DD dan bukan tanggal yang sudah lewat."
            )
            return
        pesanan = Pesanan(
            self.owner_id, pet["id"], layanan["id"], layanan["nama"], layanan["harga"],
            tanggal.isoformat(), self.jam_combo.get(), self.catatan_var.get().strip(),
        )
        try:
            with get_connection() as koneksi:
                koneksi.execute(
                    """INSERT INTO orders (owner_id, pet_id, service_id, nama_paket, harga,
                                           tanggal, jam, catatan, status, dibuat)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (pesanan.get_owner_id(), pesanan.get_pet_id(), pesanan.get_service_id(),
                     pesanan.get_nama_paket(), pesanan.get_harga(), pesanan.get_tanggal(),
                     pesanan.get_jam(), pesanan.get_catatan(), pesanan.get_status(),
                     waktu_sekarang()),
                )
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal mengirim pesanan:\n{}".format(error))
            return
        messagebox.showinfo(
            "Pesanan terkirim",
            "Pesanan {} untuk {} sudah masuk ke admin.\nStatus: Menunggu konfirmasi.".format(
                pesanan.get_nama_paket(), pet["nama"]
            ),
        )
        self.catatan_var.set("")
        self._muat_riwayat()
        self.tabs.select(1)

    # ---------- Tab: Pesanan Saya ----------
    def _buat_tab_riwayat(self):
        tab = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(tab, text="Pesanan Saya")
        tombol = ttk.Frame(tab)
        tombol.pack(fill="x", pady=(0, 10))
        ttk.Button(tombol, text="Batalkan Pesanan", style="Bahaya.TButton",
                   command=self._batalkan).pack(side="left")
        ttk.Button(tombol, text="Muat Ulang", style="Sekunder.TButton",
                   command=self._muat_riwayat).pack(side="left", padx=8)
        ttk.Label(tombol, text="Pesanan hanya bisa dibatalkan selagi berstatus Menunggu.",
                  style="Redup.TLabel").pack(side="left", padx=8)
        wadah = ttk.Frame(tab)
        wadah.pack(fill="both", expand=True)
        self.tabel = buat_tabel(
            wadah, ("ID", "Dibuat", "Hewan", "Paket", "Harga", "Jadwal", "Status"),
            (45, 140, 110, 300, 100, 150, 110), tinggi=14,
        )

    def _muat_riwayat(self):
        try:
            with get_connection() as koneksi:
                rows = koneksi.execute(
                    """SELECT o.*, p.nama AS hewan FROM orders o
                       JOIN pets p ON p.id = o.pet_id
                       WHERE o.owner_id = ? ORDER BY o.id DESC""",
                    (self.owner_id,),
                ).fetchall()
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal memuat pesanan:\n{}".format(error))
            return
        kosongkan_tabel(self.tabel)
        for row in rows:
            self.tabel.insert(
                "", "end",
                values=(row["id"], row["dibuat"][:16], row["hewan"], row["nama_paket"],
                        format_rupiah(row["harga"]),
                        "{} {}".format(row["tanggal"], row["jam"]), row["status"]),
            )

    def _batalkan(self):
        pilihan = self.tabel.selection()
        if not pilihan:
            messagebox.showwarning("Pilih data", "Pilih pesanan yang akan dibatalkan.")
            return
        pesanan_id = self.tabel.item(pilihan[0], "values")[0]
        if not messagebox.askyesno("Konfirmasi", "Batalkan pesanan terpilih?"):
            return
        try:
            with get_connection() as koneksi:
                hasil = koneksi.execute(
                    "UPDATE orders SET status='Dibatalkan' "
                    "WHERE id=? AND owner_id=? AND status='Menunggu'",
                    (pesanan_id, self.owner_id),
                )
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal membatalkan pesanan:\n{}".format(error))
            return
        if hasil.rowcount != 1:
            messagebox.showwarning(
                "Tidak dapat dibatalkan",
                "Pesanan sudah diproses admin. Hubungi admin lewat Chat Konsultasi.",
            )
        self._muat_riwayat()


class HewanSayaView:
    """Customer mengelola data hewan peliharaannya sendiri."""

    def __init__(self, parent, pengguna):
        self.owner_id = ambil_owner_id(pengguna.get_id(), pengguna.get_nama())
        self.jendela = buat_jendela(parent, "Hewan Saya", "900x600")
        buat_banner(self.jendela, "🐶 Hewan Saya", "Data hewan peliharaan untuk keperluan pemesanan")
        isi = ttk.Frame(self.jendela, padding=14)
        isi.pack(fill="both", expand=True)

        form = ttk.LabelFrame(isi, text="Data hewan", padding=10)
        form.pack(fill="x", pady=(0, 10))
        self.vars = {k: tk.StringVar() for k in ("nama", "jenis", "ras", "umur", "berat")}
        spesifikasi = (("nama", "Nama"), ("jenis", "Jenis"), ("ras", "Ras"),
                       ("umur", "Umur (tahun)"), ("berat", "Berat (kg)"))
        for kolom, (kunci, label) in enumerate(spesifikasi):
            ttk.Label(form, text=label).grid(row=0, column=kolom, sticky="w", padx=4)
            if kunci == "jenis":
                widget = ttk.Combobox(form, textvariable=self.vars[kunci], state="readonly",
                                      values=("Kucing", "Anjing", "Kelinci"), width=14)
            else:
                widget = ttk.Entry(form, textvariable=self.vars[kunci], width=16)
            widget.grid(row=1, column=kolom, padx=4, pady=4)
        tombol = ttk.Frame(isi)
        tombol.pack(fill="x", pady=(0, 10))
        ttk.Button(tombol, text="Tambah", command=lambda: self._simpan(False)).pack(side="left", padx=3)
        ttk.Button(tombol, text="Ubah", command=lambda: self._simpan(True)).pack(side="left", padx=3)
        ttk.Button(tombol, text="Hapus", style="Bahaya.TButton", command=self._hapus).pack(side="left", padx=3)
        ttk.Button(tombol, text="Bersihkan", style="Sekunder.TButton",
                   command=self._bersihkan).pack(side="left", padx=3)
        wadah = ttk.Frame(isi)
        wadah.pack(fill="both", expand=True)
        self.tabel = buat_tabel(
            wadah, ("ID", "Nama", "Jenis", "Ras", "Umur", "Berat kg"), (50, 170, 110, 200, 80, 90)
        )
        self.tabel.bind("<<TreeviewSelect>>", self._pilih)
        self._muat()

    def _muat(self):
        try:
            with get_connection() as koneksi:
                rows = koneksi.execute(
                    "SELECT * FROM pets WHERE owner_id = ? ORDER BY nama", (self.owner_id,)
                ).fetchall()
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal memuat hewan:\n{}".format(error))
            return
        kosongkan_tabel(self.tabel)
        for row in rows:
            self.tabel.insert("", "end", values=(row["id"], row["nama"], row["jenis"],
                                                 row["ras"], row["umur"], row["berat_kg"]))

    def _nilai(self):
        nilai = {k: v.get().strip() for k, v in self.vars.items()}
        if not all(nilai.values()):
            messagebox.showwarning("Validasi", "Seluruh data hewan wajib diisi.")
            return None
        try:
            umur = int(nilai["umur"])
            berat = float(nilai["berat"].replace(",", "."))
            if umur < 0 or berat <= 0:
                raise ValueError
            return buat_model_hewan(nilai["nama"], nilai["jenis"], nilai["ras"], umur, berat)
        except ValueError:
            messagebox.showwarning("Validasi", "Umur harus >= 0 dan berat harus berupa angka > 0.")
            return None

    def _simpan(self, ubah):
        pilihan = self.tabel.selection()
        if ubah and not pilihan:
            messagebox.showwarning("Pilih data", "Pilih hewan yang akan diubah.")
            return
        hewan = self._nilai()
        if hewan is None:
            return
        nilai = (hewan.get_nama(), hewan.get_jenis(), hewan.get_ras(),
                 hewan.get_umur(), hewan.get_berat_kg())
        try:
            with get_connection() as koneksi:
                if ubah:
                    pet_id = self.tabel.item(pilihan[0], "values")[0]
                    koneksi.execute(
                        "UPDATE pets SET nama=?, jenis=?, ras=?, umur=?, berat_kg=? "
                        "WHERE id=? AND owner_id=?",
                        nilai + (pet_id, self.owner_id),
                    )
                else:
                    koneksi.execute(
                        "INSERT INTO pets (owner_id, nama, jenis, ras, umur, berat_kg) "
                        "VALUES (?, ?, ?, ?, ?, ?)",
                        (self.owner_id,) + nilai,
                    )
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal menyimpan hewan:\n{}".format(error))
            return
        self._bersihkan()
        self._muat()

    def _hapus(self):
        pilihan = self.tabel.selection()
        if not pilihan:
            messagebox.showwarning("Pilih data", "Pilih hewan yang akan dihapus.")
            return
        if not messagebox.askyesno("Konfirmasi", "Hapus hewan terpilih?"):
            return
        pet_id = self.tabel.item(pilihan[0], "values")[0]
        try:
            with get_connection() as koneksi:
                koneksi.execute("DELETE FROM pets WHERE id=? AND owner_id=?", (pet_id, self.owner_id))
        except sqlite3.IntegrityError:
            messagebox.showerror("Tidak dapat dihapus",
                                 "Hewan ini sudah memiliki pesanan atau riwayat penitipan.")
            return
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal menghapus hewan:\n{}".format(error))
            return
        self._bersihkan()
        self._muat()

    def _pilih(self, _event):
        pilihan = self.tabel.selection()
        if pilihan:
            nilai = self.tabel.item(pilihan[0], "values")
            for kunci, isi in zip(("nama", "jenis", "ras", "umur", "berat"), nilai[1:]):
                self.vars[kunci].set(isi)

    def _bersihkan(self):
        for variabel in self.vars.values():
            variabel.set("")
