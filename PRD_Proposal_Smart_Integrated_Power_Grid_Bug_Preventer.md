# PRD — Proposal Pengabdian kepada Masyarakat
## Smart Integrated Power Grid dan Bug Preventer

**Basis format:** Proposal Pengabdian 2025 (dokumen contoh).
**Basis teknis:** Technical Sheet — Smart Integrated Power Grid dan Bug Preventer, Rev. 0, 12 November 2026.
**Format keluaran:** LaTeX (A4) dan PDF hasil kompilasi.
**Status:** Rancangan proposal; mitra, lokasi, persetujuan mitra, dan jadwal masih perlu dikonfirmasi.

## 1. Tujuan Dokumen

PRD ini menetapkan kebutuhan penulisan proposal pengabdian kepada masyarakat dengan topik **Smart Integrated Power Grid dan Bug Preventer**. Proposal mengikuti struktur, urutan pembahasan, dan karakter visual Proposal Pengabdian 2025, tetapi seluruh substansi disesuaikan dengan sistem energi surya *off-grid*, monitoring *Internet of Things* (IoT), dan prototipe pengusir hama berbasis ultrasonik. Dokumen contoh hanya menjadi acuan format, bukan sumber substansi.

Tujuan:
1. Menghasilkan proposal akademis yang menjelaskan kebutuhan mitra, permasalahan prioritas, solusi, metode, teknologi, anggaran, dan luaran.
2. Menjaga konsistensi spesifikasi dan RAB dengan *Technical Sheet*.
3. Memindahkan rincian rekayasa yang terlalu panjang ke lampiran.
4. Menghasilkan sumber LaTeX yang dapat diedit dan PDF yang telah diperiksa secara visual.

## 2. Dokumen Acuan dan Hierarki Informasi

| Dokumen | Fungsi |
|---|---|
| `Proposal_Pengabdian_2025.pdf` | Acuan struktur, urutan section, format tabel, dan tata letak |
| `Technical_Sheet_Smart_Integrated_Power_Grid_Bug_Preventer.pdf` | Acuan spesifikasi, arsitektur, perhitungan, risiko, pengujian, dan RAB |
| Diskusi/keputusan pengguna | Acuan batas anggaran, penyusun, ruang lingkup, dan batasan |

Urutan prioritas apabila ada perbedaan:
1. Ketentuan eksplisit terbaru dari pengguna.
2. Spesifikasi dan batasan *Technical Sheet*.
3. Struktur proposal contoh.
4. Asumsi penulis yang wajib diberi label dan tidak boleh disajikan sebagai fakta.

Jangan mengarang hasil survei, wawancara, jumlah petani, luas lahan, tingkat serangan hama, kondisi jaringan listrik, atau data produksi. Informasi mitra yang belum tersedia harus ditandai sebagai placeholder. Referensi ilmiah harus dapat ditelusuri; jangan membuat DOI, volume, halaman, atau judul artikel fiktif.

## 3. Identitas Penyusun dan Bagian yang Dikecualikan

### 3.1 Nama penyusun

Nama dicantumkan pada sampul sebagai **Disusun oleh**, bukan sebagai section Identitas Pengusul.

| No. | Nama | NIM |
|---:|---|---|
| 1 | Pradithya Putra Galang Islami | 182241014 |
| 2 | Hendra Maulana | 182241043 |

### 3.2 Bagian yang tidak dimasukkan

1. **Identitas Pengusul:** tidak dibuat sebagai section atau tabel identitas pengusul. Nama dan NIM hanya muncul pada sampul.
2. **Jadwal Pengabdian Masyarakat:** tidak dibuat sebagai jadwal final bertanggal atau Gantt chart. Jadwal disusun kembali setelah lokasi, mitra, ketersediaan perangkat, dan kesepakatan pelaksanaan dikonfirmasi.

Bagian mitra, target luaran, anggaran, dan isian substansi A–G tetap dipertahankan.

## 4. Judul dan Metadata Program

### 4.1 Judul yang direkomendasikan

**Pengembangan Smart Integrated Power Grid dan Bug Preventer Berbasis Energi Surya dan Internet of Things untuk Mendukung Kegiatan Pertanian**

Judul dapat disempurnakan setelah mitra dan lokasi sasaran diketahui. Jangan menambahkan nama desa, kelompok tani, atau sekolah yang belum dikonfirmasi.

### 4.2 Metadata program

| Elemen | Isi yang direncanakan |
|---|---|
| Skema | Program Kemitraan Masyarakat (PKM), apabila sesuai dengan skema pendanaan |
| Bidang fokus | Sains dan Teknologi / Energi Terbarukan dan Teknologi Tepat Guna |
| Topik | Sistem energi surya *off-grid*, monitoring IoT, dan prototipe pengujian pengendalian hama |
| SDG 2 | Zero Hunger — dukungan teknologi untuk kegiatan pertanian |
| SDG 7 | Affordable and Clean Energy — pemanfaatan energi surya |
| SDG 9 | Industry, Innovation and Infrastructure — penerapan sistem energi dan instrumentasi |
| SDG 17 | Partnerships for the Goals — kemitraan perguruan tinggi dan masyarakat |

Pemilihan SDG dan skema final mengikuti panduan pendanaan yang benar-benar digunakan. Jangan menyatakan peningkatan hasil panen sebagai capaian sebelum ada pengujian.

## 5. Konsep dan Batas Ruang Lingkup

**Smart Integrated Power Grid dan Bug Preventer** merupakan rancangan sistem energi surya mandiri (*off-grid*) yang mengintegrasikan array fotovoltaik, penyimpanan energi LiFePO4, MPPT, inverter, distribusi daya, monitoring ESP32, dashboard lokal, serta tiga titik prototipe pemancar ultrasonik.

### 5.1 Perangkat inti
1. Tiga modul LESSO N-Type bifacial 580 Wp.
2. Bank baterai LiFePO4 dengan target 51,2 V dan 100 Ah.
3. MPPT sebagai pengatur pengisian baterai.
4. Inverter *pure sine wave* 48 V, target 2.000 W kontinu.
5. Proteksi DC/AC, kabel, konektor, panel box, dan struktur mounting.
6. ESP32 master, sensor, rangkaian akuisisi, DC-DC converter, dan display.
7. Komunikasi node lapangan melalui RS485 sebagai opsi.
8. Tiga pole prototipe *Bug Preventer* dengan transduser dan driver ultrasonik.

