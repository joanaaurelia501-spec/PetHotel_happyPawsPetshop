"""Komponen dashboard: kartu menu (dengan hover + badge) dan kartu statistik."""

import tkinter as tk

from theme import FONT, WARNA

HOVER = "#FFF1E0"
BIRU = "#4C8BF5"
UNGU = "#8E6BBF"
HIJAU = "#2E9E5B"


class KartuMenu(tk.Frame):
    """Kartu menu yang bisa diklik: ikon, judul, keterangan, dan badge angka opsional."""

    def __init__(self, parent, ikon, judul, keterangan, perintah, warna=None):
        warna = warna or WARNA["utama"]
        super().__init__(parent, bg=WARNA["kartu"], highlightthickness=1,
                         highlightbackground=WARNA["garis"], cursor="hand2")
        self._perintah = perintah
        self._aksen = tk.Frame(self, bg=warna, width=6)
        self._aksen.pack(side="left", fill="y")
        self._ikon = tk.Label(self, text=ikon, font=(FONT, 24), bg=WARNA["kartu"], fg=warna, width=3)
        self._ikon.pack(side="left", padx=(8, 2), pady=12)
        self._teks = tk.Frame(self, bg=WARNA["kartu"])
        self._teks.pack(side="left", fill="both", expand=True, pady=10)
        self._judul = tk.Label(self._teks, text=judul, font=(FONT, 12, "bold"), anchor="w",
                               bg=WARNA["kartu"], fg=WARNA["cokelat"])
        self._judul.pack(fill="x")
        self._ket = tk.Label(self._teks, text=keterangan, font=(FONT, 9), anchor="w", justify="left",
                             wraplength=220, bg=WARNA["kartu"], fg=WARNA["redup"])
        self._ket.pack(fill="x")
        self._badge = tk.Label(self, text="", font=(FONT, 10, "bold"), bg=WARNA["bahaya"],
                               fg="#FFFFFF", padx=9, pady=2)
        self._dasar = [self, self._ikon, self._teks, self._judul, self._ket]
        for widget in self._dasar + [self._aksen, self._badge]:
            widget.bind("<Enter>", lambda _e: self._hover(True))
            widget.bind("<Leave>", lambda _e: self._hover(False))
            widget.bind("<Button-1>", lambda _e: self._perintah())

    def _hover(self, aktif):
        warna = HOVER if aktif else WARNA["kartu"]
        for widget in self._dasar:
            widget.configure(bg=warna)

    def set_badge(self, jumlah):
        if jumlah:
            self._badge.configure(text=str(jumlah))
            self._badge.pack(side="right", padx=14)
        else:
            self._badge.pack_forget()


class KartuStat(tk.Frame):
    """Kartu ringkasan angka dengan aksen warna di bagian atas."""

    def __init__(self, parent, ikon, label, warna):
        super().__init__(parent, bg=WARNA["kartu"], highlightthickness=1,
                         highlightbackground=WARNA["garis"])
        tk.Frame(self, bg=warna, height=4).pack(fill="x")
        baris = tk.Frame(self, bg=WARNA["kartu"])
        baris.pack(fill="x", padx=16, pady=(10, 0))
        self._angka = tk.Label(baris, text="0", font=(FONT, 26, "bold"),
                               bg=WARNA["kartu"], fg=warna)
        self._angka.pack(side="left")
        tk.Label(baris, text=ikon, font=(FONT, 22), bg=WARNA["kartu"], fg=warna).pack(side="right")
        tk.Label(self, text=label, font=(FONT, 9), anchor="w", bg=WARNA["kartu"],
                 fg=WARNA["redup"]).pack(fill="x", padx=16, pady=(0, 12))

    def set(self, nilai):
        self._angka.configure(text=str(nilai))
