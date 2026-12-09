# PRODUCT REQUIREMENTS DOCUMENT (PRD)
# REVISI PROPOSAL PKM
## SMART INTEGRATED POWER GRID DAN BUG PREVENTER BERBASIS ENERGI SURYA DAN INTERNET OF THINGS UNTUK MENDUKUNG KEGIATAN PERTANIAN

**Institusi:** Universitas Airlangga – Fakultas Sains dan Teknologi – Program Studi S1 Fisika  
**Skema:** Program Kemitraan Masyarakat (PKM)  
**Tahun:** 2026  
**Status dokumen:** PRD revisi / engineering baseline untuk penyempurnaan proposal  
**Versi:** 1.0 – 26 November 2026  
**Tim pengusul:**  
1. Pradithya Putra Galang Islami – NIM 182241014  
2. Hendra Maulana – NIM 182241043  

> **Catatan penggunaan:** Dokumen ini merupakan dokumen kerja revisi berdasarkan proposal lama dan keputusan desain terbaru. Data mitra, lokasi, hasil survei, quotation pemasok, datasheet komponen, dan hasil pengujian aktual harus dimasukkan setelah diverifikasi. Angka biaya merupakan estimasi RAB perencanaan, bukan harga penawaran resmi.

---

# 1. RINGKASAN EKSEKUTIF

Program ini mengembangkan teknologi tepat guna berupa **Smart Integrated Power Grid dan Bug Preventer** untuk mendukung aktivitas pertanian melalui pembangkit listrik tenaga surya off-grid, penyimpanan energi baterai, distribusi daya AC/DC yang terlindungi, sistem monitoring IoT terpusat, serta dua unit pole lapangan untuk pemantauan dan fungsi pengendalian hama.

Revisi dilakukan karena proposal sebelumnya menggunakan konfigurasi 3 × 580 Wp, baterai LiFePO4 51,2 V 100 Ah, inverter 2.000 W, MPPT 250 V/40 A, dan tiga pole. Konsep tersebut disesuaikan menjadi konfigurasi yang lebih realistis terhadap batas anggaran dan rancangan implementasi terbaru:

- Pembangkit utama menggunakan 2 modul PV LESSO N-Type 580 Wp, total 1.160 Wp.
- Penyimpanan energi menggunakan 4 baterai SMT Power GEL 12 V 120 Ah yang dirangkai seri menjadi bank 48 V 120 Ah.
- Pengatur pengisian utama menggunakan MPPT kelas 250 V/30 A yang kompatibel dengan baterai GEL 48 V.
- Inverter menggunakan pure sine wave 48 V DC ke 220 V AC dengan daya kontinu nominal 1.000 W.
- Pompa air Shimizu PS-135 E dimasukkan sebagai beban sistem, dengan daya input acuan sekitar 330 W; kemampuan start motor harus diuji terhadap surge inverter.
- Monitoring menggunakan ESP32 Master, sensor tegangan, sensor arus, battery shunt monitor, sensor suhu, display terpusat, router, dan dua outdoor access point.
- Dua pole menggunakan catu daya surya mandiri masing-masing dengan panel 100 Wp, baterai 12 V 30 Ah, MPPT 10 A, ESP32 Remote, sensor lapangan, dan enclosure outdoor.
- Sistem Bug Preventer dirancang sebagai fungsi pengendalian hama berbasis pemancar ultrasonik yang harus dipisahkan secara fungsional dari buzzer alarm. Spesifikasi driver dan transduser ultrasonik wajib dikunci melalui pengujian laboratorium dan verifikasi pengadaan.

Pagu anggaran ditetapkan sebesar **Rp50.000.000**, dengan **Rp35.000.000 untuk perangkat dan material** serta **Rp15.000.000 untuk biaya non-perangkat**. Anggaran perangkat tidak boleh dikurangi untuk menutup biaya operasional.

Program menargetkan demonstrator energi off-grid yang berfungsi, dashboard monitoring lokal, dua pole lapangan, prototipe Bug Preventer yang teruji secara terukur, SOP operasi dan pemeliharaan, pelatihan mitra, serta dokumentasi dan publikasi kegiatan.

---

# 2. LATAR BELAKANG DAN DASAR REVISI

## 2.1 Permasalahan yang dituju

Permasalahan yang menjadi dasar program adalah:

1. Keterbatasan akses energi listrik mandiri pada area pertanian yang jauh dari jaringan distribusi PLN.
2. Ketergantungan pada genset berbahan bakar fosil yang menambah biaya operasional, kebisingan, dan emisi.
3. Tidak tersedianya pemantauan terpusat terhadap produksi PV, kondisi baterai, konsumsi beban, dan status perangkat.
4. Keterbatasan teknologi pendukung pengendalian hama yang dapat diuji secara terukur.
5. Keterbatasan keterampilan mitra dalam pengoperasian, pemeliharaan, dan keselamatan instalasi listrik.

## 2.2 Evaluasi proposal lama

Proposal lama telah memuat sistem PLTS 1.740 Wp, baterai LiFePO4 5,12 kWh, inverter 2 kW, MPPT 250 V/40 A, ESP32 Master, tiga pole ultrasonik, dashboard lokal, pengujian lapangan, FMEA, dan rencana O&M.

Beberapa hal perlu diperbaiki agar narasi, desain, diagram, BOM, dan RAB konsisten:

- Konfigurasi pembangkit dan kapasitas komponen harus mengikuti revisi terbaru.
- Klaim BMS digital harus dihapus karena bank baterai terbaru menggunakan GEL dan tidak memiliki komunikasi BMS digital.
- Pemantauan baterai dilakukan melalui pengukuran eksternal, khususnya battery shunt monitor pada jalur negatif bank baterai.
- Jumlah pole diubah menjadi dua unit dan semua diagram, metode, target luaran, serta pengujian harus mengikuti jumlah tersebut.
- Pompa Shimizu PS-135 E masuk ke dalam ruang lingkup dan RAB, tetapi operasi pompa harus tunduk pada hasil pengujian surge inverter dan neraca energi.
- Panel box 50 × 60 × 30 cm hanya untuk komponen distribusi/kontrol yang sesuai; baterai dan inverter ditempatkan terpisah.
- Proteksi listrik, ukuran kabel, grounding, dan koordinasi pemutus harus dihitung ulang berdasarkan arus aktual, datasheet, panjang kabel, metode instalasi, dan kondisi lapangan.
- Bug Preventer tidak boleh dinyatakan efektif mengusir seluruh jenis hama tanpa bukti eksperimen komparatif.

## 2.3 Tujuan revisi

1. Menetapkan satu engineering baseline yang konsisten antara proposal, diagram, BOM, RAB, dan metode pengujian.
2. Menurunkan konfigurasi sistem agar realistis terhadap anggaran dan ketersediaan komponen.
3. Memastikan sistem monitoring dapat memantau seluruh parameter utama secara terpusat.
4. Memastikan dua pole lapangan dapat beroperasi secara mandiri dan berkomunikasi dengan pusat.
5. Menetapkan fungsi Bug Preventer sebagai subsistem yang dapat diuji, bukan sekadar klaim produk.
6. Memastikan aspek keselamatan kelistrikan tidak dikurangi untuk mengejar batas anggaran.

---

# 3. RUANG LINGKUP PRODUK

## 3.1 Termasuk dalam ruang lingkup

- Sistem PLTS off-grid utama 1.160 Wp.
- Bank baterai GEL 48 V 120 Ah.
- MPPT utama dan inverter 1.000 W.
- Panel distribusi AC/DC beserta proteksi.
- Pompa air Shimizu PS-135 E sebagai beban yang diuji.
- Dua stopkontak outdoor IP55/IP66.
- Monitoring IoT terpusat dan display central.
- Router pusat dan dua outdoor access point/extender.
- Dua pole dengan sistem PV dan baterai masing-masing.
- Sensor lapangan, alarm lokal, komunikasi data, dan fungsi Bug Preventer sesuai modul ultrasonik yang telah diverifikasi.
- Pengujian, commissioning, pelatihan, SOP, dan dokumentasi.

## 3.2 Tidak termasuk dalam ruang lingkup

- Sistem pembangkit paralel dengan jaringan PLN.
- Operasi pompa tanpa batas waktu atau tanpa memperhatikan neraca energi.
- Klaim bahwa ultrasonik pasti menghilangkan seluruh hama.
- Penggunaan pestisida sebagai bagian dari sistem otomatis.
- Kendali jarak jauh melalui cloud yang membutuhkan internet publik sebagai syarat utama.
- Penambahan pole ketiga pada baseline revisi.
- Penambahan beban listrik di luar daftar beban yang telah disurvei dan diuji.

## 3.3 Asumsi desain yang harus divalidasi