### 5.2 Batas ruang lingkup
- Sistem merupakan demonstrator *off-grid*, bukan sistem paralel dengan jaringan PLN.
- Pompa pertanian tidak termasuk dalam sizing energi dan RAB inti.
- Efektivitas biologis ultrasonik belum dianggap terbukti.
- Sistem tidak menggantikan Pengendalian Hama Terpadu (PHT) atau rekomendasi penyuluh.
- Rating inverter 2.000 W adalah target daya keluaran kontinu, bukan jaminan energi 2.000 W tersedia sepanjang hari.
- Proteksi listrik harus bekerja independen dari perangkat lunak ESP32.

## 6. Struktur Proposal yang Wajib Digunakan

### Bagian awal
1. Halaman sampul.
2. Judul pengabdian masyarakat.
3. Metadata skema, bidang fokus, dan topik.
4. Tabel keterkaitan SDGs.
5. Mitra Pengabdian Masyarakat.
6. Target Luaran.
7. Anggaran.

**Tidak dibuat:** section Identitas Pengusul dan section Jadwal Pengabdian Masyarakat.

### Isian Substansi Proposal
- **A. Ringkasan**
- **B. Pendahuluan**
- **C. Permasalahan dan Solusi**
  - 1. Permasalahan Prioritas
  - 2. Solusi
- **D. Metode**
- **E. Gambaran IPTEKS**
- **F. Peta Lokasi Mitra Sasaran**
- **G. Daftar Pustaka**

### Lampiran
- A. Ringkasan spesifikasi teknis.
- B. Perhitungan sistem energi dan konfigurasi PV.
- C. Single-line diagram dan arsitektur IoT.
- D. Konsep penempatan tiga pole ultrasonik.
- E. Bill of Materials dan RAB rinci.
- F. Rencana pengujian, commissioning, dan FMEA.
- G. Data pendukung mitra dan dokumentasi lokasi setelah tersedia.

## 7. Persyaratan Isi Section Awal

### 7.1 Sampul dan metadata
Sampul mengikuti nuansa proposal contoh: formal, sederhana, hierarki judul jelas, dan tidak dekoratif berlebihan. Cantumkan Universitas Airlangga, Fakultas Sains dan Teknologi/Program Studi Fisika jika sesuai dengan format pengajuan, judul proposal, keterangan proposal pengabdian, nama penyusun dan NIM, serta tahun pengajuan yang benar.

Jangan mencantumkan logo resmi, nomor surat, nama LPPM, nomor skema, atau pernyataan resmi yang belum dikonfirmasi. Tabel SDGs memuat kolom SDGs, item, dan deskripsi relevansi.

### 7.2 Mitra Pengabdian Masyarakat
Bagian mitra mengikuti tabel pada proposal contoh, tetapi disesuaikan untuk kelompok masyarakat pertanian. Data yang perlu diperoleh:
- Nama kelompok tani/mitra dan penanggung jawab.
- Kategori dan jenis mitra.
- Lokasi administratif dan alamat.
- Karakteristik lahan dan kegiatan pertanian.
- Bidang masalah mitra.
- Ketersediaan sumber listrik dan kebutuhan energi.
- Gangguan hama yang benar-benar ditemukan.
- Kesiapan mitra berpartisipasi dan memelihara sistem.

Gunakan placeholder `[NAMA MITRA]`, `[DESA/KELURAHAN]`, `[KECAMATAN]`, dan `[KABUPATEN/KOTA]` sampai data dikonfirmasi.

### 7.3 Target luaran
Gunakan tabel dengan kolom tipe luaran, jenis luaran, status target, nama item, dan keterangan/indikator. Luaran yang dapat direncanakan:
1. Prototipe sistem energi surya *off-grid* dan monitoring IoT.
2. Prototipe tiga titik *Bug Preventer* untuk pengujian lapangan.
3. Panduan penggunaan dan pemeliharaan.
4. Peningkatan pengetahuan mitra melalui sosialisasi/pelatihan.
5. Dokumentasi kegiatan.
6. Artikel ilmiah atau artikel pengabdian jika sesuai dengan ketentuan skema.

Indikator harus terukur. Integrasi perangkat tidak sama dengan keberhasilan biologis mengendalikan hama. Status luaran ditulis sebagai target, bukan capaian yang sudah terjadi.


## 8. Isian Substansi Proposal

### 8.1 A. Ringkasan
Ikuti ketentuan proposal contoh: maksimal 500 kata, kecuali panduan terbaru menetapkan batas berbeda. Ringkasan harus memuat masalah, solusi, rencana kegiatan, dan target luaran.

Urutan isi:
1. Konteks kebutuhan energi dan dukungan teknologi dalam kegiatan pertanian.
2. Permasalahan mitra yang telah dikonfirmasi melalui observasi/wawancara.
3. Solusi berupa integrasi solar PV, baterai, MPPT, inverter, IoT, dan prototipe ultrasonik.
4. Tahapan pelaksanaan: sosialisasi, identifikasi kebutuhan, integrasi teknologi, pelatihan, pengujian, evaluasi, dan keberlanjutan.
5. Target luaran dan relevansi SDGs.

Kalimat pertama harus menyampaikan masalah inti, bukan klaim umum. Kata kunci maksimal lima; rekomendasi: `energi surya; pertanian; Internet of Things; sistem off-grid; ultrasonik`.

### 8.2 B. Pendahuluan
Target panjang maksimal 1.000 kata mengikuti proposal contoh, kecuali panduan pendanaan menetapkan lain.

**B.1 Analisis situasi dan permasalahan mitra**

Uraikan berdasarkan data:
- Profil wilayah dan aktivitas pertanian.
- Kondisi sumber energi yang tersedia.
- Kebutuhan energi pertanian yang relevan.
- Gangguan hama yang teridentifikasi.
- Keterbatasan monitoring kondisi perangkat.
- Ketersediaan fasilitas, SDM, dan kemampuan pemeliharaan mitra.

