# ADR-001: Aturan tahap di write()

**Status:** diterima

## Konteks

Naskah bisa pindah tahap lewat tombol, statusbar, seretan kartu, portal, dan impor. Bila aturan hanya ada di metode tombol, menyeret kartu akan melewatinya.

## Keputusan

Pemeriksaan ada di `write()` milik naskah, lewat `_check_stage_change()`. Akibat perpindahan ada di `_on_stage_changed()`. Tombol hanya memanggil `write({"stage": ...})`.

## Akibat

- Kartu yang ditolak kembali ke kolomnya, dan pengguna membaca alasan yang sama dengan tombol.
- Tidak ada penanda di `context` untuk melewati aturan, karena `context` bisa dikirim lewat RPC.
- Modul baru wajib memanggil `super()`.