- Lokasi memiliki paparan matahari yang memadai dan tidak mengalami shading berat.
- Lokasi pemasangan tidak rawan banjir dan memiliki struktur tanah yang memadai.
- Kebutuhan beban aktual mitra dikumpulkan melalui survei.
- Jarak pole terhadap router pusat memungkinkan koneksi radio yang stabil.
- Ketersediaan komponen dan harga pemasok dikonfirmasi sebelum pembelian.
- Seluruh perangkat outdoor memiliki perlindungan lingkungan yang sesuai.

---

# 4. ARSITEKTUR SISTEM

## 4.1 Pembagian subsistem

Sistem dibagi menjadi tiga bagian utama:

1. **Power Generator Utama** – pembangkitan, penyimpanan, konversi, distribusi, dan proteksi energi.
2. **IoT dan Central Monitoring** – akuisisi data, komunikasi, penyimpanan data lokal, dan visualisasi.
3. **Pole dan Bug Preventer** – dua unit perangkat lapangan dengan sumber daya mandiri, sensor, komunikasi, alarm, dan modul pengendalian hama.

## 4.2 Arsitektur aliran daya utama

```text
PV ARRAY 2 x 580 Wp
        |
        v
PV DC ISOLATOR + DC SPD
        |
        v
MPPT 250 V / 30 A
        |
        v
PROTEKSI DC OUTPUT
        |
        v
BATTERY BANK GEL 48 V / 120 Ah
(4 x 12 V / 120 Ah, SERIES)
        |
        +---------------------> DC-DC CONVERTER
        |                              |
        |                              v
        |                       ESP32 MASTER / SENSOR
        |
        v
BATTERY MAIN FUSE + DISCONNECT
        |
        v
INVERTER PURE SINE WAVE
48 VDC / 220 VAC / 1,000 W
        |
        v
AC DISTRIBUTION PANEL
MCB + RCCB + AC SPD + PE/N BAR
        |
        +-----------> POMPA SHIMIZU PS-135 E
        |
        +-----------> OUTDOOR SOCKET 1
        |
        +-----------> OUTDOOR SOCKET 2
```

**Catatan:** Diagram ini adalah diagram konseptual. Susunan final proteksi, posisi isolator, fuse, MCB, SPD, RCCB, dan busbar harus ditentukan melalui SLD hasil perhitungan dan datasheet komponen.

## 4.3 Arsitektur monitoring dan komunikasi

```text
PV SENSOR -----------+
BATTERY SHUNT -------+
BATTERY VOLTAGE -----+
TEMPERATURE SENSOR --+----> ESP32 MASTER
INVERTER / LOAD -----+             |
                                   v
                            LOCAL DATA PROCESSING
                                   |
                    +--------------+--------------+
                    |                             |
                    v                             v
              CENTRAL DISPLAY              LOCAL NETWORK
                                                  |
                                                  v
                                            MAIN ROUTER
                                                  |
                              +-------------------+-------------------+
                              |                                       |
                              v                                       v
                       OUTDOOR AP 1                              OUTDOOR AP 2
                              |                                       |
                              v                                       v
                        ESP32 REMOTE 1                         ESP32 REMOTE 2
                              |                                       |
                       POLE SENSOR 1                           POLE SENSOR 2
                       BUG PREVENTER 1                          BUG PREVENTER 2
```

Komunikasi menggunakan Wi-Fi lokal. Sistem tetap harus dapat melakukan pemantauan lokal ketika internet publik tidak tersedia. Koneksi antara pole dan pusat harus diuji berdasarkan jarak, halangan, interferensi, dan posisi pemasangan access point.

## 4.4 Arsitektur masing-masing pole

```text
PV 100 Wp
   |
   v
MPPT 10 A
   |
   v
BATTERY 12 V / 30 Ah
   |
   +------> DC-DC CONVERTER
   |                 |
   |                 v
   |             ESP32 REMOTE
   |                 |
   |       +---------+----------+
   |       |         |          |
   |       v         v          v
   |    SENSOR    SENSOR     ALARM
   |    TEGANGAN  ARUS/SUHU  BUZZER
   |
   +------> MODUL BUG PREVENTER
             (DRIVER + TRANSDUSER
              ULTRASONIK, SETELAH
              SPESIFIKASI DIVERIFIKASI)
```

**Pemisahan fungsi:**
- Buzzer 12 V berfungsi sebagai alarm/status lokal.
- Transduser ultrasonik merupakan aktuator terpisah untuk Bug Preventer.
- Buzzer tidak boleh ditulis sebagai pengganti transduser ultrasonik.
- Driver dan transduser wajib diuji frekuensi, daya, pola pancaran, suhu, serta konsumsi energinya.

---

# 5. SPESIFIKASI TEKNIS BASELINE

## 5.1 Power Generator Utama

| Parameter | Spesifikasi revisi | Catatan |
|---|---|---|
| Modul PV | 2 × LESSO N-Type 580 Wp | Total 1.160 Wp |
| Konfigurasi PV | Ditentukan setelah verifikasi MPPT dan datasheet modul | Jangan menetapkan seri/paralel sebelum cek Voc dingin, Vmp, dan batas MPPT |
| MPPT utama | 250 V / 30 A | Harus mendukung bank 48 V dan profil GEL |
| Baterai | 4 × SMT Power GEL 12 V 120 Ah | Pastikan datasheet mengizinkan koneksi seri 4 unit |
| Konfigurasi baterai | 48 V / 120 Ah | 4 unit seri, kapasitas Ah tidak dijumlahkan |
| Energi nominal baterai | 5,76 kWh | 48 V × 120 Ah |
| Energi rencana pada 50% DoD | 2,88 kWh DC | Perkiraan konservatif; ikuti batas produsen |
| Inverter | Pure sine wave 48 V / 1.000 W | Daya kontinu; surge harus diperiksa |
| Keluaran AC | 220 VAC, 50 Hz | Verifikasi toleransi keluaran |
| Pompa | Shimizu PS-135 E | Input acuan sekitar 330 W; arus start perlu diuji |
| Panel box utama | Outdoor 50 × 60 × 30 cm | Untuk distribusi/kontrol; bukan tempat baterai dan inverter |

### Perhitungan energi awal

Kapasitas energi nominal baterai:

\[
E_{nominal}=V\times Ah
\]

\[
E_{nominal}=48\times120=5760\ Wh=5,76\ kWh
\]

Dengan asumsi perencanaan 50% DoD:

\[
E_{usable,DC}=5,76\times0,50=2,88\ kWh
\]

Dengan efisiensi inverter asumsi 90%:

\[
E_{usable,AC}=2,88\times0,90=2,592\ kWh
\]

Nilai ini merupakan estimasi perencanaan. Energi yang benar-benar dapat digunakan bergantung pada tegangan cut-off, temperatur, laju pengosongan, kondisi baterai, dan rekomendasi produsen GEL.

Estimasi produksi PV awal dengan asumsi PSH 4,5 jam/hari dan performance ratio 0,75:

\[
E_{PV}=1,16\ kWp\times4,5\ jam/hari\times0,75
\]

\[
E_{PV}\approx3,915\ kWh/hari
\]

Angka tersebut bukan jaminan produksi harian. Produksi aktual harus diukur dan dapat berubah akibat cuaca, shading, orientasi, temperatur, dan rugi-rugi sistem.

### Pemeriksaan arus inverter

Untuk inverter 1.000 W, tegangan bank 48 V, dan efisiensi 90%:

\[
I_{DC}\approx\frac{P_{AC}}{V_{DC}\times\eta}
\]

\[
I_{DC}\approx\frac{1000}{48\times0,90}=23,15\ A
\]

Nilai ini adalah arus DC perkiraan pada beban keluaran 1.000 W. Pemilihan kabel, fuse, dan disconnect tetap harus mempertimbangkan surge, temperatur, panjang kabel, metode instalasi, dan spesifikasi inverter.

### Catatan kompatibilitas baterai GEL

- Pastikan empat baterai 12 V 120 Ah dari tipe/model yang sama.
- Pastikan produsen mengizinkan konfigurasi seri 4 unit untuk bank 48 V.
- Gunakan kabel interkoneksi dengan panjang dan penampang seragam.
- Jangan mengasumsikan terdapat BMS digital atau komunikasi CAN/RS485.
- Atur bulk/absorption/float dan batas tegangan sesuai datasheet baterai.
- Hindari equalization kecuali secara eksplisit diperbolehkan oleh produsen baterai GEL.
- Pasang battery shunt monitor pada jalur negatif bank baterai sehingga arus charge dan discharge seluruh sistem terukur.
- Sediakan ventilasi sesuai panduan produsen, proteksi terminal, dan akses inspeksi.

## 5.2 Proteksi dan distribusi listrik

Komponen proteksi yang dipertahankan dalam baseline:

- PV DC isolator.
- DC SPD Type 2 untuk sisi PV.
- Fuse utama baterai beserta holder dan disconnect.
- Proteksi keluaran MPPT.
- MCB utama AC.
- RCCB 2P 30 mA.
- MCB cabang pompa.
- MCB cabang stopkontak.
- AC SPD Type 2.
- Busbar positif/negatif DC.
- Neutral bar dan protective earth bar.
- Ground rod, kabel grounding, dan clamp.
- DIN rail, terminal block, cable gland, duct, ferrule, label, dan lug/skun.

