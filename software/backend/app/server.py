"""Local HTTP REST + SSE server and static UI host using Python stdlib."""

from __future__ import annotations

import json
import mimetypes
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from .service import GridControllerService, SCENARIO_PRESETS


class GridHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        server_address: tuple[str, int],
        service: GridControllerService,
        frontend_dir: Path | None = None,
    ) -> None:
        self.service = service
        self.frontend_dir = frontend_dir
        self.stop_event = threading.Event()
        super().__init__(server_address, GridRequestHandler)

    def shutdown(self) -> None:
        self.stop_event.set()
        super().shutdown()


class GridRequestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return  # Keep console clean during live streaming & tests

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        svc: GridControllerService = self.server.service  # type: ignore[attr-defined]

        if path == "/api/health":
            snap = svc.get_snapshot()
            return self._send_json(
                200,
                {
                    "status": "ok",
                    "mode": snap["safety"]["mode"],
                    "estop_latched": snap["safety"]["estop_latched"],
                    "tick": snap["tick"],
                },
            )

        if path == "/api/telemetry/current":
            return self._send_json(200, svc.get_snapshot())

        if path == "/api/telemetry/history":
            try:
                limit = int(qs.get("limit", ["120"])[0])
            except ValueError:
                return self._send_json(400, {"error": "Invalid limit parameter; expected integer."})
            return self._send_json(200, {"samples": svc.db.list_telemetry(limit=limit)})

        if path == "/api/events":
            try:
                limit = int(qs.get("limit", ["50"])[0])
            except ValueError:
                return self._send_json(400, {"error": "Invalid limit parameter; expected integer."})
            return self._send_json(200, {"events": svc.db.list_events(limit=limit)})

        if path == "/api/field-trials":
            return self._send_json(200, {"trials": svc.db.list_field_trials()})

        if path == "/api/engineering":
            return self._send_json(200, svc.db.get_engineering_bundle())

        if path == "/api/sim/presets":
            return self._send_json(200, {"presets": SCENARIO_PRESETS})

        if path == "/api/stream":
            return self._handle_sse(svc)

        if path in ("/dashboard", "/dashboard.html", "/farmer"):
            return self._serve_farmer_dashboard()

        if not path.startswith("/api/"):
            return self._serve_static(path)

        return self._send_json(404, {"error": f"Unknown endpoint: {path}"})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        svc: GridControllerService = self.server.service  # type: ignore[attr-defined]

        try:
            body = self._read_json_body()
        except (ValueError, UnicodeDecodeError) as exc:
            return self._send_json(400, {"error": f"Invalid JSON body: {exc}"})

        if path == "/api/control/mode":
            decision = svc.set_mode(str(body.get("mode", "")))
            code = 200 if decision.allowed else 409
            return self._send_json(code, {"decision": decision.to_dict(), "snapshot": svc.get_snapshot()})

        if path == "/api/control/pole":
            pole_id = str(body.get("pole_id", ""))
            enable = bool(body.get("enable", False))
            freq = body.get("freq_khz")
            duty = body.get("duty_pct")
            result = svc.command_pole(
                pole_id=pole_id,
                enable=enable,
                freq_khz=float(freq) if freq is not None else None,
                duty_pct=float(duty) if duty is not None else None,
            )
            code = 200 if result["decision"]["allowed"] else 409
            return self._send_json(code, {**result, "snapshot": svc.get_snapshot()})

        if path == "/api/control/estop":
            action = str(body.get("action", "trigger")).lower()
            if action == "reset":
                decision = svc.reset_estop(confirm=bool(body.get("confirm", False)))
                code = 200 if decision.allowed else 400
                return self._send_json(code, {"decision": decision.to_dict(), "snapshot": svc.get_snapshot()})
            snap = svc.trigger_estop(reason=str(body.get("reason", "Manual UI Emergency Stop")))
            return self._send_json(200, {"snapshot": snap})

        if path == "/api/control/schedule":
            sched = svc.update_schedule(
                start_hour=body.get("start_hour", svc.failsafe.schedule.start_hour),
                end_hour=body.get("end_hour", svc.failsafe.schedule.end_hour),
                current_hour=body.get("current_hour"),
            )
            return self._send_json(200, {"schedule": sched, "snapshot": svc.get_snapshot()})

        if path == "/api/control/geometry":
            geom = svc.update_geometry(float(body.get("triangle_side_m", 10.0)))
            return self._send_json(200, {**geom, "snapshot": svc.get_snapshot()})

        if path == "/api/sim/scenario":
            try:
                snap = svc.apply_simulation_params(body)
            except (KeyError, ValueError, TypeError) as exc:
                return self._send_json(400, {"error": str(exc)})
            return self._send_json(200, {"snapshot": snap})

        if path == "/api/sim/pole-fault":
            try:
                node = svc.set_pole_fault(str(body.get("pole_id", "")), bool(body.get("faulted", True)))
            except KeyError as exc:
                return self._send_json(404, {"error": str(exc)})
            return self._send_json(200, {"pole": node, "snapshot": svc.get_snapshot()})

        if path == "/api/field-trials":
            required = ("species_target", "freq_khz", "spl_db", "distance_m", "pest_before", "pest_after_treatment", "pest_control_plot")
            missing = [k for k in required if k not in body]
            if missing:
                return self._send_json(400, {"error": f"Missing fields: {', '.join(missing)}"})
            try:
                trial = svc.db.add_field_trial(body)
            except (ValueError, TypeError) as exc:
                return self._send_json(400, {"error": str(exc)})
            return self._send_json(201, {"trial": trial})

        return self._send_json(404, {"error": f"Unknown endpoint: {path}"})

    def do_PATCH(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        svc: GridControllerService = self.server.service  # type: ignore[attr-defined]

        try:
            body = self._read_json_body()
        except (ValueError, UnicodeDecodeError) as exc:
            return self._send_json(400, {"error": f"Invalid JSON body: {exc}"})

        if path == "/api/engineering/commissioning":
            item = svc.db.update_commissioning_item(
                item_no=int(body["item_no"]),
                passed=bool(body["passed"]),
                note=body.get("note"),
            )
            if not item:
                return self._send_json(404, {"error": "Commissioning item not found"})
            return self._send_json(200, {"item": item})

        if path == "/api/engineering/open-items":
            item = svc.db.update_open_item(item_no=int(body["item_no"]), closed=bool(body["closed"]))
            if not item:
                return self._send_json(404, {"error": "Open item not found"})
            return self._send_json(200, {"item": item})

        if path == "/api/engineering/rab":
            actual = body.get("actual_cost_idr")
            item = svc.db.update_rab_actual(
                item_no=int(body["item_no"]),
                actual_cost_idr=int(actual) if actual is not None and actual != "" else None,
            )
            if not item:
                return self._send_json(404, {"error": "RAB item not found"})
            return self._send_json(200, {"item": item, "engineering": svc.db.get_engineering_bundle()})

        return self._send_json(404, {"error": f"Unknown endpoint: {path}"})

    def _handle_sse(self, svc: GridControllerService) -> None:
        stop_ev: threading.Event = self.server.stop_event  # type: ignore[attr-defined]
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        try:
            while not stop_ev.is_set():
                payload = json.dumps(svc.get_snapshot(), ensure_ascii=False)
                self.wfile.write(f"data: {payload}\n\n".encode("utf-8"))
                self.wfile.flush()
                if stop_ev.wait(1.0):
                    break
        except (BrokenPipeError, ConnectionResetError, OSError):
            return
        finally:
            self.close_connection = True

    def _serve_farmer_dashboard(self) -> None:
        frontend_dir: Path | None = self.server.frontend_dir  # type: ignore[attr-defined]
        candidates: list[Path] = []
        if frontend_dir is not None:
            candidates.append(frontend_dir.resolve().parent / "dashboard.html")
        candidates.append(Path(__file__).resolve().parents[2] / "dashboard.html")

        target = next((p for p in candidates if p.is_file()), None)
        if target is None:
            return self._send_json(404, {"error": "Farmer dashboard not found."})

        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _serve_static(self, req_path: str) -> None:
        frontend_dir: Path | None = self.server.frontend_dir  # type: ignore[attr-defined]
        if frontend_dir is None or not frontend_dir.exists():
            return self._send_json(404, {"error": "Frontend assets not yet built."})

        resolved_dir = frontend_dir.resolve()
        rel = "index.html" if req_path in ("", "/") else req_path.lstrip("/")
        candidate = (resolved_dir / rel).resolve()
        if not candidate.is_relative_to(resolved_dir) or not candidate.is_file():
            candidate = resolved_dir / "index.html"
            if not candidate.is_file():
                return self._send_json(404, {"error": "File not found"})

        content_type, _ = mimetypes.guess_type(str(candidate))
        data = candidate.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)


def run_simulation_loop(service: GridControllerService, stop_event: threading.Event, interval_s: float = 1.0) -> None:
    """Background 1 Hz simulation & watchdog tick loop."""
    while not stop_event.wait(interval_s):
        service.step_simulation(dt_seconds=interval_s, record_sample=True)
