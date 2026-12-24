"""Buat PDF dan log LaTeX untuk data contoh. Jalankan: python buat_contoh.py

Semua judul, nama, angka, dan rujukan di sini fiktif. Hasilnya disimpan di jurnal_beranda/demo/berkas/.
"""

import itertools
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE.parents[1] / "jurnal_beranda" / "demo" / "berkas"

# kunci, judul, penulis, objek kajian, pendekatan, jumlah bagian isi, halaman awal
ARTICLES = [
    (
        "antrean",
        "Perancangan Sistem Antrean Layanan Akademik Berbasis Web",
        ["Raditya Mahesa", "Sinta Purnama"],
        "layanan akademik",
        "pengembangan bertahap",
        5,
        1,
    ),
    (
        "arsip",
        "Pengelolaan Arsip Digital pada Kantor Desa dengan Klasifikasi Otomatis",
        ["Galih Permadi", "Wulan Safitri", "Anton Gunadi"],
        "arsip kantor desa",
        "klasifikasi teks",
        6,
        6,
    ),
    (
        "presensi",
        "Presensi Perkuliahan Menggunakan Kode QR yang Berganti Berkala",
        ["Mira Lestari", "Yoga Prakoso"],
        "presensi perkuliahan",
        "purwarupa",
        4,
        12,
    ),
    (
        "irigasi",
        "Pemantauan Kelembapan Tanah untuk Irigasi Kebun Sayur Skala Kecil",
        ["Hendra Saputra", "Laras Ayuningtyas"],
        "irigasi kebun sayur",
        "pengukuran lapangan",
        5,
        16,
    ),
    (
        "pasar",
        "Aplikasi Pencatatan Kios untuk Pengelola Pasar Tradisional",
        ["Rizal Maulana", "Dina Oktaviani"],
        "pencatatan kios pasar",
        "rancangan berpusat pengguna",
        5,
        21,
    ),
    ("sensor", "Integrasi Data Sensor dari Beberapa Merek dalam Satu Antarmuka", ["Arga Wicaksana", "Nadya Kirana"], "data sensor", "pemetaan skema", 6, 26),
    (
        "ruang",
        "Penjadwalan Ruang Kelas dengan Algoritma Genetika Sederhana",
        ["Bayu Ramadhan", "Citra Melati", "Eko Santosa"],
        "jadwal ruang kelas",
        "algoritma genetika",
        5,
        32,
    ),
    ("ulasan", "Pengelompokan Ulasan Pengguna Aplikasi Transportasi Kota", ["Farah Nabila", "Iqbal Hakim"], "ulasan pengguna", "pengelompokan teks", 6, 37),
    (
        "gudang",
        "Peramalan Kebutuhan Stok Gudang Kecil dari Data Penjualan Harian",
        ["Joko Prasetya", "Kartika Dewi"],
        "stok gudang kecil",
        "peramalan deret waktu",
        5,
        43,
    ),
    (
        "akses",
        "Evaluasi Aksesibilitas Situs Pemerintah Daerah bagi Pembaca Layar",
        ["Lukman Arif", "Maya Puspita"],
        "aksesibilitas situs",
        "pemeriksaan otomatis dan manual",
        6,
        53,
    ),
    (
        "cadangan",
        "Strategi Pencadangan Basis Data untuk Usaha dengan Satu Server",
        ["Oka Mahardika", "Putri Handayani"],
        "pencadangan basis data",
        "simulasi kegagalan",
        5,
        48,
    ),
    (
        "koperasi",
        "Kesiapan Koperasi Simpan Pinjam dalam Pencatatan Digital",
        ["Ratih Wulandari", "Surya Atmaja"],
        "pencatatan koperasi",
        "survei dan wawancara",
        6,
        1,
    ),
]

