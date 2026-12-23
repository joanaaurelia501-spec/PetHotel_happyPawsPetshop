"""Model hewan dan contoh penerapan inheritance serta polymorphism."""

from abc import ABC, abstractmethod


class HewanPeliharaan(ABC):
    """Kelas induk abstrak untuk semua jenis hewan peliharaan."""

    def __init__(self, nama, jenis, ras, umur, berat_kg, hewan_id=None):
        self.__id = hewan_id
        self.__nama = nama
        self.__jenis = jenis
        self.__ras = ras
        self.__umur = int(umur)
        self.__berat_kg = float(berat_kg)

    def get_id(self):
        return self.__id

    def get_nama(self):
        return self.__nama

    def set_nama(self, nama):
        self.__nama = nama

    def get_jenis(self):
        return self.__jenis

    def get_ras(self):
        return self.__ras

    def set_ras(self, ras):
        self.__ras = ras

    def get_umur(self):
        return self.__umur

    def set_umur(self, umur):
        self.__umur = int(umur)

    def get_berat_kg(self):
        return self.__berat_kg

    def set_berat_kg(self, berat_kg):
        self.__berat_kg = float(berat_kg)

    @abstractmethod
    def hitung_biaya(self, harga_dasar, lama_hari):
        """Menghitung tarif penginapan sesuai jenis hewan."""

    @abstractmethod
    def rincian_biaya(self, harga_dasar, lama_hari):
        """Mengembalikan rincian perhitungan tarif (polymorphism) untuk ditampilkan di UI."""


def _format_rp(nilai):
    return "Rp {:,}".format(int(nilai)).replace(",", ".")


class Kucing(HewanPeliharaan):
    def __init__(self, nama, ras, umur, berat_kg, hewan_id=None):
        super().__init__(nama, "Kucing", ras, umur, berat_kg, hewan_id=hewan_id)

    def hitung_biaya(self, harga_dasar, lama_hari):
        return int(harga_dasar * lama_hari)

    def rincian_biaya(self, harga_dasar, lama_hari):
        total = self.hitung_biaya(harga_dasar, lama_hari)
        return {
            "jenis": "Kucing",
            "tarif_dasar": int(harga_dasar),
            "penyesuaian": 0,
            "tarif_per_hari": int(harga_dasar),
            "lama_hari": int(lama_hari),
            "total": total,
            "rumus": "{} × {} hari".format(_format_rp(harga_dasar), int(lama_hari)),
            "keterangan": "Tarif standar Kucing",
        }


class Anjing(HewanPeliharaan):
    def __init__(self, nama, ras, umur, berat_kg, hewan_id=None):
        super().__init__(nama, "Anjing", ras, umur, berat_kg, hewan_id=hewan_id)

    def hitung_biaya(self, harga_dasar, lama_hari):
        tambahan = 25000 if self.get_berat_kg() > 10 else 0
        return int((harga_dasar + tambahan) * lama_hari)

    def rincian_biaya(self, harga_dasar, lama_hari):
        tambahan = 25000 if self.get_berat_kg() > 10 else 0
        per_hari = int(harga_dasar + tambahan)
        total = self.hitung_biaya(harga_dasar, lama_hari)
        if tambahan > 0:
            rumus = "({} + {}) × {} hari".format(_format_rp(harga_dasar), _format_rp(tambahan), int(lama_hari))
            ket = "Anjing berat > 10 kg (+Rp 25.000/hari)"
        else:
            rumus = "{} × {} hari".format(_format_rp(harga_dasar), int(lama_hari))
            ket = "Anjing berat ≤ 10 kg (tarif standar)"
        return {
            "jenis": "Anjing",
            "tarif_dasar": int(harga_dasar),
            "penyesuaian": tambahan,
            "tarif_per_hari": per_hari,
            "lama_hari": int(lama_hari),
            "total": total,
            "rumus": rumus,
            "keterangan": ket,
        }


class Kelinci(HewanPeliharaan):
    def __init__(self, nama, ras, umur, berat_kg, hewan_id=None):
        super().__init__(nama, "Kelinci", ras, umur, berat_kg, hewan_id=hewan_id)

    def hitung_biaya(self, harga_dasar, lama_hari):
        return int(max(0, harga_dasar - 5000) * lama_hari)

    def rincian_biaya(self, harga_dasar, lama_hari):
        per_hari = int(max(0, harga_dasar - 5000))
        total = self.hitung_biaya(harga_dasar, lama_hari)
        return {
            "jenis": "Kelinci",
            "tarif_dasar": int(harga_dasar),
            "penyesuaian": -5000,
            "tarif_per_hari": per_hari,
            "lama_hari": int(lama_hari),
            "total": total,
            "rumus": "({} - {}) × {} hari".format(_format_rp(harga_dasar), _format_rp(5000), int(lama_hari)),
            "keterangan": "Potongan ukuran kecil Kelinci (-Rp 5.000/hari)",
        }


def buat_model_hewan(nama, jenis, ras, umur, berat_kg, hewan_id=None):
    """Membuat objek hewan dari data yang tersimpan di database."""
    kelas_hewan = {"Kucing": Kucing, "Anjing": Anjing, "Kelinci": Kelinci}
    if jenis not in kelas_hewan:
        raise ValueError("Jenis hewan harus Kucing, Anjing, atau Kelinci.")
    return kelas_hewan[jenis](nama, ras, umur, berat_kg, hewan_id=hewan_id)
