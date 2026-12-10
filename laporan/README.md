# Laporan & Proposal Pengabdian kepada Masyarakat (PKM) 2026

Direktori ini memuat kode sumber LaTeX, skrip otomasi kompilasi, verifikasi gaya penulisan, daftar pustaka, aset visual, serta berkas PDF final untuk usulan **Program Kemitraan Masyarakat (PKM) 2026** — Praktikum Fisika Komputasi 2, Universitas Airlangga.

- **Judul Program:** *Pengembangan Smart Integrated Power Grid dan Bug Preventer Berbasis Energi Surya dan Internet of Things untuk Mendukung Kegiatan Pertanian*
- **Lokasi & Luas Lahan Mitra:** Desa Sekarputih, Kec. Bagor, Kab. Nganjuk, Jawa Timur ($\approx 160\text{ ru} \approx 1/4$ hektar atau $\sim 2.250$–$2.500\text{ m}^2$)
- **Tim Pengusul:** Pradithya Putra Galang Islami (182241014) & Hendra Maulana (182241043)

---

## Struktur Berkas `laporan/`

```text
laporan/
├── Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.pdf  # Dokumen PDF Final (49 Halaman)
├── Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.docx # Dokumen Microsoft Word (.docx) Final
├── Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.tex  # Berkas Master LaTeX
├── build_config.json                                       # Konfigurasi pipeline build
├── build.py                                                # Kompilasi pdflatex terisolasi ke Build/
├── build_docx.py                                           # Ekspor ke .docx native (OOXML + OMML + TikZ 300 DPI)
├── verify.py                                               # Verifikasi aturan penulisan & log LaTeX
├── references.bib                                          # Daftar pustaka BibTeX (Vancouver)
├── sections/                                               # Substansi proposal (Format LPPM UNAIR)
│   ├── 00_sampul.tex
│   ├── 00_metadata.tex                                     # Metadata LPPM, SDGs, Mitra Sekarputih
│   ├── 01_ringkasan.tex
│   ├── 02_pendahuluan.tex
│   ├── 03_permasalahan_solusi.tex
│   ├── 04_metode.tex
│   ├── 05_gambaran_ipteks.tex
│   ├── 06_peta_lokasi.tex                                  # Peta logistik UNAIR -> Desa Sekarputih
│   └── 07_daftar_pustaka.tex
├── appendices/                                             # Lampiran teknis (A–F)
│   ├── A_baseline_teknis.tex
│   ├── B_perhitungan_energi.tex
│   ├── C_diagram_sistem.tex                                # SLD, 3D, Fail-Safe, Pole, UI/UX Tree & Wiring
│   ├── D_rab_rinci.tex
│   ├── E_pengujian_fmea.tex
│   └── F_data_pendukung_mitra.tex
└── Images/
    ├── logo-unair.png
    ├── desain_perangkat_3d.jpg
    ├── Smart Power Grid Device Design Infographic.png
    ├── UI_UX_Tree_PowerGridSawah.png
    ├── wiring_stasiun_pusat_relai.jpg
    ├── wiring_stasiun_pusat_mosfet.jpg
    └── wiring_pole_node.jpg
```

---

## Cara Kompilasi & Verifikasi

```bash
cd laporan

# Kompilasi 2 pass pdflatex (seluruh file bantu diisolasi di Build/)
python3 build.py

# Verifikasi nol pelanggaran gaya penulisan, jumlah halaman, dan overfull hbox
python3 verify.py --require-log

# Bangun versi Microsoft Word (.docx) yang selaras dengan PDF
python3 build_docx.py
```

Atau jalankan langsung dari root repositori:

```bash
python3 laporan/build.py
python3 laporan/verify.py
```
