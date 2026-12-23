"""Model transaksi penitipan (Modul Anggota 4 & 5) dengan asosiasi OOP."""


class Transaksi:
    STATUS_TRANSAKSI = ("Menginap", "Selesai")
    STATUS_LAYANAN = ("Menunggu", "Dikerjakan", "Selesai", "Tidak Ada")
    HARGA_DASAR_HARI = 30000

    def __init__(
        self,
        hewan_id,
        kandang_id,
        tanggal_masuk,
        tanggal_keluar,
        lama_hari,
        total_biaya=0,
        transaksi_id=None,
        hewan=None,
        kandang=None,
        layanan=None,
        status="Menginap",
        status_layanan="Menunggu",
        biaya_menginap=0,
        biaya_layanan=0,
        jumlah_bayar=None,
        kembalian=None,
    ):
        self.__id = transaksi_id
        self.__hewan_id = hewan_id
        self.__kandang_id = kandang_id
        self.__tanggal_masuk = tanggal_masuk
        self.__tanggal_keluar = tanggal_keluar
        self.__lama_hari = int(lama_hari)
        self.__hewan = hewan
        self.__kandang = kandang
        self.__layanan = layanan
        self.__biaya_menginap = int(biaya_menginap)
        self.__biaya_layanan = int(biaya_layanan)
        self.__total_biaya = int(total_biaya)
        self.__status = status if status in self.STATUS_TRANSAKSI else "Menginap"
        self.__status_layanan = status_layanan
        self.__jumlah_bayar = jumlah_bayar
        self.__kembalian = kembalian

    def get_id(self):
        return self.__id

    def get_hewan_id(self):
        return self.__hewan_id

    def get_kandang_id(self):
        return self.__kandang_id

    def get_hewan(self):
        return self.__hewan

    def get_kandang(self):
        return self.__kandang

    def get_layanan(self):
        return self.__layanan

    def get_tanggal_masuk(self):
        return self.__tanggal_masuk

    def get_tanggal_keluar(self):
        return self.__tanggal_keluar

    def get_lama_hari(self):
        return self.__lama_hari

    def get_biaya_menginap(self):
        return self.__biaya_menginap

    def get_biaya_layanan(self):
        return self.__biaya_layanan

    def get_total_biaya(self):
        return self.__total_biaya

    def get_status(self):
        return self.__status

    def get_status_layanan(self):
        return self.__status_layanan

    def get_jumlah_bayar(self):
        return self.__jumlah_bayar

    def get_kembalian(self):
        return self.__kembalian

    def hitung_biaya_menginap(self, harga_dasar=HARGA_DASAR_HARI):
        """Memanggil polymorphism hitung_biaya() pada objek HewanPeliharaan."""
        if self.__hewan is None:
            raise ValueError("Objek hewan diperlukan untuk menghitung biaya menginap.")
        self.__biaya_menginap = self.__hewan.hitung_biaya(harga_dasar, self.__lama_hari)
        return self.__biaya_menginap

    def hitung_total(self, harga_dasar=HARGA_DASAR_HARI):
        """Menghitung biaya menginap (polymorphism) ditambah biaya layanan opsional."""
        biaya_inap = self.hitung_biaya_menginap(harga_dasar)
        biaya_layanan = self.__layanan.get_harga() if self.__layanan is not None else 0
        self.__biaya_layanan = int(biaya_layanan)
        self.__total_biaya = int(biaya_inap + self.__biaya_layanan)
        self.__status_layanan = "Menunggu" if self.__layanan is not None else "Tidak Ada"
        return self.__total_biaya

    def set_status_layanan(self, status):
        if status not in self.STATUS_LAYANAN:
            raise ValueError("Status layanan harus Menunggu, Dikerjakan, atau Selesai.")
        self.__status_layanan = status

    def proses_pembayaran(self, jumlah_bayar):
        """Memvalidasi pembayaran, menghitung kembalian, dan menyelesaikan transaksi."""
        jumlah_bayar = int(jumlah_bayar)
        if jumlah_bayar < self.__total_biaya:
            raise ValueError("Pembayaran kurang dari total tagihan.")
        self.__jumlah_bayar = jumlah_bayar
        self.__kembalian = jumlah_bayar - self.__total_biaya
        self.__status = "Selesai"
        return self.__kembalian
