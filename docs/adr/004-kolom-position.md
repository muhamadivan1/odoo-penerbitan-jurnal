# ADR-004: Kolom urutan bernama position

**Status:** diterima

## Konteks

Urutan naskah menentukan nomor halaman. Pada versi awal, kolomnya bernama `sequence` seperti kebiasaan Odoo. Saat diuji di browser, menyeret kartu di papan ikut mengubah urutan naskah, dan nomor halaman satu edisi teracak tanpa peringatan.

Penyebabnya, papan Odoo memakai kolom bernama `sequence` sebagai urutan kartu secara bawaan (`DEFAULT_HANDLE_FIELD` di `dynamic_list.js`) dan menulis ulang nilainya setelah kartu dijatuhkan.

## Keputusan

Kolomnya diganti menjadi `position`. Satu tes memastikan nama lama tidak dipakai lagi.

## Akibat

- Urutan hanya berubah dari daftar isi edisi atau layar susunan halaman, dan hanya oleh redaktur.
- Penyimpangan dari kebiasaan Odoo ini dijelaskan di komentar kodenya.
