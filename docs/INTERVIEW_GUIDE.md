# Panduan Wawancara

## Penjelasan 30 detik

> Saya membuat enam modul Odoo 19 untuk dapur penerbitan jurnal, sebagai pendamping OJS. Pekerjaan dibagi otomatis menurut beban tim, PDF dari LaTeX diperiksa sebelum dikirim, dan penulis menandai koreksi langsung di halaman tanpa membuat akun. Bagian yang paling saya suka adalah layar susunan halaman: satu naskah digeser, nomor halaman seluruh edisi ikut berubah.

## Alur demo 5 menit

1. Beranda sebagai Nadia. Tunjukkan kalimat perkiraan terlambat dan pita halaman.
2. Seret NAS-0011 ke Bukti Cetak. Tunjukkan pesan penolakannya.
3. Buka tab Pemeriksaan, tunjukkan sitasi yang belum ada.
4. Susunan Halaman, geser satu naskah.
5. Login sebagai `penulis`, klik halaman, tulis koreksi, kirim.

## Pertanyaan yang mungkin muncul

**Mengapa tidak memakai OJS saja?**
OJS tetap dipakai untuk naskah, review, dan halaman publik. Modul ini mengurus pekerjaan internal yang tidak ada di sana: beban tim, pemeriksaan PDF, honor, dan faktur. OJS 3.6 memang menambahkan fitur tugas, jadi saya tidak mengandalkan daftar tugas sebagai nilai utamanya.

**Mengapa aturan ditaruh di `write()`, bukan di tombol?**
Karena kartu bisa diseret dan data bisa ditulis lewat RPC. Lihat [ADR-001](adr/001-satu-pintu.md).

**Ceritakan bug yang menarik.**
Menyeret kartu di papan diam-diam mengacak nomor halaman. Papan Odoo menulis ulang kolom bernama `sequence`. Saya menemukannya saat menguji di browser, bukan dari unit test. Lihat [ADR-004](adr/004-kolom-position.md).

**Bagaimana nomor halaman dihitung?**
Kolom turunan yang disimpan. `@api.depends` mencakup urutan dan jumlah halaman semua naskah di edisi yang sama, jadi mengubah satu naskah menghitung ulang semuanya.

**Bagaimana memilih pelaksana?**
Antrean dihitung dalam hari, yaitu halaman yang menunggu dibagi kecepatan orang itu. Dua belas halaman di tangan cepat bisa lebih pendek daripada delapan halaman di tangan lambat.

**Mengapa posisi koreksi disimpan sebagai pecahan?**
Supaya tandanya tetap tepat di ukuran layar apa pun.

**Mengapa tidak memakai Gantt bawaan Odoo?**
Tampilan itu tidak ada di Community. Lihat [ADR-003](adr/003-layar-owl-sendiri.md).

**Bagaimana kalau dua orang mengubah urutan bersamaan?**
Server menolak daftar yang isinya tidak sama dengan isi edisi saat itu. Kalau isinya sama dan hanya urutannya berbeda, yang terakhir menyimpan yang berlaku.

## Yang perlu dijawab jujur

- Ini proyek portofolio. Penerbit dan naskahnya fiktif.
- Sinkron OJS dicocokkan dengan kode sumber OJS 3.4 dan diuji dengan server tiruan, belum dengan OJS sungguhan.
- Kodenya dikerjakan dengan bantuan AI. Sebelum wawancara, pelajari dan coba ubah sendiri bagian yang akan diceritakan.
