# Pengujian

## Ringkasan

| Berkas | Jumlah | Yang diperiksa |
| --- | --- | --- |
| `jurnal_base/test_article.py` | 12 | Perpindahan tahap, hak, DOI, sitasi APA, multi-perusahaan |
| `jurnal_base/test_issue.py` | 8 | Nomor halaman, urutan, syarat terbit |
| `jurnal_base/test_journal.py` | 4 | Angka pemeriksa ISSN, edisi berikutnya |
| `jurnal_produksi/test_galley.py` | 18 | Unggah, versi, pemeriksaan, jawaban penulis, pengingat, penguncian |
| `jurnal_produksi/test_job.py` | 13 | Pembagian beban, hari kerja, libur, jadwal, perkiraan siap |
| `jurnal_produksi/test_preflight.py` | 5 | Membaca PDF dan log LaTeX, termasuk baris log yang terpotong |
| `jurnal_produksi/test_screens.py` | 4 | Susunan halaman dan linimasa di Chrome |
| `jurnal_portal_penulis/test_portal.py` | 14 | Token, CSRF, akses orang lain, klik di halaman |
| `jurnal_keuangan/test_finance.py` | 11 | Faktur, potongan, honor, syarat lunas |
| `jurnal_ojs/test_ojs.py` | 11 | Impor, sinkron ulang, galat, kunci API |
| `jurnal_beranda/test_home.py` | 7 | Isi beranda per peran, klik di Chrome |
| **Total** | **107** | Cakupan baris Python 96% |

Hasil tersebut dari Odoo 19.0, Python 3.12, dan PostgreSQL 16.

## Menjalankan

```bash
python odoo/odoo-bin --addons-path=odoo/addons,odoo/odoo/addons,. \
  -d tes -i jurnal_beranda --stop-after-init \
  --test-tags 
```

Satu tes saja:

```bash
--test-tags /jurnal_produksi:TestJob.test_company_holidays_are_skipped
```

Tes yang membuka browser butuh Google Chrome dan `websocket-client`. Tanpa keduanya, Odoo melewati tes itu.

Pemeriksaan kode:

```bash
pip install -r requirements-dev.txt
ruff check . && ruff format --check .
pylint --load-plugins=pylint_odoo --disable=all --enable=odoolint --disable=C8101,C8112 jurnal_*
```

## Prinsip

- Data disiapkan sebagai superuser, tindakan dijalankan dengan `with_user(...)` sesuai peran.
- Tes hak akses mencoba jalur RPC, bukan hanya tombol.
- Tes portal memakai permintaan HTTP sungguhan.
- Tes OJS memakai jawaban tiruan, jadi tidak butuh jaringan.

## Kesalahan yang ditemukan saat pengembangan

| Temuan | Perbaikan |
| --- | --- |
| Menyeret kartu di papan ikut mengacak nomor halaman | Kolom urutan diganti nama, lihat [ADR-004](adr/004-kolom-position.md) |
| Kartu tidak bisa pindah kolom, padahal tidak ada galat | Odoo menambahkan kolom tahap sebagai readonly. Kolomnya ditulis sendiri di tampilan |
| Portal tampil tanpa gaya sama sekali | Satu fungsi `min()` di SCSS tidak bisa dikompilasi. Tes browser kini memeriksa gayanya |
| Teks JavaScript di portal tetap berbahasa Inggris | Modul didaftarkan ke terjemahan frontend |
| Naskah yang dipindah sekaligus menumpuk di satu orang | Beban dihitung ulang sebelum memilih pelaksana |
| Kenaikan tarif ikut mengubah naskah yang baru dibuat | Biaya dihitung saat record dibuat, bukan saat disimpan |

## Yang belum diuji otomatis

- OJS sungguhan. Lihat [OJS.md](OJS.md).
- Pengiriman email lewat server SMTP. Tes hanya memastikan email dibuat.
- `docker-compose.yml`. Container belum pernah dijalankan saat modul ini dibuat.
- Seretan memakai jari di ponsel.
