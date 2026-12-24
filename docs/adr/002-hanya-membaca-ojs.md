# ADR-002: Mendampingi OJS, hanya membaca

**Status:** diterima

## Konteks

OJS sudah menjadi tempat naskah, review, dan halaman publik. Sinkron dua arah berarti harus menentukan pemenang setiap kali data berbeda.

## Keputusan

Odoo hanya memakai permintaan GET. Naskah dikenali dari nomor OJS. Judul dan abstrak mengikuti OJS sampai tahap Penyuntingan. Setelah layout dimulai, perubahan judul hanya dicatat sebagai pesan, karena judul lama sudah ada di PDF.

## Akibat

- Kesalahan di modul ini tidak bisa merusak data OJS.
- PDF akhir masih diunggah manual ke OJS.
