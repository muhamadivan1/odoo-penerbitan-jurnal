# Panduan Upload ke GitHub

Panduan ini berisi **14 commit** dengan format [Conventional Commits](https://www.conventionalcommits.org/id/v1.0.0/), dikelompokkan per bagian: fondasi repo, lalu satu per satu modulnya beserta tes, simulasi, CI/Docker, dan dokumentasi. Semuanya ada dalam **satu blok** yang bisa disalin sekaligus, dari `git init` sampai push dan tag rilis `v1.0.0`.

## 1. Persiapan (sekali saja)

1. Pastikan Git sudah terpasang: `git --version`.
2. Atur identitas Git bila belum pernah:

    ```bash
    git config --global user.name "Muhamad Ivan Fadilah"
    git config --global user.email "email-anda@contoh.com"
    ```

3. Buka [github.com/new](https://github.com/new) (akun `muhamadivan1`) dan isi formulirnya:

    **Repository name**

    ```text
    odoo-penerbitan-jurnal
    ```

    **Description**

    ```text
    Enam modul Odoo 19 untuk produksi jurnal ilmiah, pendamping OJS: pembagian kerja tim, pemeriksaan PDF LaTeX, koreksi penulis langsung di halaman, susunan halaman edisi, linimasa, biaya publikasi, dan honor.
    ```

    | Kolom lain                      | Pilihan                                               |
    | ------------------------------- | ----------------------------------------------------- |
    | Visibility                      | **Public** (agar perekrut bisa melihat, Pages gratis) |
    | Add README                      | **Off**, sudah ada di proyek                          |
    | Add .gitignore                  | **No .gitignore**, sudah ada di proyek                |
    | Add license                     | **No license**, sudah ada di proyek (LGPL-3)          |

    Klik **Create repository**. Repo harus tetap kosong sampai blok di langkah 2 dijalankan.

4. Ekstrak ZIP, lalu buka terminal **di dalam folder `odoo-penerbitan-jurnal`**. Di Windows disarankan memakai **Git Bash** (klik kanan di folder → _Open Git Bash here_).
5. Pastikan **tidak ada** folder `.git` di dalamnya (ZIP ini memang tidak menyertakannya). `.env`, `odoo.conf`, dan `__pycache__/` sudah diabaikan oleh `.gitignore`.

## 2. Salin dan Jalankan Blok Ini

```bash
git init
git branch -M main

git add .editorconfig .gitattributes .gitignore LICENSE requirements-dev.txt ruff.toml
git commit -m "chore: initial repository setup"

git add jurnal_base/__init__.py jurnal_base/__manifest__.py jurnal_base/data jurnal_base/i18n jurnal_base/models jurnal_base/security jurnal_base/static jurnal_base/views
git commit -m "feat(base): add journals, issues, articles and page numbering"

git add jurnal_base/tests
git commit -m "test: cover stages, page numbers and citations"

git add jurnal_produksi/__init__.py jurnal_produksi/__manifest__.py jurnal_produksi/data jurnal_produksi/i18n jurnal_produksi/models jurnal_produksi/security jurnal_produksi/tools jurnal_produksi/views jurnal_produksi/static/description
git commit -m "feat(production): add jobs, proofs and automatic pdf checks"

git add jurnal_produksi/static/src
git commit -m "feat(production): add flatplan, team timeline and proof viewer"

git add jurnal_produksi/tests
git commit -m "test: cover workload, proof workflow and latex log parsing"

git add jurnal_portal_penulis
git commit -m "feat(portal): let authors mark corrections on the page"

git add jurnal_keuangan
git commit -m "feat(finance): add publication fees and team fees"

git add jurnal_ojs scripts
git commit -m "feat(ojs): read accepted articles from ojs 3.4"

git add jurnal_beranda/__init__.py jurnal_beranda/__manifest__.py jurnal_beranda/i18n jurnal_beranda/models jurnal_beranda/static jurnal_beranda/views jurnal_beranda/tests
git commit -m "feat(home): add start page with app launcher"

git add contoh jurnal_beranda/demo
git commit -m "chore(demo): add sample issue typeset with latex"

git add demo
git commit -m "feat(demo): add interactive browser simulation"

git add .github docker-compose.yml .env.example
git commit -m "ci: add github actions, dependabot and docker compose"

git add README.md CHANGELOG.md CONTRIBUTING.md PANDUAN_GITHUB.md docs
git commit -m "docs: add readme, prd, architecture, uml, bpmn, uat and guides"

git remote add origin https://github.com/muhamadivan1/odoo-penerbitan-jurnal.git
git push -u origin main
git tag -a v1.0.0 -m "Penerbitan Jurnal v1.0.0"
git push origin v1.0.0
```

Saat `git push` pertama, GitHub akan meminta login. Gunakan login lewat browser yang muncul atau Personal Access Token sebagai password.

Cek hasilnya dengan `git log --oneline`: harus ada 14 baris, dan `git status` harus bersih.

## 3. Setelah Push

1. **Aktifkan demo online**: buka **Settings → Pages → Build and deployment → Source: GitHub Actions**. Lalu buka tab **Actions**, pilih workflow **Demo (GitHub Pages)**, klik **Run workflow**. Setelah selesai, demo tersedia di `https://muhamadivan1.github.io/odoo-penerbitan-jurnal/`.
2. Tab **Actions** juga menjalankan workflow **CI** (ruff, pylint-odoo, dan 107 tes di Odoo 19 dengan PostgreSQL). Titik kuning berarti masih berjalan; tunggu sampai centang hijau.
3. Dependabot akan membuat PR pembaruan GitHub Actions sesekali. Bila CI-nya hijau, cukup klik **Merge pull request**.
4. Lengkapi bagian **About**: di halaman utama repo, klik ikon roda gigi di kanan atas, lalu isi:

    **Description**: sudah terisi dari langkah 1.3. Bila masih kosong, salin lagi teksnya dari sana.

    **Website**

    ```text
    https://muhamadivan1.github.io/odoo-penerbitan-jurnal/
    ```

    **Topics** (tempel satu per satu, tekan spasi atau Enter setelah tiap kata)

    ```text
    odoo odoo-19 odoo-module erp academic-journal publishing ojs latex pdfjs python postgresql owl editorial-workflow
    ```

    Hilangkan centang **Packages** dan **Deployments** bila ingin tampilan lebih ringkas, lalu klik **Save changes**.
5. Buat **Release** dari tag `v1.0.0` dan salin isi `CHANGELOG.md` sebagai catatan rilis.
6. _Pin_ repository ini di profil GitHub agar mudah dilihat perekrut.

## 4. Ringkasan Commit

| No | Pesan commit | Jumlah file |
| --- | --- | --- |
| 1 | `chore: initial repository setup` | 6 |
| 2 | `feat(base): add journals, issues, articles and page numbering` | 19 |
| 3 | `test: cover stages, page numbers and citations` | 5 |
| 4 | `feat(production): add jobs, proofs and automatic pdf checks` | 26 |
| 5 | `feat(production): add flatplan, team timeline and proof viewer` | 10 |
| 6 | `test: cover workload, proof workflow and latex log parsing` | 6 |
| 7 | `feat(portal): let authors mark corrections on the page` | 14 |
| 8 | `feat(finance): add publication fees and team fees` | 17 |
| 9 | `feat(ojs): read accepted articles from ojs 3.4` | 15 |
| 10 | `feat(home): add start page with app launcher` | 22 |
| 11 | `chore(demo): add sample issue typeset with latex` | 20 |
| 12 | `feat(demo): add interactive browser simulation` | 55 |
| 13 | `ci: add github actions, dependabot and docker compose` | 5 |
| 14 | `docs: add readme, prd, architecture, uml, bpmn, uat and guides` | 36 |

## 5. Bila Terjadi Masalah

| Pesan | Solusi |
| --- | --- |
| Teks yang di-paste tercampur / `nothing added to commit` berulang | Terminal kewalahan menerima paste. Hapus riwayat dengan `rm -rf .git`, simpan blok di atas ke file `../commit-jurnal.sh` (di luar folder proyek), lalu jalankan `bash ../commit-jurnal.sh` |
| `remote origin already exists` | `git remote set-url origin https://github.com/muhamadivan1/odoo-penerbitan-jurnal.git` |
| `failed to push some refs` (repo GitHub tidak kosong) | Hapus repo lalu buat ulang tanpa README, atau `git pull --rebase origin main` lalu push lagi |
| `pathspec ... did not match any files` | Terminal tidak berada di folder root proyek. Jalankan `cd odoo-penerbitan-jurnal` dulu |
| `Author identity unknown` | Jalankan langkah 1.2 lalu ulangi blok mulai dari baris `git add` yang gagal |
| Halaman Pages 404 | Pastikan langkah 3.1 sudah dilakukan dan workflow **Demo (GitHub Pages)** sudah hijau |

## 6. Alur Kerja Selanjutnya (fitur baru)

```bash
git switch -c feat/ekspor-crossref
# ... ubah kode, lalu jalankan pemeriksaan:
ruff check . && ruff format --check .
# lalu tes Odoo, perintahnya ada di docs/TESTING.md
git add .
git commit -m "feat(base): export crossref deposit xml"
git push -u origin feat/ekspor-crossref
```

Lalu buat Pull Request di GitHub, tunggu CI hijau, dan merge.
