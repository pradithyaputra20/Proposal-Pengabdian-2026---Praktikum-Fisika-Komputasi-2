"""Automated UI, Accessibility, AntiSlopUI Contract & JS Module Execution Tests."""

from __future__ import annotations

import pathlib
import re
import subprocess
import tempfile
import threading
import unittest
import urllib.request

from backend.app.server import GridHTTPServer
from backend.app.service import GridControllerService

ROOT_DIR = pathlib.Path(__file__).resolve().parents[2]
FRONTEND_DIR = ROOT_DIR / "frontend"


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


class TestFrontendArchitectureAndAntiSlopGates(unittest.TestCase):
    def setUp(self) -> None:
        self.raw_html = (FRONTEND_DIR / "index.html").read_text(encoding="utf-8")
        self.clean_html = re.sub(r"<!--.*?-->", "", self.raw_html, flags=re.S)
        self.css = (FRONTEND_DIR / "styles.css").read_text(encoding="utf-8")
        self.clean_css = re.sub(r"/\*.*?\*/", "", self.css, flags=re.S)
        self.app_js = (FRONTEND_DIR / "app.js").read_text(encoding="utf-8")

    def test_semantic_landmarks_and_light_default_theme(self) -> None:
        self.assertRegex(self.clean_html, r'<html[^>]*\blang="id"')
        self.assertRegex(self.clean_html, r'<html[^>]*\bdata-theme="light"')
        for landmark in ("header", "nav", "main", "footer"):
            matches = re.findall(rf"<{landmark}\b", self.clean_html)
            self.assertEqual(len(matches), 1, f"Expected exactly 1 <{landmark}>, found {len(matches)}")

    def test_native_dialogs_and_aria_combobox(self) -> None:
        dialogs = re.findall(r"<dialog\b[^>]*>", self.clean_html)
        self.assertEqual(len(dialogs), 5)
        for dlg in dialogs:
            self.assertIn('aria-labelledby="', dlg)

        self.assertIn('role="combobox"', self.clean_html)
        self.assertIn('aria-controls="cmd-listbox"', self.clean_html)
        self.assertIn('aria-expanded="false"', self.clean_html)
        self.assertRegex(self.clean_html, r'<ul[^>]*\bid="cmd-listbox"[^>]*\brole="listbox"')

        # Drawer dialogs must override browser UA max-width & inset for flush edge docking
        drawer_block = re.search(r"\.drawer-dialog\s*\{([^}]+)\}", self.clean_css)
        self.assertIsNotNone(drawer_block)
        self.assertIn("inset: 0", drawer_block.group(1))
        self.assertIn("max-width: none", drawer_block.group(1))

    def test_all_inputs_labeled_and_buttons_accessible(self) -> None:
        all_inputs = re.findall(r"<input\b[^>]*>", self.clean_html)
        input_ids = re.findall(r'<input\b[^>]*\bid="([^"]+)"', self.clean_html)
        label_fors = set(re.findall(r'<label\b[^>]*\bfor="([^"]+)"', self.clean_html))
        self.assertEqual(len(all_inputs), len(input_ids), "Every static <input> must have an id")
        for inp_id in input_ids:
            self.assertIn(inp_id, label_fors, f"Input #{inp_id} missing <label for='{inp_id}'>")

        buttons = re.findall(r"<button\b[^>]*>", self.clean_html)
        self.assertGreater(len(buttons), 20)
        for btn in buttons:
            self.assertIn('type="', btn, f"Button missing explicit type: {btn}")
            if "icon-btn" in btn or ("nav-item" in btn and "data-view=" in btn):
                self.assertIn('aria-label="', btn, f"Icon/rail button missing aria-label: {btn}")
            if "seg-btn" in btn:
                self.assertIn('aria-pressed="', btn, f"Segmented button missing aria-pressed: {btn}")

    def test_modular_type_scale_and_three_weights_max(self) -> None:
        root_match = re.search(r":root\s*\{([^}]+)\}", self.clean_css)
        self.assertIsNotNone(root_match)
        root_vars = _parse_css_vars(root_match.group(1))
        fs_tokens = {k: v for k, v in root_vars.items() if k.startswith("--fs-")}
        self.assertLessEqual(len(fs_tokens), 6, f"Type scale exceeds 6 modular steps: {fs_tokens}")
        self.assertGreaterEqual(len(fs_tokens), 4)

        raw_font_sizes = re.findall(r"font-size\s*:\s*([^;]+);", self.clean_css)
        self.assertGreater(len(raw_font_sizes), 20)
        for val in raw_font_sizes:
            self.assertRegex(
                val.strip(),
                r"^var\(--fs-[a-z0-9-]+\)$",
                f"Non-tokenized arbitrary font-size '{val}' violates modular scale gate T4",
            )

        weights = set(re.findall(r"font-weight\s*:\s*([^;]+);", self.clean_css))
        self.assertTrue(weights.issubset({"400", "500", "600"}), f"Unexpected font weights: {weights}")
        self.assertRegex(self.clean_css, r"strong,\s*b\s*\{\s*font-weight:\s*600;")

    def test_every_js_dom_id_exists_in_html(self) -> None:
        html_ids = set(re.findall(r'\bid="([^"]+)"', self.clean_html))
        js_ids = set(re.findall(r'\$\("([^"]+)"\)', self.app_js))
        self.assertGreater(len(js_ids), 45)
        missing = sorted(js_ids - html_ids)
        self.assertEqual(missing, [], f"IDs referenced in app.js missing from index.html: {missing}")

    def test_zero_slop_and_security_hard_gates(self) -> None:
        emoji_re = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
        banned_tokens = (
            "innerhtml",
            "dangerouslysetinnerhtml",
            "v-html",
            "transition: all",
            "transition-all",
            "#6366f1",
            "#8b5cf6",
            "#a855f7",
            "#4f46e5",
            "#7c3aed",
            "indigo",
            "violet",
            "purple",
        )
        for path in sorted(FRONTEND_DIR.glob("*")):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            low = text.lower()
            for tok in banned_tokens:
                self.assertNotIn(tok, low, f"Banned pattern '{tok}' found in {path.name}")
            self.assertIsNone(emoji_re.search(text), f"Banned emoji icon found in {path.name}")
            self.assertIsNone(re.search(r"hover[^\n{]*scale\(", low), f"Hover scaling found in {path.name}")

        # Mandatory reduced-motion & responsive breakpoints
        self.assertIn("prefers-reduced-motion: reduce", self.css)
        self.assertIn("prefers-reduced-motion: no-preference", self.css)
        self.assertIn("tabular-nums", self.css)
        self.assertIn("max-width: 767px", self.css)
        self.assertIn("max-width: 1023px", self.css)

    def test_wcag_aa_contrast_ratios_light_and_dark(self) -> None:
        root_vars = _parse_css_vars(re.search(r":root\s*\{([^}]+)\}", self.clean_css).group(1))
        dark_vars = _parse_css_vars(re.search(r'html\[data-theme="dark"\]\s*\{([^}]+)\}', self.clean_css).group(1))

        verified_pairs = [
            # Light theme surfaces, text, badges & CTA buttons
            (root_vars["--text-primary"], root_vars["--surface-page"], 4.5),
            (root_vars["--text-body"], root_vars["--surface-card"], 4.5),
            (root_vars["--text-muted"], root_vars["--surface-card"], 4.5),
            (root_vars["--text-muted"], root_vars["--surface-sidebar"], 4.5),
            (root_vars["--text-on-accent"], root_vars["--accent-default"], 4.5),
            (root_vars["--text-on-warn"], root_vars["--warn-solid"], 4.5),
            (root_vars["--text-on-danger"], root_vars["--danger-solid"], 4.5),
            (root_vars["--ok-text"], root_vars["--ok-bg"], 4.5),
            (root_vars["--warn-text"], root_vars["--warn-bg"], 4.5),
            (root_vars["--danger-text"], root_vars["--danger-bg"], 4.5),
            (root_vars["--chart-pv"], root_vars["--surface-inset"], 4.5),
            (root_vars["--chart-load"], root_vars["--surface-inset"], 4.5),
            (root_vars["--chart-soc"], root_vars["--surface-inset"], 4.5),
            # Dark theme surfaces, text & CTA buttons (including .btn-warning & .btn-danger!)
            (dark_vars["--text-primary"], dark_vars["--surface-page"], 4.5),
            (dark_vars["--text-body"], dark_vars["--surface-card"], 4.5),
            (dark_vars["--text-muted"], dark_vars["--surface-card"], 4.5),
            (dark_vars["--text-muted"], dark_vars["--surface-inset"], 4.5),
            (dark_vars["--text-on-accent"], dark_vars["--accent-default"], 4.5),
            (dark_vars["--text-on-warn"], dark_vars["--warn-solid"], 4.5),
            (dark_vars["--text-on-danger"], dark_vars["--danger-solid"], 4.5),
            (dark_vars["--chart-pv"], dark_vars["--surface-inset"], 4.5),
            (dark_vars["--chart-load"], dark_vars["--surface-inset"], 4.5),
            (dark_vars["--chart-soc"], dark_vars["--surface-inset"], 4.5),
        ]
        for fg, bg, threshold in verified_pairs:
            ratio = _contrast_ratio(fg, bg)
            self.assertGreaterEqual(ratio, threshold, f"Contrast {fg} on {bg} = {ratio:.2f} < {threshold}")


