"""Automated HTTP, Offline ESP32, AntiSlopUI, Contrast, Demo/Prod Editions, Firmware & Runtime Tests."""

from __future__ import annotations

import http.server
import json
import pathlib
import re
import subprocess
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from backend.app.server import GridHTTPServer
from backend.app.service import GridControllerService

ROOT_DIR = pathlib.Path(__file__).resolve().parents[2]
FRONTEND_DIR = ROOT_DIR / "frontend"
DASHBOARD_HTML = ROOT_DIR / "dashboard.html"
FIRMWARE_DIR = ROOT_DIR / "firmware"


def _rel_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    rgb = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast_ratio(c1: str, c2: str) -> float:
    l1, l2 = _rel_luminance(c1), _rel_luminance(c2)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def _parse_css_vars(css_block: str) -> dict[str, str]:
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", css_block)}


class TestFarmerDashboardStaticAndAntiSlop(unittest.TestCase):
    def setUp(self) -> None:
        self.raw_html = DASHBOARD_HTML.read_text(encoding="utf-8")
        self.clean_html = re.sub(r"<!--.*?-->", "", self.raw_html, flags=re.S)
        style_match = re.search(r"<style>(.*?)</style>", self.raw_html, flags=re.S)
        assert style_match is not None
        self.raw_css = style_match.group(1)
        self.clean_css = re.sub(r"/\*.*?\*/", "", self.raw_css, flags=re.S)
        script_match = re.search(r"<script>(.*?)</script>", self.raw_html, flags=re.S)
        assert script_match is not None
        self.js = script_match.group(1)

    def test_offline_esp32_zero_cdn_and_size_budget(self) -> None:
        size_bytes = len(self.raw_html.encode("utf-8"))
        self.assertLess(size_bytes, 100_000, f"Single-file dashboard too large for ESP32 LittleFS: {size_bytes} bytes")
        self.assertNotRegex(self.clean_html, r"<script[^>]+src=", "Must not reference external <script src>")
        self.assertNotRegex(self.clean_html, r"<link[^>]+href=", "Must not reference external <link href>")
        self.assertNotIn("http://", self.clean_html)
        self.assertNotIn("https://", self.clean_html)

    def test_semantic_landmarks_tabs_labels_and_anti_clutter(self) -> None:
        self.assertRegex(self.clean_html, r'<html[^>]*\blang="id"')
        self.assertRegex(self.clean_html, r'<html[^>]*\bdata-theme="light"')
        self.assertRegex(self.clean_html, r'<body[^>]*\bdata-edition="demo"')
        self.assertNotIn("user-scalable=no", self.clean_html)
        for landmark in ("header", "nav", "main", "footer"):
            matches = re.findall(rf"<{landmark}\b", self.clean_html)
            self.assertEqual(len(matches), 1, f"Expected exactly 1 <{landmark}>, found {len(matches)}")

        buttons = re.findall(r"<button\b[^>]*>", self.clean_html)
        self.assertGreaterEqual(len(buttons), 13)
        for btn in buttons:
            self.assertIn('type="button"', btn, f"Button missing explicit type='button': {btn}")

        labels_for = set(re.findall(r'<label[^>]*\bfor="([^"]+)"', self.clean_html))
        for ctrl_id in re.findall(r'<(?:input|select)[^>]*\bid="([^"]+)"', self.clean_html):
            self.assertIn(ctrl_id, labels_for, f"Control #{ctrl_id} missing <label for>")

        self.assertRegex(self.clean_html, r'<section[^>]*id="panel-power"[^>]*>')
        self.assertNotRegex(self.clean_html, r'<section[^>]*id="panel-power"[^>]*\bhidden\b')
        self.assertRegex(self.clean_html, r'<section[^>]*id="panel-pest"[^>]*\bhidden\b')
        self.assertRegex(self.clean_html, r'<section[^>]*id="panel-tech"[^>]*\bhidden\b')

        p1_match = re.search(r'<section id="panel-power".*?</section>', self.clean_html, flags=re.S)
        assert p1_match is not None
        p1_html = p1_match.group(0)
        self.assertIn("Baterai Utama", p1_html)
        self.assertIn("Panel Surya", p1_html)
        self.assertEqual(len(re.findall(r'class="bat-seg(?:\s|")', p1_html)), 10, "Must have 10 battery segments")
        for forbidden_in_tab1 in ("LiFePO4", "DoD", "BMS", "ESP32", "Modbus", "MOSFET", "Ampere", "Shunt", "Suhu", "Pole 1", "Pole 2", "Pole 3", "RS485", "Ultrasonik"):
            self.assertNotIn(forbidden_in_tab1, p1_html, f"Clutter or technical jargon '{forbidden_in_tab1}' leaked into Tab 1")
        self.assertIn('id="prod-guide-card"', self.clean_html)
        self.assertIn('id="splash-note"', self.clean_html)
        self.assertIn('<details class="tech-details">', self.clean_html)
        self.assertNotIn("Versi Siap Pakai", self.raw_html)
        self.assertNotIn("Referensi Warna UNAIR", self.raw_html)

    def test_antislop_typography_palette_motion_and_banned_patterns(self) -> None:
        self.assertIn("OVERRIDE: external display font -> geometric system display + sans stack", self.raw_css)

        root_match = re.search(r":root\s*\{([^}]+)\}", self.clean_css)
        self.assertIsNotNone(root_match)
        root_vars = _parse_css_vars(root_match.group(1))
        self.assertEqual(root_vars["--bg-canvas"].upper(), "#F4F6F9")
        self.assertEqual(root_vars["--bg-card"].upper(), "#FFFFFF")
        self.assertEqual(root_vars["--border-card"].upper(), "#D4DCE6")
        self.assertEqual(root_vars["--brand-blue"].upper(), "#14497F")
        self.assertEqual(root_vars["--unair-gold"].upper(), "#FFCB05")
        self.assertEqual(root_vars["--solar-graphic"].upper(), "#B47D00")
        self.assertEqual(root_vars["--safe-graphic"].upper(), "#057A55")
        self.assertEqual(root_vars["--alarm-graphic"].upper(), "#D42024")
        self.assertEqual(root_vars["--text-primary"].upper(), "#102033")

        fs_tokens = {k: v for k, v in root_vars.items() if k.startswith("--fs-")}
        self.assertEqual(len(fs_tokens), 6)
        for val in re.findall(r"font-size\s*:\s*([^;]+);", self.clean_css):
            self.assertRegex(val.strip(), r"^var\(--fs-[a-z0-9-]+\)$", f"Non-modular font-size: {val}")

        weights = set(re.findall(r"font-weight\s*:\s*([^;]+);", self.clean_css))
        self.assertTrue(weights.issubset({"400", "500", "600"}), f"Weights exceed 400/500/600: {weights}")

        emoji_re = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
        self.assertIsNone(emoji_re.search(self.raw_html), "Emoji icons banned; use inline SVG only")

        low = self.raw_html.lower()
        for banned in (
            "innerhtml",
            "outerhtml",
            "insertadjacenthtml",
            "dangerouslysetinnerhtml",
            "v-html",
            "transition: all",
            "linear-gradient",
            "radial-gradient",
            "box-shadow",
            "will-change",
            "#6366f1",
            "#8b5cf6",
            "#a855f7",
            "#4f46e5",
            "#7c3aed",
            "indigo",
            "violet",
            "purple",
        ):
            self.assertNotIn(banned, low, f"Banned pattern '{banned}' found in dashboard.html")

        self.assertIsNone(re.search(r":hover[^\n{]*scale\(", low), "Hover scaling banned")
        self.assertIn("prefers-reduced-motion: reduce", self.clean_css)
        self.assertIn("prefers-reduced-motion: no-preference", self.clean_css)
        self.assertIn("tabular-nums", self.clean_css)
        self.assertIn(".flow-stream.is-active .flow-dot.d2", self.clean_css)
        self.assertIn(".wave-ring.is-emitting.ring-b", self.clean_css)

    def test_every_js_dom_id_exists_in_html(self) -> None:
        html_ids = set(re.findall(r'\bid="([^"]+)"', self.clean_html))
        js_ids = set(re.findall(r'\$\("([^"]+)"\)', self.js))
        self.assertGreater(len(js_ids), 40)
        missing = sorted(js_ids - html_ids)
        self.assertEqual(missing, [], f"IDs referenced via $() missing from HTML: {missing}")

    def test_wcag_aa_contrast_ratios(self) -> None:
        root_vars = _parse_css_vars(re.search(r":root\s*\{([^}]+)\}", self.clean_css).group(1))
        text_pairs = [
            (root_vars["--text-primary"], root_vars["--bg-canvas"], 4.5),
            (root_vars["--text-primary"], root_vars["--bg-card"], 4.5),
            (root_vars["--text-muted"], root_vars["--bg-card"], 4.5),
            (root_vars["--text-muted"], root_vars["--bg-canvas"], 4.5),
            ("#FFFFFF", root_vars["--brand-blue"], 4.5),
            (root_vars["--unair-gold"], root_vars["--brand-blue"], 4.5),
            (root_vars["--brand-blue-dark"], root_vars["--brand-blue-bg"], 4.5),
            (root_vars["--text-primary"], root_vars["--unair-gold"], 4.5),
            (root_vars["--brand-blue-dark"], root_vars["--unair-gold"], 4.5),
            ("#FFFFFF", root_vars["--solar-solid"], 4.5),
            ("#FFFFFF", root_vars["--safe-solid"], 4.5),
            ("#FFFFFF", root_vars["--alarm-solid"], 4.5),
            ("#FFFFFF", root_vars["--text-primary"], 4.5),
            (root_vars["--solar-text"], root_vars["--solar-bg"], 4.5),
            (root_vars["--safe-text"], root_vars["--safe-bg"], 4.5),
            (root_vars["--alarm-text"], root_vars["--alarm-bg"], 4.5),
            (root_vars["--neutral-text"], root_vars["--neutral-bg"], 4.5),
        ]
        for fg, bg, min_ratio in text_pairs:
            ratio = _contrast_ratio(fg, bg)
            self.assertGreaterEqual(ratio, min_ratio, f"Text contrast {fg} on {bg} = {ratio:.2f} < {min_ratio}")

        for token in ("--brand-blue", "--solar-graphic", "--safe-graphic", "--alarm-graphic"):
            ratio = _contrast_ratio(root_vars[token], root_vars["--bg-card"])
            self.assertGreaterEqual(ratio, 3.0, f"Graphic contrast {root_vars[token]} on #FFFFFF = {ratio:.2f} < 3.0")
        self.assertRegex(self.clean_css, r"\.top-header\s*\{[^}]*background-color:\s*var\(--unair-gold\)")
        self.assertRegex(self.clean_css, r"\.bottom-nav\s*\{[^}]*background-color:\s*var\(--unair-gold\)")

    def test_arduino_esp32_firmware_core2_and_core3_contract(self) -> None:
        master = (FIRMWARE_DIR / "esp32_master" / "esp32_master.ino").read_text(encoding="utf-8")
        pole = (FIRMWARE_DIR / "esp32_pole_node" / "esp32_pole_node.ino").read_text(encoding="utf-8")
        readme = (FIRMWARE_DIR / "README.md").read_text(encoding="utf-8")
        littlefs_html = (FIRMWARE_DIR / "esp32_master" / "data" / "index.html").read_text(encoding="utf-8")

        self.assertIn('data-edition="prod"', littlefs_html)

        for token in (
            "USE_DUMMY_SENSORS 0",
            "PowerGrid-Sawah",
            "handleRootIndex",
            "/api/status",
            "/api/control",
            "/api/config",
            "Access-Control-Allow-Origin",
            "LOCKED_OFF",
            "RS485_TIMEOUT_MS 3000",
            "ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 0, 0)",
            "esp_task_wdt_config_t",
            "isWithinSchedule",
            "PIN_ALARM_BUZZER",
            "alarmActive",
            "alarmReason",
            "clientHour",
            "false, 0.0f",
            "frame[2] = sysState.dutyPct",
            "memmove(",
            "fmaxf(",
            "reqLoadW >= 0.0f",
            "rx[4] == 0x01",
        ):
            self.assertIn(token, master)

        main_java = (ROOT_DIR / "android-app" / "src" / "id" / "pkm" / "powergridsawah" / "MainActivity.java").read_text(encoding="utf-8")
        for token in (
            "removeCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)",
            "class BaseWebViewClient",
            "class Api23WebViewClient",
            "class Api26WebViewClient",
            "setOnApplyWindowInsetsListener",
            "displayCutout",
        ):
            self.assertIn(token, main_java)

        for token in (
            "POLE_MODBUS_ADDR",
            "ledcAttach(",
            "ledcChangeFrequency(",
            "ledcSetup(",
            "FAILSAFE_TIMEOUT_MS 3000",
            "DRIVER_MAX_TEMP_C   65.0f",
            "ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 0, 0)",
            "memmove(",
            "reqDuty",
        ):
            self.assertIn(token, pole)

        self.assertIn("LittleFS", readme)
        self.assertIn("Core 3.x", readme)

    def test_opening_splash_logo_zoom_contract(self) -> None:
        import zipfile

        for req_id in ("splash-screen", "splash-core", "splash-inner", "splash-title", "splash-edition", "splash-skip-btn", "app-stage", "bottom-nav"):
            self.assertIn(f'id="{req_id}"', self.clean_html, f"Missing opening splash element #{req_id}")

        self.assertRegex(self.clean_html, r'<div[^>]*id="splash-screen"[^>]*role="dialog"[^>]*aria-modal="true"[^>]*aria-labelledby="splash-title"')
        self.assertRegex(self.clean_html, r'<button[^>]*type="button"[^>]*id="splash-skip-btn"')
        self.assertIn("<noscript><style>.splash-screen{display:none!important}", self.clean_html)

        # #splash-skip-btn must sit outside #splash-core so the button fades instead of inflating during logo zoom
        core_pos = self.clean_html.index('id="splash-core"')
        skip_pos = self.clean_html.index('id="splash-skip-btn"')
        self.assertLess(core_pos, skip_pos)
        self.assertGreaterEqual(self.clean_html[core_pos:skip_pos].count("</div>"), 2, "#splash-core must close before #splash-skip-btn")

        # <nav class="bottom-nav"> must stay outside #app-stage so temporary zoom transform never breaks fixed nav
        stage_pos = self.clean_html.index('id="app-stage"')
        footer_end = self.clean_html.index("</footer>")
        nav_pos = self.clean_html.index('<nav class="bottom-nav"')
        self.assertLess(stage_pos, footer_end)
        self.assertLess(footer_end, nav_pos)
        self.assertIn("</div>", self.clean_html[footer_end:nav_pos], "#app-stage must close before <nav class='bottom-nav'>")

        for kf in (
            "@keyframes splashLogoIn",
            "@keyframes splashLogoZoom",
            "@keyframes splashSkipOut",
            "@keyframes splashBackdropOut",
            "@keyframes stageZoomIn",
            "@keyframes navRevealIn",
            "@keyframes tabSlideFromRight",
            "@keyframes tabSlideFromLeft",
            "@keyframes cardRiseIn",
            "@keyframes navIconPop",
            "@keyframes knobSnap",
            "@keyframes bannerSlideDown",
            "@keyframes softReveal",
        ):
            self.assertIn(kf, self.clean_css)
        self.assertIn(".tech-chevron", self.clean_css)

        self.assertIn('body[data-splash="active"]', self.clean_css)
        self.assertIn(".splash-inner", self.clean_css)
        self.assertNotRegex(self.clean_css, r"(?<![a-z0-9-])inset\s*:", "Avoid CSS shorthand 'inset:' for Android 5-10 WebView compatibility")
        splash_rule = re.search(r"\.splash-screen\s*\{([^}]+)\}", self.clean_css)
        self.assertIsNotNone(splash_rule, "Missing .splash-screen CSS rule")
        for edge in ("top", "right", "bottom", "left"):
            self.assertRegex(splash_rule.group(1), rf"\b{edge}\s*:\s*0\s*;", f".splash-screen missing explicit '{edge}: 0;'")
        no_pref_pos = self.clean_css.index("@media (prefers-reduced-motion: no-preference)")
        pre_no_pref_css = self.clean_css[:no_pref_pos]
        self.assertRegex(
            pre_no_pref_css,
            r'body\[data-splash="active"\]\s*,\s*body\[data-splash="zooming"\]\s*\{[^}]*overflow\s*:\s*hidden\s*;',
            "Scroll-lock rule for active/zooming splash must declare overflow: hidden outside prefers-reduced-motion: no-preference",
        )

        reduce_match = re.search(r"@media\s*\(prefers-reduced-motion:\s*reduce\)\s*\{(.*)\}", self.clean_css, flags=re.S)
        self.assertIsNotNone(reduce_match)
        self.assertIn(".splash-screen", reduce_match.group(1))
        self.assertIn(".app-stage.is-splash-wait", reduce_match.group(1))

        expected_demo_html = self.raw_html
        expected_prod_html = self.raw_html.replace('data-edition="demo"', 'data-edition="prod"', 1)
        littlefs_html = (FIRMWARE_DIR / "esp32_master" / "data" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(littlefs_html, expected_prod_html, "LittleFS index.html is out of sync with dashboard.html")

        for apk_name, expected_html in (
            ("PowerGridSawah-DEMO-v2.5.apk", expected_demo_html),
            ("PowerGridSawah-SiapPakai-v2.5.apk", expected_prod_html),
        ):
            apk_path = ROOT_DIR / apk_name
            self.assertTrue(apk_path.exists(), f"Missing rebuilt APK: {apk_path}")
            with zipfile.ZipFile(apk_path, "r") as zf:
                bundled = zf.read("assets/dashboard.html").decode("utf-8")
                self.assertEqual(bundled, expected_html, f"{apk_name} assets/dashboard.html is out of sync with dashboard.html")


class _MockEspHandler(http.server.BaseHTTPRequestHandler):
    state = {
        "mode": "LOCKED_OFF",
        "estopLatched": False,
        "pvW": 1410,
        "pvV": 127.5,
        "vocColdV": 169.7,
        "socPct": 88,
        "loadOn": True,
        "loadW": 350,
        "batTempC": 31.2,
        "boxTempC": 35.1,
        "airTempC": 30.4,
        "airHumPct": 67,
        "soilPct": 61,
        "freqKhz": 32,
        "dutyPct": 50,
        "poles": [
            {"id": 1, "on": False, "online": True, "driverTempC": 31.0},
            {"id": 2, "on": False, "online": True, "driverTempC": 31.0},
            {"id": 3, "on": False, "online": True, "driverTempC": 31.0},
        ],
    }

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def _send_json(self, code: int, payload: dict) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/api/status":
            self._send_json(200, self.state)
            return
        self._send_json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
        if self.path == "/api/control":
            if body.get("forceFail"):
                self._send_json(500, {"error": "simulated failure"})
                return
            if "mode" in body:
                self.state["mode"] = body["mode"]
                if body["mode"] == "LOCKED_OFF":
                    for p in self.state["poles"]:
                        p["on"] = False
            if "pole" in body and "on" in body and self.state["mode"] != "LOCKED_OFF":
                for p in self.state["poles"]:
                    if p["id"] == body["pole"]:
                        p["on"] = bool(body["on"])
            if "loadOn" in body:
                self.state["loadOn"] = bool(body["loadOn"])
                self.state["loadW"] = 350 if body["loadOn"] else 0
            self._send_json(200, self.state)
            return
        if self.path == "/api/config":
            self._send_json(200, {"ok": True, **body})
            return
        self._send_json(404, {"error": "not found"})


class TestFarmerDashboardHTTPAndRuntime(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.svc = GridControllerService(db_path=str(pathlib.Path(self.tmp.name) / "farmer.db"))
        self.srv = GridHTTPServer(("127.0.0.1", 0), service=self.svc, frontend_dir=FRONTEND_DIR)
        self.port = self.srv.server_address[1]
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()

        self.esp_srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _MockEspHandler)
        self.esp_port = self.esp_srv.server_address[1]
        self.esp_thread = threading.Thread(target=self.esp_srv.serve_forever, daemon=True)
        self.esp_thread.start()

    def tearDown(self) -> None:
        self.esp_srv.shutdown()
        self.esp_srv.server_close()
        self.srv.shutdown()
        self.srv.server_close()
        self.svc.close()
        self.tmp.cleanup()

    def test_farmer_routes_and_server_hardening(self) -> None:
        for route in ("/dashboard", "/dashboard.html", "/farmer"):
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{route}", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                self.assertIn("text/html", resp.headers.get("Content-Type", ""))
                self.assertEqual(resp.headers.get("Cache-Control"), "no-store")
                body = resp.read().decode("utf-8")
                self.assertIn("Power Grid Sawah", body)
                self.assertIn("Baterai Utama", body)

        for route in ("/", "/../dashboard.html"):
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{route}", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                self.assertIn("app.js", resp.read().decode("utf-8"))

        for bad_path in ("/api/telemetry/history?limit=abc", "/api/events?limit=notanint"):
            req = urllib.request.Request(f"http://127.0.0.1:{self.port}{bad_path}")
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req, timeout=3)
            self.assertEqual(ctx.exception.code, 400)
            ctx.exception.close()

    def test_demo_and_prod_editions_runtime_in_node(self) -> None:
        node_script = rf"""
import assert from "node:assert/strict";
import fs from "node:fs";

const baseHtml = fs.readFileSync("./dashboard.html", "utf8");
const origSetInterval = globalThis.setInterval;
globalThis.setInterval = (fn, ms) => origSetInterval(fn, ms).unref();
const origSetTimeout = globalThis.setTimeout;
globalThis.setTimeout = (fn, ms, ...args) => origSetTimeout(fn, ms, ...args).unref();
const origFetch = globalThis.fetch;

function bootEdition(edition, initialStorage = {{}}, failControl = false) {{
  const html = edition === "prod"
    ? baseHtml.replace('data-edition="demo"', 'data-edition="prod"')
    : baseHtml;
  const scriptMatch = html.match(/<script>([\s\S]*?)<\/script>/);
  const inlineJs = scriptMatch[1];

  const store = new Map(Object.entries(initialStorage));
  globalThis.localStorage = {{
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
  }};

  const byId = new Map();
  class Elem {{
    constructor(tag, attrs = {{}}) {{
      this.tagName = tag.toUpperCase();
      this.id = attrs.id || "";
      this.className = attrs.class || "";
      this.value = attrs.value || "";
      this.attributes = new Map(Object.entries(attrs));
      this.children = [];
      this._text = "";
      this.listeners = new Map();
      this.style = {{ props: new Map(), setProperty(k, v) {{ this.props.set(k, String(v)); }} }};
    }}
    set textContent(v) {{ this._text = String(v); this.children = []; }}
    get textContent() {{ return this._text + this.children.map((c) => c.textContent ?? "").join(""); }}
    setAttribute(k, v) {{
      if (k === "class") this.className = String(v);
      if (k === "value") this.value = String(v);
      this.attributes.set(k, String(v));
    }}
    getAttribute(k) {{ return k === "class" ? this.className : (this.attributes.has(k) ? this.attributes.get(k) : null); }}
    removeAttribute(k) {{ this.attributes.delete(k); }}
    hasAttribute(k) {{ return this.attributes.has(k); }}
    appendChild(c) {{ this.children.push(c); return c; }}
    addEventListener(ev, fn) {{
      if (!this.listeners.has(ev)) this.listeners.set(ev, []);
      this.listeners.get(ev).push(fn);
    }}
    async trigger(ev, extra = {{}}) {{
      for (const fn of this.listeners.get(ev) || []) await fn({{ target: this, ...extra }});
    }}
    focus() {{}}
  }}

  const clean = html.replace(/<!--[\s\S]*?-->/g, "").replace(/<script>[\s\S]*?<\/script>/, "");
  const tagRe = /<(body|section|article|header|nav|main|footer|button|input|select|div|span|p|h1|h2|svg|g|rect|circle|path|text|polygon|line)\b([^>]*)>/gi;
  const stack = [];
  let bodyEl = null;
  let m;
  while ((m = tagRe.exec(clean)) !== null) {{
    const attrs = {{}};
    const attrRe = /([a-zA-Z0-9_:-]+)(?:="([^"]*)")?/g;
    let am;
    while ((am = attrRe.exec(m[2])) !== null) attrs[am[1]] = am[2] ?? "";
    const node = new Elem(m[1], attrs);
    if (m[1].toLowerCase() === "body") bodyEl = node;
    if (node.id) byId.set(node.id, node);
    if (attrs.class && attrs.class.split(/\s+/).includes("bat-seg")) {{
      const segParent = byId.get("bat-segments");
      if (segParent) segParent.appendChild(node);
    }}
    if (["flow-pv-mid", "flow-mid-bat", "flow-mid-load"].includes(attrs.id)) stack.push(node);
    if (attrs.class && attrs.class.includes("flow-dot") && stack.length > 0) stack[stack.length - 1].appendChild(node);
  }}

  globalThis.fetch = (url, opts = {{}}) => {{
    const urlStr = String(url);
    if (failControl && urlStr.includes("/api/control")) {{
      return Promise.reject(new Error("Simulated network drop"));
    }}
    if (!urlStr.startsWith("http://127.0.0.1") && !urlStr.startsWith("http://localhost")) {{
      return new Promise(() => {{}});
    }}
    return origFetch(url, {{ ...opts, headers: {{ ...(opts.headers || {{}}), Connection: "close" }} }});
  }};
  globalThis.location = {{ protocol: "file:", host: "", hostname: "" }};
  globalThis.window = {{}};
  globalThis.document = {{
    body: bodyEl,
    getElementById: (id) => byId.get(id) || null,
    createElement: (tag) => new Elem(tag),
  }};

  new Function(inlineJs)();
  return {{ byId, store, api: globalThis.window.__FARMER_DASHBOARD__ }};
}}

// === PART A: DEMO EDITION ===
const demo = bootEdition("demo");
const db = demo.byId;
assert.equal(demo.api.edition, "demo");
assert.equal(db.get("brand-title").textContent, "Power Grid Sawah (Demo)");
assert.equal(db.get("conn-text").textContent, "Data Contoh");
assert.equal(db.get("prod-guide-card").hasAttribute("hidden"), true, "Demo must hide Siap Pakai guide card");
assert.equal(db.get("sim-dummy-card").hasAttribute("hidden"), false);
assert.equal(db.get("prod-wait-banner").hasAttribute("hidden"), true);
assert.equal(db.get("bat-soc-pct").textContent, "84%");

// Bug 1 fix check: SCHEDULED mode blocks daytime Pole toggle outside 17:00-06:00
demo.api.state.simHour = 12;
await demo.api.handleSetMode("SCHEDULED");
await demo.api.handleTogglePole(1);
assert.equal(db.get("pest-active-count").textContent, "0 / 3 Tiang Aktif");
assert.ok(db.get("pole-feedback").textContent.includes("17:00"));

// Overnight window 22:00 allows SCHEDULED Pole toggle
demo.api.state.simHour = 22;
await demo.api.handleTogglePole(1);
assert.equal(db.get("pest-active-count").textContent, "1 / 3 Tiang Aktif");

// Same-origin ESP32 URL helper check
globalThis.location = {{ protocol: "http:", host: "192.168.4.1", hostname: "192.168.4.1" }};
assert.equal(demo.api.buildEspUrl("/api/status"), "/api/status");

// === PART B: SIAP PAKAI (PROD) EDITION ===
const prod = bootEdition("prod", {{
  pgs_settings_prod_v2: JSON.stringify({{ liveMode: false, espHost: "127.0.0.1:{self.esp_port}", pollSec: 2 }})
}});
const pb = prod.byId;
assert.equal(prod.api.edition, "prod");
assert.equal(prod.api.settings.liveMode, true, "Prod edition must force liveMode=true");
assert.equal(pb.get("brand-title").textContent, "Power Grid Sawah");
assert.equal(pb.get("prod-guide-card").hasAttribute("hidden"), false, "Prod must show Siap Pakai guide card");
assert.equal(pb.get("sim-dummy-card").hasAttribute("hidden"), true, "Prod must hide dummy simulation card");
assert.equal(pb.get("cfg-live-row").hasAttribute("hidden"), true, "Prod must hide dummy/live toggle");

// Wait for initial live poll against Mock ESP32 server
await new Promise((r) => origSetTimeout(r, 80));
assert.equal(pb.get("conn-text").textContent, "Terhubung ke Alat");
assert.equal(pb.get("prod-wait-banner").hasAttribute("hidden"), true);
assert.equal(pb.get("bat-soc-pct").textContent, "88%");
assert.equal(pb.get("svg-pv-w").textContent, "1.410 W");

// Control roundtrip in Prod edition, then reset back to LOCKED_OFF
await prod.api.handleSetMode("MANUAL");
await prod.api.handleTogglePole(2);
assert.equal(pb.get("pest-active-count").textContent, "1 / 3 Tiang Aktif");
await prod.api.handleSetMode("LOCKED_OFF");
assert.equal(pb.get("pest-active-count").textContent, "0 / 3 Tiang Aktif");

// Bug 2 fix check: Rollback optimistic state when live ESP32 control fails
const prodErr = bootEdition("prod", {{
  pgs_settings_prod_v2: JSON.stringify({{ espHost: "127.0.0.1:{self.esp_port}" }})
}}, true);
await new Promise((r) => origSetTimeout(r, 80));
await prodErr.api.handleSetMode("MANUAL");
assert.equal(prodErr.api.state.mode, "LOCKED_OFF", "Mode must roll back on network failure");
assert.equal(prodErr.byId.get("conn-text").textContent, "Koneksi Terputus");
assert.equal(prodErr.byId.get("pole-feedback").hasAttribute("hidden"), false);

// === PART C: 9 ALARM SCENARIOS, MUTE/UNMUTE, & FAIL-SAFE BLOCKING ===
const alarmCases = [
  ["lowbat34", (a) => {{ a.state.socPct = 34; }}, "menipis"],
  ["cutoff18", (a) => {{ a.applyDummyPreset("cutoff"); }}, "20%"],
  ["batOvertemp", (a) => {{ a.state.batTempC = 49; }}, "panas"],
  ["boxOvertemp", (a) => {{ a.state.boxTempC = 58; }}, "panas"],
  ["estop", (a) => {{ a.state.estopLatched = true; }}, "Darurat"],
  ["rs485Timeout", (a) => {{ a.applyDummyPreset("timeout"); }}, "terputus"],
  ["driverOvertemp", (a) => {{ a.state.poles[0].driverTempC = 71; }}, "65°C"],
  ["overload", (a) => {{ a.state.loadOn = true; a.state.loadW = 2450; }}, "terlalu besar"],
  ["pvOvervolt", (a) => {{ a.state.vocColdV = 254; }}, "terlalu tinggi"],
];
for (const [label, fn, expectedText] of alarmCases) {{
  const d = bootEdition("demo");
  fn(d.api);
  d.api.render();
  assert.equal(d.byId.get("status-text").textContent, "PERINGATAN", label + " must trigger alarm");
  assert.equal(d.byId.get("alarm-banner").hasAttribute("hidden"), false, label + " must show alarm banner");
  assert.ok(d.byId.get("alarm-banner-detail").textContent.includes(expectedText), label + " banner detail mismatch");
}}

// Prod Wi-Fi disconnect after live telemetry must trigger alarm banner
const prodDrop = bootEdition("prod");
prodDrop.api.applyIoTTelemetry({{
  mode: "LOCKED_OFF", estopLatched: false, pvW: 800, pvV: 120, vocColdV: 170,
  socPct: 80, loadOn: false, loadW: 0, batTempC: 31, boxTempC: 34, airTempC: 30, airHumPct: 68, soilPct: 60,
  poles: [{{ id: 1, on: false, online: true, driverTempC: 31 }}, {{ id: 2, on: false, online: true, driverTempC: 31 }}, {{ id: 3, on: false, online: true, driverTempC: 31 }}]
}});
assert.equal(prodDrop.byId.get("status-text").textContent, "SISTEM AMAN");
prodDrop.api.state.connStatus = "error";
prodDrop.api.render();
assert.equal(prodDrop.byId.get("status-text").textContent, "PERINGATAN");
assert.ok(prodDrop.byId.get("alarm-banner-detail").textContent.includes("terputus"));

// Mute toggle + auto-unmute when cleared and re-triggered
const muteTest = bootEdition("demo");
await muteTest.byId.get("sim-cutoff-btn").trigger("click");
assert.equal(muteTest.byId.get("bat-soc-pct").textContent, "18%");
assert.equal(muteTest.api.state.alarmMuted, false);
await muteTest.byId.get("alarm-mute-btn").trigger("click");
assert.equal(muteTest.api.state.alarmMuted, true);
assert.equal(muteTest.byId.get("alarm-mute-btn").textContent, "Bunyikan");
await muteTest.byId.get("sim-sunny-btn").trigger("click");
assert.equal(muteTest.byId.get("alarm-banner").hasAttribute("hidden"), true);
await muteTest.byId.get("sim-fault-btn").trigger("click");
assert.equal(muteTest.api.state.alarmMuted, false, "New fault must auto-unmute alarm");
assert.equal(muteTest.byId.get("pole-1-status").textContent, "ALAT PANAS (MATI)");
assert.equal(muteTest.byId.get("load-status-pill").textContent, "KELEBIHAN DAYA");
muteTest.api.state.loadW = 350;
muteTest.api.render();
assert.equal(muteTest.byId.get("load-status-pill").textContent, "TERLALU PANAS");

// Load toggle must be blocked during cutoff 18%, E-Stop, and overtemp
const lockLoad = bootEdition("demo");
await lockLoad.byId.get("sim-cutoff-btn").trigger("click");
await lockLoad.byId.get("load-toggle-btn").trigger("click");
assert.equal(lockLoad.api.computeMetrics().activeLoadW, 0);
assert.equal(lockLoad.byId.get("load-feedback").hasAttribute("hidden"), false);

// Prod edition must block Pole toggle at cutoff <= 20% locally
const prodCutoff = bootEdition("prod");
prodCutoff.api.applyIoTTelemetry({{
  mode: "MANUAL", estopLatched: false, pvW: 50, pvV: 95, vocColdV: 170,
  socPct: 18, loadOn: false, loadW: 0, batTempC: 31, boxTempC: 34, airTempC: 27, airHumPct: 75, soilPct: 60,
  poles: [{{ id: 1, on: false, online: true, driverTempC: 31 }}, {{ id: 2, on: false, online: true, driverTempC: 31 }}, {{ id: 3, on: false, online: true, driverTempC: 31 }}]
}});
await prodCutoff.api.handleTogglePole(1);
assert.equal(prodCutoff.api.state.poles[0].on, false);
assert.ok(prodCutoff.byId.get("pole-feedback").textContent.includes("20%"));

// === PART D: v2.3/v2.4 SAFETY, AUDIOCONTEXT SINGLETON, PV OVERVOLT, & INPUT SYNC ===
// 1. E-Stop reset must keep load OFF (never auto-restart 350W)
const estopReset = bootEdition("demo");
assert.equal(estopReset.api.computeMetrics().activeLoadW, 350);
await estopReset.byId.get("estop-btn").trigger("click");
assert.equal(estopReset.api.state.loadOn, false);
assert.equal(estopReset.api.computeMetrics().activeLoadW, 0);
await estopReset.byId.get("estop-reset-btn").trigger("click");
assert.equal(estopReset.api.state.loadOn, false, "Reset E-Stop must keep load OFF");
assert.equal(estopReset.api.computeMetrics().activeLoadW, 0);
assert.equal(estopReset.byId.get("load-status-pill").textContent, "MATI");

// 2. Singleton AudioContext (no leak over multiple alarm ticks) + immediate unmute beep
let audioCreated = 0;
const origDateNow = Date.now;
let fakeNow = 20000;
Date.now = () => fakeNow;
const audioTest = bootEdition("demo");
globalThis.window.AudioContext = class {{
  constructor() {{ audioCreated += 1; this.currentTime = 0; this.destination = {{}}; this.state = "running"; }}
  createOscillator() {{ return {{ type: "", frequency: {{ setValueAtTime() {{}} }}, connect() {{}}, start() {{}}, stop() {{}} }}; }}
  createGain() {{ return {{ gain: {{ setValueAtTime() {{}} }}, connect() {{}} }}; }}
  resume() {{}}
}};
audioTest.api.applyDummyPreset("cutoff");
for (let i = 0; i < 10; i += 1) {{
  fakeNow += 5000;
  audioTest.api.render();
}}
assert.equal(audioCreated, 1, "AudioContext must be reused as singleton");
await audioTest.byId.get("alarm-mute-btn").trigger("click");
assert.equal(audioTest.api.state.alarmMuted, true);
await audioTest.byId.get("alarm-mute-btn").trigger("click");
assert.equal(audioTest.api.state.alarmMuted, false);
assert.ok(audioTest.api.state.lastBeepMs >= fakeNow, "Unmute must allow immediate beep");
Date.now = origDateNow;

// 3. PV Overvoltage (>= 250 V) cuts load & blocks load toggle + auto-clears load-feedback on recovery
const pvVolt = bootEdition("demo");
pvVolt.api.state.vocColdV = 260;
pvVolt.api.state.pvV = 255;
pvVolt.api.render();
assert.equal(pvVolt.api.computeMetrics().activeLoadW, 0);
assert.equal(pvVolt.byId.get("load-status-pill").textContent, "TEGANGAN TINGGI");
await pvVolt.byId.get("load-toggle-btn").trigger("click");
assert.equal(pvVolt.byId.get("load-feedback").hasAttribute("hidden"), false);
pvVolt.api.state.vocColdV = 170;
pvVolt.api.state.pvV = 125;
pvVolt.api.render();
assert.equal(pvVolt.byId.get("load-feedback").hasAttribute("hidden"), true, "Stale load-feedback must auto-clear after fault recovery");

// 4. Live telemetry updates Tab 3 config inputs when not actively focused
const syncTest = bootEdition("prod");
syncTest.api.applyIoTTelemetry({{
  mode: "LOCKED_OFF", estopLatched: false, pvW: 800, pvV: 120, vocColdV: 170,
  socPct: 80, loadOn: false, loadW: 0, batTempC: 31, boxTempC: 34, airTempC: 30, airHumPct: 68, soilPct: 60,
  freqKhz: 38, dutyPct: 65, schedStart: 18, schedEnd: 5,
  poles: [{{ id: 1, on: false, online: true, driverTempC: 31 }}, {{ id: 2, on: false, online: true, driverTempC: 31 }}, {{ id: 3, on: false, online: true, driverTempC: 31 }}]
}});
assert.equal(syncTest.byId.get("cfg-freq-khz").value, "38");
assert.equal(syncTest.byId.get("cfg-duty-pct").value, "65");
assert.equal(syncTest.byId.get("cfg-sched-start").value, "18");
assert.equal(syncTest.byId.get("cfg-sched-end").value, "5");

// 5. Directional tab transition animations & animationend cleanup
const tabAnim = bootEdition("demo");
const pPower = tabAnim.byId.get("panel-power");
const pPest = tabAnim.byId.get("panel-pest");
const pTech = tabAnim.byId.get("panel-tech");
tabAnim.api.switchTab("power"); // Same-tab repeat is a no-op
assert.equal(pPower.className, "tab-panel");
tabAnim.api.switchTab("pest");
assert.equal(pPest.className, "tab-panel is-enter-right");
assert.equal(pPower.hasAttribute("hidden"), true);
assert.equal(pPower.className, "tab-panel");
tabAnim.api.switchTab("tech");
assert.equal(pTech.className, "tab-panel is-enter-right");
tabAnim.api.switchTab("power");
assert.equal(pPower.className, "tab-panel is-enter-left");
await pPower.trigger("animationend", {{ animationName: "tabSlideFromLeft" }});
assert.equal(pPower.className, "tab-panel");

console.log("DUAL_EDITION_AND_BUGFIX_OK");
"""
        res = subprocess.run(
            ["node", "--input-type=module", "-e", node_script],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(res.returncode, 0, f"Node runtime test failed:\nSTDOUT:{res.stdout}\nSTDERR:{res.stderr}")
        self.assertIn("DUAL_EDITION_AND_BUGFIX_OK", res.stdout)

    def test_opening_splash_runtime_and_edge_cases_in_node(self) -> None:
        node_script = r"""
import assert from "node:assert/strict";
import fs from "node:fs";

const baseHtml = fs.readFileSync("./dashboard.html", "utf8");
const origSetInterval = globalThis.setInterval;
globalThis.setInterval = (fn, ms) => origSetInterval(fn, ms).unref();
const origSetTimeout = globalThis.setTimeout;
globalThis.setTimeout = (fn, ms, ...args) => origSetTimeout(fn, ms, ...args).unref();

function bootSplash(edition, reducedMotion = false, opts = {}) {
  const html = edition === "prod"
    ? baseHtml.replace('data-edition="demo"', 'data-edition="prod"')
    : baseHtml;
  const inlineJs = html.match(/<script>([\s\S]*?)<\/script>/)[1];

  const byId = new Map();
  const docListeners = new Map();
  let activeElement = null;
  class Elem {
    constructor(tag, attrs = {}) {
      this.tagName = tag.toUpperCase();
      this.id = attrs.id || "";
      this.className = attrs.class || "";
      this.value = attrs.value || "";
      this.attributes = new Map(Object.entries(attrs));
      this.children = [];
      this._text = "";
      this.listeners = new Map();
      this.focused = false;
      this.blurred = false;
      this.style = { props: new Map(), setProperty(k, v) { this.props.set(k, String(v)); } };
    }
    set textContent(v) { this._text = String(v); this.children = []; }
    get textContent() { return this._text + this.children.map((c) => c.textContent ?? "").join(""); }
    setAttribute(k, v) {
      if (k === "class") this.className = String(v);
      if (k === "value") this.value = String(v);
      this.attributes.set(k, String(v));
    }
    getAttribute(k) { return k === "class" ? this.className : (this.attributes.has(k) ? this.attributes.get(k) : null); }
    removeAttribute(k) { this.attributes.delete(k); }
    hasAttribute(k) { return this.attributes.has(k); }
    appendChild(c) { this.children.push(c); return c; }
    addEventListener(ev, fn) {
      if (!this.listeners.has(ev)) this.listeners.set(ev, []);
      this.listeners.get(ev).push(fn);
    }
    async trigger(ev, extra = {}) {
      for (const fn of this.listeners.get(ev) || []) await fn({ target: this, ...extra });
    }
    focus() { this.focused = true; activeElement = this; }
    blur() { this.blurred = true; if (activeElement === this) activeElement = null; }
  }

  const clean = html.replace(/<!--[\s\S]*?-->/g, "").replace(/<script>[\s\S]*?<\/script>/, "");
  const tagRe = /<(body|section|article|header|nav|main|footer|button|input|select|div|span|p|h1|h2|svg|g|rect|circle|path|text|polygon|line)\b([^>]*)>/gi;
  let bodyEl = null;
  let m;
  while ((m = tagRe.exec(clean)) !== null) {
    const attrs = {};
    const attrRe = /([a-zA-Z0-9_:-]+)(?:="([^"]*)")?/g;
    let am;
    while ((am = attrRe.exec(m[2])) !== null) attrs[am[1]] = am[2] ?? "";
    const node = new Elem(m[1], attrs);
    if (m[1].toLowerCase() === "body") bodyEl = node;
    if (node.id) byId.set(node.id, node);
    if (attrs.class && attrs.class.split(/\s+/).includes("bat-seg")) {
      const segParent = byId.get("bat-segments");
      if (segParent) segParent.appendChild(node);
    }
  }

  const rafQueue = new Map();
  let rafSeq = 0;
  let cancelledRafs = 0;
  const winObj = {};
  if (!opts.noMatchMedia) {
    winObj.matchMedia = opts.matchMediaFn
      ? opts.matchMediaFn
      : (q) => ({ matches: reducedMotion && String(q).includes("reduce") });
  }
  if (opts.withRaf) {
    winObj.requestAnimationFrame = (fn) => { const id = ++rafSeq; rafQueue.set(id, fn); return id; };
    winObj.cancelAnimationFrame = (id) => { if (rafQueue.delete(id)) cancelledRafs += 1; };
  }

  globalThis.localStorage = { getItem: () => null, setItem: () => {} };
  globalThis.fetch = () => Promise.reject(new Error("offline"));
  globalThis.location = { protocol: "file:", host: "", hostname: "" };
  globalThis.window = winObj;
  globalThis.document = {
    body: bodyEl,
    get activeElement() { return activeElement; },
    set activeElement(v) { activeElement = v; },
    getElementById: (id) => byId.get(id) || null,
    createElement: (tag) => new Elem(tag),
    addEventListener: (ev, fn) => {
      if (!docListeners.has(ev)) docListeners.set(ev, []);
      docListeners.get(ev).push(fn);
    },
  };

  new Function(inlineJs)();
  return {
    bodyEl,
    byId,
    api: globalThis.window.__FARMER_DASHBOARD__,
    flushRaf: () => { for (const [id, fn] of [...rafQueue.entries()]) { rafQueue.delete(id); fn(); } },
    getCancelledRafs: () => cancelledRafs,
    fireDocKey: (key) => {
      let prevented = false;
      for (const fn of docListeners.get("keydown") || []) fn({ key, preventDefault: () => { prevented = true; } });
      return prevented;
    },
  };
}

// 1. Demo edition initial state + background inert + Tab trap + focus blur + skip zoom + idempotency
const demo = bootSplash("demo", false);
assert.equal(demo.api.state.splashPhase, "intro");
assert.equal(demo.byId.get("splash-edition").textContent, "Mode Demo · Simulasi Tanpa Alat");
assert.equal(demo.byId.get("splash-edition").className, "splash-edition");
assert.ok(demo.byId.get("splash-note").textContent.includes("simulasi"));
assert.equal(demo.byId.get("page-footer").textContent, "Power Grid Sawah · Mode Demo");
assert.equal(demo.byId.get("splash-screen").hasAttribute("hidden"), false);
assert.equal(demo.byId.get("app-stage").className, "app-stage is-splash-wait");
assert.equal(demo.byId.get("app-stage").hasAttribute("inert"), true, "Background stage must be inert during splash");
assert.equal(demo.byId.get("app-stage").getAttribute("aria-hidden"), "true");
assert.equal(demo.byId.get("bottom-nav").hasAttribute("inert"), true, "Bottom nav must be inert during splash");
assert.equal(demo.bodyEl.getAttribute("data-splash"), "active", "Body must lock scroll during splash");

// Tab key must stay trapped inside splash dialog on #splash-skip-btn
assert.equal(demo.fireDocKey("Tab"), true, "Tab must be trapped while splash is open");
assert.equal(demo.byId.get("splash-skip-btn").focused, true);

await demo.byId.get("splash-skip-btn").trigger("click");
assert.equal(demo.api.state.splashPhase, "zooming");
assert.equal(demo.byId.get("splash-skip-btn").blurred, true, "Focused skip button must blur before hiding splash");
assert.equal(demo.bodyEl.getAttribute("data-splash"), "zooming");
assert.equal(demo.byId.get("splash-screen").className, "splash-screen is-zooming");
assert.equal(demo.byId.get("app-stage").className, "app-stage is-zoom-in");

// Unrelated or child-bubbled animationend must not prematurely finish splash
await demo.byId.get("splash-screen").trigger("animationend", { animationName: "splashLogoIn" });
await demo.byId.get("splash-screen").trigger("animationend", { target: demo.byId.get("splash-core"), animationName: "splashBackdropOut" });
assert.equal(demo.api.state.splashPhase, "zooming");

// Double-click during zoom must be idempotent
await demo.byId.get("splash-skip-btn").trigger("click");
assert.equal(demo.api.state.splashPhase, "zooming");

await new Promise((r) => origSetTimeout(r, 380));
assert.equal(demo.api.state.splashPhase, "done");
assert.equal(demo.byId.get("splash-screen").hasAttribute("hidden"), true);
assert.equal(demo.byId.get("splash-screen").getAttribute("aria-hidden"), "true");
assert.equal(demo.byId.get("app-stage").className, "app-stage");
assert.equal(demo.byId.get("app-stage").hasAttribute("inert"), false);
assert.equal(demo.byId.get("app-stage").hasAttribute("aria-hidden"), false);
assert.equal(demo.byId.get("bottom-nav").hasAttribute("inert"), false);
assert.equal(demo.bodyEl.hasAttribute("data-splash"), false);
assert.equal(demo.fireDocKey("Tab"), false, "Tab must not be intercepted after splash finishes");

// 2. Prod edition branding + Escape key immediate dismiss (blurs focused skip button first)
const prod = bootSplash("prod", false);
assert.equal(prod.api.state.splashPhase, "intro");
assert.equal(prod.byId.get("splash-edition").textContent, "Sistem Pemantauan & Kendali Sawah");
assert.equal(prod.byId.get("splash-edition").className, "splash-edition is-prod");
assert.ok(prod.byId.get("splash-note").textContent.includes("panel kontrol"));
assert.equal(prod.byId.get("page-footer").textContent, "Power Grid Sawah");
prod.byId.get("splash-skip-btn").focus();
prod.fireDocKey("Enter");
assert.equal(prod.api.state.splashPhase, "intro", "Non-Escape key must not dismiss splash");
prod.fireDocKey("Escape");
assert.equal(prod.api.state.splashPhase, "done");
assert.equal(prod.byId.get("splash-skip-btn").blurred, true, "Escape dismiss must blur focused button before aria-hidden");
assert.equal(prod.byId.get("splash-screen").hasAttribute("hidden"), true);
assert.equal(prod.byId.get("app-stage").className, "app-stage");
assert.equal(prod.byId.get("app-stage").hasAttribute("inert"), false);
prod.api.finishSplash(); // idempotent repeat call
assert.equal(prod.api.state.splashPhase, "done");

// 3. animationend completion finishes zoom immediately on splashBackdropOut
const animEnd = bootSplash("demo", false);
await animEnd.byId.get("splash-skip-btn").trigger("click");
assert.equal(animEnd.api.state.splashPhase, "zooming");
await animEnd.byId.get("splash-screen").trigger("animationend", { animationName: "splashBackdropOut" });
assert.equal(animEnd.api.state.splashPhase, "done");
assert.equal(animEnd.byId.get("splash-screen").hasAttribute("hidden"), true);

// 4. requestAnimationFrame paint-sync & cancellation on early dismiss
const rafCase = bootSplash("demo", false, { withRaf: true });
assert.equal(rafCase.api.state.splashPhase, "intro");
rafCase.fireDocKey("Escape");
assert.equal(rafCase.api.state.splashPhase, "done");
assert.equal(rafCase.getCancelledRafs(), 1, "Pending rAF must be cancelled on early dismiss");

// 5. Legacy WebView without window.matchMedia or with null/throwing matchMedia must boot cleanly
const legacy = bootSplash("demo", false, { noMatchMedia: true });
assert.equal(legacy.api.state.splashPhase, "intro");
legacy.api.finishSplash();
assert.equal(legacy.api.state.splashPhase, "done");

const nullMq = bootSplash("demo", false, { matchMediaFn: () => null });
assert.equal(nullMq.api.state.splashPhase, "intro");
nullMq.api.finishSplash();
assert.equal(nullMq.api.state.splashPhase, "done");

const throwMq = bootSplash("demo", false, { matchMediaFn: () => { throw new Error("matchMedia blocked"); } });
assert.equal(throwMq.api.state.splashPhase, "intro");
throwMq.api.finishSplash();
assert.equal(throwMq.api.state.splashPhase, "done");

// 6. Reduced motion skips animation completely on boot and leaves background interactive
const reduced = bootSplash("demo", true);
assert.equal(reduced.api.state.splashPhase, "done");
assert.equal(reduced.byId.get("splash-screen").hasAttribute("hidden"), true);
assert.equal(reduced.byId.get("app-stage").className, "app-stage");
assert.equal(reduced.byId.get("app-stage").hasAttribute("inert"), false);
assert.equal(reduced.bodyEl.hasAttribute("data-splash"), false);

// 7. Automatic timer sequence: intro -> zooming -> done without interaction
const autoRun = bootSplash("demo", false);
assert.equal(autoRun.api.state.splashPhase, "intro");
await new Promise((r) => origSetTimeout(r, 950));
assert.equal(autoRun.api.state.splashPhase, "zooming");
assert.equal(autoRun.byId.get("app-stage").className, "app-stage is-zoom-in");
await new Promise((r) => origSetTimeout(r, 380));
assert.equal(autoRun.api.state.splashPhase, "done");
assert.equal(autoRun.byId.get("splash-screen").hasAttribute("hidden"), true);
assert.equal(autoRun.byId.get("app-stage").className, "app-stage");

console.log("SPLASH_RUNTIME_OK");
"""
        res = subprocess.run(
            ["node", "--input-type=module", "-e", node_script],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(res.returncode, 0, f"Splash Node runtime test failed:\nSTDOUT:{res.stdout}\nSTDERR:{res.stderr}")
        self.assertIn("SPLASH_RUNTIME_OK", res.stdout)


if __name__ == "__main__":
    unittest.main()