Gunakan data primer survei/wawancara jika tersedia. Foto lokasi, lahan, sumber air, sumber listrik, dan perangkat eksisting dapat digunakan dengan caption yang benar. Jangan menyatakan mitra mengalami pemadaman, serangan hama tertentu, atau kerugian panen tanpa bukti.

**B.2 Tujuan pelaksanaan dan relevansi program**

Tujuan:
1. Mengembangkan demonstrator sumber energi surya *off-grid* untuk beban pertanian terbatas.
2. Menyediakan monitoring tegangan, arus, daya, energi, dan status baterai.
3. Mengembangkan kendali lokal dan dashboard IoT.
4. Menguji prototipe pemancar ultrasonik pada beberapa titik di area uji.
5. Meningkatkan keterampilan mitra dalam operasi dan pemeliharaan dasar.

Kaitkan dengan MBKM, IKU, dan fokus pengabdian hanya sejauh kebijakan/skema yang digunakan memang mensyaratkannya. Hindari menyatakan indikator institusi tercapai tanpa mekanisme pengukuran.

**B.3 Lain-lain yang dianggap perlu**

Bahas teknologi tepat guna, kemudahan perawatan, modularitas, keselamatan listrik, partisipasi mitra, dan keberlanjutan.

### 8.3 C. Permasalahan dan Solusi

**C.1 Permasalahan Prioritas**

Gunakan sekurang-kurangnya dua aspek yang disepakati dengan mitra. Rumusan awal untuk divalidasi:

1. **Ketersediaan dan pemantauan energi**
   - Kebutuhan sumber energi untuk beban pertanian terbatas.
   - Keterbatasan monitoring kondisi pembangkit dan baterai.
   - Belum tersedianya informasi operasional yang mudah dibaca pengguna.

2. **Dukungan teknologi pemantauan dan pengujian pengendalian hama**
   - Belum tersedianya prototipe ultrasonik yang dapat dikendalikan dan dipantau secara terukur.
   - Belum ada data lapangan untuk mengevaluasi respons hama terhadap perlakuan ultrasonik.
   - Kebutuhan pelatihan penggunaan dan pemeliharaan teknologi.

Permasalahan final wajib mengikuti kebutuhan mitra dan memperoleh persetujuan mitra. Rumusan awal ini bukan hasil survei.

**C.2 Solusi**

| Permasalahan | Solusi | Luaran/indikator |
|---|---|---|
| Keterbatasan sumber energi untuk beban pertanian terbatas | Integrasi PV, MPPT, baterai LiFePO4, inverter, distribusi, dan proteksi | Demonstrator energi off-grid beroperasi sesuai batas desain |
| Tidak tersedia pemantauan energi terpusat | ESP32, sensor, display, dan dashboard lokal | Parameter energi dan status sistem terbaca serta tercatat |
| Belum ada prototipe ultrasonik yang dapat dievaluasi | Tiga node pole ultrasonik dengan driver dan kendali manual/terjadwal | Tiga node dapat diaktifkan dan diuji; data frekuensi/output terdokumentasi |
| Keterbatasan kemampuan operasi dan perawatan | Sosialisasi, pelatihan, modul, dan pendampingan | Mitra memahami operasi dasar, prosedur keselamatan, dan pemeliharaan |

Setiap solusi harus memiliki indikator yang dapat diperiksa. Jangan menyamakan keberhasilan integrasi perangkat dengan keberhasilan biologis mengendalikan hama.

### 8.4 D. Metode
Target panjang maksimal 1.500 kata mengikuti proposal contoh, kecuali panduan pendanaan berbeda. Metode menjelaskan tahapan konkret, partisipasi mitra, evaluasi, keberlanjutan, serta peran tim. Jangan mencantumkan tanggal karena jadwal ditunda.

**Tahap 1 — Sosialisasi dan identifikasi kebutuhan**
- Memperkenalkan tujuan, batas ruang lingkup, dan fungsi sistem.
- Mengidentifikasi kebutuhan listrik, kondisi lokasi pemasangan, dan kebutuhan monitoring.
- Mengidentifikasi hama sasaran bersama mitra dan/atau penyuluh.
- Menentukan area perlakuan dan kontrol.
- Mengumpulkan masukan dan persetujuan mitra.

**Tahap 2 — Perancangan dan persiapan teknologi**
- Memeriksa datasheet panel LESSO, MPPT, baterai/BMS, dan inverter.
- Memastikan kompatibilitas konfigurasi PV dan bank baterai.
- Menyusun single-line diagram, desain proteksi, pembumian, dan jalur kabel.
- Menentukan lokasi panel box, struktur PV, dan tiga pole ultrasonik.
- Menyiapkan ESP32, sensor, driver, display, dan dashboard.

**Tahap 3 — Integrasi dan penerapan teknologi**
- Memasang modul PV dan struktur mounting.
- Mengintegrasikan MPPT, baterai, inverter, dan proteksi.
- Memasang DC-DC, ESP32 master, sensor, dan display.
- Mengintegrasikan komunikasi node lapangan melalui RS485 bila digunakan.
- Memasang tiga pole ultrasonik dan mengatur orientasi awal.
- Memastikan emergency stop dan proteksi bekerja independen dari software.

**Tahap 4 — Pelatihan dan pendampingan**
- Pelatihan pembacaan parameter energi.
- Pelatihan penggunaan dashboard dan kendali lokal.
- Pelatihan start-up, shutdown, inspeksi, dan pemeliharaan.
- Penjelasan batasan prototipe ultrasonik dan prosedur pengamatan.

**Tahap 5 — Pengujian dan evaluasi**

Pengujian teknis:
- Inspeksi visual dan verifikasi polaritas.
- Verifikasi kompatibilitas datasheet.
- Pengukuran Voc string dan parameter operasi PV.
- Uji pengisian baterai dan pemantauan BMS.
- Uji inverter dan distribusi AC secara bertahap.
- Uji sensor dengan alat referensi.
- Uji Wi-Fi lokal, RS485, timeout, dan pemulihan komunikasi.
- Uji emergency stop hardware.
- Pengukuran frekuensi dan output akustik pada titik uji.

