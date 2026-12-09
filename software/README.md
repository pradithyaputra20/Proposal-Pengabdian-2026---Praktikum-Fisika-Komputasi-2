# Software Stack — Smart Integrated Power Grid & Bug Preventer (`Power Grid Sawah` v2.5)

Direktori ini memuat keseluruhan perangkat lunak untuk sistem **Smart Integrated Power Grid & Bug Preventer**:
1. **Farmer App v2.5 (`dashboard.html` & APK Android DEMO / Siap Pakai)** — antarmuka lapangan 100% offline untuk operator/petani melalui Wi-Fi lokal ESP32 (`PowerGrid-Sawah` / `192.168.4.1`).
2. **Engineering Simulator & Commissioning UI (`frontend/` + `backend/`)** — aplikasi web lokal berbasis Python + SQLite (zero external Python dependencies) untuk simulasi fisika energi surya, injeksi gangguan RS485, pencatatan uji efektivitas hama (petak perlakuan vs kontrol), RAB, commissioning, open items, dan FMEA.
3. **Firmware ESP32 (`firmware/`)** — sketch Arduino untuk ESP32 Master (Wi-Fi AP + LittleFS + RS485 Modbus RTU) dan Remote Pole Node (MOSFET PWM ultrasonik 20–45 kHz + fail-safe timeout 3 detik).

---

## Arsitektur UI/UX (`Power Grid Sawah` v2.5)

![Arsitektur UI/UX Power Grid Sawah](UI_UX_Tree_PowerGridSawah.png)

> Aset transparan beresolusi tinggi juga tersedia pada [`UI_UX_Tree_PowerGridSawah_Transparan.png`](UI_UX_Tree_PowerGridSawah_Transparan.png).

### 1. UI/UX Tree — Farmer App v2.5 (`dashboard.html`)

```text
Power Grid Sawah v2.5 (dashboard.html | APK DEMO & Siap Pakai | ESP32 LittleFS)
├── [0] Opening Splash Screen (#splash-screen, role="dialog")
│   ├── Animasi Logo Power Grid Sawah (Tema Biru #14497F & Kuning UNAIR #FFCB05)
│   ├── Label Edisi Dinamis (Mode Demo vs Siap Pakai) & Catatan Ringkas
│   └── Tombol Lewati (#splash-skip-btn: "Masuk Aplikasi") → Zoom ke #app-stage
│
├── [1] Header Atas Persisten (.top-header, Kuning UNAIR #FFCB05)
│   ├── Identitas Aplikasi ("Power Grid Sawah" / "Power Grid Sawah (Demo)")
│   ├── Lencana Status Keselamatan ("SISTEM AMAN" / "PERINGATAN" / "MENUNGGU ALAT")
│   └── Pil Koneksi Wi-Fi Lokal ("Data Contoh" / "Belum Terhubung" / "Terhubung ke Alat" / "Koneksi Terputus")
│
├── [2] Banner Peringatan Global Auto-Alert Fail-Safe (#alarm-banner, lintas tab)
│   ├── Aktif otomatis untuk 9 kondisi gangguan:
│   │   (1) E-Stop aktif, (2) cut-off baterai <= 20%, (3) baterai menipis < 35%,
│   │   (4) suhu baterai > 45°C / kotak > 55°C, (5) overload AC > 2.000 W,
│   │   (6) overvoltage PV >= 250 V, (7) driver tiang > 65°C,
│   │   (8) timeout RS485 > 3 dtk, (9) putus Wi-Fi lokal pada mode Siap Pakai
│   └── Alarm Audio Web Audio API (singleton) + Getar + Tombol "Senyapkan"/"Bunyikan"
│
└── [3] Navigasi Bawah 3 Tab (.bottom-nav, animasi geser "1 Layar, 1 Fokus")
    ├── TAB 1: LISTRIK SAWAH (#panel-power)
    │   ├── Banner Tunggu Wi-Fi (#prod-wait-banner, khusus Siap Pakai + tombol panduan)
    │   ├── Kartu Baterai Utama: persentase SOC besar, indikator 10 segmen,
    │   │   batas aman 20%, dan pil saran tindakan bahasa awam
    │   └── Kartu Aliran Listrik Pos Sawah: Diagram aliran daya 2D real-time
    │       (Panel Surya → Baterai → Listrik Pos & Pompa Air) + Sakelar ON/OFF
    │       berproteksi otomatis (kunci saat cut-off / overload / panas / E-Stop)
    │
    ├── TAB 2: PENGUSIR HAMA (#panel-pest)
    │   ├── Strip Mode Pengaman & Darurat:
    │   │   Terkunci | Manual | Otomatis (jadwal) + "Matikan Darurat" (E-Stop)
    │   │   & "Pulihkan Darurat" (kembali ke Terkunci, beban tetap OFF)
    │   ├── Denah 3 Tiang Segitiga (s = 10 m, luas 43,3 m², animasi gelombang aktif)
    │   └── 3 Kartu Sakelar Fisik Mandiri (Tiang 1 Barat, Tiang 2 Timur, Tiang 3 Utara):
    │       status koneksi, proteksi panas driver (> 65°C), dan sakelar ON/OFF
    │
    └── TAB 3: PENGATURAN (#panel-tech)
        ├── Kartu Panduan "Tentang Power Grid Sawah" (khusus Siap Pakai: 3 langkah Wi-Fi)
        ├── Kartu Sambungan & Jadwal Hama: toggle Contoh/Alat Asli (Demo),
        │   IP alat (192.168.4.1), polling (1/2/5 dtk), jadwal otomatis (17:00–06:00),
        │   nada (20–45 kHz), kekuatan (10–80%), tombol Simpan & Cek Koneksi Alat
        ├── Kartu "Uji Coba Kondisi Sawah" (khusus Demo): 6 tombol skenario simulasi
        └── Panel Lipat (<details>, anti-clutter): 8 sel data sensor teknis
            (PV V/Voc, Arus Shunt, Tegangan/kWh Baterai, Suhu Baterai, Suhu/Kelembapan
            Udara & Kotak, Kelembapan Tanah, AC 220V & Susut Kabel DC, Koneksi 3 Tiang)
```

