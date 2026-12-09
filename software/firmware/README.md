# Firmware Arduino ESP32 — Smart Integrated Power Grid & Bug Preventer

Folder ini berisi sketch Arduino siap compile di **ESP32 Arduino Core 2.x maupun Core 3.x** untuk **ESP32 Master** dan **3 Remote Pole Node RS485**, selaras dengan **Technical Sheet Rev. 0** (`1.740 Wp` PV 3S, `LiFePO4 51,2V 100Ah` 80% DoD, `Inverter 2 kW`, sensor Tabel 4, dan kendali fail-safe Sec. 7.4).

## 1. Struktur File
- [`esp32_master/esp32_master.ino`](esp32_master/esp32_master.ino):
  - Memancarkan Wi-Fi AP lokal **`PowerGrid-Sawah`** (IP statis `192.168.4.1`, pass default `pkm2026sawah`).
  - Menyajikan UI versi **Siap Pakai** secara offline dari **LittleFS** (`esp32_master/data/index.html` sudah otomatis disiapkan saat `build_apk.sh` dijalankan).
  - Menyediakan endpoint JSON dengan CORS (`GET /api/status`, `POST /api/control`, `POST /api/config`).
  - Polling **RS485 Modbus RTU** ke Pole `#1`, `#2`, `#3` dengan timeout fail-safe `3.000 ms` + hardware watchdog kompatibel Core 2.x/3.x.
- [`esp32_pole_node/esp32_pole_node.ino`](esp32_pole_node/esp32_pole_node.ino):
  - Flash ke 3 node pole dengan mengubah `#define POLE_MODBUS_ADDR` menjadi `1`, `2`, dan `3`.
  - Menggerakkan transduser ultrasonik lewat **Driver MOSFET PWM (LEDC 20–45 kHz)** — jangan menghubungkan transduser langsung ke GPIO ESP32.
  - Otomatis mematikan output bila heartbeat RS485 terputus `> 3 detik` atau suhu driver `> 65°C`.

## 2. Dua Edisi Aplikasi Android (`PowerGridSawah` v2.5)
1. **`PowerGridSawah-DEMO-v2.5.apk`** (`id.pkm.powergridsawah.demo`):
   - Berjalan langsung dengan **Mode Contoh/Dummy** dan 6 tombol skenario simulasi gangguan untuk pelatihan dan demo tanpa perangkat keras.
2. **`PowerGridSawah-SiapPakai-v2.5.apk`** (`id.pkm.powergridsawah`):
   - Langsung terhubung ke ESP32 Master (`192.168.4.1`), tanpa tombol simulasi dummy agar tidak membingungkan petani di lapangan.
   - Keduanya memakai *package ID* berbeda sehingga **bisa di-install berdampingan** pada perangkat Android yang sama.

## 3. Library Arduino IDE
- Board Manager: **ESP32 by Espressif Systems** (v2.x atau v3.x didukung)
- Library Manager:
  - `ArduinoJson` (v7.x)
  - `OneWire` & `DallasTemperature`
  - `Adafruit SHT31 Library`

## 4. Mode Siap Pakai vs Uji Meja ESP32
- Default di `esp32_master.ino` adalah `#define USE_DUMMY_SENSORS 0` (membaca sensor lapangan nyata).
- Untuk uji meja koneksi Wi-Fi antara ESP32 Master dan APK `Siap Pakai` sebelum sensor dipasang, ubah sementara menjadi `#define USE_DUMMY_SENSORS 1`, flash ke board ESP32, lalu sambungkan HP ke Wi-Fi `PowerGrid-Sawah`.
