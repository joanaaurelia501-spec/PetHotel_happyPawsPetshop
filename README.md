# Happy Paws Petshop (Pet Hotel & Grooming)

Aplikasi desktop petshop untuk penitipan, grooming, pemesanan online customer, dan chat konsultasi. Dibuat dengan Python dan hanya memakai pustaka standar (`tkinter`, `sqlite3`, `hashlib`, `abc`).

## Menjalankan aplikasi

```text
python main.py
```

Database `pethotel.db` beserta data contoh dibuat otomatis saat pertama kali dijalankan. Database lama tetap bisa dipakai (dimigrasi otomatis, password lama otomatis di-hash).

## Alur aplikasi

Halaman pertama adalah **login memakai username**. Customer baru bisa mendaftar di tab *Daftar Customer*.

| Peran | Username / Password contoh | Akses |
|-------|---------------------------|-------|
| Admin | `admin` / `admin123` | Semua menu, termasuk Pesanan Masuk, Chat Konsultasi, dan Kelola Pegawai |
| Pegawai | `pegawai` / `pegawai123` | Operasional (pesanan, chat, hewan, layanan, check-in/out) tanpa Kelola Pegawai |
| Customer | `ayu` / `ayu123` | Paket & pesan grooming, pesanan saya, hewan saya, chat konsultasi |

Kredensial contoh ini hanya untuk demonstrasi tugas. Password disimpan sebagai hash PBKDF2.

## Paket grooming

- **Paket A – Basic Grooming:** grooming lengkap + potong/rapikan kuku.
- **Paket B – Fresh & Care Grooming:** Paket A + pet cologne.
- **Paket C – Full Set Complete Grooming:** Paket B + ear cleaning, paw & sanitary trim (mata, wajah, telapak kaki), conditioner/vitamin bulu.

Harga awal (Rp 50.000 / 75.000 / 125.000) hanyalah contoh dan dapat diubah admin di menu *Paket Layanan & Kandang*.

## Alur pesanan & chat

1. Customer memilih paket, hewan, tanggal, dan jam, lalu menekan **Kirim Pesanan**.
2. Pesanan masuk ke admin (menu **Pesanan Masuk**) dengan status *Menunggu*; admin mengubahnya menjadi *Dikonfirmasi → Diproses → Selesai* atau *Dibatalkan*.
3. Customer yang hanya ingin berkonsultasi memakai **Chat Konsultasi**; admin membalas lewat menu **Chat Konsultasi**. Dashboard menampilkan jumlah pesanan baru dan chat yang belum dibaca.

## Struktur modul

- `main.py` — alur login dan dashboard per peran; `theme.py` — warna/gaya petshop; `widgets.py` — kartu menu & statistik dashboard; `database.py` — skema, migrasi, data awal; `security.py` — hash password.
- `views/auth_view.py` — login username dan pendaftaran customer.
- `views/pegawai_view.py` — CRUD pegawai (Admin).
- `views/hewan_view.py` — CRUD pemilik dan hewan (staf).
- `views/layanan_view.py` — CRUD paket grooming dan kandang.
- `views/checkin_view.py`, `views/checkout_view.py` — penitipan, pembayaran, rekap.
- `views/customer_view.py` — katalog paket + pemesanan, pesanan saya, hewan saya (customer).
- `views/pesanan_view.py` — pesanan masuk (admin/pegawai).
- `views/chat_view.py` — chat customer dan admin.
- `models/` — model OOP (`User`, `Pemilik`, `HewanPeliharaan` + turunan, `Layanan`, `Transaksi`, `Pesanan`, `PesanChat`).

## Konsep OOP

- **Encapsulation:** atribut model privat dengan getter/setter (termasuk `Pesanan` dan `PesanChat`, yang memvalidasi status dan isi pesan).
- **Inheritance dan abstraksi:** `HewanPeliharaan` adalah abstract base class, dengan turunan `Kucing`, `Anjing`, `Kelinci`.
- **Polymorphism:** setiap jenis hewan mengimplementasikan `hitung_biaya(harga_dasar, lama_hari)` dengan aturan tarifnya sendiri.
- Check-in memakai harga dasar penitipan Rp 30.000 per hari; layanan grooming ditambahkan ke total biaya.