Pengujian biologis ultrasonik:
- Menetapkan spesies sasaran yang ditemukan di lokasi.
- Menentukan petak perlakuan dan petak kontrol.
- Mencatat frekuensi, output, jarak, tinggi, orientasi, waktu aktif, cuaca, dan kondisi tanaman.
- Mencatat aktivitas hama sebelum dan selama perlakuan.
- Mengulangi pengamatan serta mempertimbangkan habituasi dan organisme non-target.

Hasil pengujian ultrasonik harus dilaporkan sebagai data. Efektivitas tidak boleh disimpulkan tanpa pembanding dan analisis memadai.

**Tahap 6 — Keberlanjutan**
- Menyerahkan panduan operasi dan pemeliharaan.
- Menjelaskan inspeksi kabel, panel, baterai, enclosure, dan pole.
- Menyusun catatan pemeliharaan.
- Menetapkan penanggung jawab mitra untuk penggunaan dan pelaporan gangguan.
- Menyusun rekomendasi pengembangan berdasarkan evaluasi.

**Partisipasi mitra:** mitra berpartisipasi dalam identifikasi kebutuhan, penyediaan informasi lokasi, penentuan area uji, pendampingan pengamatan, pelatihan, dan pemeliharaan rutin. Tingkat partisipasi final disepakati dengan mitra.

**Peran tim:** pembagian tugas spesifik antaranggota perlu disepakati. Rancangan awal meliputi koordinasi program dan integrasi sistem; perancangan energi PV, baterai, inverter, dan proteksi; pengembangan monitoring, sensor, dashboard, dan komunikasi; pengembangan prototipe ultrasonik dan prosedur uji; serta dokumentasi, pelatihan, evaluasi, dan pelaporan. Jangan menetapkan keahlian atau jabatan yang belum dikonfirmasi.

### 8.5 E. Gambaran IPTEKS
Target panjang maksimal 500 kata mengikuti proposal contoh.

Bagian ini berisi narasi singkat dan diagram skematis yang menerangkan:
1. Panel surya 3 × 580 Wp.
2. MPPT dan bank baterai LiFePO4.
3. Inverter dan panel distribusi.
4. ESP32 master, sensor, display, dan dashboard.
5. Komunikasi ke tiga node pole ultrasonik.
6. Beban yang termasuk baseline dan beban yang dikecualikan.

Gunakan diagram TikZ sebagai visual utama. Bedakan aliran energi dan aliran data dengan jenis garis/panah. Pompa, jika ditampilkan, diberi label **opsional/pengembangan lanjutan — tidak termasuk baseline sizing dan RAB**. Beri label “diagram konseptual” atau “rancangan awal”; jangan menyajikan ilustrasi sebagai foto alat yang sudah dibuat.

### 8.6 F. Peta Lokasi Mitra Sasaran
Ikuti proposal contoh dengan peta lokasi mitra dan keterangan jarak dari institusi pengusul jika disyaratkan. Informasi yang diperlukan: alamat terkonfirmasi, koordinat/peta, jarak/rute, dan lokasi demonstrasi. Jangan mengarang peta, jarak, atau koordinat. Jika lokasi belum diputuskan, gunakan placeholder dan jangan membuat peta fiktif.

### 8.7 G. Daftar Pustaka
Gunakan sistem nomor dan gaya Vancouver seperti proposal contoh.
- Hanya sumber yang dikutip dalam teks dimasukkan.
- Prioritaskan artikel ilmiah, standar teknis, datasheet pabrikan, dan dokumen resmi.
- Referensi relevan dengan PV off-grid, LiFePO4/BMS, monitoring IoT, proteksi PV, dan evaluasi ultrasonik.
- Klaim efektivitas ultrasonik harus didukung sumber spesifik spesies.
- Verifikasi DOI, tahun, jurnal, volume, halaman, dan URL.


## 9. Baseline Teknis yang Wajib Konsisten dengan Technical Sheet

| Parameter | Baseline konsep |
|---|---|
| Modul PV | LESSO N-Type bifacial, 580 Wp |
| Jumlah modul | 3 unit |
| Kapasitas array | 1.740 Wp |
| Konfigurasi PV | 3S, satu string |
| Battery bank | Target 51,2 V; 100 Ah; 5,12 kWh nominal |
| Pembentuk bank | 4 pack LiFePO4 12 V 100 Ah, hanya jika produsen menyetujui koneksi seri empat unit |
| MPPT | Kandidat 250 V input / 40 A output; rating daya PV pada sistem 48 V wajib diverifikasi |
| Inverter | 48 V DC, pure sine wave, target 2.000 W kontinu |
| Kontrol | ESP32 master + ESP32 remote node bila diperlukan |
| Komunikasi node | RS485 kabel sebagai rancangan awal |
| Bug Preventer | 3 pole; frekuensi dan daya transduser ditentukan melalui pengujian |
| Beban baseline | IoT, ultrasonik, penerangan, dan stop kontak terbatas |
| Pompa pertanian | Tidak termasuk sizing energi dan RAB inti |
| Anggaran perangkat | Rp24.346.200 target; plafon Rp25.000.000 |
| Biaya terpisah | Transportasi, mobilisasi, konsumsi/akomodasi, dan SDM |

### 9.1 Data nameplate panel

Gunakan nilai pada listing panel yang menjadi dasar *Technical Sheet*, dengan catatan verifikasi terhadap datasheet resmi dan label fisik produk.

| Parameter | Nilai |
|---|---:|
| Maximum power (Pmax) | 580 Wp |
| Maximum power voltage (Vmp) | 42,75 V |
| Maximum power current (Imp) | 13,57 A |
| Open-circuit voltage (Voc) | 51,43 V |
| Short-circuit current (Isc) | 14,33 A |
| Efisiensi tercantum | 22,45% |
| Harga listing pada RAB | Rp2.085.000/unit |

### 9.2 Catatan baterai

Empat pack 12 V 100 Ah yang disusun seri hanya boleh digunakan apabila produsen/penjual mengonfirmasi secara tertulis bahwa pack dan BMS mendukung koneksi seri empat unit. Nilai BMS 120 A pada satu pack tidak otomatis membuktikan kompatibilitas operasi seri. Jika tidak didukung, opsi yang perlu dievaluasi adalah battery pack 51,2 V dengan BMS 16S terintegrasi yang dirancang sebagai satu kesatuan.