**Aturan keselamatan:** proteksi keselamatan tidak boleh dihilangkan atau diturunkan kualitasnya hanya untuk mengejar batas biaya. Rating fuse/MCB tidak boleh diputuskan hanya dari perkiraan. Lakukan koordinasi berdasarkan arus kerja, arus gangguan, karakteristik perangkat, breaking capacity, dan kemampuan kabel.

## 5.3 Kabel dan konektor

Ukuran berikut merupakan titik awal rancangan, bukan persetujuan final:

| Jalur | Acuan awal | Verifikasi wajib |
|---|---|---|
| PV ke MPPT | Kabel PV 6 mm² dengan konektor MC4 | Arus string, panjang, temperatur, metode pemasangan, dan voltage drop |
| MPPT ke baterai | Kabel tembaga 16 mm² | Arus keluaran MPPT, panjang, dan proteksi |
| Baterai ke inverter | Kabel tembaga fleksibel 35 mm² | Arus inverter, surge, panjang loop, terminal, dan rekomendasi inverter |
| Distribusi AC | Kabel 3 × 2,5 mm² | Arus cabang, panjang, metode instalasi, dan proteksi |
| Pompa | Kabel 3 × 1,5 mm² sebagai acuan awal | Arus nameplate, panjang, start motor, dan lingkungan |
| Pole | Sesuai arus DC dan jarak perangkat | Voltage drop, proteksi, dan ketahanan outdoor |

Gunakan konektor, skun, lug, gland, dan isolasi yang sesuai rating arus, tegangan, temperatur, dan kondisi lingkungan. Kabel baterai harus menggunakan terminal crimp yang sesuai dan ditutup pelindung terminal.

## 5.4 Pompa air

Pompa yang dimasukkan dalam revisi:

- Model: Shimizu PS-135 E.
- Sistem: 220 VAC, satu fase.
- Daya input acuan: sekitar 330 W.
- Daya motor/output acuan: sekitar 125 W.
- Kinerja aliran dan head mengikuti kurva pompa dan kondisi instalasi.

Pompa harus diperlakukan sebagai beban motor dengan arus awal yang dapat lebih tinggi daripada arus operasi normal. Sebelum operasi rutin:
1. Verifikasi nameplate dan datasheet pompa aktual.
2. Ukur arus start dan arus steady-state.
3. Uji kemampuan surge inverter.
4. Uji pompa tanpa beban lain yang tidak diperlukan.
5. Tetapkan prosedur prioritas beban jika baterai rendah.
6. Jangan menjanjikan pompa dapat beroperasi bersamaan dengan seluruh beban stopkontak sebelum pengujian dilakukan.

## 5.5 IoT dan Central Monitoring

| Komponen | Jumlah | Fungsi |
|---|---:|---|
| ESP32 Master | 1 | Akuisisi dan koordinasi monitoring pusat |
| Sensor tegangan DC | 1 set | Pengukuran tegangan sistem |
| Sensor arus DC | 2 | Pengukuran jalur yang ditentukan |
| Battery shunt monitor | 1 | Pengukuran arus masuk/keluar dan estimasi SOC |
| DS18B20 waterproof | 2 | Pemantauan temperatur |
| TFT LCD central | 1 | Tampilan utama di pusat |
| Router Wi-Fi | 1 | Jaringan lokal |
| Outdoor access point/extender | 2 | Konektivitas ke dua pole |
| DC-DC converter | 1 set | Catu daya stabil untuk elektronik |
| Enclosure IoT | 1 | Proteksi perangkat monitoring |
| Kabel komunikasi dan konektor | 1 lot | Interkoneksi sensor dan jaringan |

### Parameter dashboard

Dashboard pusat setidaknya menampilkan:

1. Tegangan PV.
2. Arus PV.
3. Daya PV.
4. Energi PV kumulatif.
5. Tegangan baterai.
6. Arus charge/discharge baterai.
7. Estimasi SOC baterai.
8. Temperatur baterai atau ruang baterai.
9. Status inverter.
10. Status pompa.
11. Status jaringan dan ESP32 Master.
12. Status komunikasi Pole 1 dan Pole 2.
13. Tegangan baterai masing-masing pole.
14. Status sensor pole.
15. Status alarm dan Bug Preventer.
16. Waktu pembaruan data dan status data valid/tidak valid.

SOC pada baterai GEL merupakan estimasi berbasis pengukuran eksternal. SOC tidak boleh dinyatakan sebagai pembacaan BMS. Algoritma estimasi perlu dikalibrasi dan dijelaskan keterbatasannya.

## 5.6 Dua unit Pole

Setiap pole memiliki baseline:

| Komponen | Jumlah per pole | Total dua pole |
|---|---:|---:|
| Panel surya 100 Wp | 1 | 2 |
| Baterai 12 V 30 Ah | 1 | 2 |
| MPPT 10 A | 1 | 2 |
| ESP32 Remote | 1 | 2 |
| Sensor ultrasonik jarak/objek waterproof | 1 | 2 |
| Sensor tegangan/arus/temperatur | 1 set | 2 set |
| Buzzer 12 V | 1 | 2 |
| DC-DC converter | 1 | 2 |
| Enclosure IP65 | 1 | 2 |
| Kabel, mounting, konektor | 1 set | 2 set |
| Struktur pole/rack | 1 | 2 |
| PoE injector/adaptor outdoor | 1 | 2 |

Catatan:
- Perangkat jaringan outdoor harus memiliki sumber daya yang sesuai. Jangan mengasumsikan seluruh access point dapat ditenagai oleh baterai pole tanpa menghitung konsumsi daya 24 jam.
- Jika access point memakai PoE, pastikan tegangan, standar PoE, injector, dan kebutuhan daya sesuai perangkat.
- Penempatan AP perlu diuji agar sinyal dari router pusat tetap memadai.
- Kapasitas baterai pole harus diuji terhadap beban ESP32, sensor, buzzer, Bug Preventer, dan perangkat jaringan yang benar-benar disuplai dari pole.

## 5.7 Bug Preventer

Bug Preventer merupakan subsistem pengendalian hama berbasis gelombang ultrasonik yang harus dikembangkan dan diuji sebagai perangkat terpisah dari alarm buzzer.

Persyaratan minimum:
- Memiliki driver penggerak transduser yang sesuai dengan spesifikasi transduser.
- Frekuensi kerja ditentukan dari karakteristik hama sasaran dan hasil uji laboratorium; rentang 20–65 kHz dari proposal lama hanya boleh dipakai sebagai rentang eksplorasi awal, bukan spesifikasi final tanpa pengukuran.
- Memiliki pengaturan duty cycle atau jadwal operasi.
- Memiliki proteksi arus lebih, temperatur, dan kondisi tegangan rendah.
- Default OFF ketika ESP32 reboot atau komunikasi hilang.
- Memiliki interlock perangkat keras untuk pemutusan aktuator jika dibutuhkan.
- Merekam waktu aktif, frekuensi, duty cycle, status driver, dan gangguan.
- Tidak mengklaim efektivitas pada burung, tikus, dan semua serangga sekaligus tanpa bukti spesifik.

**Open item penting:** BOM revisi saat ini mencantumkan buzzer 12 V tetapi belum merinci secara eksplisit harga dan spesifikasi driver serta transduser ultrasonik. Sebelum proposal final dan pengadaan, tim harus menetapkan:
1. Jenis hama sasaran prioritas.
2. Jenis transduser dan frekuensi resonansinya.
3. Daya listrik driver dan kebutuhan arus.
4. SPL dan pola pancaran terukur.
5. Jarak efektif yang diuji.
6. Proteksi dan enclosure.
7. Harga dua set driver-transduser.
8. Penyesuaian internal RAB Rp35 juta tanpa mengurangi proteksi keselamatan.

Jika komponen ultrasonik belum dapat dikunci, statusnya harus ditulis sebagai prototipe pengembangan yang menunggu verifikasi, bukan perangkat siap operasi.

---

# 6. KEBUTUHAN FUNGSIONAL DAN NON-FUNGSIONAL

## 6.1 Functional Requirements

| ID | Kebutuhan | Kriteria penerimaan |
|---|---|---|
| FR-01 | Sistem menghasilkan daya dari PV | Tegangan dan arus PV terbaca pada kondisi operasi |
| FR-02 | MPPT mengisi bank baterai | Profil pengisian sesuai datasheet GEL |
| FR-03 | Inverter memasok beban AC | Keluaran AC stabil pada pengujian beban |
| FR-04 | Pompa dapat diuji sebagai beban | Start dan operasi tidak menyebabkan inverter trip pada kondisi uji yang ditetapkan |
| FR-05 | Monitoring energi pusat | Parameter utama tampil di dashboard dan display |
| FR-06 | Estimasi SOC baterai | Nilai dihitung dari pengukuran shunt/tegangan dan diberi label estimasi |
| FR-07 | Pole mengirim data | Data Pole 1 dan Pole 2 diterima pusat |
| FR-08 | Sistem menyimpan log | Data memiliki timestamp dan status validitas |
| FR-09 | Alarm lokal bekerja | Buzzer aktif sesuai kondisi alarm yang diprogram |
| FR-10 | Bug Preventer dikendalikan | Driver/transduser aktif sesuai jadwal dan interlock |
| FR-11 | Kondisi komunikasi gagal aman | Aktuator Bug Preventer masuk kondisi OFF saat timeout |
| FR-12 | Sistem dapat dioperasikan lokal | Monitoring tetap tersedia tanpa internet publik |

