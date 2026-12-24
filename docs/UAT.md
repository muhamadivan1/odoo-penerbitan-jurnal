# User Acceptance Test

Skenario untuk dijalankan pengguna dengan data contoh. Kolom hasil dikosongkan untuk diisi penguji.

## A. Produksi

| No | Peran | Langkah | Hasil yang diharapkan | Hasil |
| --- | --- | --- | --- | --- |
| A1 | Nadia | Di papan Naskah, seret NAS-0014 ke Penyuntingan | Kartu pindah, pelaksana dan tenggat terisi | |
| A2 | Nadia | Seret NAS-0011 ke Bukti Cetak | Ditolak. Pesan menyebut sitasi dan daftar periksa | |
| A3 | Sekar | Buka NAS-0011, tab Pemeriksaan | "Sitasi dan rujukan silang" gagal, tertulis `belumada` | |
| A4 | Sekar | Unggah versi baru dengan `jurnal_beranda/demo/berkas/akses.pdf`, tanpa log | Pemeriksaan otomatis lolos | |
| A5 | Sekar | Tekan Semua Sudah Diperiksa, lalu Kirim ke Penulis | Naskah pindah ke Bukti Cetak, email muncul di riwayat | |
| A6 | Sekar | Coba pindahkan NAS-0010, milik Raka | Ditolak, pesan menyebut nama Raka | |

## B. Penulis

| No | Peran | Langkah | Hasil yang diharapkan | Hasil |
| --- | --- | --- | --- | --- |
| B1 | Penulis | Buka Naskah Saya, lalu Periksa Bukti Cetak | Halaman PDF dan tiga koreksi terlihat | |
| B2 | Penulis | Klik di halaman, tulis koreksi | Tanda baru muncul tepat di titik itu | |
| B3 | Penulis | Tekan Kirim Koreksi | Naskah kembali ke Layout | |
| B4 | Layout editor | Buka naskah itu | Koreksi terlihat di halaman, bisa ditandai selesai | |

## C. Edisi

| No | Peran | Langkah | Hasil yang diharapkan | Hasil |
| --- | --- | --- | --- | --- |
| C1 | Nadia | Di Susunan Halaman, seret satu naskah ke urutan lain | Semua nomor halaman berubah mengikuti | |
| C2 | Raka | Buka Susunan Halaman | Bisa melihat, tidak bisa mengubah urutan | |
| C3 | Nadia | Di Linimasa, seret pekerjaan layout ke Bima | Ditolak, Bima tidak mengerjakan layout | |
| C4 | Nadia | Terbitkan JTI Vol. 8 No. 2 | Ditolak, pesan menyebut naskah yang belum siap | |
| C5 | Nadia | Ubah judul naskah di JTI Vol. 8 No. 1 | Ditolak, naskah sudah terbit | |

## D. Keuangan

| No | Peran | Langkah | Hasil yang diharapkan | Hasil |
| --- | --- | --- | --- | --- |
| D1 | Nadia | Beri potongan 50% tanpa alasan | Tidak bisa disimpan | |
| D2 | Yuni | Pilih dua naskah di Biaya Publikasi, lalu Buat Faktur | Dua faktur draf terbentuk | |
| D3 | Yuni | Pilih semua di Honor Tim, lalu Buat Tagihan | Satu tagihan per orang | |
| D4 | Raka | Buka Honor Tim | Hanya honornya sendiri yang terlihat | |

## Persetujuan UAT

| Nama | Jabatan | Tanggal | Tanda tangan |
| --- | --- | --- | --- |
| | | | |
