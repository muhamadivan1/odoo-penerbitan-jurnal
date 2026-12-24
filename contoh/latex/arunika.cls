% Kelas jurnal contoh: A4 dua kolom, dengan judul lebar satu halaman di bagian atas.
% Dipakai untuk membuat bukti cetak di data contoh. Jurnal dan isinya fiktif.
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{arunika}[2026/12/24 Jurnal contoh Arunika]
\LoadClass[10pt,twocolumn,twoside]{article}
\RequirePackage[a4paper,top=24mm,bottom=22mm,inner=20mm,outer=17mm,columnsep=7mm]{geometry}
\RequirePackage[T1]{fontenc}
\RequirePackage{charter}
\RequirePackage[scaled=0.92]{helvet}
\RequirePackage{microtype,xcolor,graphicx,booktabs,amsmath,tikz,fancyhdr,titlesec}
\RequirePackage[font={small,sf},labelfont=bf]{caption}
\RequirePackage[hidelinks]{hyperref}

% Isian dari berkas naskah
\newcommand{\jurnal}[1]{\def\@jurnal{#1}}
\newcommand{\edisi}[1]{\def\@edisi{#1}}
\newcommand{\warna}[1]{\definecolor{tinta}{HTML}{#1}}
\newcommand{\afiliasi}[1]{\def\@afiliasi{#1}}
\newcommand{\abstrak}[1]{\def\@abstrak{#1}}
\newcommand{\katakunci}[1]{\def\@katakunci{#1}}
\newcommand{\penulissingkat}[1]{\def\@penulissingkat{#1}}
\newcommand{\halamanawal}[1]{\setcounter{page}{#1}}

% Kepala halaman: halaman genap menampilkan jurnal, halaman ganjil menampilkan penulis
\setlength{\headheight}{14pt}
\pagestyle{fancy}\fancyhf{}
\renewcommand{\headrulewidth}{0.4pt}
\fancyhead[LE]{\sffamily\small\thepage\quad\@jurnal}
\fancyhead[RE]{\sffamily\small\@edisi}
\fancyhead[LO]{\sffamily\small\@penulissingkat}
\fancyhead[RO]{\sffamily\small\@edisi\quad\thepage}
\fancypagestyle{awal}{\fancyhf{}\renewcommand{\headrulewidth}{0pt}\fancyfoot[C]{\sffamily\small\thepage}}

\titleformat{\section}{\sffamily\bfseries\large\color{tinta}}{\thesection}{0.6em}{}
\titleformat{\subsection}{\sffamily\bfseries\normalsize}{\thesubsection}{0.6em}{}
\titlespacing*{\section}{0pt}{2.2ex plus .6ex}{0.9ex}

\renewcommand{\maketitle}{%
  \twocolumn[{%
    \begin{flushleft}
      {\color{tinta}\rule{\textwidth}{3pt}}\par\vspace{5pt}
      {\sffamily\small\bfseries\color{tinta}\@jurnal}\hfill{\sffamily\small\@edisi}\par\vspace{18pt}
      {\sffamily\bfseries\LARGE\raggedright\@title\par}\vspace{11pt}
      {\large\@author\par}\vspace{4pt}{\small\itshape\@afiliasi\par}\vspace{13pt}
      \colorbox{tinta!7}{\parbox{\dimexpr\textwidth-2\fboxsep}{\vspace{4pt}\small\textsf{\textbf{Abstrak.}} \@abstrak\par\vspace{5pt}\textsf{\textbf{Kata kunci:}} \@katakunci\vspace{4pt}}}
    \end{flushleft}\vspace{10pt}}]%
  \thispagestyle{awal}}

\AtBeginDocument{\renewcommand{\figurename}{Gambar}\renewcommand{\tablename}{Tabel}\renewcommand{\refname}{Daftar Pustaka}}
