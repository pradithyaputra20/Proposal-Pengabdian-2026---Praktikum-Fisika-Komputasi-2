"""SQLite local storage mirroring ESP32 ring buffer, audit logs, field trials, and engineering tables."""

from __future__ import annotations

import sqlite3
import threading
import time
from pathlib import Path
from typing import Any

# Seed data directly from Technical Sheet Tables 5, 6, 7, 8
SEED_COMMISSIONING = [
    (1, "Inspeksi visual", "Tidak ada kabel terkelupas, koneksi longgar, polaritas terbalik, atau enclosure rusak."),
    (2, "Verifikasi datasheet", "Seluruh tegangan/arus PV, MPPT, baterai, BMS, dan inverter kompatibel."),
    (3, "Uji isolasi dan kontinuitas", "Dilakukan personel kompeten dengan prosedur dan alat sesuai sistem."),
    (4, "Uji PV tanpa beban", "Voc string sesuai ekspektasi dan tidak melampaui rating MPPT."),
    (5, "Uji pengisian baterai", "Tegangan, arus, temperatur, dan profil pengisian sesuai batas pabrikan."),
    (6, "Uji inverter", "Tegangan/frekuensi AC, fungsi proteksi, dan beban bertahap normal."),
    (7, "Uji sensor", "Dibandingkan dengan alat referensi dan dicatat error kalibrasinya."),
    (8, "Uji komunikasi", "Wi-Fi lokal, RS485, timeout, dan pemulihan koneksi berfungsi."),
    (9, "Uji emergency stop", "Aktuator/beban yang ditentukan berhenti melalui jalur hardware."),
    (10, "Uji ultrasonic", "Frekuensi dan output terukur pada titik uji; tidak mengklaim efektivitas hama sebelum studi biologis."),
    (11, "Uji beban berkelanjutan", "Suhu kabel, terminal, inverter, dan baterai tetap dalam batas datasheet."),
]

SEED_FMEA = [
    ("BMS tidak mendukung seri", "Ketidakseimbangan pack, trip, kerusakan", 9, 4, 7, "Verifikasi tertulis; jangan merangkai sebelum disetujui; gunakan pack 48 V yang kompatibel."),
    ("Fuse salah rating", "Proteksi gagal atau nuisance trip", 10, 3, 7, "Hitung arus gangguan, breaking capacity, rating DC, dan koordinasi."),
    ("Kabel DC undersized", "Panas berlebih/kebakaran", 10, 4, 6, "Ampacity dan voltage drop dihitung; inspeksi termal."),
    ("Air masuk enclosure", "Korosi/short circuit", 8, 5, 5, "Enclosure outdoor, gland, drip loop, inspeksi."),
    ("ESP32 hang/komunikasi putus", "Kendali tidak tersedia", 5, 4, 3, "Watchdog, timeout, default OFF, kontrol lokal."),
    ("Transduser tidak efektif", "Tidak ada pengurangan hama", 6, 6, 7, "Uji terkontrol, spesies target, kontrol pembanding."),
    ("Pompa overload inverter", "Inverter trip/kerusakan", 8, 4, 5, "Pompa dikeluarkan dari baseline; analisis starting current sebelum integrasi."),
]

SEED_OPEN_ITEMS = [
    (1, "Datasheet resmi panel dan koefisien temperatur Voc", "Minta datasheet resmi dan foto label modul."),
    (2, "Apakah baterai 12 V mendukung empat unit seri", "Minta pernyataan tertulis penjual/pabrikan; cek BMS, balancing, batas charge/discharge."),
    (3, "Spesifikasi MPPT", "Verifikasi PV max power pada 48 V, Voc max, input current, output current, dan profil LiFePO4."),
    (4, "Spesifikasi inverter", "Verifikasi 48 V, 2 kW kontinu, surge, idle consumption, cut-off, efisiensi, grounding."),
    (5, "Profil beban nyata", "Catat W, jam/hari, surge, prioritas, dan energi harian."),
    (6, "Lokasi dan kondisi pemasangan", "Ukur shading, orientasi, kemiringan, angin, tanah, risiko banjir, dan jarak kabel."),
    (7, "Spesies hama target", "Identifikasi bersama petani/penyuluh dan susun protokol uji."),
    (8, "Data transduser", "Tentukan frekuensi, SPL, bandwidth, daya, driver, dan hasil pengukuran."),
    (9, "Dimensi display dan panel box", "Tentukan jenis interface, dimensi perangkat, ventilasi, dan akses servis."),
    (10, "Harga quotation", "Minta penawaran tertulis termasuk ongkir barang, garansi, sertifikasi, dan pajak."),
]

