"""Komponen kecil yang dipakai bersama oleh tampilan aplikasi."""

import tkinter as tk
from tkinter import ttk

from theme import WARNA, atur_jendela


def buat_jendela(parent, judul, ukuran="900x600", minsize=(720, 480)):
    jendela = tk.Toplevel(parent)
    jendela.title(judul)
    lebar, tinggi = (int(n) for n in ukuran.split("x"))
    atur_jendela(jendela, lebar, tinggi, minsize)
    jendela.configure(bg=WARNA["bg"])
    jendela.transient(parent)
    return jendela


def buat_tabel(parent, kolom, lebar=None, tinggi=10):
    tabel = ttk.Treeview(parent, columns=kolom, show="headings", height=tinggi)
    for indeks, nama in enumerate(kolom):
        tabel.heading(nama, text=nama)
        tabel.column(
            nama,
            width=(lebar[indeks] if lebar else 130),
            anchor="w",
        )
    gulir = ttk.Scrollbar(parent, orient="vertical", command=tabel.yview)
    tabel.configure(yscrollcommand=gulir.set)
    tabel.pack(side="left", fill="both", expand=True)
    gulir.pack(side="right", fill="y")
    return tabel


def format_rupiah(jumlah):
    return "Rp {:,}".format(int(jumlah or 0)).replace(",", ".")


def kosongkan_tabel(tabel):
    for item in tabel.get_children():
        tabel.delete(item)


def buat_area_gulir(parent):
    """Area yang bisa digulir (scrollbar + mouse wheel). Mengembalikan (luar, isi)."""
    luar = ttk.Frame(parent)
    kanvas = tk.Canvas(luar, bg=WARNA["bg"], highlightthickness=0)
    gulir = ttk.Scrollbar(luar, orient="vertical", command=kanvas.yview)
    isi = ttk.Frame(kanvas)
    id_jendela = kanvas.create_window((0, 0), window=isi, anchor="nw")
    isi.bind("<Configure>", lambda _e: kanvas.configure(scrollregion=kanvas.bbox("all")))
    kanvas.bind("<Configure>", lambda e: kanvas.itemconfigure(id_jendela, width=e.width))
    kanvas.configure(yscrollcommand=gulir.set)
    kanvas.pack(side="left", fill="both", expand=True)
    gulir.pack(side="right", fill="y")

    def roda(event):
        try:
            if not str(event.widget).startswith(str(luar)):
                return
            if event.widget.winfo_class() in ("Treeview", "Text", "Listbox", "TCombobox"):
                return
            if isi.winfo_reqheight() > kanvas.winfo_height():
                kanvas.yview_scroll(int(-event.delta / 120), "units")
        except tk.TclError:
            pass

    kanvas.bind_all("<MouseWheel>", roda, add="+")
    return luar, isi