PARAGRAPHS = [
    "Perhatian terhadap {o} meningkat seiring bertambahnya layanan yang berpindah ke bentuk digital. Banyak pengelola sudah memiliki data, tetapi data itu tersebar di beberapa berkas dan sulit dibandingkan dari waktu ke waktu.",
    "Kajian ini memakai pendekatan {m} karena masalahnya melibatkan orang, aturan, dan alat sekaligus. Setiap keputusan rancangan dicatat bersama alasannya supaya dapat diperiksa kembali oleh pihak lain.",
    "Pengamatan awal dilakukan selama dua pekan. Catatan lapangan dibaca ulang oleh dua orang secara terpisah, lalu perbedaan penafsirannya dibahas sampai diperoleh kesepakatan.",
    "Kendala yang paling sering muncul adalah isian ganda. Petugas menulis hal yang sama pada dua tempat, sehingga perbaikan di satu tempat tidak selalu sampai ke tempat lainnya.",
    "Rancangan dibagi menjadi tiga lapisan, yaitu masukan, pengolahan, dan penyajian. Pembagian ini memudahkan pengujian karena setiap lapisan dapat diganti tanpa mengubah lapisan lainnya.",
    "Pada konteks {o}, ketepatan waktu sama pentingnya dengan kelengkapan. Data yang lengkap namun terlambat tidak lagi membantu petugas mengambil keputusan pada hari itu.",
    "Pengujian memakai data contoh yang disusun khusus untuk naskah ini. Karena itu, angka pada tabel dan gambar hanya memperlihatkan cara penyajian dan tidak menggambarkan keadaan sebenarnya.",
    "Hasil percobaan menunjukkan pola yang serupa pada setiap kelompok. Selisih antarkelompok lebih banyak disebabkan oleh kelengkapan isian dibandingkan oleh cara pengolahan.",
    "Pengguna meminta penjelasan singkat di samping setiap isian. Setelah penjelasan ditambahkan, pertanyaan kepada petugas berkurang dan waktu pengisian menjadi lebih merata.",
    "Batasan kajian ini adalah jumlah lokasi yang sedikit. Penerapan {m} di tempat lain memerlukan penyesuaian istilah, jam layanan, dan pembagian tugas.",
    "Aturan penamaan dibuat sependek mungkin agar mudah diingat. Setiap perubahan aturan diberi tanggal berlaku, sehingga data lama tetap dapat dibaca dengan aturan yang sesuai.",
    "Pembahasan dengan pengelola menghasilkan dua usulan. Usulan pertama menyangkut urutan kerja, sedangkan usulan kedua menyangkut siapa yang berwenang memperbaiki isian setelah disimpan.",
]
SECTIONS = ["Pendahuluan", "Tinjauan Pustaka", "Metode", "Perancangan", "Hasil dan Pembahasan", "Evaluasi"]
INKS = {"koperasi": "8C4A86"}


def chart(rng):
    bars = "".join(
        rf"\fill[tinta!{shade}] ({index * 0.95},0) rectangle ++(0.62,{rng.uniform(1, 3):.2f});" for index, shade in enumerate((35, 55, 75, 90, 60, 45, 80))
    )
    return rf"\begin{{figure}}[t]\centering\begin{{tikzpicture}}\foreach \y in {{0,1,2,3}} \draw[gray!30] (-0.2,\y) -- (6.6,\y);{bars}\end{{tikzpicture}}\caption{{Sebaran nilai pada tujuh kelompok data contoh.}}\label{{fig:a}}\end{{figure}}"


def line_chart(rng):
    lines = ""
    for shade in (100, 45):
        points = " -- ".join(f"({x * 0.8:.1f},{rng.uniform(0.4, 1.2) + x * 0.22:.2f})" for x in range(9))
        lines += rf"\draw[tinta!{shade},line width=1.2pt] {points};"
    return rf"\begin{{figure}}[t]\centering\begin{{tikzpicture}}\draw[gray!40] (0,0) grid[step=0.8] (6.4,3.2);{lines}\end{{tikzpicture}}\caption{{Perubahan nilai pada dua kelompok data contoh.}}\end{{figure}}"


def flow():
    """Bagan alur selebar dua kolom."""
    names = ["Masukan", "Pemeriksaan", "Pengolahan", "Penyajian", "Umpan balik"]
    boxes = "".join(
        rf"\node[draw=tinta,fill=tinta!10,minimum width=27mm,minimum height=13mm,font=\sffamily\small] (n{i}) at ({i * 3.45},0) {{{name}}};"
        for i, name in enumerate(names)
    )
    arrows = "".join(rf"\draw[->,tinta,line width=1pt] (n{i}) -- (n{i + 1});" for i in range(len(names) - 1))
    return rf"\begin{{figure*}}[t]\centering\begin{{tikzpicture}}{boxes}{arrows}\draw[->,tinta,line width=1pt] (n4.south) -- ++(0,-0.6) -| (n0.south);\end{{tikzpicture}}\caption{{Alur kerja yang diusulkan.}}\end{{figure*}}"


def table(rng):
    rows = "".join(rf"Kelompok {name} & {rng.randint(20, 60)} & {rng.randint(61, 95)} & {rng.uniform(1, 9):.1f}\\" for name in "ABCDE")
    return rf"\begin{{table}}[t]\centering\small\caption{{Ringkasan data contoh.}}\label{{tab:a}}\begin{{tabular}}{{lrrr}}\toprule Kelompok & Awal & Akhir & Galat\\\midrule {rows}\bottomrule\end{{tabular}}\end{{table}}"


