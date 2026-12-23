"""Hashing password sederhana memakai pustaka standar (tanpa dependensi tambahan)."""

import hashlib
import hmac
import os

_PREFIX = "pbkdf2_sha256"
_ITERASI = 120_000


def hash_password(password):
    """Mengubah password menjadi hash PBKDF2 dengan salt acak."""
    salt = os.urandom(16)
    hasil = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _ITERASI)
    return "{}${}${}${}".format(_PREFIX, _ITERASI, salt.hex(), hasil.hex())


def sudah_di_hash(nilai):
    return str(nilai).startswith(_PREFIX + "$")


def verifikasi_password(password, tersimpan):
    """Memeriksa password terhadap hash yang tersimpan di database."""
    if not sudah_di_hash(tersimpan):
        return False
    try:
        _, iterasi, salt, hasil = tersimpan.split("$")
        cek = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt), int(iterasi)
        )
    except ValueError:
        return False
    return hmac.compare_digest(cek.hex(), hasil)
