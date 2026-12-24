# Database

Tabel dibuat oleh ORM Odoo. Diagram hanya memuat kolom yang penting untuk memahami relasinya.

```mermaid
erDiagram
    JURNAL_JOURNAL ||--o{ JURNAL_ISSUE : menerbitkan
    JURNAL_JOURNAL ||--o{ JURNAL_ARTICLE : menerima
    JURNAL_ISSUE |o--o{ JURNAL_ARTICLE : memuat
    JURNAL_ARTICLE ||--o{ JURNAL_ARTICLE_AUTHOR : ditulis
    JURNAL_ARTICLE_AUTHOR }o--|| RES_PARTNER : adalah
    JURNAL_ARTICLE ||--o{ JURNAL_JOB : dikerjakan
    JURNAL_JOB }o--o| RES_USERS : ditugaskan
    JURNAL_MEMBER }o--|| RES_USERS : adalah
    JURNAL_ARTICLE ||--o{ JURNAL_GALLEY : dicetak
    JURNAL_GALLEY ||--o{ JURNAL_CHECK : diperiksa
    JURNAL_GALLEY ||--o{ JURNAL_MARK : dikoreksi
    JURNAL_ARTICLE |o--o| ACCOUNT_MOVE : ditagih
    JURNAL_JOB ||--o| JURNAL_FEE : menghasilkan
    JURNAL_FEE }o--o| ACCOUNT_MOVE : dibayar

    JURNAL_ARTICLE {
        int id PK
        varchar code
        varchar stage
        int position
        int page_count
        int first_page
        int last_page
        varchar doi
        int ojs_id
    }
    JURNAL_JOB {
        int id PK
        varchar kind
        int round
        varchar state
        date date_start
        date date_deadline
        date done_on
    }
    JURNAL_GALLEY {
        int id PK
        int version
        varchar checksum
        varchar state
        date answer_due
        varchar access_token
    }
    JURNAL_MARK {
        int id PK
        int page
        numeric x
        numeric y
        text body
        varchar state
    }
```

Posisi koreksi (`x` dan `y`) disimpan sebagai pecahan 0 sampai 1 dari ukuran halaman. Tandanya tetap tepat di layar ponsel maupun monitor besar.

## Constraint

| Tabel | Constraint | Gunanya |
| --- | --- | --- |
| `jurnal_journal` | `UNIQUE (code, company_id)` | Singkatan jurnal tidak ganda |
| `jurnal_issue` | `UNIQUE (journal_id, volume, number)` | Satu edisi per nomor |
| `jurnal_article` | `UNIQUE (doi)` | DOI tidak ganda |
| `jurnal_article` | `UNIQUE (journal_id, ojs_id)` bila `ojs_id` terisi | Sinkron berulang tidak menggandakan naskah |
| `jurnal_article_author` | `UNIQUE (article_id, partner_id)` | Penulis tidak tercantum dua kali |
| `jurnal_galley` | `UNIQUE (article_id, version)` | Dua unggahan bersamaan tidak berebut nomor versi |
| `jurnal_job` | `CHECK (date_deadline >= date_start)` | Jadwal masuk akal |
| `jurnal_fee` | `UNIQUE (job_id)` | Satu pekerjaan, satu honor |

## Kolom turunan yang disimpan

| Kolom | Dihitung ulang saat |
| --- | --- |
| `first_page`, `last_page` | Urutan, jumlah halaman, tahap, atau halaman pertama edisi berubah |
| `open_job_id`, `assigned_id`, `date_deadline` | Status pekerjaan berubah |
| `apc_state` | Status faktur atau pembayarannya berubah |
| `jurnal_job.pages` | Jumlah halaman naskah berubah, dan berhenti setelah pekerjaan selesai |

Terlambat atau tidaknya pekerjaan tidak disimpan, karena jawabannya berubah setiap hari tanpa ada yang mengubah data.
