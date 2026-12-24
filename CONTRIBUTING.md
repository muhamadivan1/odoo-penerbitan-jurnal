# Kontribusi

1. Buat branch dari `main`: `feat/...`, `fix/...`, atau `docs/...`.
2. Tulis teks antarmuka dalam bahasa Inggris, lalu tambahkan terjemahannya di `i18n/id.po`. Komentar kode memakai bahasa Indonesia.
3. Sertakan tes untuk setiap perubahan aturan.
4. Jalankan pemeriksaan di [docs/TESTING.md](docs/TESTING.md).
5. Pakai format [Conventional Commits](https://www.conventionalcommits.org/id/v1.0.0/), lalu buat Pull Request.

Memperbarui berkas terjemahan setelah menambah teks:

```bash
python odoo/odoo-bin i18n export -c odoo.conf -d <database> -l pot id jurnal_base
```