SEED_RAB = [
    (1, "LESSO N-Type bifacial 580 Wp", "3", 6_255_000, "Listing pengguna (Rp2.085.000/unit)"),
    (2, "RB Power LiFePO4 12 V 100 Ah (opsi seri hanya jika disetujui produsen)", "4", 8_691_200, "Listing pengguna (Rp2.172.800/unit)"),
    (3, "Inverter pure sine wave 48 V, 2 kW kontinu", "1", 2_200_000, "Allowance perencanaan"),
    (4, "MPPT kandidat 250 V / 40 A, sesuai datasheet", "1", 1_800_000, "Allowance perencanaan"),
    (5, "Proteksi PV/baterai/AC, SPD, RCBO, disconnect", "1 set", 1_200_000, "Allowance perencanaan"),
    (6, "Kabel PV, kabel baterai, kabel AC, konektor", "1 set", 800_000, "Allowance perencanaan"),
    (7, "Rangka dan mounting PV", "1 set", 800_000, "Allowance perencanaan"),
    (8, "ESP32, sensor, PCB, DC-DC, display", "1 set", 800_000, "Allowance perencanaan"),
    (9, "Transduser ultrasonik dan driver", "3 set", 600_000, "Allowance perencanaan"),
    (10, "Pole/enclosure dan material outdoor", "1 set", 400_000, "Allowance perencanaan"),
    (11, "Panel box dan terminal distribusi", "1 set", 400_000, "Allowance perencanaan"),
    (12, "Fabrikasi dan perakitan", "1 lot", 400_000, "Allowance perencanaan"),
]