### 9.3 Catatan MPPT dan inverter

MPPT 250 V / 40 A hanya kandidat. Verifikasi batas Voc terkoreksi temperatur, arus input PV, daya PV maksimum pada baterai 48 V, arus pengisian maksimum, dan rekomendasi pabrikan. Inverter 2.000 W juga merupakan target; verifikasi daya kontinu, surge, efisiensi, proteksi, dan kompatibilitas beban.

### 9.4 Catatan Bug Preventer

Tiga pole dengan susunan segitiga adalah geometri penempatan awal, bukan bukti cakupan akustik merata. Frekuensi, SPL, sudut pancaran, jarak, tinggi, orientasi, dan *duty cycle* harus diuji. Efektivitas terhadap spesies sasaran perlu dievaluasi dengan petak perlakuan dan kontrol. Jangan menyatakan sistem dapat mengusir semua serangga atau burung.

## 10. Anggaran dan RAB Perangkat

### 10.1 Batas anggaran
- Plafon perangkat/material alat: **maksimal Rp25.000.000**.
- Total target RAB *Technical Sheet*: **Rp24.346.200**.
- Sisa terhadap plafon: **Rp653.800**.
- Transportasi, mobilisasi, konsumsi/akomodasi, dan SDM dihitung terpisah.
- Pompa pertanian, pekerjaan sipil besar, internet/cloud berbayar, dan biaya uji laboratorium eksternal tidak termasuk.

### 10.2 RAB target perangkat

| No. | Komponen | Qty | Satuan | Target biaya (Rp) |
|---:|---|---:|---|---:|
| 1 | LESSO N-Type bifacial 580 Wp | 3 | Unit | 6.255.000 |
| 2 | RB Power LiFePO4 12 V 100 Ah (seri hanya jika disetujui produsen) | 4 | Unit | 8.691.200 |
| 3 | Inverter pure sine wave 48 V, 2 kW kontinu | 1 | Unit | 2.200.000 |
| 4 | MPPT kandidat 250 V / 40 A, sesuai datasheet | 1 | Unit | 1.800.000 |
| 5 | Proteksi PV/baterai/AC, SPD, RCBO, disconnect | 1 | Set | 1.200.000 |
| 6 | Kabel PV, kabel baterai, kabel AC, konektor | 1 | Set | 800.000 |
| 7 | Rangka dan mounting PV | 1 | Set | 800.000 |
| 8 | ESP32, sensor, PCB, DC-DC, display | 1 | Set | 800.000 |
| 9 | Transduser ultrasonik dan driver | 3 | Set | 600.000 |
| 10 | Pole/enclosure dan material outdoor | 1 | Set | 400.000 |
| 11 | Panel box dan terminal distribusi | 1 | Set | 400.000 |
| 12 | Fabrikasi dan perakitan | 1 | Lot | 400.000 |
|  | **Subtotal target perangkat** |  |  | **24.346.200** |
|  | **Sisa terhadap plafon Rp25.000.000** |  |  | **653.800** |

**Catatan anggaran:**
1. Harga panel Rp2.085.000/unit dan baterai Rp2.172.800/unit mengikuti listing yang digunakan dalam *Technical Sheet*.
2. Harga komponen lain merupakan *allowance* perencanaan dan harus diganti dengan quotation pemasok.
3. RAB adalah target alokasi awal, bukan bukti seluruh komponen tersedia dengan spesifikasi dan sertifikasi sesuai pada harga tersebut.
4. Jika quotation aktual melampaui plafon, optimasi dilakukan pada jumlah panel atau fitur tambahan. Proteksi keselamatan, kualitas kabel, dan persyaratan BMS tidak boleh dikurangi.
5. Tidak termasuk: transportasi/pickup, mobilisasi SDM, konsumsi/akomodasi, pompa pertanian, pekerjaan sipil besar, internet/cloud berbayar, dan biaya uji laboratorium eksternal.

### 10.3 Penyajian pada proposal utama

Pada halaman Anggaran, tampilkan total target perangkat Rp24.346.200, plafon Rp25.000.000, dan keterangan bahwa biaya transportasi, mobilisasi, konsumsi/akomodasi, serta SDM direncanakan terpisah. Rincian 12 komponen dapat ditempatkan pada lampiran atau tabel anggaran utama sesuai ruang halaman. Jangan menambahkan nominal biaya yang belum memiliki dasar.

Jika format administrasi mewajibkan RAB kegiatan selain perangkat, tandai sebagai komponen yang menunggu penyusunan terpisah. Jangan menjumlahkan biaya yang belum diketahui ke subtotal perangkat.

## 11. Persyaratan Persamaan dan Penulisan LaTeX

### 11.1 Persamaan utama

Semua persamaan utama yang diberi nomor wajib menggunakan:

```latex
\begin{equation}
...
\end{equation}
```

Persamaan utama yang panjang atau memuat penurunan beberapa baris wajib menggunakan:

```latex
\begin{equation}
\begin{aligned}
...
\end{aligned}
\end{equation}
```

### 11.2 Persamaan pendukung/nonutama

Persamaan yang tidak memerlukan nomor wajib menggunakan:

```latex
\begin{equation*}
...
\end{equation*}
```

Untuk persamaan pendukung yang panjang:

```latex
\begin{equation*}
\begin{aligned}
...
\end{aligned}
\end{equation*}
```

Jangan mengganti persamaan utama dengan `\\[...\\]`, `$$...$$`, atau `align` terpisah. Terapkan aturan ini pada isi utama dan lampiran.

### 11.3 Persamaan yang relevan

Perhitungan lengkap dapat ditempatkan pada lampiran. Proposal utama hanya menggunakan persamaan yang diperlukan untuk menjelaskan kapasitas sistem.

Kapasitas array PV:

```latex
\begin{equation}
P_{\mathrm{PV}} = N_{\mathrm{mod}} P_{\mathrm{mod}}
\end{equation}
```

Estimasi energi harian:

```latex
\begin{equation}
E_{\mathrm{PV}} =
P_{\mathrm{PV}} \times \mathrm{PSH} \times \mathrm{PR}
\end{equation}
```

Energi nominal baterai:

