"""Coordinator service linking physics simulation, RS485 nodes, fail-safe engine, and storage."""

from __future__ import annotations

import threading
import time
from typing import Any

from . import config
from .engine.energy_sim import EnergySimulator, compute_triangle_area_m2
from .engine.failsafe import FailSafeEngine
from .engine.rs485_sim import RS485BusSimulator
from .models import SafetyDecision, SystemMode
from .storage.db import LocalDatabase

SCENARIO_PRESETS: dict[str, dict[str, Any]] = {
    "SUNNY_NOON": {
        "label": "Siang Cerah (Baseline)",
        "irradiance_wm2": 900.0,
        "ambient_temp_c": 31.0,
        "cell_temp_c": 45.0,
        "cold_design_temp_c": 10.0,
        "battery_temp_c": 32.0,
        "enclosure_temp_c": 36.0,
        "air_humidity_pct": 68.0,
        "soil_moisture_pct": 58.0,
        "requested_ac_load_w": 380.0,
        "current_hour": 12,
    },
    "CLOUDY_DUSK": {
        "label": "Mendung / Sore (Jadwal Aktif)",
        "irradiance_wm2": 180.0,
        "ambient_temp_c": 26.0,
        "cell_temp_c": 28.0,
        "cold_design_temp_c": 10.0,
        "battery_temp_c": 28.0,
        "enclosure_temp_c": 30.0,
        "air_humidity_pct": 84.0,
        "soil_moisture_pct": 64.0,
        "requested_ac_load_w": 240.0,
        "current_hour": 18,
    },
    "COLD_MORNING_VOC": {
        "label": "Pagi Dingin (Uji Voc Cold)",
        "irradiance_wm2": 720.0,
        "ambient_temp_c": 6.0,
        "cell_temp_c": 8.0,
        "cold_design_temp_c": 2.0,
        "battery_temp_c": 14.0,
        "enclosure_temp_c": 16.0,
        "air_humidity_pct": 79.0,
        "soil_moisture_pct": 66.0,
        "requested_ac_load_w": 150.0,
        "current_hour": 8,
    },
    "PUMP_OVERLOAD": {
        "label": "Uji Beban Pompa (>2 kW Trip)",
        "irradiance_wm2": 820.0,
        "ambient_temp_c": 30.0,
        "cell_temp_c": 42.0,
        "cold_design_temp_c": 10.0,
        "battery_temp_c": 34.0,
        "enclosure_temp_c": 38.0,
        "requested_ac_load_w": 2450.0,
    },
    "BATTERY_OVERTEMP": {
        "label": "Suhu Baterai Berlebih (>45°C)",
        "battery_temp_c": 48.5,
        "enclosure_temp_c": 46.0,
    },
}


