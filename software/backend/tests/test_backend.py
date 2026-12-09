"""Automated unit & HTTP integration tests for Smart Integrated Power Grid & Bug Preventer."""

from __future__ import annotations

import json
import math
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from backend.app.engine.energy_sim import (
    EnergySimulator,
    compute_battery_cable_drop,
    compute_pv_metrics,
    compute_triangle_area_m2,
)
from backend.app.server import GridHTTPServer
from backend.app.service import GridControllerService
from backend.app.storage.db import LocalDatabase


class TestPhysicsAndSizing(unittest.TestCase):
    def test_technical_sheet_pv_daily_yield_and_cold_voc(self) -> None:
        pv = compute_pv_metrics(irradiance_wm2=1000.0, cell_temp_c=25.0, cold_design_temp_c=10.0)
        self.assertAlmostEqual(pv.estimated_daily_kwh, 5.8725, places=4)
        self.assertLess(pv.v_oc_cold_v, 250.0)
        self.assertGreater(pv.voc_margin_to_250v, 0.0)

        # Extreme sub-zero check pushes Voc higher
        pv_extreme = compute_pv_metrics(irradiance_wm2=1000.0, cell_temp_c=25.0, cold_design_temp_c=-30.0)
        self.assertGreater(pv_extreme.v_oc_cold_v, pv.v_oc_cold_v)

    def test_battery_cable_voltage_drop_matches_section_6_2(self) -> None:
        dv, pct = compute_battery_cable_drop(current_a=43.4, length_m=1.5, area_mm2=16.0, nominal_v=51.2)
        self.assertAlmostEqual(dv, 0.1424, places=3)
        self.assertAlmostEqual(pct, 0.278, places=2)

    def test_triangle_area_formula(self) -> None:
        self.assertAlmostEqual(compute_triangle_area_m2(10.0), (math.sqrt(3.0) / 4.0) * 100.0, places=5)
        self.assertEqual(compute_triangle_area_m2(0.0), 0.0)

    def test_inverter_overload_and_low_soc_cutoff(self) -> None:
        sim = EnergySimulator(initial_soc_pct=75.0)
        sim.inputs.requested_ac_load_w = 2400.0
        _, _, _, inv, _ = sim.step(dt_seconds=1.0)
        self.assertTrue(inv.overload_trip)
        self.assertEqual(inv.ac_load_w, 0.0)

        sim_low = EnergySimulator(initial_soc_pct=19.0)
        sim_low.inputs.requested_ac_load_w = 400.0
        _, _, _, inv_low, _ = sim_low.step(dt_seconds=1.0)
        self.assertTrue(inv_low.low_voltage_cutoff)
        self.assertEqual(inv_low.ac_load_w, 0.0)


