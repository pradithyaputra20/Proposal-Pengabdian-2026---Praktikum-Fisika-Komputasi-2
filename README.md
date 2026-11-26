# Proposal Pengabdian kepada Masyarakat (PKM) 2026
## Praktikum Fisika Komputasi 2 - Universitas Airlangga

![LaTeX](https://img.shields.io/badge/Document-LaTeX-2e7d32.svg)
![Build](https://img.shields.io/badge/Build-pdflatex-0288d1.svg)
![Status](https://img.shields.io/badge/Status-Complete%20(41%20Pages)-success.svg)
![Institution](https://img.shields.io/badge/UNAIR-FST%20Fisika-blue.svg)

Repositori ini memuat seluruh naskah akademik, kode sumber LaTeX, dokumentasi teknis rekayasa, dan berkas keluaran PDF untuk usulan program pengabdian kepada masyarakat skema **Program Kemitraan Masyarakat (PKM)** tahun 2026.

---

### Judul Program:
> **PENGEMBANGAN SMART INTEGRATED POWER GRID DAN BUG PREVENTER BERBASIS ENERGI SURYA DAN INTERNET OF THINGS UNTUK MENDUKUNG KEGIATAN PERTANIAN**

### Tim Pengusul:
1. **Pradithya Putra Galang Islami** (182241014)
2. **Hendra Maulana** (182241043)

**Program Studi S1 Fisika, Fakultas Sains dan Teknologi, Universitas Airlangga, Surabaya, 2026**

---

## 📌 Ringkasan Eksekutif

Program ini mengembangkan demonstrator teknologi tepat guna terpadu di kawasan persawahan Jawa Timur untuk mengatasi dua persoalan utama mitra kelompok tani:
1. **Keterbatasan Pasokan Energi Mandiri:** Mengembangkan sistem pembangkit listrik tenaga surya *off-grid* berkapasitas **1.160 Wp** (2 $\times$ LESSO N-Type Bifacial 580 Wp seri 2S), penyimpan energi bank baterai GEL 48 V 120 Ah (5,76 kWh nominal, 2,88 kWh usable pada 50% DoD) dengan *battery shunt monitor* eksternal, inverter *pure sine wave* 1.000 W, serta integrasi operasional beban pompa air permukaan **Shimizu PS-135 E** (daya masukan $\approx 330\text{ W}$) dan dua titik stopkontak luar ruangan IP55/IP66.
2. **Pengendalian Hama Fisik Terukur:** Menerapkan dua unit tiang (*pole*) pemantau lapangan bertenaga surya mandiri (masing-masing 100 Wp PV, baterai 12 V 30 Ah, MPPT 10 A, ESP32 Remote, dan buzzer 12 V alarm) untuk menguji prototipe **Bug Preventer** (transduser piezoelektrik frekuensi ultrasonik) secara komparatif pada petak perlakuan ($30\text{ m} \times 30\text{ m}$) terhadap petak kontrol pembanding berjarak penyangga $\ge 20\text{ m}$.
3. **Monitoring IoT Terpusat Tanpa Cloud:** Seluruh data arus, tegangan, suhu, dan estimasi SOC ditampilkan secara langsung pada layar TFT LCD di pos jaga dan *dashboard* lokal berbasis Wi-Fi lokal melalui router sentral dan dua unit *outdoor access point*.

---

## 🛠️ Desain Perangkat dan Tata Letak Rekayasa

![Desain Perangkat 3D](Images/desain_perangkat_3d.jpg)

### Rincian Bagian Desain:
- **A. Power Generator Utama (Pembangkit & Kontrol Pusat):** Konstruksi atap pelindung, bentang rangka modul PV ($3,6 \times 2,0\text{ m}$), rak terbuka berventilasi khusus untuk 4 unit baterai GEL dan inverter 1.000 W (terpisah dari kotak panel), pompa Shimizu PS-135 E, dan stopkontak luar ruangan IP55/IP66.
- **B. Pole (2 Unit Monitoring Wireless):** Tiang galvanis setinggi 3,0 m berpondasi beton tapak $0,3 \times 0,3\text{ m}$, modul surya 100 Wp, kotak panel IP65 berisi MPPT 10 A, baterai 12 V 30 Ah, ESP32 Remote, sensor ultrasonik waterproof, buzzer alarm, dan outdoor Wi-Fi extender.
- **C. Isi Panel Box Kontrol Utama ($50 \times 60 \times 30\text{ cm}$):** Pemutus DC isolator 2P, DC SPD Tipe 2, sekering proteksi MPPT dan baterai, busbar tembaga, unit MPPT 30 A, MCB AC utama 2P 16 A, RCCB 30 mA, MCB cabang pompa dan stopkontak, terminal blok, serta mikrokontroler ESP32 Master dan display digital.

---

## 📊 Spesifikasi Teknis Utama (Engineering Baseline)

| Parameter | Spesifikasi Rekayasa | Catatan Verifikasi |
|---|---|---|
| **Array Modul PV** | 2 $\times$ LESSO N-Type Bifacial 580 Wp ($1.160\text{ Wp}$) | Konfigurasi 2S ($V_{\mathrm{mp}}=85,5\text{ V}$, $V_{\mathrm{oc,cold}}\approx 105,5\text{ V}$) |
| **Penyimpanan Baterai** | 4 $\times$ SMT Power GEL 12 V 120 Ah (Seri 48 V 120 Ah) | Energi nominal 5,76 kWh, 2,88 kWh usable (50% DoD), non-digital BMS |
| **Pemantauan Energi** | *Battery Shunt Monitor* eksternal pada jalur negatif | Mengukur arus keluar/masuk dan estimasi SOC terkalibrasi |
| **Solar Charge Controller** | MPPT 48 V, 250 V / 30 A | Efisiensi $\ge 95\%$, profil pengisian GEL (*absorption* 57,6 V, *float* 54 V) |
| **Inverter Daya** | *Pure Sine Wave* 48 V DC ke 220 V AC, 1.000 W Kontinu | Efisiensi $\approx 90\%$, toleransi *surge* beban kejut start motor |
| **Pompa Air Irigasi** | Shimizu PS-135 E (220 V AC, input $\approx 330\text{ W}$) | Dilengkapi *float switch* dan relai kendali proteksi *dry-run* |
| **IoT & Central Display** | ESP32 Master Dual-Core, Display TFT LCD Pos Jaga | Router Wi-Fi lokal dan 2 unit Outdoor Access Point |
| **Unit Pole Lapangan** | 2 Unit Mandiri (PV 100 Wp, Baterai 30 Ah, MPPT 10 A) | ESP32 Remote, sensor lingkungan, buzzer alarm lokal 12 V |
| **Bug Preventer** | Prototipe transduser ultrasonik + driver penggerak | Diuji komparatif pada petak perlakuan vs kontrol |
| **Anggaran Total** | **Rp 50.000.000** | Rp 35.000.000 (Perangkat/70%), Rp 15.000.000 (Operasional/30%) |

---

## 📁 Struktur Berkas Repositori

```text
├── Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.pdf   # Dokumen PDF Final (41 Halaman)
├── Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.tex   # Berkas Master LaTeX
├── build_config.json                                        # Konfigurasi JSON untuk pipeline build
├── build.py                                                 # Skrip Python kompilasi pdflatex terisolasi
├── verify.py                                                # Skrip Python verifikasi mutu & aturan antislop
├── references.bib                                           # Basis data pustaka BibTeX standar Vancouver
├── README.md                                                # Dokumentasi proyek repositori
├── .gitignore                                               # Pengabaian berkas pembantu dan direktori Build
├── sections/                                                # Bagian substansi proposal (Format LPPM UNAIR)
│   ├── 00_sampul.tex                                        # Halaman sampul formal 1 halaman
│   ├── 00_metadata.tex                                      # Metadata LPPM, SDGs, Mitra, Luaran, Anggaran
│   ├── 01_ringkasan.tex                                     # Bagian A: Ringkasan usulan
│   ├── 02_pendahuluan.tex                                   # Bagian B: Pendahuluan dan analisis situasi mitra
│   ├── 03_permasalahan_solusi.tex                           # Bagian C: Permasalahan dan solusi prioritas
│   ├── 04_metode.tex                                        # Bagian D: Metode pelaksanaan dan peran pengusul
│   ├── 05_gambaran_ipteks.tex                               # Bagian E: Gambaran IPTEKS (TikZ arsitektur)
│   ├── 06_peta_lokasi.tex                                   # Bagian F: Peta lokasi & rute logistik (TikZ)
│   └── 07_daftar_pustaka.tex                                # Bagian G: Daftar pustaka bernomor (Vancouver)
├── appendices/                                              # Lampiran teknis mendalam
│   ├── A_baseline_teknis.tex                                # Lampiran A: Engineering baseline spesifikasi teknis
│   ├── B_perhitungan_energi.tex                             # Lampiran B: Penurunan matematis & neraca energi
│   ├── C_diagram_sistem.tex                                 # Lampiran C: SLD kelistrikan, desain 3D & geometri
│   ├── D_rab_rinci.tex                                      # Lampiran D: BOM lengkap 57 item & RAB Rp 50 Juta
│   ├── E_pengujian_fmea.tex                                 # Lampiran E: Commissioning, uji akustik & 15 FMEA
│   └── F_data_pendukung_mitra.tex                           # Lampiran F: 15 Open items & instrumen survei mitra
└── Images/                                                  # Aset visual pendukung
    ├── logo-unair.png                                       # Logo resmi Universitas Airlangga 6x6 cm
    └── desain_perangkat_3d.jpg                              # Infografis desain fisik 3D perangkat
```

---

## ⚡ Cara Kompilasi Dokumen

Proyek ini telah dikonfigurasi dengan sistem otomasi kompilasi menggunakan Python dan JSON sehingga seluruh berkas pembantu (`.aux`, `.log`, `.out`, dll.) secara otomatis diisolasi ke dalam direktori `Build/`:

```bash
# Kompilasi otomatis menggunakan skrip build
python build.py

# Verifikasi tata letak, aturan penulisan antislop, dan integritas berkas
python verify.py
```

Jika ingin mengompilasi manual menggunakan `pdflatex`:
```bash
# Buat direktori Build
mkdir Build

# Jalankan 2 pass kompilasi untuk menstabilkan referensi silang
pdflatex -interaction=nonstopmode -output-directory=Build Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.tex
pdflatex -interaction=nonstopmode -output-directory=Build Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.tex

# Salin berkas PDF hasil kompilasi ke direktori utama
cp Build/Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.pdf .
```

---

## 📄 Hak Cipta dan Lisensi

Hak cipta naskah proposal dan perancangan sistem dimiliki oleh **Tim Pengusul PKM 2026 Departemen Fisika, Fakultas Sains dan Teknologi, Universitas Airlangga**. Seluruh isi dokumen ditujukan untuk pemenuhan tugas akademik Praktikum Fisika Komputasi 2 dan usulan pengabdian kepada masyarakat kemitraan petani persawahan.