def body(topic, method, parts, rng):
    pool = itertools.cycle(rng.sample(PARAGRAPHS, len(PARAGRAPHS)))
    text = []
    for index, section in enumerate([*SECTIONS[:parts], "Simpulan"]):
        text.append(rf"\section{{{section}}}")
        if index == 1:
            text.append(chart(rng))
        if index == 2:
            text.append(flow())
        if index == 3:
            text.append(table(rng))
        if index == 4:
            text.append(line_chart(rng))
        for step in range(3 if section == "Simpulan" else 21):
            paragraph = next(pool).format(o=topic, m=method)
            if index == 1 and step == 1:
                paragraph += r" Gambaran umumnya dapat dilihat pada Gambar~\ref{fig:a}, dan pendekatan sejenis pernah dibahas sebelumnya~\cite{a,b}."
            if index == 3 and step == 2:
                paragraph += r" Ringkasannya disajikan pada Tabel~\ref{tab:a}. Galat rata-rata dihitung dengan"
                paragraph += r"\begin{equation} E = \frac{1}{n}\sum_{i=1}^{n}\left|\frac{y_i-\hat{y}_i}{y_i}\right| \times 100. \end{equation}"
            text.append(paragraph + "\n")
    return "\n".join(text)


def source(key, title, authors, topic, method, parts, first, broken=False):
    rng = random.Random(key)
    journal, issue = (
        ("Jurnal Ekonomi Kerakyatan Arunika", "Vol. 5 No. 1")
        if key == "koperasi"
        else ("Jurnal Teknologi Informasi Arunika", "Vol. 8 No. 1" if ARTICLES.index(next(a for a in ARTICLES if a[0] == key)) < 5 else "Vol. 8 No. 2")
    )
    short = authors[0].split()[-1] + (" dan " + authors[1].split()[-1] if len(authors) == 2 else " dkk.")
    # Versi rusak: sitasi tanpa rujukan dan satu alamat panjang yang melewati batas kolom
    extra = (
        r"\par Rujukan ini belum ada di daftar pustaka~\cite{belumada}. \mbox{https://contoh.arunika.example.com/data/percobaan/kelompok-a/ringkasan-akhir}"
        if broken
        else ""
    )
    return rf"""\documentclass{{arunika}}
\hypersetup{{pdftitle={{{title}}},pdfauthor={{{", ".join(authors)}}}}}
\jurnal{{{journal}}}\edisi{{{issue}}}\warna{{{INKS.get(key, "2C4A9E")}}}\penulissingkat{{{short}}}
\title{{{title}}}\author{{{", ".join(authors)}}}\afiliasi{{Universitas Arunika, Bandung (contoh)}}
\abstrak{{Naskah ini adalah contoh tata letak dengan isi fiktif. Kajian membahas {topic} dengan pendekatan {method}, mulai dari pengamatan, perancangan, sampai evaluasi terbatas. Data yang ditampilkan disusun khusus untuk contoh dan tidak menggambarkan keadaan sebenarnya.}}
\katakunci{{{topic}, {method}, naskah contoh}}
\halamanawal{{{first}}}
\emergencystretch=3em
\begin{{document}}
\maketitle
{body(topic, method, parts, rng)}{extra}
\begin{{thebibliography}}{{9}}\small
\bibitem{{a}} Penulis Contoh A. (2024). Judul rujukan fiktif pertama. \textit{{Majalah Contoh}}, 3(1), 1--9.
\bibitem{{b}} Penulis Contoh B. (2025). Judul rujukan fiktif kedua. \textit{{Majalah Contoh}}, 4(2), 10--18.
\end{{thebibliography}}
\end{{document}}
"""


def build(name, text):
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        shutil.copy(HERE / "arunika.cls", folder)
        (folder / f"{name}.tex").write_text(text, encoding="utf-8")
        for _run in range(2):  # dua kali supaya nomor gambar dan tabel terisi
            subprocess.run(["pdflatex", "-interaction=nonstopmode", f"{name}.tex"], cwd=folder, check=False, capture_output=True)
        for suffix in ("pdf", "log"):
            shutil.copy(folder / f"{name}.{suffix}", OUT)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = set(sys.argv[1:])
    for article in ARTICLES:
        if not wanted or article[0] in wanted:
            build(article[0], source(*article))
    # Satu versi bermasalah, untuk memperlihatkan pemeriksaan otomatis yang gagal
    build("akses-rusak", source(*ARTICLES[9], broken=True))