class TestFrontendRuntimeModulesAndHTTP(unittest.TestCase):
    def test_static_modules_served_over_http(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            svc = GridControllerService(db_path=str(pathlib.Path(tmp) / "ui.db"))
            srv = GridHTTPServer(("127.0.0.1", 0), service=svc, frontend_dir=FRONTEND_DIR)
            port = srv.server_address[1]
            thread = threading.Thread(target=srv.serve_forever, daemon=True)
            thread.start()
            try:
                for asset in ("/", "/styles.css", "/dom.js", "/sld.js", "/charts.js", "/app.js"):
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}{asset}", timeout=3) as resp:
                        self.assertEqual(resp.status, 200, f"Failed serving {asset}")
                        body = resp.read().decode("utf-8")
                        self.assertGreater(len(body), 100)
            finally:
                srv.shutdown()
                srv.server_close()
                svc.close()

    def test_es_modules_execute_edge_cases_and_neutralize_xss_in_node(self) -> None:
        node_script = r"""
import assert from "node:assert/strict";

// Minimal standards-aligned DOM shim for testing dom.js, sld.js, and charts.js
class MockElement {
  constructor(tag, ns = null) {
    this.tagName = tag.toUpperCase();
    this.namespaceURI = ns;
    this.attributes = new Map();
    this.dataset = {};
    this.children = [];
    this.parentNode = null;
    this._text = "";
    this.className = "";
    this.listeners = new Map();
    this.style = {
      props: new Map(),
      setProperty(k, v) { this.props.set(k, String(v)); },
    };
    this.classList = {
      toggle: (cls, force) => {
        const set = new Set(this.className.split(/\s+/).filter(Boolean));
        const add = force !== undefined ? Boolean(force) : !set.has(cls);
        if (add) set.add(cls); else set.delete(cls);
        this.className = [...set].join(" ");
        return add;
      },
      add: (cls) => { this.classList.toggle(cls, true); },
      remove: (cls) => { this.classList.toggle(cls, false); },
    };
  }
  set textContent(v) {
    this._text = String(v);
    this.children = [];
  }
  get textContent() {
    if (this.children.length === 0) return this._text;
    return this._text + this.children.map((c) => c.textContent ?? c.data ?? "").join("");
  }
  setAttribute(k, v) {
    if (k === "class") this.className = String(v);
    this.attributes.set(k, String(v));
  }
  getAttribute(k) { return this.attributes.get(k) ?? null; }
  removeAttribute(k) { this.attributes.delete(k); }
  appendChild(child) {
    if (child && typeof child === "object") child.parentNode = this;
    this.children.push(child);
    return child;
  }
  replaceChildren(...nodes) {
    this.children = [];
    this._text = "";
    for (const n of nodes) if (n != null) this.appendChild(n);
  }
  addEventListener(ev, fn) {
    if (!this.listeners.has(ev)) this.listeners.set(ev, []);
    this.listeners.get(ev).push(fn);
  }
  dispatch(ev, payload = {}) {
    for (const fn of this.listeners.get(ev) || []) fn(payload);
  }
  getBoundingClientRect() { return { left: 0, top: 0, width: 640, height: 216 }; }
}

globalThis.window = {
  matchMedia: () => ({ matches: true }), // Verify reduced-motion static path
};
globalThis.document = {
  createElement: (tag) => new MockElement(tag),
  createElementNS: (ns, tag) => new MockElement(tag, ns),
  createTextNode: (txt) => ({ nodeType: 3, data: String(txt), textContent: String(txt) }),
};

const { el, setMetricText } = await import("./frontend/dom.js");
const { renderTrendChart, renderSparkline } = await import("./frontend/charts.js");
const { renderSingleLineDiagram, renderNodeInspector, renderTriangleVisualizer } = await import("./frontend/sld.js");

// 1. XSS Neutrality Test: raw HTML tags in text must never create child elements
const xssPayload = '<img src=x onerror="alert(1)"><script>boom()</script>';
const safeBox = el("div", { text: xssPayload });
assert.equal(safeBox.children.length, 0);
assert.equal(safeBox.textContent, xssPayload);

// 2. Chart edge cases: empty array, single sample (visible horizontal segment!), multi-sample + keyboard scrub
const chartHost = el("div");
renderTrendChart(chartHost, []);
assert.ok(chartHost.textContent.includes("Menunggu aliran sampel"));

renderTrendChart(chartHost, [{ ts: 1700000000, pv_w: 800, ac_load_w: 200, battery_soc_pct: 50 }], "all");
const svg1 = chartHost._chartRefs.svgRoot;
const d1 = chartHost._chartRefs.pvPath.getAttribute("d");
assert.ok(svg1 && !d1.includes("NaN") && d1.includes("L"), "Single-sample chart must render visible L segment");

const multiSamples = [
  { ts: 1700000001, pv_w: 1350, ac_load_w: 420, battery_soc_pct: 76 },
  { ts: 1700000002, pv_w: 1410, ac_load_w: 2200, battery_soc_pct: 75.8 },
  { ts: 1700000003, pv_w: 980, ac_load_w: 0, battery_soc_pct: 75.9 },
];
renderTrendChart(chartHost, multiSamples, "power");
assert.equal(chartHost._chartRefs.socPath.getAttribute("visibility"), "hidden");
assert.equal(chartHost._chartRefs.pvPath.getAttribute("visibility"), "visible");

svg1.dispatch("keydown", { key: "ArrowLeft", preventDefault() {} });
assert.equal(chartHost._chartRefs.crossLine.getAttribute("visibility"), "visible");
svg1.dispatch("keydown", { key: "Escape", preventDefault() {} });
assert.equal(chartHost._chartRefs.crossLine.getAttribute("visibility"), "hidden");

// Sparkline boundary checks
const sparkHost = el("div");
renderSparkline(sparkHost, [500]);
assert.equal(sparkHost.children.length, 0);
renderSparkline(sparkHost, [500, 900, 1200], 1500);
assert.equal(sparkHost.children.length, 1);

// 3. Single Line Diagram (dynamic layout measurement + persistent DOM) & Progressive Inspector
const sampleSnap = {
  tick: 4,
  timestamp: 1700000010,
  pv: { irradiance_wm2: 840, cell_temp_c: 41, v_mp_string_v: 125.2, v_oc_string_v: 151.0, v_oc_cold_v: 170.6, cold_design_temp_c: 10, voc_margin_to_250v: 79.4, i_mp_a: 11.1, p_pv_w: 1390, estimated_daily_kwh: 5.87 },
  mppt: { state: "BULK", efficiency: 0.95, charge_current_a: 25.8, charge_power_w: 1355, max_input_v: 250, max_output_a: 40, voc_warning: false },
  battery: { voltage_v: 52.5, current_a: 16.2, soc_pct: 77.4, usable_kwh_remaining: 2.94, temp_c: 31.2, bms_alarm: false, bms_alarm_reason: null, series_verified_by_vendor: false },
  inverter: { ac_load_w: 420, dc_input_current_a: 8.9, efficiency: 0.9, overload_trip: false, low_voltage_cutoff: false, estimated_runtime_h: null, cable_voltage_drop_v: 0.029, cable_voltage_drop_pct: 0.06 },
  environment: { ambient_temp_c: 29.5, air_humidity_pct: 68, soil_moisture_pct: 62, enclosure_temp_c: 33.1 },
  safety: { booted_safe_off: true, mode: "MANUAL", estop_latched: false, estop_reason: null, active_interlocks: [], watchdog_ok: true },
  schedule: { start_hour: 17, end_hour: 6, current_hour: 12, window_active: false },
  ultrasonic: {
    active_poles: 1,
    total_power_w: 12.0,
    triangle_side_m: 10,
    triangle_area_m2: 43.3,
    experimental_notice: "Notice",
    poles: [
      { pole_id: "POLE_1", modbus_addr: 1, link_status: "ONLINE", actuator_on: true, freq_khz: 38, duty_pct: 50, driver_temp_c: 34, power_draw_w: 12, tx_frames: 10, crc_errors: 0 },
      { pole_id: "POLE_2", modbus_addr: 2, link_status: "TIMEOUT", actuator_on: false, freq_khz: 32, duty_pct: 50, driver_temp_c: 31, power_draw_w: 0, tx_frames: 8, crc_errors: 3 },
      { pole_id: "POLE_3", modbus_addr: 3, link_status: "ONLINE", actuator_on: false, freq_khz: 32, duty_pct: 50, driver_temp_c: 31, power_draw_w: 0, tx_frames: 10, crc_errors: 0 },
    ],
  },
};

const sldHost = el("div");
let picked = null;
renderSingleLineDiagram(sldHost, sampleSnap, "pv", (id) => { picked = id; });
const pvBtnBefore = sldHost._sldRefs.nodes.pv.btn;

// Simulate real layout box coordinates and verify dynamic busbar alignment
sldHost._sldRefs.root.clientWidth = 720;
sldHost._sldRefs.root.clientHeight = 240;
sldHost._sldRefs.nodeGrid.offsetLeft = 4;
sldHost._sldRefs.nodeGrid.offsetTop = 8;
const mockBoxes = {
  pv: [0, 0, 160, 88],
  isolator: [180, 0, 160, 88],
  mppt: [360, 0, 160, 88],
  battery: [540, 0, 160, 88],
  rs485: [0, 120, 340, 88],
  esp32: [360, 120, 160, 88],
  inverter: [540, 120, 160, 88],
};
for (const [id, [l, t, w, h]] of Object.entries(mockBoxes)) {
  Object.assign(sldHost._sldRefs.nodes[id].btn, { offsetLeft: l, offsetTop: t, offsetWidth: w, offsetHeight: h });
}

sampleSnap.pv.p_pv_w = 1405;
renderSingleLineDiagram(sldHost, sampleSnap, "pv", null);
assert.equal(sldHost._sldRefs.nodes.pv.btn, pvBtnBefore);
assert.equal(sldHost._sldRefs.nodes.pv.metric.textContent, "1405 W");
assert.equal(sldHost._sldRefs.busLayer.getAttribute("viewBox"), "0 0 720 240");
assert.equal(sldHost._sldRefs.buses.pvIso.flow.getAttribute("d"), "M 164.0 52.0 L 184.0 52.0");

// Clicking Inverter button triggers selection callback even after subsequent null-callback tick
sldHost._sldRefs.nodes.inverter.btn.dispatch("click");
assert.equal(picked, "inverter");

// Node Inspector supports collapsed null prompt + all 7 hardware nodes + in-place updates
const inspHost = el("div");
renderNodeInspector(inspHost, sampleSnap, null, () => {});
assert.equal(inspHost.children[0].className, "inspector-prompt");

for (const nid of ["pv", "isolator", "mppt", "battery", "inverter", "esp32", "rs485"]) {
  renderNodeInspector(inspHost, sampleSnap, nid, () => {});
  assert.ok(inspHost.textContent.length > 30);
}
const boxBefore = inspHost.children[0];
renderNodeInspector(inspHost, sampleSnap, "rs485", () => {});
assert.equal(inspHost.children[0], boxBefore, "Inspector must update in place on 1 Hz ticks");

// Triangle Visualizer active wave + timeout states
const triHost = el("div");
renderTriangleVisualizer(triHost, sampleSnap.ultrasonic);
assert.ok(triHost._triRefs.poles[0].waveInner.getAttribute("class").includes("is-emitting"));
assert.ok(triHost._triRefs.poles[1].group.getAttribute("class").includes("is-timeout"));

// Metric text helper under reduced motion
const mNode = el("span");
setMetricText(mNode, 1234.6, (v) => `${Math.round(v)} W`);
assert.equal(mNode.textContent, "1235 W");

console.log("NODE_MODULE_TESTS_OK");
"""
        res = subprocess.run(
            ["node", "--input-type=module", "-e", node_script],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(res.returncode, 0, f"Node module test failed:\nSTDOUT:{res.stdout}\nSTDERR:{res.stderr}")
        self.assertIn("NODE_MODULE_TESTS_OK", res.stdout)

    def test_app_js_full_end_to_end_against_live_http_server(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            svc = GridControllerService(db_path=str(pathlib.Path(tmp) / "e2e.db"))
            for _ in range(5):
                svc.step_simulation(dt_seconds=1.0, record_sample=True)
            srv = GridHTTPServer(("127.0.0.1", 0), service=svc, frontend_dir=FRONTEND_DIR)
            port = srv.server_address[1]
            thread = threading.Thread(target=srv.serve_forever, daemon=True)
            thread.start()
            try:
                e2e_node = rf"""
import assert from "node:assert/strict";
import fs from "node:fs";

const BASE = "http://127.0.0.1:{port}";
const origFetch = globalThis.fetch;
globalThis.fetch = (url, opts = {{}}) => {{
  const headers = {{ ...(opts.headers || {{}}), Connection: "close" }};
  return origFetch(url.startsWith("http") ? url : BASE + url, {{ ...opts, headers }});
}};

class Elem {{
  constructor(tag, attrs = {{}}) {{
    this.tagName = tag.toUpperCase();
    this.id = attrs.id || "";
    this.className = attrs.class || "";
    this.value = attrs.value ?? "";
    this.checked = "checked" in attrs;
    this.open = false;
    this.dataset = {{}};
    this.attributes = new Map(Object.entries(attrs));
    for (const [k, v] of Object.entries(attrs)) {{
      if (k.startsWith("data-")) {{
        const camel = k.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
        this.dataset[camel] = v;
      }}
    }}
    this.children = [];
    this.parentNode = null;
    this._text = "";
    this.listeners = new Map();
    this.style = {{ setProperty() {{}} }};
    this.classList = {{
      contains: (c) => this.className.split(/\s+/).filter(Boolean).includes(c),
      toggle: (c, f) => {{
        const s = new Set(this.className.split(/\s+/).filter(Boolean));
        const add = f !== undefined ? Boolean(f) : !s.has(c);
        if (add) s.add(c); else s.delete(c);
        this.className = [...s].join(" ");
        return add;
      }},
      add: (c) => {{ this.classList.toggle(c, true); }},
      remove: (c) => {{ this.classList.toggle(c, false); }},
    }};
  }}
  set textContent(v) {{ this._text = String(v); this.children = []; }}
  get textContent() {{
    return this._text + this.children.map((c) => c.textContent ?? "").join("");
  }}
  setAttribute(k, v) {{
    if (k === "class") this.className = String(v);
    if (k === "id") this.id = String(v);
    this.attributes.set(k, String(v));
  }}
  getAttribute(k) {{ return this.attributes.get(k) ?? null; }}
  removeAttribute(k) {{ this.attributes.delete(k); }}
  appendChild(c) {{
    if (c && typeof c === "object") {{
      c.parentNode = this;
      if (c.id) byId.set(c.id, c);
      if (Array.isArray(c.children)) {{
        const walk = (n) => {{
          if (n && typeof n === "object") {{
            if (n.id) byId.set(n.id, n);
            for (const ch of n.children || []) walk(ch);
          }}
        }};
        walk(c);
      }}
    }}
    this.children.push(c);
    return c;
  }}
  removeChild(c) {{
    this.children = this.children.filter((x) => x !== c);
  }}
  replaceChildren(...nodes) {{
    this.children = [];
    this._text = "";
    for (const n of nodes) {{
      if (n != null) {{
        this.appendChild(typeof n === "string" ? document.createTextNode(n) : n);
      }}
    }}
  }}
  addEventListener(ev, fn) {{
    if (!this.listeners.has(ev)) this.listeners.set(ev, []);
    this.listeners.get(ev).push(fn);
  }}
  async trigger(ev, extra = {{}}) {{
    const e = {{ target: this, preventDefault() {{}}, ...extra }};
    for (const fn of this.listeners.get(ev) || []) await fn(e);
  }}
  showModal() {{ this.open = true; }}
  close() {{ this.open = false; }}
  focus() {{ document.activeElement = this; }}
  scrollIntoView() {{}}
  getBoundingClientRect() {{ return {{ left: 0, top: 0, width: 640, height: 216 }}; }}
  findAll(pred, acc = []) {{
    if (pred(this)) acc.push(this);
    for (const c of this.children) {{
      if (c && typeof c.findAll === "function") c.findAll(pred, acc);
    }}
    return acc;
  }}
}}

const byId = new Map();
const allElems = [];
const html = fs.readFileSync("./frontend/index.html", "utf8").replace(/<!--[\s\S]*?-->/g, "");
const tagRe = /<(section|article|aside|header|nav|main|footer|dialog|form|button|input|details|summary|div|span|strong|p|h1|h2|h3|ol|ul|li|table|tbody)\b([^>]*)>/gi;
let m;
while ((m = tagRe.exec(html)) !== null) {{
  const attrs = {{}};
  const attrRe = /([a-zA-Z0-9_-]+)(?:="([^"]*)")?/g;
  let am;
  while ((am = attrRe.exec(m[2])) !== null) attrs[am[1]] = am[2] ?? "";
  const node = new Elem(m[1], attrs);
  allElems.push(node);
  if (node.id) byId.set(node.id, node);
}}

const docElem = new Elem("html", {{ lang: "id", "data-theme": "light" }});
const bodyElem = new Elem("body", {{}});
const docListeners = new Map();

function matchSelector(el, sel) {{
  if (sel === ".sidebar-nav .nav-item") return el.classList.contains("nav-item") && el.attributes.has("data-view");
  if (sel === "[data-mobile-view]") return el.attributes.has("data-mobile-view");
  if (sel === "[data-jump-view]") return el.attributes.has("data-jump-view");
  if (sel === "#mode-segmented .seg-btn") return el.classList.contains("seg-btn") && el.attributes.has("data-mode");
  if (sel === "#chart-filter-group .seg-btn") return el.classList.contains("seg-btn") && el.attributes.has("data-chart-filter");
  if (sel === "#event-filter-group .seg-btn") return el.classList.contains("seg-btn") && el.attributes.has("data-ev-sev");
  if (sel === "[data-eng-tab]") return el.attributes.has("data-eng-tab");
  if (sel === ".eng-subpanel") return el.classList.contains("eng-subpanel");
  if (sel === ".workspace-view") return el.classList.contains("workspace-view");
  if (sel === ".preset-btn") return el.classList.contains("preset-btn");
  return false;
}}

globalThis.window = {{ matchMedia: () => ({{ matches: true }}) }};
globalThis.localStorage = {{
  _s: new Map(),
  getItem(k) {{ return this._s.get(k) ?? null; }},
  setItem(k, v) {{ this._s.set(k, String(v)); }},
}};
const origSetInterval = globalThis.setInterval;
globalThis.setInterval = (fn, ms) => origSetInterval(fn, ms).unref();
const origSetTimeout = globalThis.setTimeout;
globalThis.setTimeout = (fn, ms, ...args) => origSetTimeout(fn, ms, ...args).unref();
globalThis.document = {{
  documentElement: docElem,
  body: bodyElem,
  activeElement: null,
  getElementById: (id) => byId.get(id) || null,
  createElement: (t) => new Elem(t),
  createElementNS: (_, t) => new Elem(t),
  createTextNode: (txt) => ({{ textContent: String(txt) }}),
  querySelectorAll: (sel) => allElems.filter((e) => matchSelector(e, sel)),
  addEventListener: (ev, fn) => {{
    if (!docListeners.has(ev)) docListeners.set(ev, []);
    docListeners.get(ev).push(fn);
  }},
}};

await import("./frontend/app.js");
await new Promise((r) => globalThis.fetch(BASE + "/api/health").then(() => r()));
await new Promise((r) => globalThis.fetch(BASE + "/api/health").then(() => r()));

// 1. Verify KPIs populated & SLD inspector starts collapsed cleanly (no duplicate PV metrics)
assert.ok(byId.get("kpi-pv-w").textContent.endsWith("W"), "PV KPI should render Watts");
assert.ok(byId.get("kpi-bat-soc").textContent.endsWith("%"), "SOC KPI should render %");
assert.equal(byId.get("sld-inspector").children[0].className, "inspector-prompt", "SLD inspector starts collapsed");
assert.equal(byId.get("rab-tbody").children.length, 12, "12 RAB items rendered");
assert.equal(byId.get("fmea-tbody").children.length, 7, "7 FMEA rows rendered");

// Verify history deduplication (6 initial DB samples -> still 6, not 7 after renderSnapshot(cur))
assert.ok(byId.get("trend-chart-container").textContent.includes("(6 sampel)"), "Initial history must not duplicate tail timestamp");

// 2. Regression: PUMP_OVERLOAD syncs sim-ac-load to 2450W, shows warning hint, and auto-opens Inverter inspector
const overloadBtn = allElems.find((e) => e.dataset.preset === "PUMP_OVERLOAD");
await overloadBtn.trigger("click");
assert.equal(byId.get("sim-ac-load").value, "2450");
assert.equal(byId.get("val-ac-load").textContent, "2450");
assert.equal(byId.get("sim-threshold-hint").classList.contains("hidden"), false);
assert.ok(byId.get("sld-inspector").textContent.includes("Inverter Pure Sine Wave"));

// 3. Regression: BATTERY_OVERTEMP reports true DC Deficit + BMS cutoff (never false 'Surplus')
const overtempBtn = allElems.find((e) => e.dataset.preset === "BATTERY_OVERTEMP");
await overtempBtn.trigger("click");
assert.ok(byId.get("balance-net-text").textContent.includes("Defisit"), "BMS cutoff must show Deficit, not Surplus");
assert.ok(byId.get("balance-net-text").textContent.includes("Diputus BMS"));

// Reset back to SUNNY_NOON baseline
const sunnyBtn = allElems.find((e) => e.dataset.preset === "SUNNY_NOON");
await sunnyBtn.trigger("click");
assert.equal(byId.get("sim-ac-load").value, "380");

// 4. Regression: Live per-pole parameter tuning while pole is ON
const manualSeg = allElems.find((e) => e.dataset.mode === "MANUAL");
await manualSeg.trigger("click");
const pole1Card = byId.get("pole-cards-container").children[0];
const poleButtons = pole1Card.findAll((n) => n.tagName === "BUTTON");
const togglePole1Btn = poleButtons[0];
const saveParamPole1Btn = poleButtons[1];
await togglePole1Btn.trigger("click"); // Turn POLE_1 ON at default 32 kHz
assert.ok(pole1Card.textContent.includes("ON ·"));

const freq1Inp = byId.get("pole-freq-POLE_1");
freq1Inp.value = "44";
await freq1Inp.trigger("input");
await saveParamPole1Btn.trigger("click"); // Apply 44 kHz live without turning POLE_1 OFF
assert.ok(pole1Card.textContent.includes("44kHz"), "POLE_1 must update to 44kHz while remaining ON");

// 5. Regression: RAB in-flight sibling edit & Commissioning checkbox persistent DOM focus safety
const rabInputs = byId.get("rab-tbody").findAll((n) => n.tagName === "INPUT");
assert.equal(rabInputs.length, 12);
const rabInp1 = rabInputs[0];
const rabInp2 = rabInputs[1];
rabInp1.value = "5400000";
await rabInp1.trigger("input");
// User tabs to rabInp2 and starts typing while rabInp1 change PATCH runs
rabInp2.focus();
rabInp2.value = "1850000";
await rabInp2.trigger("input");
await rabInp1.trigger("change");
const rabInputsAfter = byId.get("rab-tbody").findAll((n) => n.tagName === "INPUT");
assert.equal(rabInputsAfter[1], rabInp2, "RAB DOM inputs must persist across PATCH updates");
assert.equal(document.activeElement, rabInp2, "Keyboard focus on sibling RAB input must not drop");
assert.equal(rabInp2.value, "1850000", "In-flight typing in sibling RAB input must not be overwritten");

const commChk1 = byId.get("comm-chk-1");
commChk1.focus();
commChk1.checked = true;
await commChk1.trigger("change");
assert.equal(byId.get("comm-chk-1"), commChk1, "Commissioning checkbox DOM node must persist");
assert.equal(document.activeElement, commChk1, "Focus must stay on toggled checkbox");

// 6. Schedule form boundary validation
byId.get("sched-start").value = "29";
await byId.get("schedule-form").trigger("submit");
assert.equal(byId.get("sched-start").getAttribute("aria-invalid"), "true");
assert.equal(byId.get("schedule-form-error").classList.contains("hidden"), false);

byId.get("sched-start").value = "18";
await byId.get("schedule-form").trigger("submit");
assert.equal(byId.get("schedule-form-error").classList.contains("hidden"), true);

// 7. Field trial validation reset on modal reopen + XSS neutrality + exact zero-delta formatting
await byId.get("open-trial-modal-btn").trigger("click");
byId.get("trial-species").value = "";
await byId.get("trial-form").trigger("submit");
assert.equal(byId.get("trial-species").getAttribute("aria-invalid"), "true");
await byId.get("trial-cancel-btn").trigger("click");
await byId.get("open-trial-modal-btn").trigger("click");
assert.equal(byId.get("trial-species").getAttribute("aria-invalid"), "false", "Reopening modal must clear stale errors");
assert.equal(byId.get("trial-form-error").classList.contains("hidden"), true);

byId.get("trial-species").value = "<script>xss()</script>Wereng";
byId.get("trial-after").value = "39";
byId.get("trial-control").value = "39";
await byId.get("trial-form").trigger("submit");
assert.equal(byId.get("trial-dialog").open, false);
assert.ok(byId.get("trials-tbody").textContent.includes("<script>xss()</script>Wereng"));
assert.ok(byId.get("trials-tbody").textContent.includes("0.0%"), "Zero delta must render 0.0%, not -0%");
assert.equal(byId.get("trials-avg-diff").textContent, "0.0% hama");

// 8. E-Stop trigger & dialog reset flow
await byId.get("estop-btn").trigger("click");
assert.equal(byId.get("estop-banner").classList.contains("hidden"), false);
await byId.get("estop-reset-open").trigger("click");
assert.equal(byId.get("estop-dialog").open, true);
await byId.get("estop-confirm-btn").trigger("click");
assert.equal(byId.get("estop-dialog").open, false);
assert.equal(byId.get("estop-banner").classList.contains("hidden"), true);

// 9. Command Palette Ctrl+K (aria-expanded false -> true -> false) + ArrowDown + Enter navigation
assert.equal(byId.get("cmd-input").getAttribute("aria-expanded"), "false");
for (const fn of docListeners.get("keydown") || []) {{
  fn({{ ctrlKey: true, key: "k", preventDefault() {{}} }});
}}
assert.equal(byId.get("cmd-dialog").open, true);
assert.equal(byId.get("cmd-input").getAttribute("aria-expanded"), "true");
await byId.get("cmd-input").trigger("keydown", {{ key: "ArrowDown" }});
await byId.get("cmd-input").trigger("keydown", {{ key: "Enter" }});
assert.equal(byId.get("cmd-dialog").open, false);
assert.equal(byId.get("cmd-input").getAttribute("aria-expanded"), "false");
assert.equal(byId.get("view-ultrasonic").classList.contains("active"), true);

console.log("APP_E2E_OK");
"""
                res = subprocess.run(
                    ["node", "--input-type=module", "-e", e2e_node],
                    cwd=str(ROOT_DIR),
                    capture_output=True,
                    text=True,
                    timeout=12,
                )
                self.assertEqual(res.returncode, 0, f"App E2E failed:\nSTDOUT:{res.stdout}\nSTDERR:{res.stderr}")
                self.assertIn("APP_E2E_OK", res.stdout)
                self.assertNotIn("ConnectionResetError", res.stderr)
            finally:
                srv.shutdown()
                srv.server_close()
                svc.close()


if __name__ == "__main__":
    unittest.main()
