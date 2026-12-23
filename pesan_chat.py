"""Model pesan chat konsultasi antara customer dan admin."""


class PesanChat:
    MAKS_KARAKTER = 1000

    def __init__(self, customer_id, pengirim_role, pengirim_id, isi,
                 waktu=None, dibaca=False, pesan_id=None):
        isi = isi.strip()
        if not isi:
            raise ValueError("Pesan tidak boleh kosong.")
        if len(isi) > self.MAKS_KARAKTER:
            raise ValueError("Pesan maksimal {} karakter.".format(self.MAKS_KARAKTER))
        self.__id = pesan_id
        self.__customer_id = customer_id
        self.__pengirim_role = pengirim_role
        self.__pengirim_id = pengirim_id
        self.__isi = isi
        self.__waktu = waktu
        self.__dibaca = dibaca

    def get_id(self):
        return self.__id

    def get_customer_id(self):
        return self.__customer_id

    def get_pengirim_role(self):
        return self.__pengirim_role

    def get_pengirim_id(self):
        return self.__pengirim_id

    def get_isi(self):
        return self.__isi

    def get_waktu(self):
        return self.__waktu

    def is_dibaca(self):
        return self.__dibaca
