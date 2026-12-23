"""Tema tampilan petshop (warna, font, dan gaya ttk) untuk seluruh aplikasi."""

import tkinter as tk
from tkinter import ttk

NAMA_TOKO = "Happy Paws Petshop"
TAGLINE = "Pet Hotel & Grooming"

FONT = "Segoe UI"

WARNA = {
    "bg": "#FFF7EC",          # krem hangat
    "kartu": "#FFFFFF",
    "utama": "#F28C28",       # oranye
    "utama_gelap": "#D9731A",
    "cokelat": "#4A2C17",
    "teks": "#4A2C17",
    "redup": "#8A7060",
    "aksen": "#2BA39B",       # teal
    "garis": "#EBD9C4",
    "bahaya": "#C8483C",
    "pesan_saya": "#FFE2BD",
    "pesan_lain": "#FFFFFF",
}


def terapkan_tema(root):
    """Mengatur gaya ttk bertema petshop pada seluruh aplikasi."""
    w = WARNA
    root.configure(bg=w["bg"])
    s = ttk.Style(root)
    s.theme_use("clam")

    s.configure(".", background=w["bg"], foreground=w["teks"], font=(FONT, 10),
                bordercolor=w["garis"], lightcolor=w["bg"], darkcolor=w["bg"],
                troughcolor=w["garis"], focuscolor=w["utama"])
    s.configure("TFrame", background=w["bg"])
    s.configure("Kartu.TFrame", background=w["kartu"], relief="solid",
                borderwidth=1, bordercolor=w["garis"])
    s.configure("TLabel", background=w["bg"], foreground=w["teks"])
    s.configure("Kartu.TLabel", background=w["kartu"])
    s.configure("KartuJudul.TLabel", background=w["kartu"], font=(FONT, 13, "bold"),
                foreground=w["cokelat"])
    s.configure("Harga.TLabel", background=w["kartu"], font=(FONT, 17, "bold"),
                foreground=w["utama_gelap"])
    s.configure("Angka.TLabel", background=w["kartu"], font=(FONT, 24, "bold"),
                foreground=w["utama_gelap"])
    s.configure("Redup.TLabel", foreground=w["redup"])
    s.configure("KartuRedup.TLabel", background=w["kartu"], foreground=w["redup"])
    s.configure("Judul.TLabel", font=(FONT, 20, "bold"), foreground=w["cokelat"])

    s.configure("Banner.TFrame", background=w["utama"])
    s.configure("Banner.TLabel", background=w["utama"], foreground="#FFFFFF",
                font=(FONT, 20, "bold"))
    s.configure("BannerSub.TLabel", background=w["utama"], foreground="#FFF0DC",
                font=(FONT, 10))

    s.configure("TLabelframe", background=w["bg"], bordercolor=w["garis"], relief="solid")
    s.configure("TLabelframe.Label", background=w["bg"], foreground=w["cokelat"],
                font=(FONT, 10, "bold"))

    s.configure("TButton", background=w["utama"], foreground="#FFFFFF",
                bordercolor=w["utama"], padding=(12, 7), font=(FONT, 10, "bold"))
    s.map("TButton",
          background=[("disabled", w["garis"]), ("pressed", w["utama_gelap"]),
                      ("active", w["utama_gelap"])],
          foreground=[("disabled", w["redup"])])
    s.configure("Sekunder.TButton", background=w["garis"], foreground=w["cokelat"],
                bordercolor=w["garis"])
    s.map("Sekunder.TButton", background=[("active", "#F3E3CD")])
    s.configure("Bahaya.TButton", background=w["bahaya"], bordercolor=w["bahaya"])
    s.map("Bahaya.TButton", background=[("active", "#A93A30")])
    s.configure("Banner.TButton", background="#FFFFFF", foreground=w["utama_gelap"],
                bordercolor="#FFFFFF")
    s.map("Banner.TButton", background=[("active", "#FFEBD2")])
    s.configure("Menu.TButton", background=w["kartu"], foreground=w["cokelat"],
                bordercolor=w["garis"], padding=(14, 16), font=(FONT, 11, "bold"),
                justify="center")
    s.map("Menu.TButton", background=[("active", "#FFEBD2"), ("pressed", "#FFE2BD")])

    s.configure("TEntry", fieldbackground="#FFFFFF", bordercolor=w["garis"], padding=5)
    s.configure("TCombobox", fieldbackground="#FFFFFF", bordercolor=w["garis"],
                arrowcolor=w["cokelat"], padding=5)
    s.map("TCombobox", fieldbackground=[("readonly", "#FFFFFF")],
          selectbackground=[("readonly", "#FFFFFF")],
          selectforeground=[("readonly", w["teks"])])

    s.configure("TNotebook", background=w["bg"], bordercolor=w["garis"])
    s.configure("TNotebook.Tab", background=w["garis"], foreground=w["cokelat"],
                padding=(16, 8), font=(FONT, 10, "bold"))
    s.map("TNotebook.Tab",
          background=[("selected", w["utama"])],
          foreground=[("selected", "#FFFFFF")])

    s.configure("Treeview", background="#FFFFFF", fieldbackground="#FFFFFF",
                foreground=w["teks"], rowheight=28, bordercolor=w["garis"])
    s.map("Treeview", background=[("selected", w["utama"])],
          foreground=[("selected", "#FFFFFF")])
    s.configure("Treeview.Heading", background=w["cokelat"], foreground="#FFF7EC",
                font=(FONT, 10, "bold"), padding=6, relief="flat")
    s.map("Treeview.Heading", background=[("active", "#6B4226")])


def buat_banner(parent, judul, subjudul="", aksi=None):
    """Banner oranye di bagian atas. aksi: daftar (teks, perintah) untuk tombol kanan."""
    banner = ttk.Frame(parent, style="Banner.TFrame", padding=(22, 14))
    banner.pack(fill="x")
    kiri = ttk.Frame(banner, style="Banner.TFrame")
    kiri.pack(side="left")
    ttk.Label(kiri, text=judul, style="Banner.TLabel").pack(anchor="w")
    if subjudul:
        ttk.Label(kiri, text=subjudul, style="BannerSub.TLabel").pack(anchor="w")
    for teks, perintah in reversed(aksi or []):
        ttk.Button(banner, text=teks, command=perintah, style="Banner.TButton").pack(
            side="right", padx=(8, 0)
        )
    return banner


def atur_jendela(jendela, lebar, tinggi, minsize=(640, 480)):
    """Mengatur ukuran jendela agar tidak melebihi layar, lalu memusatkannya."""
    layar_l = jendela.winfo_screenwidth()
    layar_t = jendela.winfo_screenheight()
    lebar = min(lebar, int(layar_l * 0.94))
    tinggi = min(tinggi, int(layar_t * 0.86))
    x = max(0, (layar_l - lebar) // 2)
    y = max(0, (layar_t - tinggi) // 2 - 20)
    jendela.geometry("{}x{}+{}+{}".format(lebar, tinggi, x, y))
    jendela.minsize(min(minsize[0], lebar), min(minsize[1], tinggi))