class LocalDatabase:
    """Thread-safe SQLite store with bounded telemetry ring buffer."""

    def __init__(self, db_path: str | Path, max_telemetry_rows: int = 2000) -> None:
        self.db_path = str(db_path)
        self.max_telemetry_rows = max_telemetry_rows
        self._lock = threading.Lock()
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()
        self._seed_engineering_tables()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def _init_schema(self) -> None:
        with self._lock:
            cur = self._conn.cursor()
            cur.executescript(
                """
                CREATE TABLE IF NOT EXISTS telemetry_samples (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts REAL NOT NULL,
                    pv_w REAL NOT NULL,
                    pv_v REAL NOT NULL,
                    pv_voc_cold_v REAL NOT NULL,
                    battery_v REAL NOT NULL,
                    battery_a REAL NOT NULL,
                    battery_soc_pct REAL NOT NULL,
                    battery_temp_c REAL NOT NULL,
                    ac_load_w REAL NOT NULL,
                    ambient_temp_c REAL NOT NULL,
                    soil_moisture_pct REAL NOT NULL,
                    active_poles INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS safety_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts REAL NOT NULL,
                    severity TEXT NOT NULL,
                    code TEXT NOT NULL,
                    message TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS field_trials (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts REAL NOT NULL,
                    species_target TEXT NOT NULL,
                    freq_khz REAL NOT NULL,
                    spl_db REAL NOT NULL,
                    distance_m REAL NOT NULL,
                    weather TEXT NOT NULL,
                    pest_before INTEGER NOT NULL,
                    pest_after_treatment INTEGER NOT NULL,
                    pest_control_plot INTEGER NOT NULL,
                    notes TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS commissioning_items (
                    item_no INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    criteria TEXT NOT NULL,
                    passed INTEGER NOT NULL DEFAULT 0,
                    note TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS fmea_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    failure_mode TEXT NOT NULL,
                    impact TEXT NOT NULL,
                    s INTEGER NOT NULL,
                    o INTEGER NOT NULL,
                    d INTEGER NOT NULL,
                    rpn INTEGER NOT NULL,
                    mitigation TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS open_items (
                    item_no INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    action_required TEXT NOT NULL,
                    closed INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS rab_items (
                    item_no INTEGER PRIMARY KEY,
                    component TEXT NOT NULL,
                    qty TEXT NOT NULL,
                    target_cost_idr INTEGER NOT NULL,
                    actual_cost_idr INTEGER,
                    source_note TEXT NOT NULL
                );
                """
            )
            self._conn.commit()

    def _seed_engineering_tables(self) -> None:
        with self._lock:
            cur = self._conn.cursor()
            if cur.execute("SELECT COUNT(*) FROM commissioning_items").fetchone()[0] == 0:
                cur.executemany(
                    "INSERT INTO commissioning_items (item_no, title, criteria) VALUES (?, ?, ?)",
                    SEED_COMMISSIONING,
                )
            if cur.execute("SELECT COUNT(*) FROM fmea_items").fetchone()[0] == 0:
                cur.executemany(
                    "INSERT INTO fmea_items (failure_mode, impact, s, o, d, rpn, mitigation) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    [(f, imp, s, o, d, s * o * d, mit) for f, imp, s, o, d, mit in SEED_FMEA],
                )
            if cur.execute("SELECT COUNT(*) FROM open_items").fetchone()[0] == 0:
                cur.executemany(
                    "INSERT INTO open_items (item_no, title, action_required) VALUES (?, ?, ?)",
                    SEED_OPEN_ITEMS,
                )
            if cur.execute("SELECT COUNT(*) FROM rab_items").fetchone()[0] == 0:
                cur.executemany(
                    "INSERT INTO rab_items (item_no, component, qty, target_cost_idr, actual_cost_idr, source_note) VALUES (?, ?, ?, ?, NULL, ?)",
                    SEED_RAB,
                )
            self._conn.commit()

    def insert_telemetry(self, sample: dict[str, Any]) -> None:
        with self._lock:
            cur = self._conn.cursor()
            cur.execute(
                """
                INSERT INTO telemetry_samples (
                    ts, pv_w, pv_v, pv_voc_cold_v, battery_v, battery_a,
                    battery_soc_pct, battery_temp_c, ac_load_w,
                    ambient_temp_c, soil_moisture_pct, active_poles
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sample["ts"],
                    sample["pv_w"],
                    sample["pv_v"],
                    sample["pv_voc_cold_v"],
                    sample["battery_v"],
                    sample["battery_a"],
                    sample["battery_soc_pct"],
                    sample["battery_temp_c"],
                    sample["ac_load_w"],
                    sample["ambient_temp_c"],
                    sample["soil_moisture_pct"],
                    sample["active_poles"],
                ),
            )
            cur.execute(
                """
                DELETE FROM telemetry_samples
                WHERE id NOT IN (
                    SELECT id FROM telemetry_samples ORDER BY id DESC LIMIT ?
                )
                """,
                (self.max_telemetry_rows,),
            )
            self._conn.commit()

    def list_telemetry(self, limit: int = 120) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM telemetry_samples ORDER BY id DESC LIMIT ?", (max(1, min(1000, limit)),)
            ).fetchall()
        return [dict(r) for r in reversed(rows)]

    def insert_event(self, severity: str, code: str, message: str, ts: float | None = None) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO safety_events (ts, severity, code, message) VALUES (?, ?, ?, ?)",
                (ts if ts is not None else time.time(), severity, code, message),
            )
            self._conn.commit()

    def list_events(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM safety_events ORDER BY id DESC LIMIT ?", (max(1, min(500, limit)),)
            ).fetchall()
        return [dict(r) for r in rows]

    def add_field_trial(self, payload: dict[str, Any]) -> dict[str, Any]:
        ts = time.time()
        with self._lock:
            cur = self._conn.cursor()
            cur.execute(
                """
                INSERT INTO field_trials (
                    ts, species_target, freq_khz, spl_db, distance_m, weather,
                    pest_before, pest_after_treatment, pest_control_plot, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ts,
                    str(payload["species_target"]).strip(),
                    float(payload["freq_khz"]),
                    float(payload["spl_db"]),
                    float(payload["distance_m"]),
                    str(payload.get("weather", "Cerah")),
                    int(payload["pest_before"]),
                    int(payload["pest_after_treatment"]),
                    int(payload["pest_control_plot"]),
                    str(payload.get("notes", "")).strip(),
                ),
            )
            row_id = cur.lastrowid
            self._conn.commit()
            row = cur.execute("SELECT * FROM field_trials WHERE id = ?", (row_id,)).fetchone()
        return dict(row)

    def list_field_trials(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM field_trials ORDER BY id DESC LIMIT ?", (max(1, min(200, limit)),)
            ).fetchall()
        return [dict(r) for r in rows]

    def update_commissioning_item(self, item_no: int, passed: bool, note: str | None = None) -> dict[str, Any] | None:
        with self._lock:
            cur = self._conn.cursor()
            if note is None:
                cur.execute("UPDATE commissioning_items SET passed = ? WHERE item_no = ?", (1 if passed else 0, item_no))
            else:
                cur.execute(
                    "UPDATE commissioning_items SET passed = ?, note = ? WHERE item_no = ?",
                    (1 if passed else 0, note.strip(), item_no),
                )
            self._conn.commit()
            row = cur.execute("SELECT * FROM commissioning_items WHERE item_no = ?", (item_no,)).fetchone()
        return dict(row) if row else None

    def update_open_item(self, item_no: int, closed: bool) -> dict[str, Any] | None:
        with self._lock:
            cur = self._conn.cursor()
            cur.execute("UPDATE open_items SET closed = ? WHERE item_no = ?", (1 if closed else 0, item_no))
            self._conn.commit()
            row = cur.execute("SELECT * FROM open_items WHERE item_no = ?", (item_no,)).fetchone()
        return dict(row) if row else None

    def update_rab_actual(self, item_no: int, actual_cost_idr: int | None) -> dict[str, Any] | None:
        with self._lock:
            cur = self._conn.cursor()
            cur.execute("UPDATE rab_items SET actual_cost_idr = ? WHERE item_no = ?", (actual_cost_idr, item_no))
            self._conn.commit()
            row = cur.execute("SELECT * FROM rab_items WHERE item_no = ?", (item_no,)).fetchone()
        return dict(row) if row else None

    def get_engineering_bundle(self) -> dict[str, Any]:
        with self._lock:
            commissioning = [dict(r) for r in self._conn.execute("SELECT * FROM commissioning_items ORDER BY item_no").fetchall()]
            fmea = [dict(r) for r in self._conn.execute("SELECT * FROM fmea_items ORDER BY rpn DESC, id ASC").fetchall()]
            open_items = [dict(r) for r in self._conn.execute("SELECT * FROM open_items ORDER BY item_no").fetchall()]
            rab = [dict(r) for r in self._conn.execute("SELECT * FROM rab_items ORDER BY item_no").fetchall()]

        target_total = sum(r["target_cost_idr"] for r in rab)
        effective_total = sum(
            r["actual_cost_idr"] if r["actual_cost_idr"] is not None else r["target_cost_idr"] for r in rab
        )
        return {
            "commissioning": commissioning,
            "fmea": fmea,
            "open_items": open_items,
            "rab": {
                "items": rab,
                "ceiling_idr": 25_000_000,
                "target_total_idr": target_total,
                "projected_total_idr": effective_total,
                "remaining_idr": 25_000_000 - effective_total,
                "over_budget": effective_total > 25_000_000,
            },
        }