### 2. UI/UX Tree — Engineering Simulator & Commissioning UI (`frontend/index.html`)

```text
Engineering Simulator & Commissioning UI (frontend/index.html | Python + SQLite)
├── [Shell] Sidebar Kiri Collapsible (.app-sidebar) & Topbar (.app-topbar)
│   ├── Sidebar Grup "Operasi Real-Time": Ringkasan Grid & SLD | Node 3-Pole (0/3)
│   ├── Sidebar Grup "Pengujian & Kesiapan": Lab Simulasi | Uji Lapangan | Kesiapan Engineering (0/21)
│   ├── Indikator Stream Telemetri & Status "Boot Safe-OFF Terverifikasi"
│   ├── Topbar: Breadcrumb, Palet Perintah (Ctrl+K), Drawer Skenario Cepat,
│   │   Mode Segmen (LOCKED_OFF / MANUAL / SCHEDULED), Tema Terang/Gelap SCADA, E-STOP
│   └── Banner Kontekstual: "EMERGENCY STOP TERKUNCI" & "INTERLOCK PROTEKSI AKTIF"
│
├── [View 1] Ringkasan Grid & SLD (#view-grid)
│   ├── 4 Kartu KPI Bento (Array PV + sparkline, Bank Baterai, Inverter AC, Lingkungan)
│   ├── Single-Line Diagram Interaktif 7 Node + Node Inspector Progresif
│   ├── Grafik Tren Daya & SOC Real-Time (filter Semua/Daya/SOC + keyboard scrub)
│   ├── Pita Neraca Daya DC (Surplus/Defisit, Total Beban, Status Interlock)
│   └── Tabel Log Interlock, Alarm & Kejadian SQLite (filter ALL/CRITICAL/WARNING/INFO)
│
├── [View 2] Node Ultrasonik 3-Pole (#view-ultrasonic)
│   ├── Banner Status Eksperimental & Geometri Segitiga Interaktif (s = 3–35 m)
│   ├── Panel Lipat Jadwal Otomatis (Jam Mulai, Selesai, Simulasi 0–23)
│   └── Kartu Kontrol Node RS485/Modbus RTU (toggle & tuning frekuensi/duty live)
│
├── [View 3] Lab Simulasi Fisika & Injeksi Gangguan (#view-simulator)
│   ├── 5 Preset Skenario Instan (SUNNY_NOON, CLOUDY_DUSK, COLD_MORNING_VOC,
│   │   PUMP_OVERLOAD > 2 kW, BATTERY_OVERTEMP > 45°C)
│   ├── 6 Slider Parameter Fisika (Iradiasi, Suhu Sel, Cold Voc, Beban AC, Suhu Baterai, SOC)
│   └── Injeksi Putus Kabel RS485 (> 3 dtk Auto-OFF) & Verifikasi Seri Baterai
│
├── [View 4] Log Uji Efektivitas Lapangan (#view-trials)
│   ├── 3 Kartu Ringkasan (Total Uji, Rata-Rata Selisih vs Kontrol, Spesies Terakhir)
│   └── Tabel Perbandingan Perlakuan vs Kontrol (SQLite) + "+ Catat Uji Lapangan"
│
├── [View 5] Kesiapan Engineering, RAB & FMEA (#view-engineering)
│   ├── 4 Kartu Progres (Proyeksi RAB, Commissioning 11, Open Items 10, RPN FMEA)
│   └── 4 Sub-Tab Progresif: Tabel RAB Interaktif (12) | Checklist Commissioning (11) |
│       Checklist Open Items (10) | Matriks Risiko FMEA terurut RPN (7)
│
└── [Overlays] 5 Dialog Native (<dialog>) & Live Toast (#toast-region)
    ├── #estop-dialog (Konfirmasi Reset E-Stop ke LOCKED_OFF)
    ├── #trial-dialog (Formulir Input Uji Efektivitas Lapangan)
    ├── #sim-drawer (Drawer Skenario & Injeksi Gangguan Cepat)
    ├── #cmd-dialog (Palet Perintah Cepat Ctrl+K, WAI-ARIA combobox)
    └── #mobile-nav-dialog (Drawer Navigasi Mobile < 768 px)
```