## 6.2 Non-Functional Requirements

- **Safety:** proteksi listrik bekerja secara independen dari ESP32.
- **Reliability:** sistem tidak mengaktifkan aktuator ketika kondisi tegangan/temperatur di luar batas.
- **Maintainability:** kabel, terminal, fuse, sensor, dan modul dapat diakses untuk inspeksi.
- **Usability:** dashboard mudah dipahami operator mitra.
- **Modularity:** pembangkit utama, monitoring, dan pole dapat diuji terpisah.
- **Data integrity:** data memiliki timestamp, satuan, dan penanda sensor error.
- **Environmental protection:** perangkat outdoor menggunakan enclosure, gland, konektor, dan mounting sesuai kondisi lapangan.
- **Offline capability:** fungsi utama tidak bergantung pada internet publik.

---

# 7. PERSYARATAN KESELAMATAN DAN BUG PREVENTER LOGIC

## 7.1 Prinsip fail-safe

1. Status awal aktuator Bug Preventer adalah OFF saat boot.
2. Driver tidak aktif ketika tegangan suplai berada di luar rentang aman.
3. Driver mati ketika temperatur melebihi batas desain.
4. Driver mati ketika komunikasi remote mengalami timeout.
5. Hardware watchdog digunakan untuk mendeteksi firmware hang.
6. Pemutus darurat bekerja melalui jalur perangkat keras dan tidak bergantung pada software.
7. Proteksi arus lebih dan hubung singkat harus bekerja tanpa perintah mikrokontroler.

## 7.2 Status operasi

| Status | Kondisi | Tindakan |
|---|---|---|
| NORMAL | Tegangan, temperatur, dan komunikasi normal | Monitoring berjalan |
| WARNING | SOC/tegangan mulai rendah atau sensor memberi peringatan | Tampilkan peringatan dan batasi beban non-prioritas |
| LOW BATTERY | Tegangan mencapai batas yang ditetapkan produsen | Nonaktifkan beban/aktuator non-prioritas |
| COMMUNICATION LOST | Data pole tidak diterima melewati timeout | Tandai data stale; aktuator lokal masuk OFF |
| SENSOR ERROR | Pembacaan tidak valid | Jangan menggunakan data untuk keputusan kritis |
| OVER TEMPERATURE | Temperatur melebihi batas desain | Nonaktifkan aktuator terkait |
| EMERGENCY STOP | Tombol darurat ditekan | Putus suplai aktuator melalui interlock hardware |

Nilai ambang tegangan dan temperatur tidak boleh ditetapkan secara generik. Nilai final harus mengikuti datasheet baterai, inverter, driver, dan hasil pengujian.

---

# 8. RENCANA PENGUJIAN DAN COMMISSIONING

## 8.1 Pengujian Power Generator Utama

1. Pemeriksaan visual dan mekanik.
2. Verifikasi datasheet PV, MPPT, baterai, inverter, dan pompa.
3. Verifikasi polaritas dan kontinuitas grounding.
4. Pengukuran Voc string PV.
5. Pengujian MPPT dan profil pengisian GEL.
6. Pengukuran tegangan dan arus bank baterai.
7. Pengujian inverter tanpa beban dan dengan beban bertahap.
8. Pengujian start pompa dan pengukuran arus awal.
9. Pengujian beban stopkontak sesuai batas sistem.
10. Pengujian proteksi MCB, fuse, RCCB, SPD, dan emergency shutdown sesuai prosedur aman.
11. Uji operasi berkelanjutan dan pemantauan temperatur terminal/kabel.

## 8.2 Pengujian IoT

- Bandingkan pembacaan sensor tegangan dengan multimeter referensi.
- Bandingkan pembacaan arus dengan alat ukur referensi.
- Verifikasi battery shunt membaca arus charge dan discharge dengan arah yang benar.
- Uji estimasi SOC pada beberapa kondisi pengisian dan pengosongan.
- Verifikasi temperatur sensor.
- Uji pembaruan data dashboard.
- Uji penyimpanan log dan timestamp.
- Uji kehilangan koneksi Wi-Fi dan pemulihan koneksi.
- Uji komunikasi masing-masing pole.
- Uji kondisi sensor terputus dan pembacaan tidak masuk akal.

Target galat pengukuran awal dapat ditetapkan ≤5% untuk sensor yang sesuai kelasnya, tetapi target akhir harus disesuaikan dengan datasheet sensor dan alat referensi. Jangan menetapkan target ≤3% sebelum kemampuan sensor dan metode kalibrasinya dibuktikan.

## 8.3 Pengujian Pole

- Uji tegangan panel dan arus pengisian.
- Uji tegangan baterai dan konsumsi energi harian.
- Uji komunikasi ke pusat pada kondisi jarak lapangan aktual.
- Uji ketahanan koneksi saat cuaca dan halangan berubah.
- Uji sensor dan alarm buzzer.
- Uji konsumsi daya setiap modul selama 24 jam.
- Uji otonomi baterai pole.
- Uji ingress protection dan pemasangan kabel outdoor.

## 8.4 Pengujian Bug Preventer

1. Verifikasi frekuensi keluaran driver.
2. Verifikasi bentuk sinyal dan daya keluaran menggunakan instrumen yang sesuai.
3. Ukur SPL dengan alat ukur yang sesuai untuk rentang ultrasonik.
4. Ukur perubahan SPL terhadap jarak dan orientasi.
5. Uji temperatur driver selama operasi.
6. Uji duty cycle dan jadwal kerja.
7. Uji kondisi baterai rendah.
8. Uji komunikasi terputus dan watchdog.
9. Lakukan pengamatan hama pada petak perlakuan dan petak kontrol.
10. Dokumentasikan organisme non-target dan kemungkinan habituasi.

Pengujian biologis perlu mencatat jenis hama, jumlah sampel, waktu observasi, kondisi cuaca, fase tanaman, perlakuan, kontrol, dan metode pencacahan. Kesimpulan harus dibatasi pada data yang benar-benar diperoleh.

## 8.5 Desain pengujian lapangan

Desain awal:
- Petak perlakuan: area yang dipasangi dua pole Bug Preventer.
- Petak kontrol: area pembanding tanpa aktivasi Bug Preventer.
- Kedua petak sebisa mungkin memiliki varietas, umur tanaman, dan perlakuan agronomi yang sebanding.
- Jarak antarpetak harus mempertimbangkan kemungkinan rambatan akustik.
- Catat baseline sebelum aktivasi dan pengamatan berkala setelah aktivasi.

Indikator:
- Jumlah/aktivitas hama per satuan sampel.
- Frekuensi dan duty cycle perangkat.
- SPL pada beberapa jarak.
- Kondisi cuaca dan kecepatan angin.
- Konsumsi energi perangkat.
- Perubahan aktivitas hama antara perlakuan dan kontrol.

Tidak boleh menyimpulkan eliminasi hama secara absolut hanya dari perangkat menyala atau dari pengamatan singkat.

---

# 9. METODE PELAKSANAAN PROGRAM

## Tahap 1 – Survei dan identifikasi mitra
- Menentukan kelompok tani dan lokasi definitif.
- Mengidentifikasi kebutuhan energi dan profil beban.
- Mendata jenis hama dominan bersama mitra/PPL.
- Mengukur kondisi lokasi, shading, akses kendaraan, jarak komunikasi, dan potensi banjir.
- Menetapkan lokasi PV, panel distribusi, baterai, pompa, dua pole, serta petak kontrol.

## Tahap 2 – Finalisasi rekayasa
- Verifikasi datasheet seluruh komponen.
- Menghitung konfigurasi string PV.
- Memastikan batas MPPT dan profil GEL.
- Menyusun SLD dan perhitungan kabel/proteksi.
- Menghitung neraca energi harian dan beban prioritas.
- Memfinalisasi arsitektur IoT dan jaringan.
- Memfinalisasi modul driver-transduser Bug Preventer.
- Menutup seluruh open items sebelum pembelian.

## Tahap 3 – Pengadaan dan fabrikasi
- Pengadaan komponen sesuai BOM final.
- Fabrikasi rangka PV dan pole.
- Pembuatan panel distribusi.
- Perakitan monitoring dan dashboard.
- Perakitan dua node pole.
- Pengujian laboratorium sebelum mobilisasi.

