# UML

## Use case

```mermaid
flowchart LR
    R((Redaktur))
    S((Penyunting))
    L((Layout editor))
    P((Penulis))
    K((Keuangan))
    O((OJS))
    R --> u1([Menyusun edisi dan urutan halaman])
    R --> u2([Mengatur jadwal tim])
    R --> u3([Menerbitkan edisi])
    R --> u4([Memberi potongan biaya])
    S --> u5([Menyelesaikan penyuntingan])
    L --> u6([Mengunggah dan memeriksa bukti cetak])
    L --> u7([Menandai koreksi selesai])
    P --> u8([Menandai koreksi di halaman])
    P --> u9([Menyetujui bukti cetak])
    K --> u10([Menagih biaya publikasi])
    K --> u11([Membuat tagihan honor])
    O --> u12([Menyediakan naskah yang diterima])
```

## Class

```mermaid
classDiagram
    class Journal {
        +code
        +doi_prefix
        +trim_width
        +proof_days
        +action_ojs_sync()
    }
    class Issue {
        +volume
        +number
        +start_page
        +forecast_date
        +reorder_articles(ids)
        +get_flatplan_data()
        +action_publish()
        #_check_publish()
    }
    class Article {
        +stage
        +position
        +first_page
        +write(vals)
        #_check_stage_change(new)
        #_on_stage_changed(old)
    }
    class Job {
        +kind
        +round
        +reschedule(user, start, deadline)
        +get_timeline_data(start, days)
        #_open_for(article, kind)
        #_finish(state)
    }
    class Member {
        +pages_per_day
        +load_days
        #_suggest(kind, company)
        #_plan(company, start, days)
    }
    class Galley {
        +version
        +state
        +action_send()
        +action_run_checks()
        #_answer(partner, approve, note)
    }
    class Mark {
        +page
        +x
        +y
        +body
    }
    class Check {
        +result
        +is_manual
    }
    class Fee {
        +quantity
        +rate
        +action_create_bills()
    }
    Journal "1" --> "*" Issue
    Issue "1" --> "*" Article
    Article "1" --> "*" Job
    Article "1" --> "*" Galley
    Galley "1" --> "*" Mark
    Galley "1" --> "*" Check
    Job ..> Member : memilih pelaksana
    Job "1" --> "0..1" Fee
```

## State naskah

```mermaid
stateDiagram-v2
    [*] --> Diterima
    Diterima --> Penyuntingan
    Penyuntingan --> Layout
    Layout --> BuktiCetak: semua pemeriksaan lolos
    BuktiCetak --> Layout: penulis mengirim koreksi
    BuktiCetak --> SiapTerbit: penulis menyetujui
    SiapTerbit --> Layout: ditemukan kesalahan
    SiapTerbit --> Terbit: edisi diterbitkan
    Diterima --> Ditarik
    Penyuntingan --> Ditarik
    Layout --> Ditarik
    BuktiCetak --> Ditarik
    SiapTerbit --> Ditarik
    Ditarik --> Diterima: dipulihkan
    Terbit --> [*]
```

## State bukti cetak

```mermaid
stateDiagram-v2
    [*] --> Draf: PDF diunggah
    Draf --> DiPenulis: dikirim
    Draf --> Diganti: versi baru diunggah
    DiPenulis --> Koreksi
    DiPenulis --> Disetujui
    Disetujui --> Koreksi: dibuka lagi oleh redaktur
    Koreksi --> [*]
    Disetujui --> [*]
    Diganti --> [*]
```

## Sequence: dari unggah sampai disetujui

```mermaid
sequenceDiagram
    actor L as Layout editor
    actor P as Penulis
    participant G as galley
    participant F as preflight
    participant A as article
    participant J as job
    L->>G: create(pdf, log)
    G->>F: read_pdf(), read_latex_log()
    F-->>G: halaman, huruf, sitasi
    G->>A: page_count baru, nomor halaman bergeser
    L->>G: action_send()
    G->>A: write(stage: proof)
    A->>G: _check_sendable()
    A->>J: tutup layout, buka proofreading
    G-->>P: email berisi tautan
    P->>G: tandai koreksi
    P->>G: _answer()
    alt ada koreksi
        G->>A: write(stage: layout)
        A->>J: putaran baru, orang yang sama
    else disetujui
        G->>A: write(stage: ready)
        A->>A: buat DOI
    end
```