---

## Struktur Direktori `software/`

```text
software/
├── dashboard.html                          # Single-file offline Farmer App v2.5 (< 100 KB)
├── run_local.py                            # Entry point server web lokal (Python stdlib)
├── PowerGridSawah-DEMO-v2.5.apk            # Android APK edisi Demo (6 skenario simulasi)
├── PowerGridSawah-SiapPakai-v2.5.apk       # Android APK edisi Lapangan (ESP32 192.168.4.1)
├── UI_UX_Tree_PowerGridSawah.png           # Diagram arsitektur UI/UX (2400x1350)
├── UI_UX_Tree_PowerGridSawah_Transparan.png# Diagram arsitektur UI/UX latar transparan
├── backend/
│   ├── app/                                # HTTP server, physics engine, failsafe, SQLite
│   └── tests/                              # 31 automated unit, UI, accessibility & E2E tests
├── frontend/                               # Engineering Simulator UI (HTML/CSS/ES modules)
├── android-app/                            # Wrapper Android WebView + skrip build_apk.sh
└── firmware/                               # Sketch Arduino ESP32 Master & Pole Node
```

---

## Menjalankan Secara Lokal

Prasyarat: **Python 3.10+** (tanpa `pip install`, hanya library standar Python) dan **Node.js 18+** (khusus untuk menjalankan test suite JS/DOM).

```bash
cd software
python3 run_local.py
```

Setelah server berjalan di `http://127.0.0.1:8000` (default port `8000`, otomatis mencari port kosong jika terpakai):
- **Engineering Simulator UI:** `http://127.0.0.1:8000/`
- **Farmer App v2.5 Dashboard:** `http://127.0.0.1:8000/dashboard` (atau `/farmer`)

---

## Menjalankan Pengujian Otomatis (31 Tests)

```bash
cd software
python3 -m unittest discover -s backend/tests -v
```

Cakupan pengujian mencakup:
- Model fisika PV ($V_{\mathrm{oc,cold}}$, susut kabel DC, luas segitiga, overload inverter, cut-off SOC 20%)
- State machine keselamatan (`LOCKED_OFF` saat boot, E-Stop latch & reset, jadwal otomatis, timeout RS485 > 3 detik, interlock suhu)
- Kontrak offline ESP32 (zero CDN, budget < 100 KB), kontras WCAG AA, anti-slop UI, XSS neutrality, dan E2E HTTP/DOM pada Node.js
- Sinkronisasi `dashboard.html` dengan `firmware/esp32_master/data/index.html` dan kedua berkas APK v2.5

---

## Build Ulang APK Android (Opsional)

Memerlukan **JDK 17** dan **Android SDK Build-Tools 34.0.0** (`ANDROID_HOME`). Kredensial keystore disediakan melalui variabel lingkungan (berkas `*.keystore` diabaikan oleh Git demi keamanan):

```bash
cd software
export KEYSTORE_PASS="ganti-dengan-sandi-keystore-anda"
# Opsional: KEY_PASS, KEYSTORE_ALIAS, KEYSTORE_PATH, KEYSTORE_DNAME
bash android-app/build_apk.sh
```

Skrip ini secara otomatis menyinkronkan edisi `demo` & `prod` dari `dashboard.html`, memperbarui `firmware/esp32_master/data/index.html` untuk ESP32 LittleFS, menandatangani APK (v1/v2/v3, tanpa berkas `.idsig`), dan memverifikasi hasil dengan `apksigner` serta `zipalign`.

Untuk panduan flashing firmware ESP32, lihat [`firmware/README.md`](firmware/README.md). Sebelum pemasangan lapangan di Desa Sekarputih, ubah kata sandi default SoftAP `WIFI_AP_PASS` pada `firmware/esp32_master/esp32_master.ino` sesuai kebijakan operasional mitra.
