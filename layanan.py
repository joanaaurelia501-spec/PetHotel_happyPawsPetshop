"""Model paket layanan."""


class Layanan:
    def __init__(self, nama, kategori, harga, deskripsi="", layanan_id=None):
        self.__id = layanan_id
        self.__nama = nama
        self.__kategori = kategori
        self.__harga = int(harga)
        self.__deskripsi = deskripsi

    def get_id(self):
        return self.__id

    def get_nama(self):
        return self.__nama

    def set_nama(self, nama):
        self.__nama = nama

    def get_kategori(self):
        return self.__kategori

    def set_kategori(self, kategori):
        self.__kategori = kategori

    def get_harga(self):
        return self.__harga

    def set_harga(self, harga):
        self.__harga = int(harga)

    def get_deskripsi(self):
        return self.__deskripsi

    def set_deskripsi(self, deskripsi):
        self.__deskripsi = deskripsi


class Kandang:
    """Model kandang penitipan hewan (Modul Anggota 3)."""

    JENIS_VALID = ("Kucing", "Anjing", "Kelinci")
    STATUS_VALID = ("Kosong", "Terisi")

    def __init__(self, nomor, jenis_hewan, status="Kosong", kandang_id=None):
        self.__id = kandang_id
        self.__nomor = ""
        self.__jenis_hewan = ""
        self.__status = "Kosong"
        self.set_nomor(nomor)
        self.set_jenis_hewan(jenis_hewan)
        self.set_status(status)

    def get_id(self):
        return self.__id

    def get_nomor(self):
        return self.__nomor

    def set_nomor(self, nomor):
        nomor = str(nomor).strip()
        if not nomor:
            raise ValueError("Nomor kandang wajib diisi.")
        self.__nomor = nomor

    def get_jenis_hewan(self):
        return self.__jenis_hewan

    def set_jenis_hewan(self, jenis_hewan):
        if jenis_hewan not in self.JENIS_VALID:
            raise ValueError("Jenis hewan kandang harus Kucing, Anjing, atau Kelinci.")
        self.__jenis_hewan = jenis_hewan

    def get_status(self):
        return self.__status

    def set_status(self, status):
        if status not in self.STATUS_VALID:
            raise ValueError("Status kandang harus Kosong atau Terisi.")
        self.__status = status
