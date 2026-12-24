# Deployment

## Lokal tanpa Docker

Kebutuhan: Python 3.12, PostgreSQL 16, dan Git. Di Windows, cara termudah adalah WSL dengan Ubuntu 24.04.

```bash
git clone --depth 1 --branch 19.0 https://github.com/odoo/odoo.git
git clone https://github.com/muhamadivan1/odoo-penerbitan-jurnal.git

sudo apt install -y python3-venv python3-dev build-essential postgresql libpq-dev libldap2-dev libsasl2-dev
sudo -u postgres createuser --createdb $USER

python3 -m venv venv && . venv/bin/activate
pip install -r odoo/requirements.txt

python odoo/odoo-bin --addons-path=odoo/addons,odoo/odoo/addons,odoo-penerbitan-jurnal \
  -d jurnal -i jurnal_beranda --with-demo --load-language id_ID
```

Buka <http://localhost:8069>. Setelah mengubah kode Python atau XML, jalankan ulang dengan `-u jurnal_base`. Modul lain ikut diperbarui karena bergantung padanya.

## Pengaturan awal

Untuk pemakaian tanpa data contoh, isi berurutan di menu **Konfigurasi**:

1. **Jurnal**: singkatan, ISSN, awalan DOI, ukuran halaman, biaya, dan tarif honor.
2. **Tim Produksi**: siapa mengerjakan apa, dan berapa halaman per hari.
3. **Daftar Periksa Layout**: sesuaikan dengan gaya selingkung.
4. Hari libur bersama di kalender kerja perusahaan, supaya tenggat melewatinya.

## Docker

```bash
cp .env.example .env
docker compose run --rm odoo odoo -d jurnal -i jurnal_beranda --with-demo --load-language id_ID --stop-after-init
docker compose up -d
```

Password PostgreSQL disimpan saat volume pertama kali dibuat. Untuk menggantinya di lingkungan lokal, hapus volume dengan `docker compose down -v`. Perintah itu juga menghapus datanya.

## Server sungguhan

`docker-compose.yml` di repo ini untuk lingkungan lokal. Untuk server, siapkan juga:

- [ ] HTTPS lewat reverse proxy dan `proxy_mode = True`
- [ ] `web.base.url` yang benar, karena tautan penulis memakai alamat itu
- [ ] `admin_passwd` yang kuat dan `list_db = False`
- [ ] `workers` lebih dari 0 dan jalur `/websocket` diteruskan ke port gevent
- [ ] Batas unggah di reverse proxy minimal 35 MB
- [ ] Server email keluar, supaya bukti cetak sampai ke penulis
- [ ] Cadangan harian untuk database **dan** filestore, karena PDF ada di filestore
- [ ] Tanpa data contoh

## Membuat ulang naskah contoh

PDF contoh dibuat dengan LaTeX. Berkasnya sudah ada di repo, jadi langkah ini hanya perlu bila ingin mengubahnya:

```bash
python contoh/latex/buat_contoh.py
```