## Tahap 4 – Instalasi lapangan
- Pemasangan struktur dan panel PV.
- Pemasangan bank baterai di rak terpisah dan berventilasi.
- Pemasangan inverter pada lokasi berventilasi.
- Pemasangan panel distribusi pada box outdoor.
- Pemasangan pompa dan jalur pipa.
- Pemasangan router dan access point.
- Pemasangan dua pole.
- Pengujian koneksi dan keselamatan.

## Tahap 5 – Commissioning dan pelatihan
- Menjalankan checklist commissioning.
- Menguji dashboard dan seluruh sensor.
- Menguji pompa dan batas beban.
- Menguji Bug Preventer dan fungsi fail-safe.
- Melatih mitra terkait operasi, pemantauan, dan tindakan darurat.
- Menyerahkan SOP dan logbook.

## Tahap 6 – Evaluasi dan keberlanjutan
- Melakukan pengamatan performa energi.
- Mengevaluasi data monitoring.
- Mengevaluasi hasil uji Bug Preventer.
- Memperbaiki konfigurasi berdasarkan hasil lapangan.
- Menetapkan kader teknis mitra.
- Menyerahkan sistem dan dokumen O&M.

---

# 10. TARGET LUARAN DAN INDIKATOR KEBERHASILAN

| Luaran | Target | Indikator verifikasi |
|---|---|---|
| Demonstrator PLTS off-grid | 1 sistem 1.160 Wp | PV, MPPT, baterai, inverter, dan distribusi beroperasi |
| Bank baterai | 48 V 120 Ah GEL | Tegangan, arus, temperatur, dan estimasi SOC dapat dipantau |
| Pompa air | 1 unit | Berhasil diuji start dan operasi pada kondisi beban yang ditetapkan |
| Central monitoring | 1 sistem | Parameter utama tampil pada display dan dashboard |
| Pole IoT | 2 unit | Kedua pole mengirim data ke pusat |
| Bug Preventer | 2 titik prototipe | Frekuensi, SPL, konsumsi daya, dan respons lapangan terdokumentasi |
| SOP O&M | 1 dokumen | Memuat startup, shutdown, inspeksi, keselamatan, dan troubleshooting |
| Pelatihan mitra | Minimal 1 kegiatan | Minimal 80% peserta memenuhi evaluasi pemahaman/praktik |
| Dokumentasi | 1 paket | Foto, video, dan laporan kegiatan tersedia |

Target produksi energi dan waktu operasi harus ditetapkan setelah profil beban, PSH lokasi, dan hasil commissioning tersedia. Jangan menjanjikan produksi energi harian atau runtime tertentu tanpa pengukuran.

---

# 11. RENCANA ANGGARAN BIAYA (RAB)

## 11.1 Kebijakan anggaran

| Kelompok anggaran | Nilai |
|---|---:|
| A. Perangkat dan material | **Rp35.000.000** |
| B. Biaya pelatihan | Rp2.500.000 |
| C. Biaya lain-lain/dokumentasi | Rp3.000.000 |
| D. Transportasi dan akomodasi | Rp6.500.000 |
| E. Jasa/tenaga instalasi | Rp3.000.000 |
| **TOTAL** | **Rp50.000.000** |

Ketentuan:
- Anggaran perangkat Rp35.000.000 adalah alokasi tetap.
- Biaya non-perangkat Rp15.000.000 tidak boleh diambil dari alokasi perangkat.
- Total pengajuan tidak boleh melebihi Rp50.000.000.
- Seluruh harga merupakan estimasi perencanaan yang wajib diverifikasi dengan quotation.
- Item tambahan untuk commissioning dan instalasi harus dibuktikan kebutuhan serta kewajaran harganya.

## 11.2 A. Perangkat dan material – Rp35.000.000

### A.1 Power Generator Utama

| No. | Nama barang | Jumlah | Harga satuan | Harga total |
|---:|---|---:|---:|---:|
| 1 | Panel surya LESSO N-Type 580 Wp | 2 unit | Rp2.170.000 | Rp4.340.000 |
| 2 | Baterai SMT Power GEL 12 V 120 Ah | 4 unit | Rp2.600.000 | Rp10.400.000 |
| 3 | MPPT 48 V, 250 V / 30 A | 1 unit | Rp1.350.000 | Rp1.350.000 |
| 4 | Inverter pure sine wave 48 V / 1.000 W | 1 unit | Rp1.000.000 | Rp1.000.000 |
| 5 | Pompa Shimizu PS-135 E | 1 unit | Rp850.000 | Rp850.000 |
| 6 | Panel box outdoor 50 × 60 × 30 cm | 1 unit | Rp462.500 | Rp462.500 |
| 7 | PV DC isolator 2P | 1 unit | Rp250.000 | Rp250.000 |
| 8 | DC SPD Type 2 PV | 1 unit | Rp300.000 | Rp300.000 |
| 9 | Battery fuse + holder | 1 set | Rp300.000 | Rp300.000 |
| 10 | MPPT fuse + holder | 1 set | Rp150.000 | Rp150.000 |
| 11 | Main AC MCB 2P | 1 unit | Rp120.000 | Rp120.000 |
| 12 | RCCB 2P 30 mA | 1 unit | Rp250.000 | Rp250.000 |
| 13 | MCB cabang pompa | 1 unit | Rp120.000 | Rp120.000 |
| 14 | MCB cabang stopkontak | 1 unit | Rp120.000 | Rp120.000 |
| 15 | AC SPD Type 2 | 1 unit | Rp250.000 | Rp250.000 |
| 16 | Kabel PV 6 mm² + MC4 | 1 lot | Rp450.000 | Rp450.000 |
| 17 | Kabel MPPT ke baterai 16 mm² | 1 lot | Rp300.000 | Rp300.000 |
| 18 | Kabel baterai ke inverter 35 mm² + skun | 1 lot | Rp650.000 | Rp650.000 |
| 19 | Kabel AC 3 × 2,5 mm² | 1 lot | Rp350.000 | Rp350.000 |
| 20 | Kabel pompa 3 × 1,5 mm² | 1 lot | Rp150.000 | Rp150.000 |
| 21 | Busbar DC positif dan negatif | 1 set | Rp250.000 | Rp250.000 |
| 22 | Terminal block, DIN rail, PE bar, N bar, gland, duct | 1 lot | Rp450.000 | Rp450.000 |
| 23 | Stopkontak outdoor IP55/IP66 | 2 unit | Rp150.000 | Rp300.000 |
| 24 | Pipa PVC, fitting, check valve | 1 lot | Rp550.000 | Rp550.000 |
| 25 | Float switch + relay pompa | 1 set | Rp250.000 | Rp250.000 |
| 26 | Ground rod, kabel, clamp | 1 set | Rp350.000 | Rp350.000 |
| 27 | Struktur mounting PV + rak baterai | 1 set | Rp800.000 | Rp800.000 |
|  | **Subtotal A.1** |  |  | **Rp25.112.500** |

### A.2 IoT dan Central Monitoring

| No. | Nama barang | Jumlah | Harga satuan | Harga total |
|---:|---|---:|---:|---:|
| 1 | ESP32 Master | 1 unit | Rp100.000 | Rp100.000 |
| 2 | Sensor tegangan DC | 1 unit | Rp100.000 | Rp100.000 |
| 3 | Sensor arus DC | 2 unit | Rp100.000 | Rp200.000 |
| 4 | Battery shunt monitor | 1 unit | Rp250.000 | Rp250.000 |
| 5 | DS18B20 waterproof | 2 unit | Rp40.000 | Rp80.000 |
| 6 | TFT LCD central | 1 unit | Rp350.000 | Rp350.000 |
| 7 | Router Wi-Fi utama | 1 unit | Rp200.000 | Rp200.000 |
| 8 | Outdoor Wi-Fi extender/access point | 2 unit | Rp200.000 | Rp400.000 |
| 9 | DC-DC converter | 1 unit | Rp100.000 | Rp100.000 |
| 10 | Enclosure IoT | 1 unit | Rp150.000 | Rp150.000 |
| 11 | Kabel komunikasi dan konektor | 1 lot | Rp100.000 | Rp100.000 |
|  | **Subtotal A.2** |  |  | **Rp2.030.000** |

### A.3 Pole dan Wireless Monitoring

