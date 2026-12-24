# Arsitektur

## Hubungan antarmodul

```mermaid
flowchart BT
    base[jurnal_base<br/>jurnal, edisi, naskah] --> mail[mail]
    prod[jurnal_produksi] --> base
    prod --> portal[portal, resource]
    author[jurnal_portal_penulis] --> prod
    fin[jurnal_keuangan] --> prod
    fin --> account[account]
    ojs[jurnal_ojs] --> base
    home[jurnal_beranda] --> fin
    home --> ojs
    home --> author
```

Anak panah berarti "bergantung pada". `jurnal_base` tidak tahu apa pun tentang PDF, uang, atau OJS. Penerbit kecil bisa memasang dua modul pertama saja.

## Satu pintu untuk pindah tahap

Semua perpindahan lewat `jurnal.article.write()`:

```mermaid
flowchart LR
    a[Tombol] --> w[write stage]
    b[Seret kartu] --> w
    c[Portal penulis] --> w
    d[Impor atau RPC] --> w
    w --> k[_check_stage_change<br/>boleh atau tidak]
    k --> s[simpan]
    s --> o[_on_stage_changed<br/>akibatnya]
```

Modul lain memperluas dua metode itu dengan `super()`. `jurnal_produksi` menambahkan syarat bukti cetak dan membuat pekerjaan. Alasannya ada di [ADR-001](adr/001-satu-pintu.md).

## Alur bukti cetak

1. Layout editor mengunggah PDF dan berkas `.log`.
2. `tools/preflight.py` membaca jumlah dan ukuran halaman, huruf yang tidak tertanam, judul PDF, serta sitasi dan baris bermasalah dari log. Berkas ini tidak menyentuh database, jadi mudah dites.
3. Jumlah halaman PDF menggantikan perkiraan, lalu nomor halaman naskah sesudahnya ikut bergeser.
4. Setelah semua pemeriksaan lolos, penulis menerima tautan bertoken.
5. Jawaban penulis memindahkan naskah ke Siap Terbit, atau kembali ke Layout dengan putaran baru.

## Tampilan

| Bagian | Teknologi |
| --- | --- |
| Papan, formulir, daftar, kalender | View standar Odoo |
| Beranda, susunan halaman, linimasa | Komponen OWL dengan `ir.actions.client` |
| Bukti cetak di formulir | Field widget OWL dengan pdf.js bawaan Odoo |
| Portal penulis | QWeb dan `Interaction` di frontend Odoo |

Gambar halaman digambar oleh browser dari PDF, hanya saat halamannya mendekati layar. Server tidak perlu membuat dan menyimpan gambar kecil.

## Warna

Setiap tahap memakai satu tinta cetak, dan warnanya sama di semua layar. Warna selalu disertai teks, jadi arti tahap tidak bergantung pada warna.

## Keputusan arsitektur

- [ADR-001: Aturan tahap di write()](adr/001-satu-pintu.md)
- [ADR-002: Mendampingi OJS, hanya membaca](adr/002-hanya-membaca-ojs.md)
- [ADR-003: Linimasa dan susunan halaman buatan sendiri](adr/003-layar-owl-sendiri.md)
- [ADR-004: Kolom urutan bernama position](adr/004-kolom-position.md)
