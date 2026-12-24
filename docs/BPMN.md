# Proses Bisnis (BPMN)

## As-is: sebelum memakai sistem

Kondisi umum yang dijadikan skenario proyek ini.

```mermaid
flowchart LR
    a[Naskah diterima di OJS] --> b[Dicatat ulang di spreadsheet]
    b --> c[Dibagikan lewat grup pesan]
    c --> d[Layout]
    d --> e[PDF dikirim lewat email]
    e --> f[Koreksi dibalas dengan kalimat]
    f --> d
    e --> g[Nomor halaman diisi manual]
    g --> h[Unggah ke OJS]
```

| Titik masalah | Akibat |
| --- | --- |
| Pembagian tugas lewat pesan | Tidak jelas siapa sedang memegang apa |
| Koreksi berupa kalimat | Layout editor menebak letaknya |
| Tidak ada pemeriksaan baku | Kesalahan yang sama terulang di edisi berikutnya |
| Nomor halaman diisi di akhir | Satu naskah berubah, semuanya diulang |

## To-be: dengan modul ini

![Proses produksi edisi](bpmn/produksi-edisi.png)

Berkas sumber: [`bpmn/produksi-edisi.bpmn`](bpmn/produksi-edisi.bpmn), bisa dibuka di [demo.bpmn.io](https://demo.bpmn.io).

| Langkah | Di modul |
| --- | --- |
| Baca naskah dari OJS | Otomatis tiap 6 jam, atau tombol **Sinkron dari OJS** |
| Tempatkan di edisi | Kolom **Edisi** di formulir naskah |
| Pilih pelaksana, hitung tenggat | Otomatis saat naskah pindah tahap |
| Periksa PDF dan log | Otomatis saat **Unggah Bukti Cetak** |
| Centang daftar periksa, kirim | Tombol **Kirim ke Penulis** |
| Baca dan tandai koreksi | Portal penulis |
| Susun urutan halaman | Layar **Susunan Halaman** |
| Terbitkan edisi | Tombol **Terbitkan Edisi** |

Mengunggah PDF akhir ke OJS masih dilakukan manual, sesuai [ADR-002](adr/002-hanya-membaca-ojs.md).
