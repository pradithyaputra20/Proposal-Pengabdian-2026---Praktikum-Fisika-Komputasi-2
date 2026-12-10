# Smart Integrated Power Grid & Bug Preventer (PKM 2026)
### Praktikum Fisika Komputasi 2 — Universitas Airlangga

[![CI](https://github.com/pradithyaputra20/Proposal-Pengabdian-2026---Praktikum-Fisika-Komputasi-2/actions/workflows/ci.yml/badge.svg)](https://github.com/pradithyaputra20/Proposal-Pengabdian-2026---Praktikum-Fisika-Komputasi-2/actions/workflows/ci.yml)
[![Proposal PDF](https://img.shields.io/badge/Proposal-LaTeX%20(49%20Pages)-2e7d32.svg)](laporan/Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.pdf)
[![Proposal DOCX](https://img.shields.io/badge/Proposal-Word%20DOCX-1b5e20.svg)](laporan/Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.docx)
[![Release](https://img.shields.io/badge/Android%20APK-v2.5-0288d1.svg)](software/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Institution](https://img.shields.io/badge/UNAIR-FST%20Fisika-14497F.svg)](#tim-pengusul)

Repositori terpadu untuk naskah akademik **Proposal Program Kemitraan Masyarakat (PKM) 2026** (`laporan/`) beserta seluruh **perangkat lunak aplikasi lapangan, simulator rekayasa, APK Android v2.5, dan firmware ESP32** (`software/`).

---

### Judul Program
> **PENGEMBANGAN SMART INTEGRATED POWER GRID DAN BUG PREVENTER BERBASIS ENERGI SURYA DAN INTERNET OF THINGS UNTUK MENDUKUNG KEGIATAN PERTANIAN**

### Lokasi & Luas Lahan Mitra Sasaran
**Desa Sekarputih, Kec. Bagor, Kab. Nganjuk, Jawa Timur** — luas lahan sawah mitra sekitar **160 ru ($\approx 1/4$ hektar atau $\sim 2.250$–$2.500\text{ m}^2$)**

### Tim Pengusul
1. **Pradithya Putra Galang Islami** (`182241014`)
2. **Hendra Maulana** (`182241043`)

**Program Studi S1 Fisika, Fakultas Sains dan Teknologi, Universitas Airlangga, Surabaya — 2026**

---

## Ringkasan Sistem

1. **Pembangkit Listrik Tenaga Surya *Off-Grid* Mandiri (`1.160 Wp`):** 2 × LESSO N-Type Bifacial 580 Wp (seri 2S), bank baterai SMT Power GEL 48 V 120 Ah (5,76 kWh nominal / 2,88 kWh usable pada 50% DoD) dengan *battery shunt monitor* eksternal, MPPT 250 V / 30 A, inverter *pure sine wave* 1.000 W, serta dukungan beban pompa air **Shimizu PS-135 E** (~330 W) dan 2 stopkontak luar ruangan IP55/IP66.
2. **Pengendalian Hama Terukur (*Bug Preventer*):** Unit tiang (*pole*) pemantau bertenaga surya mandiri dengan ESP32 Remote, sensor lingkungan, alarm buzzer 12 V terpisah, dan modul transduser ultrasonik yang diuji secara komparatif antara petak perlakuan ($30\text{ m} \times 30\text{ m}$) dan petak kontrol berjarak penyangga $\ge 20\text{ m}$.
3. **Monitoring IoT & Aplikasi 100% Offline (`Power Grid Sawah` v2.5):** Telemetri lokal tanpa cloud melalui Wi-Fi lokal ESP32 (`PowerGrid-Sawah` / `192.168.4.1`), dilengkapi layar TFT pos jaga, aplikasi Android (*Demo* & *Siap Pakai*), serta **Engineering Simulator & Commissioning UI** berbasis Python + SQLite.

---

## Desain Perangkat Keras 3D

![Desain Perangkat 3D](laporan/Images/desain_perangkat_3d.jpg)

- **A. Power Generator Utama:** Rangka modul PV ($3,6 \times 2,0\text{ m}$), rak terbuka berventilasi untuk bank baterai GEL 48 V dan inverter 1.000 W (terpisah dari panel box), pompa Shimizu PS-135 E, dan stopkontak IP55/IP66.
- **B. Tiang Pole Lapangan:** Tiang galvanis 3,0 m berfondasi beton $0,3 \times 0,3\text{ m}$, PV mandiri 100 Wp, panel IP65 (MPPT 10 A, baterai 12 V 30 Ah, ESP32 Remote), sensor lingkungan, buzzer alarm, dan transduser ultrasonik.
- **C. Kotak Panel Kontrol Utama ($50 \times 60 \times 30\text{ cm}$):** DC Isolator 2P, DC SPD Tipe 2, sekering MPPT & baterai, busbar tembaga, MPPT 30 A, MCB AC utama 2P 10 A, RCCB 30 mA, MCB cabang pompa & stopkontak, serta ESP32 Master + layar TFT.

### Skema Pengkabelan Elektronika (*Wiring Diagram*)
Tiga skema pengkabelan fungsional (Lampiran C.6 pada proposal) tersedia di `laporan/Images/`:
- **Stasiun Pusat — Varian Relai 4-Kanal:** [`wiring_stasiun_pusat_relai.jpg`](laporan/Images/wiring_stasiun_pusat_relai.jpg)
- **Stasiun Pusat — Varian Sensor SHT31 & Driver MOSFET Alarm:** [`wiring_stasiun_pusat_mosfet.jpg`](laporan/Images/wiring_stasiun_pusat_mosfet.jpg)
- **Unit Tiang Lapangan (*Remote Pole Node*) Mandiri:** [`wiring_pole_node.jpg`](laporan/Images/wiring_pole_node.jpg)

---

## Arsitektur UI/UX Aplikasi (`Power Grid Sawah` v2.5)

![Arsitektur UI/UX Power Grid Sawah](software/UI_UX_Tree_PowerGridSawah.png)

Rincian lengkap *UI/UX Tree* untuk **Farmer App v2.5 (`dashboard.html`)** dan **Engineering Simulator UI (`frontend/index.html`)** tersedia di:
- Dokumentasi perangkat lunak: [`software/README.md`](software/README.md)
- Naskah proposal (Lampiran C.5): [`laporan/appendices/C_diagram_sistem.tex`](laporan/appendices/C_diagram_sistem.tex)

---

## Spesifikasi Teknis Utama (Engineering Baseline PKM 2026)

| Parameter | Spesifikasi Rekayasa | Catatan Verifikasi |
|---|---|---|
| **Lokasi & Luas Mitra** | Desa Sekarputih, Kec. Bagor, Kab. Nganjuk | Lahan sawah $\approx 160\text{ ru}$ ($\approx 1/4\text{ ha}$ / $\sim 2.250$–$2.500\text{ m}^2$), non-PLN ($\approx 120\text{ km}$ dari Kampus C UNAIR) |
| **Array Modul PV** | 2 × LESSO N-Type Bifacial 580 Wp (`1.160 Wp`) | Konfigurasi 2S ($V_{\mathrm{mp}} = 85,5\text{ V}$, $V_{\mathrm{oc,cold}} \approx 105,5\text{ V}$) |
| **Bank Baterai** | 4 × SMT Power GEL 12 V 120 Ah (`48 V 120 Ah`) | 5,76 kWh nominal, 2,88 kWh usable (50% DoD), shunt eksternal |
| **Charge Controller** | MPPT 48 V, 250 V / 30 A | Efisiensi $\ge 95\%$, profil GEL (*absorption* 57,6 V, *float* 54 V) |
| **Inverter Daya** | *Pure Sine Wave* 48 V DC → 220 V AC, `1.000 W` | Efisiensi $\approx 90\%$, pengujian *inrush* pompa air |
| **Pompa Air Irigasi** | Shimizu PS-135 E (220 V AC, input ~330 W) | Dilengkapi *float switch* dan proteksi *dry-run* |
| **Perangkat Lunak** | `Power Grid Sawah` v2.5 + Engineering Simulator | 100% offline (ESP32 LittleFS, Android APK, Python + SQLite) |
| **Anggaran Total** | **Rp 50.000.000** | Rp 35.000.000 Perangkat (70%) + Rp 15.000.000 Operasional (30%) |

---

## Struktur Repositori

```text
.
├── README.md                                               # Dokumentasi utama repositori
├── CONTRIBUTING.md                                         # Panduan kontribusi & standar verifikasi
├── LICENSE                                                 # Lisensi MIT
├── .gitignore                                              # Pengabaian build LaTeX, cache, DB, & keystore
├── .github/
│   └── workflows/
│       └── ci.yml                                          # CI otomatis: 31 software tests + LaTeX verify
├── laporan/                                                # Naskah Proposal PKM 2026 (LaTeX -> PDF & DOCX)
│   ├── README.md
│   ├── Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.pdf
│   ├── Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.docx
│   ├── Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.tex
│   ├── build.py                                            # Kompilasi pdflatex terisolasi ke Build/
│   ├── build_docx.py                                       # Generator Word (.docx) native + TikZ 300 DPI
│   ├── verify.py                                           # Pemeriksaan gaya penulisan & log LaTeX
│   ├── build_config.json
│   ├── references.bib
│   ├── sections/                                           # Substansi proposal (00_sampul .. 07_pustaka)
│   ├── appendices/                                         # Lampiran A–F (termasuk C.5 UI/UX Tree)
│   └── Images/                                             # Logo UNAIR, Desain 3D, UI/UX Tree PNG
└── software/                                               # Perangkat Lunak, APK Android & Firmware ESP32
    ├── README.md
    ├── dashboard.html                                      # Farmer App v2.5 single-file (< 100 KB)
    ├── run_local.py                                        # Server web lokal Python stdlib
    ├── PowerGridSawah-DEMO-v2.5.apk                        # APK Demo (6 skenario simulasi)
    ├── PowerGridSawah-SiapPakai-v2.5.apk                   # APK Lapangan (ESP32 192.168.4.1)
    ├── UI_UX_Tree_PowerGridSawah.png                       # Diagram UI/UX beresolusi tinggi (2400x1350)
    ├── UI_UX_Tree_PowerGridSawah_Transparan.png            # Diagram UI/UX latar transparan
    ├── backend/                                            # Engine fisika, fail-safe, SQLite, & 31 tests
    ├── frontend/                                           # Engineering Simulator & Commissioning UI
    ├── android-app/                                        # Android WebView wrapper & build_apk.sh
    └── firmware/                                           # Sketch ESP32 Master & Pole Node (Arduino)
```

---

## Panduan Cepat (Quick Start)

### 1. Kompilasi & Verifikasi Proposal LaTeX (`laporan/`)

```bash
cd laporan
python3 build.py
python3 verify.py --require-log
python3 build_docx.py   # Ekspor versi Microsoft Word (.docx)
```

### 2. Menjalankan Simulator & Farmer Dashboard (`software/`)

```bash
cd software
python3 run_local.py
```

Akses melalui browser lokal (default port `8000`, otomatis mencari port kosong jika terpakai):
- Engineering Simulator UI: `http://127.0.0.1:8000/`
- Farmer App v2.5 Dashboard: `http://127.0.0.1:8000/dashboard`

### 3. Menjalankan Automated Test Suite (`31 Tests`)

```bash
cd software
python3 -m unittest discover -s backend/tests -v
```

---

## Unduh Aplikasi Android (`v2.5`)

Dua edisi APK Android tersedia pada direktori [`software/`](software/) dan halaman **GitHub Releases (`v2.5`)**:
- **`PowerGridSawah-DEMO-v2.5.apk`** (`id.pkm.powergridsawah.demo`) — untuk presentasi dan pelatihan dengan 6 skenario simulasi bawaan tanpa perangkat keras.
- **`PowerGridSawah-SiapPakai-v2.5.apk`** (`id.pkm.powergridsawah`) — untuk operasional lapangan, terhubung langsung ke Wi-Fi lokal ESP32 `PowerGrid-Sawah` (`192.168.4.1`).

---

## Kontribusi & Lisensi

- Baca [`CONTRIBUTING.md`](CONTRIBUTING.md) untuk standar kontribusi, konvensi komit, dan pemeriksaan wajib sebelum PR.
- Proyek ini dirilis di bawah lisensi **MIT** — lihat [`LICENSE`](LICENSE).
