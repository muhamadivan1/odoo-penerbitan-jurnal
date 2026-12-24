# ADR-003: Linimasa dan susunan halaman buatan sendiri

**Status:** diterima

## Konteks

Tampilan Gantt tidak ada di Odoo Community. Modul pihak ketiga ada, tetapi menambah ketergantungan dan lisensi yang berbeda. Susunan halaman per bentangan tidak ada padanannya di Odoo.

## Keputusan

Keduanya dibuat sebagai client action OWL. Isinya diambil dalam satu panggilan, dan setiap perubahan disimpan lewat metode model yang menjalankan aturan yang sama dengan formulir.

## Akibat

- Kodenya kecil dan khusus. Linimasa ini tidak punya hubungan antartugas seperti Gantt di edisi Enterprise.
- Setiap seretan punya pengganti: tombol naik dan turun, atau panah di papan ketik.
- Kenaikan versi Odoo perlu mengecek kedua layar ini.
