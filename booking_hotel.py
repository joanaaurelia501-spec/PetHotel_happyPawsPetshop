"""Model permintaan booking penitipan Pet Hotel dari customer."""


class BookingHotel:
    STATUS = ("Menunggu", "Dikonfirmasi", "Check-In", "Dibatalkan")

    def __init__(
        self,
        owner_id,
        pet_id,
        service_id,
        tanggal_masuk,
        tanggal_keluar,
        lama_hari,
        estimasi_menginap,
        estimasi_layanan,
        estimasi_total,
        catatan="",
        status="Menunggu",
        transaction_id=None,
        booking_id=None,
    ):
        self.__id = booking_id
        self.__owner_id = owner_id
        self.__pet_id = pet_id
        self.__service_id = service_id
        self.__tanggal_masuk = tanggal_masuk
        self.__tanggal_keluar = tanggal_keluar
        self.__lama_hari = int(lama_hari)
        self.__estimasi_menginap = int(estimasi_menginap)
        self.__estimasi_layanan = int(estimasi_layanan)
        self.__estimasi_total = int(estimasi_total)
        self.__catatan = catatan
        self.__status = "Menunggu"
        self.set_status(status)
        self.__transaction_id = transaction_id

    def get_id(self):
        return self.__id

    def get_owner_id(self):
        return self.__owner_id

    def get_pet_id(self):
        return self.__pet_id

    def get_service_id(self):
        return self.__service_id

    def get_tanggal_masuk(self):
        return self.__tanggal_masuk

    def get_tanggal_keluar(self):
        return self.__tanggal_keluar

    def get_lama_hari(self):
        return self.__lama_hari

    def get_estimasi_menginap(self):
        return self.__estimasi_menginap

    def get_estimasi_layanan(self):
        return self.__estimasi_layanan

    def get_estimasi_total(self):
        return self.__estimasi_total

    def get_catatan(self):
        return self.__catatan

    def get_status(self):
        return self.__status

    def set_status(self, status):
        if status not in self.STATUS:
            raise ValueError("Status booking Pet Hotel tidak dikenal.")
        self.__status = status

    def get_transaction_id(self):
        return self.__transaction_id