| No. | Nama barang | Jumlah | Harga satuan | Harga total |
|---:|---|---:|---:|---:|
| 1 | Panel surya 100 Wp | 2 unit | Rp500.000 | Rp1.000.000 |
| 2 | Baterai 12 V 30 Ah | 2 unit | Rp500.000 | Rp1.000.000 |
| 3 | MPPT 10 A | 2 unit | Rp250.000 | Rp500.000 |
| 4 | ESP32 Remote | 2 unit | Rp100.000 | Rp200.000 |
| 5 | Sensor ultrasonik waterproof | 2 unit | Rp80.000 | Rp160.000 |
| 6 | Sensor tegangan/arus/temperatur | 2 set | Rp100.000 | Rp200.000 |
| 7 | Buzzer 12 V | 2 unit | Rp20.000 | Rp40.000 |
| 8 | DC-DC converter | 2 unit | Rp40.000 | Rp80.000 |
| 9 | Enclosure IP65 | 2 unit | Rp150.000 | Rp300.000 |
| 10 | Kabel, mounting, dan konektor | 2 set | Rp150.000 | Rp300.000 |
| 11 | Struktur pole/rack | 2 set | Rp300.000 | Rp600.000 |
| 12 | PoE injector/adaptor outdoor | 2 unit | Rp50.000 | Rp100.000 |
|  | **Subtotal A.3** |  |  | **Rp4.480.000** |

**Catatan kritis A.3:** rincian di atas belum secara eksplisit memisahkan driver dan transduser ultrasonik Bug Preventer. Komponen tersebut harus dimasukkan ke BOM final setelah spesifikasi dan quotation tersedia. Lakukan penyesuaian alokasi di dalam plafon perangkat Rp35.000.000; jangan mengurangi komponen proteksi keselamatan.

### A.4 Material Pendukung Instalasi dan Commissioning

| No. | Nama barang | Jumlah | Harga satuan | Harga total |
|---:|---|---:|---:|---:|
| 1 | Pondasi/anchor pole | 2 set | Rp450.000 | Rp900.000 |
| 2 | Conduit/cable tray dan aksesori | 1 lot | Rp550.000 | Rp550.000 |
| 3 | DIN rail AC energy meter | 1 unit | Rp250.000 | Rp250.000 |
| 4 | Panel voltmeter/ammeter | 1 set | Rp300.000 | Rp300.000 |
| 5 | Material grounding/bonding tambahan | 1 lot | Rp400.000 | Rp400.000 |
| 6 | Cable ties, ferrule, label, baut, mur, aksesori | 1 lot | Rp477.500 | Rp477.500 |
| 7 | Perlengkapan pengujian/commissioning dan consumables | 1 lot | Rp500.000 | Rp500.000 |
|  | **Subtotal A.4** |  |  | **Rp3.377.500** |

### Rekapitulasi perangkat

| Subbagian | Jumlah |
|---|---:|
| A.1 Power Generator Utama | Rp25.112.500 |
| A.2 IoT dan Central Monitoring | Rp2.030.000 |
| A.3 Pole dan Wireless Monitoring | Rp4.480.000 |
| A.4 Material Pendukung dan Commissioning | Rp3.377.500 |
| **Total perangkat dan material** | **Rp35.000.000** |

## 11.3 B. Biaya pelatihan – Rp2.500.000

| No. | Uraian | Volume | Harga satuan | Jumlah |
|---:|---|---:|---:|---:|
| 1 | Rapat koordinasi tim | 4 kali | Rp250.000 | Rp1.000.000 |
| 2 | Konsumsi pelatihan | 30 orang | Rp30.000 | Rp900.000 |
| 3 | Modul/materi pelatihan | 20 paket | Rp30.000 | Rp600.000 |
|  | **Subtotal B** |  |  | **Rp2.500.000** |

## 11.4 C. Biaya dokumentasi dan luaran – Rp3.000.000

| No. | Uraian | Volume | Harga satuan | Jumlah |
|---:|---|---:|---:|---:|
| 1 | Paket dokumentasi foto/video kegiatan | 1 paket | Rp1.200.000 | Rp1.200.000 |
| 2 | Editing video dan laporan | 1 paket | Rp800.000 | Rp800.000 |
| 3 | Artikel/publikasi dan paket luaran kegiatan | 1 paket | Rp1.000.000 | Rp1.000.000 |
|  | **Subtotal C** |  |  | **Rp3.000.000** |

## 11.5 D. Transportasi dan akomodasi – Rp6.500.000

| No. | Uraian | Volume | Harga satuan | Jumlah |
|---:|---|---:|---:|---:|
| 1 | Survei lokasi awal | 2 kali | Rp500.000 | Rp1.000.000 |
| 2 | Transportasi kendaraan tim | 4 kali | Rp750.000 | Rp3.000.000 |
| 3 | Akomodasi | 4 orang-malam | Rp300.000 | Rp1.200.000 |
| 4 | Uang harian | 8 orang-hari | Rp100.000 | Rp800.000 |
| 5 | Pengiriman/mobilisasi perangkat | 1 paket | Rp500.000 | Rp500.000 |
|  | **Subtotal D** |  |  | **Rp6.500.000** |

## 11.6 E. Jasa dan tenaga instalasi – Rp3.000.000

| No. | Uraian | Volume | Harga satuan | Jumlah |
|---:|---|---:|---:|---:|
| 1 | Teknisi instalasi/fabrikasi | 6 orang-hari | Rp250.000 | Rp1.500.000 |
| 2 | Asisten lapangan | 6 orang-hari | Rp250.000 | Rp1.500.000 |
|  | **Subtotal E** |  |  | **Rp3.000.000** |

## 11.7 Rekapitulasi keseluruhan

| Komponen | Anggaran |
|---|---:|
| Perangkat dan material | Rp35.000.000 |
| Pelatihan | Rp2.500.000 |
| Dokumentasi dan luaran | Rp3.000.000 |
| Transportasi dan akomodasi | Rp6.500.000 |
| Jasa dan tenaga instalasi | Rp3.000.000 |
| **TOTAL ANGGARAN** | **Rp50.000.000** |

Persentase:
- Perangkat dan material: 70%.
- Biaya non-perangkat: 30%.

---

# 12. FMEA – ANALISIS RISIKO DAN PENCEGAHAN KEGAGALAN

FMEA digunakan untuk mengidentifikasi potensi kegagalan sebelum pengadaan, saat instalasi, dan selama operasi. Skala Severity (S), Occurrence (O), dan Detection (D) menggunakan nilai 1–10. RPN = S × O × D. Nilai awal berikut adalah penilaian kualitatif perencanaan dan harus diperbarui berdasarkan hasil uji.

| No. | Mode kegagalan | Dampak | S | O | D | RPN | Pencegahan/mitigasi |
|---:|---|---|---:|---:|---:|---:|---|
| 1 | Salah konfigurasi seri baterai GEL | Tegangan tidak seimbang, umur baterai menurun, risiko kerusakan | 9 | 4 | 6 | 216 | Verifikasi izin seri dari produsen, gunakan baterai identik, inspeksi tegangan tiap unit |
| 2 | Profil MPPT tidak sesuai GEL | Overcharge/undercharge dan degradasi baterai | 9 | 4 | 5 | 180 | Verifikasi profil bulk/absorption/float sesuai datasheet |
| 3 | Kabel DC undersized | Panas berlebih, voltage drop, kebakaran | 10 | 4 | 6 | 240 | Hitung KHA, panjang kabel, voltage drop, temperatur, dan proteksi |
| 4 | Rating fuse/MCB tidak tepat | Proteksi gagal atau nuisance trip | 10 | 3 | 7 | 210 | Koordinasi proteksi, DC-rated device, breaking capacity sesuai arus gangguan |
| 5 | Inverter gagal saat start pompa | Inverter trip atau rusak | 8 | 5 | 5 | 200 | Ukur inrush current, cek surge rating, uji start pompa secara terkontrol |
| 6 | Air masuk panel/enclosure | Korosi, short circuit, kerusakan elektronik | 8 | 5 | 5 | 200 | Enclosure sesuai IP, gland, drip loop, gasket, dan inspeksi |
| 7 | Shunt salah pemasangan | SOC dan arus tidak akurat | 7 | 4 | 5 | 140 | Seluruh arus bank melalui shunt, verifikasi arah dan kalibrasi |
| 8 | Wi-Fi pole terputus | Data pole tidak tampil di pusat | 6 | 5 | 4 | 120 | Site survey RF, watchdog, local buffering, status stale |
| 9 | Access point menguras baterai pole | Pole mati atau monitoring terhenti | 8 | 5 | 5 | 200 | Hitung Wh/hari, uji otonomi, optimasi jadwal dan catu daya AP |
| 10 | ESP32 hang | Monitoring atau kendali terganggu | 6 | 4 | 4 | 96 | Hardware watchdog, default OFF, logging dan recovery |
| 11 | Driver/transduser ultrasonik panas | Perangkat rusak atau tidak stabil | 8 | 4 | 6 | 192 | Uji termal, proteksi arus, duty cycle, heatsink dan enclosure |
| 12 | Bug Preventer tidak efektif | Tidak ada perubahan aktivitas hama | 7 | 6 | 7 | 294 | Uji kontrol-perlakuan, identifikasi spesies, ukur SPL, evaluasi frekuensi dan habituasi |
| 13 | Baterai pole kekurangan energi | Pole berhenti beroperasi | 7 | 5 | 5 | 175 | Neraca energi 24 jam, low-voltage cutoff, optimasi beban |
| 14 | Grounding tidak memadai | Risiko sengatan dan kerusakan surja | 10 | 3 | 7 | 210 | Pengukuran grounding, bonding, SPD, inspeksi instalasi |
| 15 | Data sensor tidak valid | Keputusan sistem salah | 7 | 4 | 5 | 140 | Validasi range, deteksi sensor putus, kalibrasi, data-quality flag |

