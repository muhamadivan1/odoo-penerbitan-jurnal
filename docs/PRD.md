# Product Requirements Document

| | |
| --- | --- |
| Produk | Penerbitan Jurnal, enam modul Odoo 19 |
| Versi | 1.0.0 |
| Pemilik | Muhamad Ivan Fadilah |
| Status | Selesai untuk rilis pertama |

Dokumen ini disusun untuk proyek portofolio. Penerbit dan kebutuhannya adalah skenario, bukan hasil wawancara dengan lembaga tertentu.

## 1. Latar belakang

OJS mengelola pengiriman naskah, review, dan halaman publik jurnal. Setelah naskah diterima, pekerjaan di dapur penerbitan masih banyak: penyuntingan, tata letak, bukti cetak, koreksi penulis, susunan edisi, tagihan, dan honor. PKP sendiri menulis bahwa pada OJS 3.5 ke bawah, daftar tugas, tenggat, dan penugasan [umumnya dikelola lewat spreadsheet dan email](https://pkp.sfu.ca/?p=15985). OJS 3.6 menambahkan fitur tugas, tetapi tidak dirancang untuk memeriksa PDF, menghitung beban tim, atau membuat tagihan.

## 2. Tujuan

1. Setiap orang tahu apa yang harus dikerjakan hari ini.
2. Kesalahan teknis PDF ditemukan sebelum sampai ke penulis.
3. Redaktur tahu lebih awal kalau edisi akan terlambat.
4. Biaya dan honor mengikuti pekerjaan yang benar-benar terjadi.

## 3. Pengguna

| Peran | Kebutuhan utama |
| --- | --- |
| Redaktur pelaksana | Menyusun edisi, membagi pekerjaan, menerbitkan |
| Penyunting | Tahu urutan naskah yang harus disunting |
| Layout editor | Mengunggah PDF, melihat koreksi tepat di tempatnya |
| Proofreader | Memantau bukti cetak yang sedang di penulis |
| Penulis | Memeriksa bukti cetak tanpa membuat akun |
| Keuangan | Menagih biaya publikasi, membayar honor |

## 4. Kebutuhan fungsional

| ID | Kebutuhan | Modul |
| --- | --- | --- |
| F-01 | Papan naskah per tahap yang bisa diseret | `jurnal_base` |
| F-02 | Nomor halaman seluruh edisi dihitung dari urutan dan jumlah halaman | `jurnal_base` |
| F-03 | DOI dan sitasi APA 7 dibuat otomatis | `jurnal_base` |
| F-04 | Pekerjaan dan tenggat dibuat saat naskah pindah tahap | `jurnal_produksi` |
| F-05 | Bukti cetak berversi dengan pemeriksaan otomatis dan daftar periksa manual | `jurnal_produksi` |
| F-06 | Layar susunan halaman dengan gambar halaman sebenarnya | `jurnal_produksi` |
| F-07 | Linimasa tim untuk menggeser jadwal dan pelaksana | `jurnal_produksi` |
| F-08 | Penulis menandai koreksi, menyetujui, atau mengirim pesan | `jurnal_portal_penulis` |
| F-09 | Faktur biaya publikasi dengan potongan beralasan | `jurnal_keuangan` |
| F-10 | Honor tim per halaman atau per naskah, ditagihkan per orang | `jurnal_keuangan` |
| F-11 | Naskah yang diterima terbaca dari OJS | `jurnal_ojs` |
| F-12 | Beranda dengan edisi berikutnya, pekerjaan, dan peringatan | `jurnal_beranda` |

## 5. Aturan bisnis

| ID | Aturan |
| --- | --- |
| BR-01 | Tahap tidak bisa dilompati. Mundur boleh, kecuali setelah terbit |
| BR-02 | Pekerjaan orang lain hanya bisa diselesaikan oleh redaktur |
| BR-03 | Pekerjaan baru diberikan ke orang dengan antrean terpendek dalam hari kerja, bukan jumlah naskah |
| BR-04 | Perbaikan bukti cetak kembali ke layout editor yang sama |
| BR-05 | Naskah mendesak tidak ikut antre |
| BR-06 | Bukti cetak dengan pemeriksaan gagal, atau daftar periksa yang belum lengkap, tidak bisa dikirim |
| BR-07 | Berkas yang sudah diunggah tidak bisa diganti. Perbaikan selalu menjadi versi baru |
| BR-08 | Naskah siap terbit hanya setelah penulis menyetujui, atau redaktur atas namanya |
| BR-09 | Edisi terbit hanya bila semua naskah siap dan biayanya lunas atau dibebaskan |
| BR-10 | Setelah terbit, urutan, nomor halaman, judul, dan DOI tidak bisa diubah |
| BR-11 | Biaya publikasi dikunci saat naskah masuk. Kenaikan tarif tidak berlaku surut |
| BR-12 | Honor dihitung dari putaran pertama. Putaran perbaikan sudah termasuk |

## 6. Kebutuhan nonfungsional

- **Integritas**: aturan ada di model, jadi tombol, seret kartu, impor, dan RPC diperiksa dengan cara yang sama.
- **Keamanan**: penulis hanya bisa membuka bukti cetaknya sendiri. Kunci API OJS hanya terbaca oleh redaktur.
- **Bahasa**: sumber berbahasa Inggris, terjemahan Indonesia disertakan.
- **Akses**: seret selalu punya pengganti lewat tombol atau papan ketik.

## 7. Di luar lingkup rilis ini

Pengiriman naskah dan review, mengunggah galley ke OJS, pendaftaran DOI ke Crossref, konversi XML JATS, pengecekan kemiripan naskah, dan pajak honor.

## 8. Kriteria penerimaan

Skenario lengkapnya ada di [UAT.md](UAT.md).