```latex
\begin{equation}
E_{\mathrm{nom}} = V_{\mathrm{bank}} C_{\mathrm{bank}}
\end{equation}
```

Jika menjelaskan penurunan atau beberapa langkah perhitungan, gunakan `equation` dengan `aligned`, bukan memecahnya menjadi persamaan tanpa konteks.

### 11.4 Satuan dan notasi
- Gunakan `siunitx` untuk satuan.
- Gunakan notasi konsisten: Wp, V, A, Ah, Wh, kWh, PSH, PR, Voc, Vmp, Isc, Imp, SOC, BMS, MPPT.
- Simbol dijelaskan saat pertama kali muncul.
- Bedakan nilai nominal, nilai maksimum, asumsi, dan hasil ukur.


## 12. Gaya Bahasa dan Editorial

Bahasa proposal harus akademis, formal, objektif, dan ringkas. Gunakan diksi yang lazim pada artikel ilmiah; hindari bahasa promosi dan hiperbola seperti “revolusioner”, “sangat luar biasa”, “paling canggih”, atau “terobosan besar”.

Ketentuan:
- Ide pokok ditempatkan pada kalimat pertama paragraf; penjelasan dan bukti mengikuti.
- Hindari pengulangan latar belakang pada beberapa section.
- Gunakan kalimat aktif ketika pelaku tindakan jelas.
- Istilah teknis dalam bahasa Inggris ditulis *italic* apabila sesuai kaidah.
- Pertahankan nama komponen dan protokol: *Maximum Power Point Tracking* (MPPT), *Battery Management System* (BMS), *State of Charge* (SOC), *off-grid*, *dashboard*, dan *fail-safe*.
- Jangan menggunakan klaim manfaat yang belum didukung data pengukuran.

Pola paragraf: (1) ide pokok; (2) penjelasan teknis/konteks; (3) bukti, data, atau rujukan; (4) hubungan dengan solusi/tujuan program.

## 13. Persyaratan Gambar, Diagram, dan Tabel

### 13.1 Caption

Wajib menggunakan:

```latex
\renewcommand{\figurename}{Gambar}
\renewcommand{\tablename}{Tabel}
```

Seluruh gambar harus memiliki caption “Gambar”, bukan “Figure”. Seluruh tabel harus memiliki caption “Tabel”, bukan “Table”.

### 13.2 Gambar TikZ yang direncanakan

1. **Gambar 1 — Diagram blok sistem Smart Integrated Power Grid dan Bug Preventer.** Aliran PV → MPPT → baterai → inverter/distribusi, serta cabang kontrol ESP32 dan node ultrasonik.
2. **Gambar 2 — Arsitektur monitoring dan komunikasi IoT.** Sensor, ESP32 master, RS485, remote node, display, dan dashboard Wi-Fi lokal.
3. **Gambar 3 — Skema penempatan tiga pole ultrasonik.** Area uji, tiga pole, dan label bahwa pola segitiga adalah konfigurasi uji awal.
4. **Gambar 4 — Diagram tahapan penerapan teknologi.** Sosialisasi, desain, integrasi, pelatihan, pengujian, dan keberlanjutan.

### 13.3 Ketentuan teknis TikZ
- Gunakan `\resizebox{\linewidth}{!}{...}` atau `adjustbox` bila diagram perlu diskalakan.
- Untuk diagram dengan teks panjang, atur ukuran node dan jarak; jangan hanya mengecilkan keseluruhan gambar sampai teks sulit dibaca.
- Node memiliki ruang cukup untuk teks.
- Jarak horizontal dan vertikal konsisten.
- Hindari panah menembus node atau saling berpotongan tanpa alasan.
- Gunakan warna terbatas dan kontras yang baik; warna bukan satu-satunya pembeda makna.
- Jangan menaruh paragraf panjang di dalam node.
- Periksa PDF pada skala 100% dan 150%.
- Pastikan diagram tidak melewati margin, terpotong, atau overlap dengan caption.

### 13.4 Gambar eksternal
Gambar dari internet boleh digunakan jika diperlukan, misalnya foto panel atau contoh transduser. Sumber harus jelas; file disimpan pada `figures/`; URL, tanggal akses, dan lisensi dicatat; caption diberi sitasi; dan gambar tidak boleh menyiratkan bahwa alat telah difabrikasi jika belum. Prioritaskan TikZ untuk diagram arsitektur dan fenomena.

### 13.5 Tabel
- Tabel tidak melewati margin.
- Gunakan `tabularx`, `longtable`, atau `adjustbox` sesuai kebutuhan.
- Header konsisten dan diulang pada tabel panjang.
- Hindari font terlalu kecil.
- Tabel RAB memuat satuan, volume, harga satuan jika tersedia, dan subtotal.
- Jangan membagi satu baris item ke dua halaman.

## 14. Spesifikasi Template LaTeX

### 14.1 Format umum

| Parameter | Ketentuan |
|---|---|
| Kertas | A4 |
| Orientasi | Portrait; landscape hanya untuk tabel yang benar-benar lebar |
| Font isi | Times New Roman atau padanan LaTeX yang kompatibel |
| Ukuran font isi | 12 pt |
| Spasi | 1,15 |
| Margin | Mengikuti panduan resmi; jika belum tersedia, gunakan margin seimbang dan konsisten |
| Bahasa | Bahasa Indonesia |
| Sitasi | Vancouver, numerik |
| Output | PDF dan source `.tex` |
| Diagram | TikZ |
| Caption | Gambar dan Tabel |
| Header/footer | Sederhana, konsisten, nomor halaman jelas |

### 14.2 Paket LaTeX yang disarankan

```latex
\documentclass[12pt,a4paper]{article}

\usepackage[a4paper,margin=2.5cm]{geometry}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage[indonesian]{babel}
\usepackage{newtxtext,newtxmath}
\usepackage{setspace}
\usepackage{microtype}

\usepackage{amsmath,amssymb}
\usepackage{siunitx}
\usepackage{graphicx}
\usepackage{float}
\usepackage{caption}
\usepackage{subcaption}
\usepackage{booktabs}
\usepackage{tabularx}
\usepackage{longtable}
\usepackage{array}
\usepackage{multirow}
\usepackage{enumitem}
\usepackage{xcolor}
\usepackage{tikz}
\usepackage{adjustbox}
\usepackage{fancyhdr}
\usepackage{hyperref}
\usepackage{cleveref}

\usetikzlibrary{
  arrows.meta,
  positioning,
  shapes.geometric,
  fit,
  calc,
  backgrounds,
  matrix
}

\setstretch{1.15}
\renewcommand{\figurename}{Gambar}
\renewcommand{\tablename}{Tabel}
```

