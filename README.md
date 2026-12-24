# Penerbitan Jurnal untuk Odoo 19

[![CI](https://github.com/muhamadivan1/odoo-penerbitan-jurnal/actions/workflows/ci.yml/badge.svg)](https://github.com/muhamadivan1/odoo-penerbitan-jurnal/actions/workflows/ci.yml)
![Odoo 19.0](https://img.shields.io/badge/Odoo-19.0-714B67)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB)
![Lisensi LGPL-3](https://img.shields.io/badge/lisensi-LGPL--3-blue)

Enam modul Odoo untuk dapur penerbitan jurnal ilmiah: pembagian kerja penyuntingan dan layout, pemeriksaan otomatis PDF hasil LaTeX, koreksi penulis langsung di halaman, susunan halaman edisi, biaya publikasi, dan honor tim. Modul ini **mendampingi OJS**, bukan menggantikannya. Pengiriman naskah dan review tetap di OJS.

**Coba simulasinya:** <https://muhamadivan1.github.io/odoo-penerbitan-jurnal/>. Simulasi berjalan di browser tanpa server dan meniru aturan modul. Tampilan Odoo aslinya ada pada tangkapan layar di bawah.

![Beranda di Odoo](docs/screenshots/01-beranda.png)

## Masalah yang diselesaikan

| Masalah di lapangan | Cara modul menanganinya |
| --- | --- |
| Tugas dan tenggat produksi dicatat di spreadsheet dan email | Pekerjaan dibuat otomatis saat naskah pindah tahap, diberikan ke orang dengan antrean terpendek |
| Sitasi yang belum ada atau huruf yang tidak tertanam baru ketahuan setelah terbit | PDF dan log LaTeX diperiksa saat diunggah. Yang gagal tidak bisa dikirim ke penulis |
| Koreksi penulis datang lewat pesan: "halaman 3, baris agak bawah" | Penulis mengeklik titiknya di halaman, tanpa membuat akun |
| Satu naskah bertambah halaman, semua nomor di belakangnya harus dihitung ulang | Nomor halaman seluruh edisi mengalir sendiri |
| Baru sadar edisi terlambat menjelang tanggal terbit | Beranda menghitung perkiraan siap dari antrean kerja yang sebenarnya |

Masalah pertama juga diakui pengembang OJS. PKP menulis bahwa pada OJS 3.5 ke bawah, tugas dan tenggat [umumnya dikelola di luar OJS](https://pkp.sfu.ca/?p=15985). OJS 3.6 menambahkan fitur tugas, jadi nilai modul ini ada pada pemeriksaan PDF, beban tim, susunan halaman, dan keuangannya.

## Modul

| Modul | Isi |
| --- | --- |
| `jurnal_base` | Jurnal, edisi, naskah, penulis, nomor halaman, DOI, sitasi |
| `jurnal_produksi` | Pekerjaan, tim, bukti cetak, pemeriksaan otomatis, susunan halaman, linimasa |
| `jurnal_portal_penulis` | Penulis memeriksa dan mengoreksi bukti cetak |
| `jurnal_keuangan` | Biaya publikasi (APC) dan honor tim |
| `jurnal_ojs` | Membaca naskah yang diterima dari OJS 3.4 |
| `jurnal_beranda` | Halaman awal, peluncur layar, dan data contoh |

## Tangkapan layar

| Susunan halaman edisi | Linimasa tim |
| --- | --- |
| ![Susunan halaman](docs/screenshots/02-susunan-halaman.png) | ![Linimasa](docs/screenshots/03-linimasa.png) |
| **Papan naskah** | **Pemeriksaan otomatis** |
| ![Papan naskah](docs/screenshots/04-papan-naskah.png) | ![Pemeriksaan](docs/screenshots/06-pemeriksaan-otomatis.png) |
| **Penulis menandai koreksi** | **Layout editor memperbaiki** |
| ![Portal penulis](docs/screenshots/13-portal-bukti-cetak.png) | ![Koreksi penulis](docs/screenshots/11-koreksi-penulis.png) |

## Teknologi

Odoo 19 Community (ORM, QWeb, OWL, portal), Python 3.12, PostgreSQL 16, pdf.js dan Chart.js bawaan Odoo, LaTeX untuk naskah contoh, Docker Compose, GitHub Actions.

## Menjalankan dengan Docker

```bash
cp .env.example .env          # lalu ganti password di dalamnya
docker compose run --rm odoo odoo -d jurnal -i jurnal_beranda --with-demo --load-language id_ID --stop-after-init
docker compose up -d
```

Buka <http://localhost:8069/odoo?db=jurnal>. Cara tanpa Docker ada di [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

| Peran | Login | Peran | Login |
| --- | --- | --- | --- |
| Redaktur pelaksana | `nadia` | Penyunting | `bima` |
| Layout editor | `raka`, `sekar` | Penyunting dan proofreader | `tania` |
| Keuangan | `yuni` | Penulis (portal) | `penulis` |

Password sama dengan login. Akun ini hanya ada bila data contoh dipasang. Jangan memasang data contoh di server sungguhan.

## Pengujian

107 tes Odoo dengan cakupan baris Python 96%, termasuk tes yang membuka Chrome sungguhan. Rinciannya di [docs/TESTING.md](docs/TESTING.md).

## Dokumentasi

| Dokumen | Isi |
| --- | --- |
| [PRD](docs/PRD.md) | Kebutuhan, aturan bisnis, kriteria penerimaan |
| [Arsitektur](docs/ARCHITECTURE.md) | Hubungan antarmodul dan alur bukti cetak |
| [Database](docs/DATABASE.md) | ERD, constraint, kolom turunan |
| [UML](docs/UML.md) | Use case, class, state, sequence |
| [BPMN](docs/BPMN.md) | Proses bisnis as-is dan to-be |
| [Integrasi OJS](docs/OJS.md) | Cara sinkron dan batasannya |
| [Pengujian](docs/TESTING.md) | Strategi dan hasil tes |
| [UAT](docs/UAT.md) | Skenario uji penerimaan per peran |
| [Keamanan](docs/SECURITY.md) | Hak akses dan perlindungan |
| [Deployment](docs/DEPLOYMENT.md) | Lokal, Docker, server |
| [Panduan pengguna](docs/USER_GUIDE.md) | Langkah per peran |
| [Panduan wawancara](docs/INTERVIEW_GUIDE.md) | Penjelasan keputusan teknis |
| [ADR](docs/adr) | Catatan keputusan arsitektur |

## Lisensi

[LGPL-3](LICENSE), sama dengan Odoo Community. Proyek portofolio oleh [Muhamad Ivan Fadilah](https://github.com/muhamadivan1), tidak berafiliasi dengan Odoo S.A. maupun Public Knowledge Project. Penerbit, jurnal, penulis, dan isi naskah contoh semuanya fiktif. ISSN `0000-xxxx` dan awalan DOI `10.5555` hanya untuk contoh.