class TestFailSafeAndService(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"
        self.svc = GridControllerService(db_path=str(self.db_path))

    def tearDown(self) -> None:
        self.svc.close()
        self.tmp.cleanup()

    def test_boot_defaults_all_poles_off_and_locked(self) -> None:
        snap = self.svc.get_snapshot()
        self.assertEqual(snap["safety"]["mode"], "LOCKED_OFF")
        self.assertTrue(snap["safety"]["booted_safe_off"])
        for pole in snap["ultrasonic"]["poles"]:
            self.assertFalse(pole["actuator_on"])

        # Attempting to turn on POLE_1 while LOCKED_OFF must fail
        res = self.svc.command_pole("POLE_1", enable=True)
        self.assertFalse(res["decision"]["allowed"])
        self.assertEqual(res["decision"]["code"], "MODE_LOCKED_OFF")

    def test_schedule_window_and_parameter_gates(self) -> None:
        self.svc.set_mode("SCHEDULED")
        self.svc.update_schedule(start_hour=17, end_hour=6, current_hour=12)
        res_day = self.svc.command_pole("POLE_1", enable=True)
        self.assertFalse(res_day["decision"]["allowed"])
        self.assertEqual(res_day["decision"]["code"], "OUTSIDE_SCHEDULE")

        # Inside overnight window (20:00)
        self.svc.update_schedule(start_hour=17, end_hour=6, current_hour=20)
        res_bad_freq = self.svc.command_pole("POLE_1", enable=True, freq_khz=5.0)
        self.assertFalse(res_bad_freq["decision"]["allowed"])
        self.assertEqual(res_bad_freq["decision"]["code"], "INVALID_FREQ")

        res_ok = self.svc.command_pole("POLE_1", enable=True, freq_khz=38.0, duty_pct=60.0)
        self.assertTrue(res_ok["decision"]["allowed"])
        self.assertTrue(res_ok["pole"]["actuator_on"])

    def test_rs485_timeout_forces_active_pole_off(self) -> None:
        self.svc.set_mode("MANUAL")
        res = self.svc.command_pole("POLE_2", enable=True)
        self.assertTrue(res["decision"]["allowed"])

        # Inject fault at t=100, then advance clock past RS485_TIMEOUT_S (3.0s)
        self.svc.set_pole_fault("POLE_2", True, now_ts=100.0)
        snap = self.svc.step_simulation(dt_seconds=1.0, record_sample=False, now_ts=104.5)
        pole2 = next(p for p in snap["ultrasonic"]["poles"] if p["pole_id"] == "POLE_2")
        self.assertEqual(pole2["link_status"], "TIMEOUT")
        self.assertFalse(pole2["actuator_on"])

        # Attempting to re-enable while TIMED OUT must be rejected
        res_blocked = self.svc.command_pole("POLE_2", enable=True)
        self.assertFalse(res_blocked["decision"]["allowed"])
        self.assertEqual(res_blocked["decision"]["code"], "RS485_TIMEOUT")

    def test_estop_latch_and_explicit_reset(self) -> None:
        self.svc.set_mode("MANUAL")
        self.svc.command_pole("POLE_1", enable=True)
        self.svc.command_pole("POLE_3", enable=True)

        snap = self.svc.trigger_estop("Unit test E-Stop")
        self.assertTrue(snap["safety"]["estop_latched"])
        self.assertEqual(snap["safety"]["mode"], "LOCKED_OFF")
        for pole in snap["ultrasonic"]["poles"]:
            self.assertFalse(pole["actuator_on"])

        # Cannot arm mode while latched
        mode_res = self.svc.set_mode("MANUAL")
        self.assertFalse(mode_res.allowed)

        # Reset without confirm fails
        self.assertFalse(self.svc.reset_estop(confirm=False).allowed)
        # Reset with confirm succeeds and stays LOCKED_OFF
        self.assertTrue(self.svc.reset_estop(confirm=True).allowed)
        self.assertEqual(self.svc.get_snapshot()["safety"]["mode"], "LOCKED_OFF")

    def test_overtemp_interlock_shuts_down_actuators(self) -> None:
        self.svc.set_mode("MANUAL")
        self.svc.command_pole("POLE_1", enable=True)
        snap = self.svc.apply_simulation_params({"preset": "BATTERY_OVERTEMP"})
        self.assertFalse(snap["ultrasonic"]["poles"][0]["actuator_on"])
        self.assertTrue(len(snap["safety"]["active_interlocks"]) > 0)


class TestDatabaseAndSeedData(unittest.TestCase):
    def test_seeded_engineering_tables_and_ring_buffer(self) -> None:
        db = LocalDatabase(":memory:", max_telemetry_rows=5)
        bundle = db.get_engineering_bundle()
        self.assertEqual(len(bundle["commissioning"]), 11)
        self.assertEqual(len(bundle["fmea"]), 7)
        self.assertEqual(bundle["fmea"][0]["rpn"], 252)
        self.assertEqual(len(bundle["open_items"]), 10)
        self.assertEqual(bundle["rab"]["target_total_idr"], 24_346_200)
        self.assertEqual(bundle["rab"]["remaining_idr"], 653_800)
        self.assertFalse(bundle["rab"]["over_budget"])

        for i in range(10):
            db.insert_telemetry(
                {
                    "ts": float(i),
                    "pv_w": 100.0,
                    "pv_v": 120.0,
                    "pv_voc_cold_v": 165.0,
                    "battery_v": 51.2,
                    "battery_a": 1.0,
                    "battery_soc_pct": 75.0,
                    "battery_temp_c": 30.0,
                    "ac_load_w": 200.0,
                    "ambient_temp_c": 29.0,
                    "soil_moisture_pct": 60.0,
                    "active_poles": 0,
                }
            )
        self.assertEqual(len(db.list_telemetry(limit=50)), 5)
        db.close()


class TestHTTPAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.svc = GridControllerService(db_path=str(Path(self.tmp.name) / "api.db"))
        frontend_dir = Path(__file__).resolve().parents[2] / "frontend"
        self.server = GridHTTPServer(("127.0.0.1", 0), service=self.svc, frontend_dir=frontend_dir)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.svc.close()
        self.tmp.cleanup()

    def _req(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
        url = f"http://127.0.0.1:{self.port}{path}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"} if body is not None else {}
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=3) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            try:
                return err.code, json.loads(err.read().decode("utf-8"))
            finally:
                err.close()

    def test_end_to_end_http_endpoints(self) -> None:
        code, health = self._req("GET", "/api/health")
        self.assertEqual(code, 200)
        self.assertEqual(health["mode"], "LOCKED_OFF")

        # Blocked pole command returns 409
        code, blocked = self._req("POST", "/api/control/pole", {"pole_id": "POLE_1", "enable": True})
        self.assertEqual(code, 409)
        self.assertEqual(blocked["decision"]["code"], "MODE_LOCKED_OFF")

        # Switch to MANUAL and enable POLE_1
        code, _ = self._req("POST", "/api/control/mode", {"mode": "MANUAL"})
        self.assertEqual(code, 200)
        code, ok_pole = self._req("POST", "/api/control/pole", {"pole_id": "POLE_1", "enable": True, "freq_khz": 40.0, "duty_pct": 55.0})
        self.assertEqual(code, 200)
        self.assertTrue(ok_pole["pole"]["actuator_on"])

        # Add field trial & toggle commissioning checklist
        code, trial = self._req(
            "POST",
            "/api/field-trials",
            {
                "species_target": "Wereng coklat (Nilaparvata lugens)",
                "freq_khz": 40.0,
                "spl_db": 92.0,
                "distance_m": 6.0,
                "weather": "Cerah berangin",
                "pest_before": 42,
                "pest_after_treatment": 29,
                "pest_control_plot": 40,
                "notes": "Uji awal petak 1",
            },
        )
        self.assertEqual(code, 201)
        self.assertEqual(trial["trial"]["species_target"], "Wereng coklat (Nilaparvata lugens)")

        code, comm = self._req("PATCH", "/api/engineering/commissioning", {"item_no": 1, "passed": True, "note": "OK visual"})
        self.assertEqual(code, 200)
        self.assertEqual(comm["item"]["passed"], 1)

        code, open_item = self._req("PATCH", "/api/engineering/open-items", {"item_no": 2, "closed": True})
        self.assertEqual(code, 200)
        self.assertEqual(open_item["item"]["closed"], 1)

        code, rab_upd = self._req("PATCH", "/api/engineering/rab", {"item_no": 3, "actual_cost_idr": 2950000})
        self.assertEqual(code, 200)
        self.assertTrue(rab_upd["engineering"]["rab"]["over_budget"])

        code, overload_snap = self._req("POST", "/api/sim/scenario", {"preset": "PUMP_OVERLOAD"})
        self.assertEqual(code, 200)
        self.assertTrue(overload_snap["snapshot"]["inverter"]["overload_trip"])
        self.assertFalse(overload_snap["snapshot"]["ultrasonic"]["poles"][0]["actuator_on"])

        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/", timeout=3) as html_resp:
            self.assertEqual(html_resp.status, 200)
            self.assertIn("Smart Integrated Power Grid", html_resp.read().decode("utf-8"))
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/app.js", timeout=3) as js_resp:
            self.assertEqual(js_resp.status, 200)
            self.assertIn("javascript", js_resp.headers.get("Content-Type", ""))


if __name__ == "__main__":
    unittest.main()