Catatan:
- `newtxtext,newtxmath` merupakan padanan Times yang dapat digunakan pada sistem LaTeX yang tidak memiliki font Times New Roman. Jika memakai XeLaTeX/LuaLaTeX dan font Times New Roman tersedia, `fontspec` dapat digunakan.
- Hindari paket yang saling bertentangan.
- Jangan mengaktifkan `\onehalfspacing` jika persyaratan final adalah 1,15.
- Margin final harus mengikuti pedoman proposal pendanaan jika tersedia.

### 14.3 Struktur file proyek

```text
proposal_smart_integrated_power_grid/
├── main.tex
├── sections/
│   ├── 00_sampul.tex
│   ├── 00_metadata.tex
│   ├── 01_ringkasan.tex
│   ├── 02_pendahuluan.tex
│   ├── 03_permasalahan_solusi.tex
│   ├── 04_metode.tex
│   ├── 05_gambaran_ipteks.tex
│   ├── 06_peta_lokasi.tex
│   └── 07_daftar_pustaka.tex
├── appendices/
│   ├── A_baseline_teknis.tex
│   ├── B_perhitungan_energi.tex
│   ├── C_diagram_sistem.tex
│   ├── D_rab_rinci.tex
│   ├── E_pengujian_fmea.tex
│   └── F_data_pendukung_mitra.tex
├── figures/
│   ├── diagram_blok.tikz
│   ├── arsitektur_iot.tikz
│   ├── tata_letak_pole.tikz
│   └── peta_mitra.png
├── references.bib
└── README.md
```

File peta mitra hanya ditambahkan setelah alamat mitra dipastikan.

### 14.4 Kerangka `main.tex`

```latex
\documentclass[12pt,a4paper]{article}

% Preamble: paket, font, margin, header/footer, caption, TikZ.

\begin{document}

\input{sections/00_sampul}
\clearpage
\input{sections/00_metadata}
\clearpage

\input{sections/01_ringkasan}
\input{sections/02_pendahuluan}
\input{sections/03_permasalahan_solusi}
\input{sections/04_metode}
\input{sections/05_gambaran_ipteks}
\input{sections/06_peta_lokasi}
\input{sections/07_daftar_pustaka}

\appendix
\input{appendices/A_baseline_teknis}
\input{appendices/B_perhitungan_energi}
\input{appendices/C_diagram_sistem}
\input{appendices/D_rab_rinci}
\input{appendices/E_pengujian_fmea}
\input{appendices/F_data_pendukung_mitra}

\end{document}
```

Jangan membuat pemanggilan `\input` untuk section Identitas Pengusul atau Jadwal Pengabdian Masyarakat.

## 15. Isi Lampiran Teknis

Lampiran memuat rincian yang diperlukan untuk menilai kelayakan teknis, tetapi akan membuat proposal utama terlalu padat.

### Lampiran A — Baseline teknis
- Spesifikasi modul LESSO.
- Spesifikasi baterai RB Power.
- Spesifikasi kandidat MPPT dan inverter.
- ESP32, sensor, display, driver, dan komunikasi.
- Tiga pole ultrasonik.
- Batasan sistem dan data yang perlu diverifikasi.

### Lampiran B — Perhitungan energi
- Kapasitas array PV.
- Tegangan Vmp dan Voc string.
- Pemeriksaan Voc pada temperatur rendah.
- Estimasi produksi energi harian.
- Kapasitas nominal dan energi usable baterai.
- Estimasi runtime berdasarkan asumsi.
- Arus sisi baterai inverter.
- Pemeriksaan arus pengisian MPPT.

Asumsi PSH 4,5 jam/hari dan PR 0,75 dari *Technical Sheet* adalah asumsi perencanaan awal, bukan hasil pengukuran lokasi.

### Lampiran C — Diagram sistem
- Single-line diagram PV–MPPT–battery–inverter–AC distribution.
- Proteksi DC dan AC.
- Jalur DC-DC untuk kontrol.
- Arsitektur ESP32 master, remote node, RS485, sensor, dan dashboard.
- Skema penempatan tiga pole ultrasonik.

### Lampiran D — RAB rinci
Masukkan tabel 12 komponen, kuantitas, target biaya, subtotal, sisa plafon, serta catatan harga listing dan *allowance*.

### Lampiran E — Pengujian dan FMEA
- Checklist commissioning.
- Pengujian sensor dan komunikasi.
- Pengujian emergency stop.
- Pengujian output ultrasonik.
- Protokol petak perlakuan dan kontrol.
- FMEA awal dan rencana mitigasi.

### Lampiran F — Data pendukung mitra
Profil mitra, foto lokasi, data kebutuhan energi, catatan wawancara, peta lokasi, dan persetujuan mitra jika telah tersedia.


## 16. Risiko, Asumsi, dan Keputusan Terbuka

| Isu | Status | Tindakan |
|---|---|---|
| Dukungan baterai 12 V untuk seri empat unit | Belum terverifikasi | Minta persetujuan tertulis produsen atau gunakan pack 51,2 V yang sesuai |
| Rating MPPT untuk 1.740 Wp pada sistem 48 V | Kandidat | Verifikasi datasheet input PV, Voc dingin, dan daya pengisian |
| Datasheet resmi panel | Perlu dicocokkan | Cocokkan listing, label fisik, dan dokumen pabrikan |
| Rating inverter dan surge | Target konsep | Verifikasi daya kontinu, surge, efisiensi, proteksi, dan kompatibilitas beban |
| Spesies sasaran ultrasonik | Belum ditetapkan | Survei dan konsultasi dengan mitra/penyuluh |
| Frekuensi dan SPL ultrasonik | Belum ditentukan | Seleksi transduser dan pengukuran instrumen |
| Cakupan tiga pole | Belum tervalidasi | Pengukuran beberapa titik dan uji lapangan |
| Lokasi dan kondisi tanah | Belum tersedia | Survei untuk desain pondasi dan mounting |
| Profil beban aktual | Belum final | Inventarisasi beban, jam operasi, dan prioritas |
| Pompa pertanian | Di luar baseline | Perhitungan terpisah jika dimasukkan pada tahap berikutnya |
| Nama mitra dan persetujuan | Belum tersedia pada bahan saat ini | Konfirmasi nama, lokasi, kebutuhan, dan persetujuan |
| Jadwal kegiatan | Ditunda | Disusun setelah mitra dan skema pendanaan ditetapkan |