## 12.1 Bug Preventer sebagai area risiko khusus

RPN tertinggi pada rancangan awal dapat berasal dari ketidakpastian efektivitas biologis. Mitigasinya bukan sekadar menambah daya pemancar, tetapi:
- Menetapkan spesies hama sasaran.
- Mengukur frekuensi dan SPL aktual.
- Mengukur pola pancaran dan atenuasi terhadap jarak.
- Menggunakan petak kontrol.
- Menghindari klaim efektivitas universal.
- Memeriksa dampak terhadap organisme non-target.
- Mengevaluasi habituasi dan kebutuhan variasi pola operasi.

---

# 13. BUG PREVENTER WORKFLOW DAN BUG PREVENTION CHECKLIST

Bagian ini menerapkan pendekatan **Bug Preventer** sebagai proses pencegahan kesalahan desain, pengadaan, instalasi, firmware, dan pengujian. Tujuannya adalah mencegah masalah ditemukan setelah sistem terpasang di lapangan.

## 13.1 Tahapan Bug Preventer

### A. Requirement validation
- [ ] Semua kebutuhan mitra tercatat.
- [ ] Profil beban aktual telah diukur/dikonfirmasi.
- [ ] Jumlah pole ditetapkan dua unit di seluruh dokumen.
- [ ] Fungsi buzzer dan transduser ultrasonik dibedakan.
- [ ] Semua parameter monitoring memiliki satuan dan rentang ukur.

### B. Engineering validation
- [ ] Datasheet panel PV sesuai dengan konfigurasi.
- [ ] Voc pada temperatur minimum tidak melampaui batas MPPT.
- [ ] MPPT mendukung bank 48 V dan baterai GEL.
- [ ] Produsen baterai mengizinkan empat unit seri.
- [ ] Tegangan charge GEL sesuai rekomendasi pabrikan.
- [ ] Inverter memiliki daya kontinu dan surge yang sesuai.
- [ ] Pompa diuji terhadap kemampuan start inverter.
- [ ] Kabel dihitung dari KHA, panjang, dan voltage drop.
- [ ] Fuse/MCB DC memiliki rating DC yang benar.
- [ ] Breaking capacity proteksi sesuai kondisi gangguan.
- [ ] Grounding dan SPD terkoordinasi.

### C. Procurement validation
- [ ] Model dan tipe komponen tidak hanya berdasarkan judul listing.
- [ ] Foto label/nameplate diminta dari pemasok.
- [ ] Datasheet resmi tersedia.
- [ ] Garansi dan retur dikonfirmasi.
- [ ] Harga dan ongkos kirim dicatat.
- [ ] Spesifikasi driver dan transduser ultrasonik dikunci.
- [ ] Kompatibilitas PoE dan access point dikonfirmasi.

### D. Assembly validation
- [ ] Polaritas setiap jalur diverifikasi.
- [ ] Terminal dikencangkan sesuai rekomendasi.
- [ ] Kabel diberi label.
- [ ] Tidak ada sambungan terbuka.
- [ ] Gland dan enclosure tertutup baik.
- [ ] Baterai dan inverter tidak ditempatkan dalam panel box kontrol yang sama.
- [ ] Jalur daya dan sinyal ditata untuk mengurangi gangguan.

### E. Firmware and IoT validation
- [ ] Output aktuator default OFF saat boot.
- [ ] Sensor memiliki batas validasi.
- [ ] Data invalid ditandai, bukan ditampilkan seolah normal.
- [ ] Komunikasi timeout diuji.
- [ ] Watchdog diuji.
- [ ] Dashboard menampilkan timestamp.
- [ ] Status pole offline dapat diketahui.
- [ ] Kehilangan internet tidak menghentikan fungsi lokal.
- [ ] Emergency stop tidak bergantung pada software.

### F. Field acceptance
- [ ] Commissioning ditandatangani personel teknis.
- [ ] Uji pompa telah dilakukan.
- [ ] Uji otonomi baterai pole telah dilakukan.
- [ ] Uji jaringan di lokasi telah dilakukan.
- [ ] Pengujian Bug Preventer memiliki kontrol dan perlakuan.
- [ ] Mitra menerima SOP.
- [ ] Seluruh temuan kritis ditutup sebelum serah terima.

## 13.2 Klasifikasi defect

| Prioritas | Definisi | Contoh | Tindakan |
|---|---|---|---|
| Critical | Mengancam keselamatan atau berpotensi merusak sistem | Proteksi baterai tidak ada, polaritas salah, kabel panas | Hentikan pengujian sampai diperbaiki |
| High | Fungsi inti gagal | MPPT tidak cocok, inverter gagal start pompa, pole tidak berkomunikasi | Perbaiki sebelum commissioning |
| Medium | Fungsi tambahan terganggu | Grafik dashboard tidak tampil, logging terlambat | Perbaiki sebelum serah terima |
| Low | Masalah tampilan/dokumentasi | Label tidak konsisten, tata letak UI | Masukkan ke daftar penyempurnaan |

---

# 14. OPEN ITEMS – WAJIB DITUTUP SEBELUM PENGADAAN

| No. | Open item | Verifikasi yang dibutuhkan | Status |
|---:|---|---|---|
| 1 | Datasheet PV LESSO 580 Wp | Voc, Vmp, Isc, Imp, koefisien temperatur | Belum diverifikasi |
| 2 | Konfigurasi string PV | Hitung Voc dingin dan rentang MPPT | Belum final |
| 3 | MPPT 250 V/30 A | Batas daya PV pada 48 V, profil GEL, arus charge | Belum diverifikasi |
| 4 | Baterai SMT Power GEL | Izin konfigurasi seri 4 unit dan parameter charge | Belum diverifikasi |
| 5 | Inverter 1.000 W | Surge rating, idle power, low-voltage cutoff | Belum diverifikasi |
| 6 | Pompa PS-135 E | Nameplate, arus operasi dan inrush | Wajib diuji |
| 7 | Fuse dan MCB | Rating, DC/AC suitability, breaking capacity | Belum final |
| 8 | Kabel | KHA, panjang, voltage drop, temperatur | Belum final |
| 9 | Battery shunt | Rentang arus, tegangan, kalibrasi, penempatan | Belum final |
| 10 | Outdoor AP/extender | Konsumsi daya, PoE, jarak, kebutuhan catu | Belum final |
| 11 | Bug Preventer | Driver, transduser, frekuensi, SPL, daya, harga | Belum final |
| 12 | Dua pole | Struktur, pondasi, tinggi, ketahanan angin | Belum final |
| 13 | Lokasi mitra | Koordinat, shading, banjir, akses, jaringan | Menunggu survei |
| 14 | Profil beban | Daya dan jam operasi tiap beban | Menunggu survei |
| 15 | Quotation | Harga, garansi, ongkir, ketersediaan | Menunggu pemasok |

**Aturan:** Open item yang berpengaruh terhadap keselamatan atau kompatibilitas tidak boleh dianggap selesai hanya karena komponen sudah tercantum dalam RAB.

---

# 15. SOP OPERASI DAN PEMELIHARAAN

## 15.1 Startup
1. Pastikan area panel dan baterai kering dan aman.
2. Periksa kondisi fisik kabel, terminal, dan enclosure.
3. Pastikan tidak ada beban AC yang sedang tersambung secara tidak semestinya.
4. Periksa tegangan bank baterai.
5. Nyalakan sistem sesuai urutan yang ditetapkan produsen MPPT dan inverter.
6. Periksa dashboard dan status komunikasi.
7. Sambungkan beban secara bertahap.
8. Jalankan pompa hanya setelah kondisi energi dan kemampuan inverter memenuhi syarat.

## 15.2 Shutdown
1. Matikan pompa dan beban AC.
2. Matikan inverter sesuai manual.
3. Isolasi sumber PV/baterai mengikuti prosedur pabrikan.
4. Jangan melepas konektor PV saat berbeban kecuali perangkat memang dirancang untuk itu.
5. Catat kondisi akhir dan anomali.

## 15.3 Pemeliharaan berkala
- Pemeriksaan visual harian oleh kader mitra.
- Pemeriksaan koneksi dan kebersihan panel secara berkala.
- Pemeriksaan temperatur terminal dan enclosure.
- Pemeriksaan kondisi baterai dan tegangan masing-masing unit.
- Pemeriksaan grounding dan proteksi oleh personel kompeten.
- Pemeriksaan log komunikasi dan sensor.
- Pemeriksaan pole, mounting, baut, dan enclosure setelah cuaca ekstrem.

Pekerjaan pada sisi DC baterai dan AC harus dilakukan oleh personel yang memahami keselamatan listrik dan menggunakan prosedur isolasi yang benar.

