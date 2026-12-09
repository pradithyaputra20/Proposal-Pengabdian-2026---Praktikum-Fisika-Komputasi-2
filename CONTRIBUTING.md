# Panduan Kontribusi (Contributing Guidelines)

Terima kasih telah berkontribusi pada repositori **Smart Integrated Power Grid & Bug Preventer (PKM 2026 — Universitas Airlangga)**.

## Alur Kerja Pengembangan

1. Buat *branch* baru dari `main` dengan nama yang deskriptif:
   - `feat/<nama-fitur>` untuk penambahan fitur perangkat lunak atau bagian laporan baru
   - `fix/<nama-perbaikan>` untuk perbaikan bug atau revisi teknis
   - `docs/<nama-dokumentasi>` untuk pembaruan dokumentasi
2. Gunakan format pesan komit **Conventional Commits** (`feat:`, `fix:`, `docs:`, `chore:`, `test:`).
3. Pastikan tidak ada berkas rahasia (`*.keystore`, kredensial) maupun artefak sementara (`Build/`, `__pycache__/`, `*.db`, `*.apk.idsig`) yang ikut terkomit.

## Validasi Wajib Sebelum Pull Request

### 1. Validasi Laporan LaTeX (`laporan/`)

```bash
cd laporan
python3 build.py
python3 verify.py
```

Aturan mutu naskah pada `laporan/verify.py`:
- Tidak boleh mengandung *em dash* (`—`) maupun *triple dash* (`---`) pada berkas `.tex` di `sections/` dan `appendices/`.
- Tidak boleh mengandung kata hiperbolis terlarang (`kritis`, `revolusioner`, `fundamental`, `ekstrim`, `mutakhir`, `terobosan`, `game-changer`).
- Kompilasi `pdflatex` 2 pass harus berhasil tanpa error.

### 2. Validasi Perangkat Lunak (`software/`)

```bash
cd software
python3 -m unittest discover -s backend/tests -v
bash -n android-app/build_apk.sh
```

Pastikan seluruh **31 unit/UI/E2E tests** lulus 100%, dan jika `software/dashboard.html` diubah, sinkronkan ulang `firmware/esp32_master/data/index.html` serta APK v2.5 menggunakan `software/android-app/build_apk.sh`.