## 17. Quality Assurance dan Validasi PDF

PDF final tidak boleh dinyatakan selesai hanya karena kompilasi berhasil.

### 17.1 Validasi struktur
- [ ] Tidak ada section Identitas Pengusul.
- [ ] Tidak ada Jadwal Pengabdian Masyarakat bertanggal pada versi ini.
- [ ] Nama kedua penyusun dan NIM tercantum pada sampul.
- [ ] Section A–G lengkap dan urut.
- [ ] Lampiran teknis tersedia dan dirujuk dari isi utama.
- [ ] Tidak ada sisa substansi proposal robotika dari dokumen contoh.

### 17.2 Validasi teknis
- [ ] Jumlah panel tetap 3 × 580 Wp = 1.740 Wp.
- [ ] Baseline baterai 51,2 V 100 Ah ditulis sebagai target bersyarat.
- [ ] Peringatan kompatibilitas BMS dan koneksi seri dicantumkan.
- [ ] MPPT 250 V/40 A disebut kandidat, bukan spesifikasi final.
- [ ] Inverter 2.000 W disebut target rating daya kontinu.
- [ ] Pompa tidak dimasukkan dalam sizing dan RAB inti.
- [ ] Efektivitas ultrasonik tidak diklaim sebelum uji terkontrol.
- [ ] Anggaran perangkat sama dengan *Technical Sheet*: Rp24.346.200.
- [ ] Plafon perangkat Rp25.000.000 tidak terlampaui.
- [ ] Transportasi, mobilisasi, konsumsi/akomodasi, dan SDM dipisahkan.

### 17.3 Validasi LaTeX
- [ ] Semua environment `equation`, `equation*`, `aligned`, `table`, `figure`, dan `tikzpicture` ditutup benar.
- [ ] Persamaan utama menggunakan `equation`.
- [ ] Penurunan panjang menggunakan `equation` + `aligned`.
- [ ] Persamaan nonutama menggunakan `equation*` atau `equation*` + `aligned`.
- [ ] Caption gambar menampilkan “Gambar”.
- [ ] Caption tabel menampilkan “Tabel”.
- [ ] Semua referensi silang dan sitasi ter-resolve.
- [ ] Tidak ada `Overfull \hbox` yang terlihat pada PDF final.
- [ ] Tidak ada gambar atau tabel terpotong.
- [ ] Tidak ada teks saling menimpa.
- [ ] Tidak ada halaman kosong yang tidak diperlukan.
- [ ] Nomor halaman dan header/footer konsisten.

### 17.4 Pemeriksaan visual
Periksa seluruh halaman PDF:
- Tampilan 100% untuk keterbacaan normal.
- Tampilan 150% untuk diagram dan tabel teknis.
- Periksa khusus halaman RAB, diagram TikZ, dan lampiran.
- Pastikan gambar dan caption tidak terpisah jika memungkinkan.
- Jika tabel panjang, gunakan `longtable` dengan header berulang.
- Jika diagram terlalu lebar, atur ulang node dan layout; jangan hanya mengecilkan seluruh gambar sampai teks tidak terbaca.

Kompilasi menggunakan XeLaTeX/LuaLaTeX jika memakai font sistem Times New Roman. Jika memakai `newtxtext` dan `newtxmath`, pdfLaTeX dapat digunakan. Kompilasi berulang sampai daftar isi, sitasi, dan referensi silang stabil.

## 18. Acceptance Criteria

PRD terpenuhi apabila:
1. Proposal menggunakan topik Smart Integrated Power Grid dan Bug Preventer.
2. Format dan urutan section mengacu pada Proposal Pengabdian 2025, bukan menyalin substansi robotika.
3. Section Identitas Pengusul tidak dibuat.
4. Jadwal final tidak dimasukkan pada versi ini.
5. Nama penyusun dan NIM dicantumkan pada sampul.
6. Bagian mitra dan target luaran tetap ada.
7. Section A–G lengkap dan sesuai topik.
8. Technical Sheet menjadi acuan baseline teknis.
9. RAB perangkat sama dengan Rp24.346.200 dan tidak melebihi plafon Rp25.000.000.
10. Biaya transportasi, mobilisasi, konsumsi/akomodasi, dan SDM dinyatakan terpisah.
11. Rincian teknis yang panjang ditempatkan pada lampiran.
12. Persamaan mengikuti aturan environment yang ditentukan pengguna.
13. Caption gambar menggunakan “Gambar” dan caption tabel menggunakan “Tabel”.
14. Diagram TikZ proporsional, terbaca, dan tidak overlap.
15. Klaim teknis dan luaran dibatasi oleh data yang tersedia.
16. File `.tex` dapat dikompilasi dan PDF lolos pemeriksaan visual.

## 19. Output Akhir yang Diminta

1. `Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.tex` — sumber utama LaTeX.
2. Folder `sections/` — seluruh bagian isi proposal.
3. Folder `appendices/` — lampiran teknis.
4. Folder `figures/` — diagram TikZ dan gambar pendukung.
5. `references.bib` — daftar pustaka yang telah diverifikasi.
6. `Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.pdf` — PDF hasil kompilasi.
7. `README.md` — instruksi kompilasi dan struktur proyek.

**Catatan akhir:** Proposal merupakan rancangan awal yang masih membutuhkan konfirmasi mitra, lokasi, data permasalahan, persetujuan mitra, dan panduan skema pendanaan. Kekosongan informasi tersebut tidak boleh diisi dengan data fiktif. Technical Sheet Rev. 0 digunakan sebagai baseline rekayasa, bukan bukti bahwa perangkat telah dibangun atau tervalidasi.
