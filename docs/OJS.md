# Integrasi OJS

## Cara kerja

```mermaid
sequenceDiagram
    participant C as Cron tiap 6 jam atau tombol
    participant O as Odoo
    participant J as OJS 3.4
    C->>O: _ojs_sync()
    loop 50 naskah per halaman
        O->>J: GET /api/v1/submissions?stageIds=4,5&status=1
        J-->>O: items, itemsMax
        O->>J: GET /api/v1/submissions/{id}/publications/{pid}
        J-->>O: judul, abstrak, penulis
    end
    O->>O: buat atau perbarui naskah
```

Tahap 4 adalah Copyediting dan tahap 5 adalah Production. Status 1 berarti masih berjalan.

## Mengaktifkan

1. Di OJS, buka profil pengguna, tab **API Key**, lalu buat kunci. Pakai akun yang bisa melihat naskah jurnal itu.
2. Di Odoo, buka jurnal, tab **OJS**. Isi alamat seperti `https://jurnal.example.ac.id/index.php/jti` dan kuncinya.
3. Tekan **Sinkron dari OJS**.

## Mencoba tanpa OJS

```bash
python scripts/ojs_tiruan.py
```

Alamat dan kuncinya tertulis di awal berkas itu.

## Yang sudah dan belum terbukti

Bentuk permintaan dan jawabannya dicocokkan dengan kode sumber `pkp-lib` cabang `stable-3_4_0`, lalu diuji dengan server tiruan. **Modul ini belum pernah dihubungkan ke OJS sungguhan.** Uji dulu dengan OJS percobaan sebelum dipakai. Versi 3.3 dan 3.5 belum diperiksa.