---

# 16. MANAJEMEN DATA DAN DASHBOARD

## 16.1 Struktur data minimum

Setiap rekaman data memuat:
- Timestamp.
- Device ID.
- Parameter.
- Nilai.
- Satuan.
- Status validitas.
- Status koneksi.
- Kode error jika ada.

## 16.2 Data yang ditampilkan

Dashboard memisahkan tampilan:
1. Ringkasan sistem utama.
2. Produksi energi PV.
3. Kondisi bank baterai.
4. Konsumsi beban dan pompa.
5. Status Pole 1.
6. Status Pole 2.
7. Status Bug Preventer.
8. Alarm dan riwayat gangguan.
9. Log harian.

## 16.3 Ketentuan kualitas data
- Data yang tidak diperbarui harus ditandai stale/offline.
- Nilai sensor di luar rentang tidak boleh dianggap normal.
- SOC harus diberi label estimasi.
- Data historis tidak boleh dihapus saat perangkat restart jika penyimpanan lokal tersedia.
- Waktu perangkat perlu disinkronkan atau diberi penanda waktu lokal yang konsisten.

---

# 17. ORGANISASI DAN PEMBAGIAN TUGAS

## 17.1 Pradithya Putra Galang Islami – Ketua tim
- Koordinasi program dan mitra.
- Perancangan sistem energi surya.
- Perhitungan kapasitas PV dan baterai.
- Perancangan distribusi dan proteksi DC/AC.
- Pengawasan instalasi mekanik dan kelistrikan.
- Penyusunan SLD, BOM, RAB, dan SOP.
- Koordinasi commissioning dan laporan akhir.

## 17.2 Hendra Maulana – Anggota tim
- Perancangan instrumentasi elektronika.
- Firmware ESP32 Master dan Remote.
- Integrasi sensor dan dashboard.
- Perancangan komunikasi jaringan.
- Integrasi driver dan transduser Bug Preventer.
- Kalibrasi sensor dan pengujian sistem.
- Dokumentasi dan evaluasi data lapangan.

Pembagian tugas dapat disesuaikan dengan arahan dosen pembimbing dan ketentuan administrasi PKM.

---

# 18. KEBERLANJUTAN PROGRAM

1. Menetapkan minimal dua kader teknis dari kelompok tani.
2. Menyerahkan SOP dan logbook pemeliharaan.
3. Melakukan pelatihan operasi dan keselamatan.
4. Menyediakan diagram kelistrikan dan daftar komponen.
5. Menyediakan panduan troubleshooting.
6. Menetapkan jadwal pemeriksaan dan penggantian komponen.
7. Melakukan pendampingan pasca-instalasi sesuai kesepakatan.
8. Mengumpulkan data performa untuk penyempurnaan desain berikutnya.

---

# 19. KONSISTENSI DOKUMEN PROPOSAL YANG HARUS DIREVISI

Saat memindahkan PRD ini ke template proposal PKM, lakukan sinkronisasi pada seluruh bagian berikut:

| Bagian proposal lama | Revisi yang wajib dilakukan |
|---|---|
| Judul dan ringkasan | Sesuaikan narasi dengan 1.160 Wp, GEL 48 V 120 Ah, inverter 1 kW, dua pole, dan pompa |
| SDGs | Pertahankan relevansi SDG 2, 7, 9, dan 17 bila sesuai dengan panduan program |
| Identitas mitra | Ganti placeholder dengan data mitra yang sudah disepakati |
| Target luaran | Ubah tiga pole menjadi dua pole dan masukkan pompa serta central monitoring |
| Anggaran | Ganti plafon perangkat Rp25 juta menjadi perangkat Rp35 juta dan total Rp50 juta |
| Ringkasan | Hapus klaim LiFePO4/BMS dan spesifikasi lama |
| Pendahuluan | Sesuaikan permasalahan dengan kebutuhan energi, monitoring, pompa, dan hama |
| Solusi | Gunakan arsitektur revisi |
| Metode | Ubah instalasi, pengujian, dan jumlah pole |
| Gambaran IPTEKS | Ganti diagram blok dan spesifikasi |
| Peta lokasi | Masukkan lokasi definitif setelah survei |
| Daftar pustaka | Verifikasi ulang seluruh referensi dan DOI |
| Lampiran teknis | Perbarui engineering baseline, perhitungan, SLD, BOM, FMEA, commissioning, dan open items |

## 19.1 Klaim lama yang harus dihapus atau diperbarui

- 3 × 580 Wp dan 1.740 Wp.
- Baterai LiFePO4 51,2 V 100 Ah.
- BMS digital terintegrasi.
- Inverter 2.000 W.
- MPPT 250 V/40 A.
- Tiga pole Bug Preventer.
- Pompa dikecualikan dari baseline.
- Klaim runtime dan produksi energi yang dihitung dari konfigurasi lama.
- Klaim komunikasi Modbus RS485 jika implementasi revisi menggunakan Wi-Fi dan belum ada perangkat RS485.
- Klaim akurasi sensor ≤3% sebelum kalibrasi.
- Klaim efektivitas pengusiran hama tanpa hasil pengujian.

---

# 20. KRITERIA PENERIMAAN AKHIR

Sistem dinyatakan siap diserahterimakan apabila:

1. Semua komponen utama telah diverifikasi terhadap datasheet.
2. Konfigurasi PV, MPPT, GEL, inverter, dan proteksi dinyatakan kompatibel.
3. Tidak ada temuan keselamatan kategori Critical.
4. Sistem pembangkit dan distribusi bekerja sesuai batas desain.
5. Pompa telah diuji dan batas operasinya terdokumentasi.
6. Dashboard menampilkan parameter utama dengan status data yang benar.
7. Kedua pole berkomunikasi pada lokasi pemasangan.
8. Sistem Bug Preventer telah menjalani uji teknis dan protokol lapangan yang terdokumentasi.
9. SOP, diagram, dan logbook diserahkan kepada mitra.
10. Mitra telah mengikuti pelatihan dan memahami prosedur keselamatan.
11. Seluruh open item kritis ditutup atau dicatat sebagai batasan yang disetujui secara tertulis.

---

# 21. PENUTUP

Revisi proposal Smart Integrated Power Grid dan Bug Preventer diarahkan untuk menghasilkan sistem energi surya off-grid yang lebih realistis, aman, modular, dan dapat dipantau secara terpusat. Penggunaan dua modul PV 580 Wp, bank baterai GEL 48 V 120 Ah, inverter 1.000 W, pompa Shimizu PS-135 E, central monitoring, serta dua pole IoT menjadi baseline baru yang harus digunakan secara konsisten pada seluruh bagian proposal.

Keberhasilan program tidak hanya dinilai dari perangkat yang berhasil dirakit, tetapi juga dari kompatibilitas teknis, keselamatan instalasi, kualitas data monitoring, kemampuan mitra mengoperasikan sistem, serta hasil pengujian Bug Preventer yang dilaporkan secara objektif.

**Prinsip final:** keselamatan dan validitas teknis tidak boleh dikorbankan untuk mengejar harga murah. Seluruh angka teknis dan biaya harus dikunci kembali melalui datasheet, perhitungan rekayasa, survei lapangan, quotation pemasok, dan commissioning.

---

# LAMPIRAN A – TAUTAN ACUAN PENGADAAN

Panel box utama yang telah dipilih:

- [Shopee – Box Panel Outdoor 50 × 60 × 30 cm](https://shopee.co.id/box-panel-outdoor-50x60-60x50-50x60x30-60x50x30-50-x-60-x-30-i.212817314.4083252794)

Tautan komponen lainnya harus diisi berdasarkan listing yang benar-benar diperiksa. Jangan memasukkan tautan yang hanya menyerupai nama komponen tetapi spesifikasi atau rating-nya tidak sesuai.

# LAMPIRAN B – REFERENSI STANDAR TEKNIS UNTUK DIVERIFIKASI

Daftar berikut merupakan acuan awal yang juga muncul atau relevan dengan proposal lama. Pastikan edisi dan keberlakuannya diperiksa sebelum dicantumkan sebagai dasar kepatuhan:

1. IEC 62548 – Photovoltaic (PV) arrays: Design requirements.
2. IEC 60364-7-712 – Low-voltage electrical installations: Solar photovoltaic power supply systems.
3. PUIL/SNI 0225 – Persyaratan Umum Instalasi Listrik; periksa edisi yang berlaku.
4. IEC 61643-31 – Surge protective devices connected to the DC side of photovoltaic installations.
5. IEC 62446 – Grid connected photovoltaic systems: documentation, commissioning tests and inspection; tentukan bagian yang relevan untuk sistem yang dirancang.

**Peringatan referensi:** Referensi jurnal dan DOI pada proposal lama perlu diverifikasi satu per satu melalui penerbit atau basis data ilmiah sebelum digunakan. Jangan mempertahankan sitasi yang belum dapat dibuktikan keberadaan dan kecocokan isinya.
