"""Model pesanan grooming dari customer."""


class Pesanan:
    STATUS = ("Menunggu", "Dikonfirmasi", "Diproses", "Selesai", "Dibatalkan")

    def __init__(self, owner_id, pet_id, service_id, nama_paket, harga,
                 tanggal, jam, catatan="", status="Menunggu", pesanan_id=None):
        self.__id = pesanan_id
        self.__owner_id = owner_id
        self.__pet_id = pet_id
        self.__service_id = service_id
        self.__nama_paket = nama_paket
        self.__harga = int(harga)
        self.__tanggal = tanggal
        self.__jam = jam
        self.__catatan = catatan
        self.__status = status

    def get_id(self):
        return self.__id

    def get_owner_id(self):
        return self.__owner_id

    def get_pet_id(self):
        return self.__pet_id

    def get_service_id(self):
        return self.__service_id

    def get_nama_paket(self):
        return self.__nama_paket

    def get_harga(self):
        return self.__harga

    def get_tanggal(self):
        return self.__tanggal

    def get_jam(self):
        return self.__jam

    def get_catatan(self):
        return self.__catatan

    def get_status(self):
        return self.__status

    def set_status(self, status):
        if status not in self.STATUS:
            raise ValueError("Status pesanan tidak dikenal.")
        self.__status = status
