# Panduan Pengguna

## Redaktur pelaksana

1. Buat edisi di **Edisi**, tentukan tanggal terbit, lalu tekan **Mulai Produksi**.
2. Buka naskah yang diterima, pilih edisinya, lalu tekan **Mulai Penyuntingan**.
3. Pantau **Beranda**. Kalimat merah berarti edisi diperkirakan terlambat.
4. Di **Linimasa Tim**, seret pekerjaan ke orang yang lebih longgar.
5. Di **Susunan Halaman**, atur urutan naskah. Klik naskah untuk menyorot halamannya.
6. Setelah semua siap dan biayanya lunas, buka edisi lalu tekan **Terbitkan Edisi**.

Penulis menjawab lewat telepon? Buka bukti cetaknya, lalu tekan **Setujui Atas Nama Penulis**. Nama Anda tercatat.

## Penyunting

1. Buka **Pekerjaan Saya**, lalu tekan **Mulai**.
2. Setelah selesai, buka naskahnya dan tekan **Penyuntingan Selesai**.

## Layout editor

1. Kompilasi naskah sampai selesai, lalu buka naskahnya di Odoo.
2. Tekan **Unggah Bukti Cetak**. Sertakan berkas `.log` supaya sitasi dan baris yang terlalu lebar ikut diperiksa.
3. Baca tab **Pemeriksaan**. Yang gagal harus diperbaiki, lalu unggah versi baru.
4. Centang butir manual, kemudian tekan **Kirim ke Penulis**.
5. Kalau penulis mengirim koreksi, tandanya terlihat di halaman. Tekan **Sudah Diperbaiki** satu per satu, atau tulis alasan bila ditolak.

| Pemeriksaan | Cara memperbaiki di LaTeX |
| --- | --- |
| Huruf tertanam | Kompilasi dengan `pdflatex` atau `lualatex`, dan pastikan gambar PDF juga menanam hurufnya |
| Judul di properti PDF | `\hypersetup{pdftitle={...}}` |
| Sitasi dan rujukan silang | Jalankan BibTeX atau Biber, lalu kompilasi dua kali |
| Baris di dalam batas kolom | Beri `\-` pada kata panjang, atau pakai `\url{}` untuk alamat |

## Penulis

1. Buka tautan di email. Tidak perlu membuat akun.
2. Klik bagian halaman yang salah, lalu tulis perbaikannya.
3. Tekan **Kirim Koreksi**, atau **Setujui untuk Diterbitkan** bila sudah benar.

## Keuangan

1. **Keuangan > Biaya Publikasi**: pilih naskah, lalu tekan **Buat Faktur**.
2. **Keuangan > Honor Tim**: tambahkan mitra bestari secara manual, pilih baris, lalu tekan **Buat Tagihan**.