class GridControllerService:
    """Thread-safe controller coordinating simulation ticks, safety interlocks, and queries."""

    def __init__(self, db_path: str = "backend/data/grid_prototype.db") -> None:
        self._lock = threading.RLock()
        self.db = LocalDatabase(db_path)
        self.energy = EnergySimulator(initial_soc_pct=76.0)
        self.bus = RS485BusSimulator()
        self.failsafe = FailSafeEngine(
            bus=self.bus,
            on_event=lambda sev, code, msg: self.db.insert_event(sev, code, msg),
        )
        self._tick_count = 0
        self._latest_snapshot: dict[str, Any] = {}
        self.step_simulation(dt_seconds=1.0, record_sample=True)

    def close(self) -> None:
        self.db.close()

    def step_simulation(self, dt_seconds: float = 1.0, record_sample: bool = True, now_ts: float | None = None) -> dict[str, Any]:
        with self._lock:
            dc_control_w = 10.0 + self.bus.total_actuator_power_w()
            pv, mppt, battery, inverter, env = self.energy.step(dt_seconds=dt_seconds, dc_control_load_w=dc_control_w)
            self.failsafe.enforce_tick(battery, inverter, env, now_ts=now_ts)

            active_poles = sum(1 for n in self.bus.nodes.values() if n.actuator_on)
            now_wall = time.time()
            self._tick_count += 1

            snapshot = {
                "timestamp": now_wall,
                "tick": self._tick_count,
                "pv": pv.to_dict(),
                "mppt": mppt.to_dict(),
                "battery": battery.to_dict(),
                "inverter": inverter.to_dict(),
                "environment": env.to_dict(),
                "safety": self.failsafe.status.to_dict(),
                "schedule": self.failsafe.schedule.to_dict(),
                "ultrasonic": {
                    "experimental_notice": "Prototipe pengujian deterrent — efektivitas biologis belum dianggap terbukti sebelum uji terkontrol (Section 8.2).",
                    "triangle_side_m": self.bus.triangle_side_m,
                    "triangle_area_m2": round(compute_triangle_area_m2(self.bus.triangle_side_m), 2),
                    "active_poles": active_poles,
                    "total_power_w": self.bus.total_actuator_power_w(),
                    "poles": [n.to_dict() for n in self.bus.nodes.values()],
                },
                "baseline": {
                    "pv_wp": config.PV_ARRAY_PMAX_WP,
                    "battery_nominal_kwh": config.BATTERY_NOMINAL_KWH,
                    "battery_usable_dc_kwh": config.BATTERY_USABLE_DC_KWH,
                    "inverter_continuous_w": config.INVERTER_CONTINUOUS_W,
                    "rab_ceiling_idr": config.RAB_CEILING_IDR,
                },
            }
            self._latest_snapshot = snapshot

            if record_sample:
                self.db.insert_telemetry(
                    {
                        "ts": now_wall,
                        "pv_w": pv.p_pv_w,
                        "pv_v": pv.v_mp_string_v,
                        "pv_voc_cold_v": pv.v_oc_cold_v,
                        "battery_v": battery.voltage_v,
                        "battery_a": battery.current_a,
                        "battery_soc_pct": battery.soc_pct,
                        "battery_temp_c": battery.temp_c,
                        "ac_load_w": inverter.ac_load_w,
                        "ambient_temp_c": env.ambient_temp_c,
                        "soil_moisture_pct": env.soil_moisture_pct,
                        "active_poles": active_poles,
                    }
                )
            return snapshot

    def get_snapshot(self) -> dict[str, Any]:
        with self._lock:
            return self._latest_snapshot

    def set_mode(self, mode_str: str) -> SafetyDecision:
        with self._lock:
            try:
                mode = SystemMode(mode_str)
            except ValueError:
                return SafetyDecision(False, "INVALID_MODE", f"Invalid mode: {mode_str}")
            res = self.failsafe.set_mode(mode)
            self.step_simulation(dt_seconds=0.1, record_sample=False)
            return res

    def command_pole(
        self, pole_id: str, enable: bool, freq_khz: float | None = None, duty_pct: float | None = None
    ) -> dict[str, Any]:
        with self._lock:
            pv, mppt, battery, inverter, env = self.energy.step(dt_seconds=0.0, dc_control_load_w=10.0)
            decision, node = self.failsafe.command_pole(
                pole_id=pole_id,
                enable=enable,
                freq_khz=freq_khz,
                duty_pct=duty_pct,
                battery=battery,
                inverter=inverter,
                environment=env,
            )
            self.step_simulation(dt_seconds=0.1, record_sample=False)
            return {"decision": decision.to_dict(), "pole": node.to_dict() if node else None}

    def trigger_estop(self, reason: str = "Manual UI Emergency Stop") -> dict[str, Any]:
        with self._lock:
            self.failsafe.trigger_estop(reason=reason)
            return self.step_simulation(dt_seconds=0.1, record_sample=False)

    def reset_estop(self, confirm: bool) -> SafetyDecision:
        with self._lock:
            res = self.failsafe.reset_estop(confirm=confirm)
            self.step_simulation(dt_seconds=0.1, record_sample=False)
            return res

    def update_schedule(self, start_hour: int, end_hour: int, current_hour: int | None = None) -> dict[str, Any]:
        with self._lock:
            self.failsafe.schedule.start_hour = max(0, min(23, int(start_hour)))
            self.failsafe.schedule.end_hour = max(0, min(23, int(end_hour)))
            if current_hour is not None:
                self.failsafe.schedule.current_hour = max(0, min(23, int(current_hour)))
            self.step_simulation(dt_seconds=0.1, record_sample=False)
            return self.failsafe.schedule.to_dict()

    def update_geometry(self, triangle_side_m: float) -> dict[str, Any]:
        with self._lock:
            self.bus.triangle_side_m = max(1.0, min(100.0, float(triangle_side_m)))
            self.step_simulation(dt_seconds=0.1, record_sample=False)
            return {
                "triangle_side_m": self.bus.triangle_side_m,
                "triangle_area_m2": round(compute_triangle_area_m2(self.bus.triangle_side_m), 2),
            }

    def apply_simulation_params(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            preset_name = payload.get("preset")
            if preset_name:
                if preset_name not in SCENARIO_PRESETS:
                    raise ValueError(f"Unknown scenario preset: {preset_name}")
                merged = {**SCENARIO_PRESETS[preset_name], **{k: v for k, v in payload.items() if k != "preset"}}
                self.db.insert_event("INFO", "SCENARIO_PRESET", f"Applied simulation preset: {preset_name}")
            else:
                merged = payload

            numeric_fields = (
                "irradiance_wm2",
                "ambient_temp_c",
                "cell_temp_c",
                "cold_design_temp_c",
                "battery_temp_c",
                "enclosure_temp_c",
                "air_humidity_pct",
                "soil_moisture_pct",
                "requested_ac_load_w",
            )
            for field in numeric_fields:
                if field in merged and merged[field] is not None:
                    setattr(self.energy.inputs, field, float(merged[field]))

            if "soc_pct" in merged and merged["soc_pct"] is not None:
                self.energy.soc_pct = max(5.0, min(100.0, float(merged["soc_pct"])))
            if "current_hour" in merged and merged["current_hour"] is not None:
                self.failsafe.schedule.current_hour = max(0, min(23, int(merged["current_hour"])))
            if "series_verified_by_vendor" in merged and merged["series_verified_by_vendor"] is not None:
                self.energy.inputs.series_verified_by_vendor = bool(merged["series_verified_by_vendor"])

            return self.step_simulation(dt_seconds=0.5, record_sample=True)

    def set_pole_fault(self, pole_id: str, faulted: bool, now_ts: float | None = None) -> dict[str, Any]:
        with self._lock:
            node = self.bus.set_link_fault(pole_id, faulted, now_ts=now_ts)
            if faulted:
                self.db.insert_event("WARNING", "FAULT_INJECTED", f"RS485 link fault injected on {pole_id}.")
            else:
                self.db.insert_event("INFO", "FAULT_CLEARED", f"RS485 link restored on {pole_id}.")
            self.step_simulation(dt_seconds=0.1, record_sample=False, now_ts=now_ts)
            return node.to_dict()
