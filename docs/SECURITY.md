# Keamanan

## Hak akses

| Data | Staf produksi | Redaktur | Keuangan | Penulis |
| --- | --- | --- | --- | --- |
| Naskah | Melihat semua, memindahkan pekerjaannya | Semua | Sama dengan staf, bisa membuat faktur | Status naskahnya di portal |
| Edisi dan urutan | Melihat | Semua | Melihat | Tidak ada |
| Jadwal | Melihat, memulai pekerjaannya | Semua | Melihat | Tidak ada |
| Bukti cetak | Mengunggah untuk pekerjaannya | Semua | Melihat | Miliknya, setelah dikirim |
| Honor | Miliknya | Semua | Semua | Tidak ada |
| Kunci API OJS | Tidak terbaca | Mengisi dan membaca | Tidak terbaca | Tidak ada |

## Perlindungan

| Ancaman | Penanganan |
| --- | --- |
| Tahap atau status diubah lewat RPC | Diperiksa di `write()` dan `create()`, tidak ada jalan pintas lewat `context` |
| PDF diganti setelah penulis menyetujui | Berkas tidak bisa diganti, hanya bisa versi baru |
| Orang lain membuka bukti cetak | Token acak per bukti cetak, atau login sebagai penulisnya |
| Penulis menghapus koreksi naskah lain | Hanya koreksi di bukti cetak itu yang dicari |
| Skrip disisipkan di koreksi | Teks dipasang lewat `textContent` dan escape QWeb |
| Jawaban dikirim dari situs lain | Token CSRF wajib di formulir jawaban |
| Kunci OJS bocor lewat pengalihan | Pengalihan tidak diikuti, HTTPS wajib kecuali ke `localhost` |
| Kunci OJS terkirim ke alamat baru | Mengganti alamat menghapus kunci lama |
| PDF rusak atau sangat besar | Ditolak dengan pesan yang jelas, batasnya 30 MB |

## Hal yang perlu diketahui

- Siapa pun yang memegang tautan bukti cetak bisa menjawabnya. Itu pilihan sadar supaya penulis tidak perlu membuat akun. Token tidak kedaluwarsa sendiri.
- Kunci API OJS tersimpan di database tanpa enkripsi, seperti kunci lain di Odoo. Lindungi cadangan databasenya.
- Alamat OJS diisi redaktur, dan server akan mengirim permintaan ke alamat itu. Berikan peran redaktur hanya kepada orang yang dipercaya.
- Data contoh berisi akun dengan password sederhana. Jangan dipasang di server sungguhan.

## Rahasia

`.env` dan `odoo.conf` ada di `.gitignore`. Yang ikut ke Git hanya `.env.example`.
