"""Tampilan admin/pegawai: pesanan grooming yang masuk dari customer."""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from database import get_connection
from theme import buat_banner
from views.common import buat_jendela, buat_tabel, format_rupiah, kosongkan_tabel

URUTAN_STATUS = "CASE o.status WHEN 'Menunggu' THEN 0 WHEN 'Dikonfirmasi' THEN 1 " \
                "WHEN 'Diproses' THEN 2 WHEN 'Selesai' THEN 3 ELSE 4 END"
SEGAR_MS = 5000


class PesananAdminView:
    def __init__(self, parent):
        self.jendela = buat_jendela(parent, "Pesanan Masuk", "1180x700", minsize=(980, 560))
        buat_banner(self.jendela, "📥 Pesanan Masuk", "Pesanan grooming dari customer — diperbarui otomatis")
        isi = ttk.Frame(self.jendela, padding=14)
        isi.pack(fill="both", expand=True)
        self.data = {}

        atas = ttk.Frame(isi)
        atas.pack(fill="x", pady=(0, 10))
        ttk.Label(atas, text="Tampilkan status:").pack(side="left")
        self.filter_var = tk.StringVar(value="Semua")
        filter_combo = ttk.Combobox(
            atas, textvariable=self.filter_var, state="readonly", width=16,
            values=("Semua", "Menunggu", "Dikonfirmasi", "Diproses", "Selesai", "Dibatalkan"),
        )
        filter_combo.pack(side="left", padx=8)
        filter_combo.bind("<<ComboboxSelected>>", lambda _e: self._muat())
        ttk.Button(atas, text="Muat Ulang", style="Sekunder.TButton",
                   command=self._muat).pack(side="left")

        wadah = ttk.Frame(isi)
        wadah.pack(fill="both", expand=True)
        self.tabel = buat_tabel(
            wadah,
            ("ID", "Masuk", "Customer", "Telepon", "Hewan", "Paket", "Harga", "Jadwal", "Status"),
            (45, 125, 130, 110, 100, 230, 90, 130, 100), tinggi=12,
        )
        self.tabel.bind("<<TreeviewSelect>>", self._tampilkan_detail)

        self.detail_var = tk.StringVar(value="Pilih pesanan untuk melihat detail.")
        detail = ttk.LabelFrame(isi, text="Detail pesanan", padding=10)
        detail.pack(fill="x", pady=(10, 0))
        ttk.Label(detail, textvariable=self.detail_var, wraplength=1050, justify="left").pack(anchor="w")

        aksi = ttk.Frame(isi)
        aksi.pack(fill="x", pady=(10, 0))
        for teks, status, gaya in (
            ("✔ Konfirmasi", "Dikonfirmasi", "TButton"),
            ("✂ Mulai Proses", "Diproses", "TButton"),
            ("🏁 Tandai Selesai", "Selesai", "TButton"),
            ("✖ Batalkan", "Dibatalkan", "Bahaya.TButton"),
        ):
            ttk.Button(aksi, text=teks, style=gaya,
                       command=lambda s=status: self._ubah_status(s)).pack(side="left", padx=(0, 8))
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
        terpilih = self.tabel.selection()
        id_terpilih = terpilih[0] if terpilih else None
        status = self.filter_var.get()
        try:
            with get_connection() as koneksi:
                rows = koneksi.execute(
                    """SELECT o.*, ow.nama AS customer, ow.telepon, ow.alamat,
                              p.nama AS hewan, p.jenis, p.ras, p.berat_kg
                       FROM orders o
                       JOIN owners ow ON ow.id = o.owner_id
                       JOIN pets p ON p.id = o.pet_id
                       WHERE (? = 'Semua' OR o.status = ?)
                       ORDER BY {}, o.tanggal, o.jam, o.id""".format(URUTAN_STATUS),
                    (status, status),
                ).fetchall()
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal memuat pesanan:\n{}".format(error))
            return
        kosongkan_tabel(self.tabel)
        self.data = {}
        for row in rows:
            iid = str(row["id"])
            self.data[iid] = dict(row)
            self.tabel.insert(
                "", "end", iid=iid,
                values=(row["id"], row["dibuat"][:16], row["customer"], row["telepon"],
                        "{} ({})".format(row["hewan"], row["jenis"]), row["nama_paket"],
                        format_rupiah(row["harga"]),
                        "{} {}".format(row["tanggal"], row["jam"]), row["status"]),
            )
        if id_terpilih in self.data:
            self.tabel.selection_set(id_terpilih)

    def _tampilkan_detail(self, _event):
        pilihan = self.tabel.selection()
        row = self.data.get(pilihan[0]) if pilihan else None
        if not row:
            return
        self.detail_var.set(
            "Customer: {}  |  Telepon: {}  |  Alamat: {}\n"
            "Hewan: {} ({}, {}, {} kg)  |  Paket: {}  |  Jadwal: {} {}\n"
            "Catatan customer: {}".format(
                row["customer"], row["telepon"], row["alamat"] or "-",
                row["hewan"], row["jenis"], row["ras"], row["berat_kg"],
                row["nama_paket"], row["tanggal"], row["jam"], row["catatan"] or "-",
            )
        )

    def _ubah_status(self, status):
        pilihan = self.tabel.selection()
        if not pilihan:
            messagebox.showwarning("Pilih data", "Pilih pesanan yang akan diubah.")
            return
        row = self.data[pilihan[0]]
        if row["status"] in ("Selesai", "Dibatalkan"):
            messagebox.showwarning("Tidak dapat diubah",
                                   "Pesanan berstatus {} tidak dapat diubah lagi.".format(row["status"]))
            return
        if status == "Dibatalkan" and not messagebox.askyesno(
            "Konfirmasi", "Batalkan pesanan {} milik {}?".format(row["nama_paket"], row["customer"])
        ):
            return
        try:
            with get_connection() as koneksi:
                koneksi.execute(
                    "UPDATE orders SET status = ? WHERE id = ? AND status NOT IN ('Selesai', 'Dibatalkan')",
                    (status, row["id"]),
                )
        except sqlite3.Error as error:
            messagebox.showerror("Database", "Gagal mengubah status:\n{}".format(error))
            return
        self._muat()
