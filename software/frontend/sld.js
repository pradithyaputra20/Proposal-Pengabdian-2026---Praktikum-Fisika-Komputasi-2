/** Safe DOM Interactive Single Line Diagram, Node Inspector, & 3-Pole Acoustic Visualizer. */

import { el, svg, icon } from "./dom.js";

const NODE_DEFS = [
  { id: "pv", area: "pv", title: "PV Array 3S", sub: "3× 580Wp Seri", iconName: "sun" },
  { id: "isolator", area: "iso", title: "Isolator & SPD", sub: "Proteksi DC 250V", iconName: "shield" },
  { id: "mppt", area: "mppt", title: "MPPT 250/40", sub: "Pengisi Baterai", iconName: "zap" },
  { id: "battery", area: "bat", title: "LiFePO4 Bank", sub: "51.2V · 100Ah", iconName: "battery" },
  { id: "rs485", area: "rs485", title: "RS485 3-Pole", sub: "Modbus Ultrasonik", iconName: "radio" },
  { id: "esp32", area: "esp", title: "ESP32 Master", sub: "DC-DC & Fail-Safe", iconName: "cpu" },
  { id: "inverter", area: "inv", title: "Inverter 2 kW", sub: "48V DC → 230V AC", iconName: "zap" },
];

export function renderSingleLineDiagram(container, snap, selectedId = "pv", onSelect = null) {
  if (!container || !snap || !snap.pv) return;

  if (!container._sldRefs) {
    container._sldRefs = buildSldDOM(container, onSelect);
  } else if (typeof onSelect === "function") {
    container._sldRefs.onSelect = onSelect;
  }

  const refs = container._sldRefs;
  const { pv, mppt, battery: bat, inverter: inv, ultrasonic: us, safety } = snap;

  const pvActive = pv.p_pv_w > 10 && !mppt.voc_warning;
  const chargeActive = mppt.charge_power_w > 5 && !mppt.voc_warning && !bat.bms_alarm;
  const invActive = inv.ac_load_w > 0 && !inv.overload_trip && !inv.low_voltage_cutoff;
  const rs485Active = us.active_poles > 0 && !safety.estop_latched;
  const anyTimeout = (us.poles || []).some((p) => p.link_status === "TIMEOUT");

  const setBus = (pair, active, fault) => {
    const cls = ["sld-bus-flow"];
    if (fault) cls.push("is-fault");
    else if (active) cls.push("flow-active", "is-energized");
    pair.flow.setAttribute("class", cls.join(" "));
  };

  setBus(refs.buses.pvIso, pvActive, mppt.voc_warning);
  setBus(refs.buses.isoMppt, pvActive, mppt.voc_warning);
  setBus(refs.buses.mpptBat, chargeActive, bat.bms_alarm || mppt.voc_warning);
  setBus(refs.buses.batInv, invActive, inv.overload_trip || inv.low_voltage_cutoff);
  setBus(refs.buses.batEsp, !safety.estop_latched, safety.estop_latched);
  setBus(refs.buses.espRs, rs485Active, safety.estop_latched || anyTimeout);

  const nodeStates = {
    pv: {
      metric: `${pv.p_pv_w.toFixed(0)} W`,
      detail: `${pv.v_mp_string_v.toFixed(1)} V · ${pv.i_mp_a.toFixed(1)} A`,
      tone: mppt.voc_warning ? "danger" : pvActive ? "ok" : "neutral",
      statusText: mppt.voc_warning ? "VOC TINGGI" : pvActive ? "PRODUKSI" : "IDLE",
    },
    isolator: {
      metric: `Voc ${pv.v_oc_cold_v.toFixed(1)} V`,
      detail: `Margin +${pv.voc_margin_to_250v.toFixed(1)} V`,
      tone: mppt.voc_warning ? "danger" : pv.voc_margin_to_250v < 25 ? "warn" : "ok",
      statusText: mppt.voc_warning ? "LIMIT >250V" : "AMAN",
    },
    mppt: {
      metric: mppt.state,
      detail: `Ichg ${mppt.charge_current_a.toFixed(1)} A`,
      tone: mppt.voc_warning ? "danger" : chargeActive ? "ok" : "neutral",
      statusText: `${(mppt.efficiency * 100).toFixed(0)}% EFF`,
    },
    battery: {
      metric: `${bat.soc_pct.toFixed(1)}% SOC`,
      detail: `${bat.voltage_v.toFixed(2)} V · ${bat.current_a >= 0 ? "+" : ""}${bat.current_a.toFixed(1)} A`,
      tone: bat.bms_alarm ? "danger" : bat.soc_pct <= 25 ? "warn" : "ok",
      statusText: bat.bms_alarm ? "BMS ALARM" : bat.current_a >= 0 ? "CHARGING" : "DISCHARGE",
    },
    inverter: {
      metric: inv.overload_trip ? "TRIP >2kW" : `${inv.ac_load_w.toFixed(0)} W AC`,
      detail: `IDC ${inv.dc_input_current_a.toFixed(1)} A · ΔV ${inv.cable_voltage_drop_v.toFixed(2)} V`,
      tone: inv.overload_trip ? "danger" : inv.low_voltage_cutoff ? "warn" : invActive ? "ok" : "neutral",
      statusText: inv.overload_trip ? "OVERLOAD" : inv.low_voltage_cutoff ? "CUTOFF 20%" : "NORMAL",
    },
    esp32: {
      metric: safety.mode,
      detail: safety.estop_latched ? "E-STOP LATCHED" : "Watchdog 1 Hz OK",
      tone: safety.estop_latched ? "danger" : safety.active_interlocks?.length ? "warn" : "ok",
      statusText: safety.estop_latched ? "TRIPPED" : "GUARDED",
    },
    rs485: {
      metric: `${us.active_poles}/3 Aktif`,
      detail: `${us.total_power_w.toFixed(1)} W · s=${us.triangle_side_m}m`,
      tone: anyTimeout ? "danger" : rs485Active ? "ok" : "neutral",
      statusText: anyTimeout ? "TIMEOUT" : rs485Active ? "EMITTING" : "STANDBY",
    },
  };

  for (const def of NODE_DEFS) {
    const nRef = refs.nodes[def.id];
    const st = nodeStates[def.id];
    const isSelected = Boolean(selectedId) && def.id === selectedId;
    nRef.btn.classList.toggle("is-selected", isSelected);
    nRef.btn.setAttribute("aria-pressed", String(isSelected));
    nRef.btn.dataset.tone = st.tone;
    nRef.metric.textContent = st.metric;
    nRef.detail.textContent = st.detail;
    nRef.badge.textContent = st.statusText;
    nRef.badge.className = `sld-mini-badge tone-${st.tone}`;
  }

  syncSldBusGeometry(refs);

  refs.root.setAttribute(
    "aria-label",
    `Single Line Diagram: PV ${pv.p_pv_w.toFixed(0)}W, Baterai ${bat.soc_pct.toFixed(1)}%, Inverter ${inv.ac_load_w.toFixed(0)}W, Mode ${safety.mode}`
  );
}

function buildSldDOM(container, onSelect) {
  const makeBus = (d) => {
    const base = svg("path", { d, className: "sld-bus-base" });
    const flow = svg("path", { d, className: "sld-bus-flow" });
    return { base, flow };
  };

  // Initial SSR / headless fallback coordinates in 800x260 viewBox
  const buses = {
    pvIso: makeBus("M 176 62 L 224 62"),
    isoMppt: makeBus("M 376 62 L 424 62"),
    mpptBat: makeBus("M 576 62 L 624 62"),
    batInv: makeBus("M 702 108 L 702 154"),
    batEsp: makeBus("M 664 108 L 664 132 L 500 132 L 500 154"),
    espRs: makeBus("M 424 198 L 376 198"),
  };

  const busPairs = Object.values(buses);
  const busLayer = svg(
    "svg",
    {
      viewBox: "0 0 800 260",
      preserveAspectRatio: "none",
      className: "sld-bus-svg",
      "aria-hidden": "true",
    },
    busPairs.map((b) => b.base),
    busPairs.map((b) => b.flow)
  );

  const nodes = {};
  const nodeGrid = el("div", { className: "sld-node-grid" });
  const refs = { root: null, busLayer, nodeGrid, buses, nodes, onSelect };

  for (const def of NODE_DEFS) {
    const badge = el("span", { className: "sld-mini-badge tone-neutral", text: "IDLE" });
    const metric = el("div", { className: "sld-node-metric tabular", text: "--" });
    const detail = el("div", { className: "sld-node-detail tabular", text: "--" });

    const btn = el(
      "button",
      {
        type: "button",
        className: `sld-node area-${def.area}`,
        "aria-pressed": "false",
        dataset: { sldNode: def.id, tone: "neutral" },
        onClick: () => {
          if (typeof refs.onSelect === "function") refs.onSelect(def.id);
        },
      },
      el(
        "div",
        { className: "sld-node-top" },
        el("span", { className: "sld-node-title" }, icon(def.iconName, 14), def.title),
        badge
      ),
      metric,
      detail
    );

    nodes[def.id] = { btn, badge, metric, detail };
    nodeGrid.appendChild(btn);
  }

  const root = el("div", { className: "sld-stage", role: "group", "aria-label": "Single Line Diagram" }, busLayer, nodeGrid);
  refs.root = root;
  container.replaceChildren(root);

  if (typeof ResizeObserver === "function") {
    const ro = new ResizeObserver(() => syncSldBusGeometry(refs));
    ro.observe(root);
    refs.resizeObserver = ro;
  }

  return refs;
}

/** Dynamically aligns SVG busbars to exact DOM button edges across viewports & zoom levels. */
function syncSldBusGeometry(refs) {
  const w = refs.root?.clientWidth || 0;
  const h = refs.root?.clientHeight || 0;
  if (w < 480 || h < 80) return;

  const gx = refs.nodeGrid?.offsetLeft || 0;
  const gy = refs.nodeGrid?.offsetTop || 0;

  const box = (id) => {
    const b = refs.nodes[id]?.btn;
    if (!b || !b.offsetWidth || !b.offsetHeight) return null;
    const x = gx + b.offsetLeft;
    const y = gy + b.offsetTop;
    return {
      left: x,
      right: x + b.offsetWidth,
      top: y,
      bottom: y + b.offsetHeight,
      cx: x + b.offsetWidth * 0.5,
      cy: y + b.offsetHeight * 0.5,
      w: b.offsetWidth,
    };
  };

  const pv = box("pv");
  const iso = box("isolator");
  const mppt = box("mppt");
  const bat = box("battery");
  const inv = box("inverter");
  const esp = box("esp32");
  const rs = box("rs485");
  if (!pv || !iso || !mppt || !bat || !inv || !esp || !rs) return;

  refs.busLayer.setAttribute("viewBox", `0 0 ${w} ${h}`);

  const setPath = (pair, d) => {
    pair.base.setAttribute("d", d);
    pair.flow.setAttribute("d", d);
  };

  const row1Y = ((pv.cy + bat.cy) * 0.5).toFixed(1);
  const midGapY = ((Math.max(pv.bottom, iso.bottom, mppt.bottom, bat.bottom) + Math.min(rs.top, esp.top, inv.top)) * 0.5).toFixed(1);
  const invX = (bat.left + bat.w * 0.72).toFixed(1);
  const espFeedX = (bat.left + bat.w * 0.30).toFixed(1);
  const row2Y = ((esp.cy + rs.cy) * 0.5).toFixed(1);

  setPath(refs.buses.pvIso, `M ${pv.right.toFixed(1)} ${row1Y} L ${iso.left.toFixed(1)} ${row1Y}`);
  setPath(refs.buses.isoMppt, `M ${iso.right.toFixed(1)} ${row1Y} L ${mppt.left.toFixed(1)} ${row1Y}`);
  setPath(refs.buses.mpptBat, `M ${mppt.right.toFixed(1)} ${row1Y} L ${bat.left.toFixed(1)} ${row1Y}`);
  setPath(refs.buses.batInv, `M ${invX} ${bat.bottom.toFixed(1)} L ${invX} ${inv.top.toFixed(1)}`);
  setPath(
    refs.buses.batEsp,
    `M ${espFeedX} ${bat.bottom.toFixed(1)} L ${espFeedX} ${midGapY} L ${esp.cx.toFixed(1)} ${midGapY} L ${esp.cx.toFixed(1)} ${esp.top.toFixed(1)}`
  );
  setPath(refs.buses.espRs, `M ${esp.left.toFixed(1)} ${row2Y} L ${rs.right.toFixed(1)} ${row2Y}`);
}

export function renderNodeInspector(container, snap, selectedId, onNavigate, onClose = null) {
  if (!container || !snap || !snap.pv) return;

  if (!selectedId) {
    if (!container._inspRefs || container._inspRefs.nodeId !== null) {
      const prompt = el(
        "div",
        { className: "inspector-prompt" },
        icon("info", 15),
        el("span", {
          text: "Pilih salah satu dari 7 blok perangkat di atas untuk membuka parameter rekayasa detail.",
        })
      );
      container._inspRefs = { nodeId: null };
      container.replaceChildren(prompt);
    }
    return;
  }

  const { pv, mppt, battery: bat, inverter: inv, ultrasonic: us, safety, schedule } = snap;

  const specs = {
    pv: {
      title: "Array Surya PV · 3S LESSO 580Wp",
      ref: "Section 4.1 · Konfigurasi 3 Modul Seri",
      action: { label: "Uji Parameter Surya", view: "simulator" },
      items: [
        ["Daya Output String", `${pv.p_pv_w.toFixed(1)} W`],
        ["Iradiasi Saat Ini", `${pv.irradiance_wm2.toFixed(0)} W/m²`],
        ["Tegangan Kerja (Vmp)", `${pv.v_mp_string_v.toFixed(1)} V`],
        ["Arus Kerja (Imp)", `${pv.i_mp_a.toFixed(2)} A`],
        ["Temperatur Sel PV", `${pv.cell_temp_c.toFixed(1)} °C`],
        ["Estimasi Energi Harian", `${pv.estimated_daily_kwh.toFixed(2)} kWh/hari`],
      ],
    },
    isolator: {
      title: "PV DC Isolator, Fuse & Surge Protection (SPD)",
      ref: "Section 4.2 · Verifikasi Tegangan Dingin < 250 V",
      action: { label: "Simulasi Pagi Dingin", preset: "COLD_MORNING_VOC" },
      items: [
        ["Voc String Aktual", `${pv.v_oc_string_v.toFixed(1)} V`],
        ["Voc Desain Dingin", `${pv.v_oc_cold_v.toFixed(1)} V`],
        ["Suhu Desain Minimum", `${pv.cold_design_temp_c.toFixed(0)} °C`],
        ["Margin terhadap 250V", `${pv.voc_margin_to_250v.toFixed(1)} V`],
        ["Status Interlock Voc", mppt.voc_warning ? "LOCKOUT (>250V)" : "Aman (<250V)"],
        ["Batas Input MPPT", `${mppt.max_input_v.toFixed(0)} V DC`],
      ],
    },
    mppt: {
      title: "MPPT Solar Charge Controller 250V / 40A",
      ref: "Section 4.3 · Regulasi Pengisian Bank 51.2V",
      action: { label: "Lihat Kurva Daya", focusId: "trend-chart-container" },
      items: [
        ["Tahap Pengisian", mppt.state],
        ["Daya Pengisian", `${mppt.charge_power_w.toFixed(1)} W`],
        ["Arus Pengisian", `${mppt.charge_current_a.toFixed(2)} A`],
        ["Batas Arus Maks", `${mppt.max_output_a.toFixed(0)} A`],
        ["Efisiensi Konversi", `${(mppt.efficiency * 100).toFixed(1)} %`],
        ["Peringatan Tegangan", mppt.voc_warning ? "Aktif" : "Tidak Ada"],
      ],
    },
    battery: {
      title: "Bank Baterai LiFePO4 51.2V / 100Ah (5.12 kWh)",
      ref: "Section 5 · Usable DoD 80% (Cut-off SOC ≤ 20%)",
      action: { label: "Buka Lab Simulasi", view: "simulator" },
      items: [
        ["State of Charge (SOC)", `${bat.soc_pct.toFixed(1)} %`],
        ["Tegangan Terminal", `${bat.voltage_v.toFixed(2)} V`],
        ["Arus Net Baterai", `${bat.current_a >= 0 ? "+" : ""}${bat.current_a.toFixed(2)} A`],
        ["Energi Usable Tersisa", `${bat.usable_kwh_remaining.toFixed(2)} kWh`],
        ["Suhu Pack Baterai", `${bat.temp_c.toFixed(1)} °C`],
        ["Verifikasi Seri 4×12V", bat.series_verified_by_vendor ? "Terverifikasi" : "Menunggu Vendor"],
      ],
    },
    inverter: {
      title: "Inverter Pure Sine Wave 48V / 2.000W & AC DB",
      ref: "Section 6.2 · Drop Kabel DC 16 mm² (1,5 m)",
      action: { label: "Uji Beban Inverter", view: "simulator" },
      items: [
        ["Beban AC Aktif", `${inv.ac_load_w.toFixed(0)} W`],
        ["Arus Input DC", `${inv.dc_input_current_a.toFixed(2)} A`],
        ["Drop Tegangan Kabel", `${inv.cable_voltage_drop_v.toFixed(3)} V (${inv.cable_voltage_drop_pct.toFixed(2)}%)`],
        ["Efisiensi Inverter", `${(inv.efficiency * 100).toFixed(0)} %`],
        ["Estimasi Runtime", inv.estimated_runtime_h ? `${inv.estimated_runtime_h.toFixed(2)} jam` : "Surplus Surya"],
        ["Status Proteksi", inv.overload_trip ? "OVERLOAD TRIP" : inv.low_voltage_cutoff ? "LOW SOC CUTOFF" : "Normal"],
      ],
    },
    esp32: {
      title: "DC-DC Converter & ESP32 Master Fail-Safe",
      ref: "Section 7.4 · State Machine & Hardware Watchdog",
      action: { label: "Lihat Audit Trail", focusId: "events-section" },
      items: [
        ["Mode Operasi", safety.mode],
        ["Boot Safe-OFF", safety.booted_safe_off ? "Terverifikasi" : "Periksa"],
        ["Status E-Stop", safety.estop_latched ? "TERKUNCI (LATCHED)" : "Siaga Normal"],
        ["Watchdog 1 Hz", safety.watchdog_ok ? "Aktif" : "Fault"],
        ["Jendela Jadwal", `${String(schedule.start_hour).padStart(2, "0")}:00–${String(schedule.end_hour).padStart(2, "0")}:00 (${schedule.window_active ? "Aktif" : "Tutup"})`],
        ["Interlock Aktif", safety.active_interlocks?.length ? `${safety.active_interlocks.length} aturan` : "0 (Bersih)"],
      ],
    },
    rs485: {
      title: "Jaringan RS485 / Modbus RTU · 3 Pole Ultrasonik",
      ref: "Section 7.2 & 8 · Timeout Komunikasi > 3 Detik = Auto-OFF",
      action: { label: "Kelola Node 3-Pole", view: "ultrasonic" },
      items: [
        ["Pole Aktif", `${us.active_poles} dari 3 Pole`],
        ["Total Daya Akustik", `${us.total_power_w.toFixed(1)} W`],
        ["Jarak Antarpole (s)", `${us.triangle_side_m} m`],
        ["Luas Area Uji (A△)", `${us.triangle_area_m2.toFixed(2)} m²`],
        ["Status Link Node", (us.poles || []).map((p) => `${p.pole_id.replace("POLE_", "P")}:${p.link_status}`).join(" · ")],
        ["Total CRC Error", String((us.poles || []).reduce((acc, p) => acc + (p.crc_errors || 0), 0))],
      ],
    },
  };

  const cur = specs[selectedId] || specs.pv;

  if (!container._inspRefs || container._inspRefs.nodeId !== selectedId) {
    const titleEl = el("h3", { className: "inspector-title", text: cur.title });
    const subEl = el("p", { className: "inspector-sub", text: cur.ref });
    const actionLabelSpan = el("span", { text: cur.action.label });
    const actionBtn = el(
      "button",
      {
        type: "button",
        className: "btn btn-ghost btn-sm",
        onClick: () => {
          const act = container._inspRefs?.currentAction;
          if (act && typeof container._inspRefs?.onNavigate === "function") {
            container._inspRefs.onNavigate(act);
          }
        },
      },
      actionLabelSpan,
      icon("chevron-right", 14)
    );

    const closeBtn =
      typeof onClose === "function"
        ? el(
            "button",
            {
              type: "button",
              className: "icon-btn",
              "aria-label": "Tutup inspektor komponen",
              title: "Tutup inspektor",
              onClick: () => {
                if (typeof container._inspRefs?.onClose === "function") {
                  container._inspRefs.onClose();
                }
              },
            },
            icon("x", 14)
          )
        : null;

    const cells = cur.items.map(([k, v]) => {
      const dt = el("dt", { text: k });
      const dd = el("dd", { className: "tabular", text: v });
      const wrap = el("div", { className: "inspector-cell" }, dt, dd);
      return { wrap, dt, dd };
    });

    const wrapper = el(
      "div",
      { className: "inspector-box" },
      el(
        "div",
        { className: "inspector-head" },
        el("div", null, titleEl, subEl),
        el("div", { className: "inspector-actions" }, actionBtn, closeBtn)
      ),
      el("dl", { className: "inspector-dl" }, cells.map((c) => c.wrap))
    );

    container._inspRefs = {
      nodeId: selectedId,
      currentAction: cur.action,
      onNavigate,
      onClose,
      titleEl,
      subEl,
      actionLabelSpan,
      cells,
    };
    container.replaceChildren(wrapper);
    return;
  }

  // Same selected node on 1 Hz SSE tick -> update values in place without re-animating or dropping focus
  const refs = container._inspRefs;
  refs.currentAction = cur.action;
  refs.onNavigate = onNavigate;
  refs.onClose = onClose;
  refs.titleEl.textContent = cur.title;
  refs.subEl.textContent = cur.ref;
  refs.actionLabelSpan.textContent = cur.action.label;
  cur.items.forEach(([k, v], idx) => {
    if (refs.cells[idx]) {
      refs.cells[idx].dt.textContent = k;
      refs.cells[idx].dd.textContent = v;
    }
  });
}

export function renderTriangleVisualizer(container, ultrasonic) {
  if (!container || !ultrasonic) return;

  if (!container._triRefs) {
    container._triRefs = buildTriangleDOM(container);
  }

  const refs = container._triRefs;
  const poles = ultrasonic.poles || [];
  const coords = [
    { idx: 0, label: "Pole 1", p: poles[0] },
    { idx: 1, label: "Pole 2", p: poles[1] },
    { idx: 2, label: "Pole 3", p: poles[2] },
  ];

  refs.areaText.textContent = `${ultrasonic.triangle_area_m2.toFixed(1)} m²`;
  refs.sideText.textContent = `s = ${ultrasonic.triangle_side_m} m`;
  refs.svgRoot.setAttribute(
    "aria-label",
    `Geometri segitiga 3-pole dengan jarak ${ultrasonic.triangle_side_m} meter dan luas ${ultrasonic.triangle_area_m2.toFixed(1)} meter persegi`
  );

  for (const { idx, label, p } of coords) {
    const slot = refs.poles[idx];
    const node = p || { actuator_on: false, link_status: "ONLINE", freq_khz: 32 };
    const isTimeout = node.link_status === "TIMEOUT";
    const isOn = Boolean(node.actuator_on) && !isTimeout;

    slot.group.setAttribute("class", `tri-node ${isTimeout ? "is-timeout" : isOn ? "is-active" : "is-idle"}`);
    slot.waveOuter.setAttribute("class", isOn ? "tri-wave tri-wave-outer is-emitting" : "tri-wave hidden-svg");
    slot.waveInner.setAttribute("class", isOn ? "tri-wave tri-wave-inner is-emitting" : "tri-wave hidden-svg");
    slot.caption.textContent = `${label} · ${isTimeout ? "TIMEOUT" : isOn ? `${node.freq_khz} kHz` : "OFF"}`;
  }
}

function buildTriangleDOM(container) {
  const positions = [
    { cx: 74, cy: 214, lx: 74, ly: 244 },  // Pole 1 bottom-left
    { cx: 306, cy: 214, lx: 306, ly: 244 }, // Pole 2 bottom-right
    { cx: 190, cy: 38, lx: 190, ly: 18 },   // Pole 3 top
  ];

  const areaText = svg("text", {
    x: 190,
    y: 152,
    "text-anchor": "middle",
    className: "tri-center-val tabular",
    text: "43.3 m²",
  });
  const sideText = svg("text", {
    x: 190,
    y: 170,
    "text-anchor": "middle",
    className: "tri-center-sub tabular",
    text: "s = 10 m",
  });

  const poleRefs = positions.map((pos) => {
    const waveOuter = svg("circle", { cx: pos.cx, cy: pos.cy, r: 28, className: "tri-wave hidden-svg" });
    const waveInner = svg("circle", { cx: pos.cx, cy: pos.cy, r: 19, className: "tri-wave hidden-svg" });
    const dot = svg("circle", { cx: pos.cx, cy: pos.cy, r: 10, className: "tri-dot" });
    const caption = svg("text", {
      x: pos.lx,
      y: pos.ly,
      "text-anchor": "middle",
      className: "tri-label tabular",
      text: "Pole",
    });
    const group = svg("g", { className: "tri-node is-idle" }, waveOuter, waveInner, dot, caption);
    return { group, waveOuter, waveInner, dot, caption };
  });

  const svgRoot = svg(
    "svg",
    {
      viewBox: "0 0 380 260",
      role: "img",
      "aria-label": "Geometri penempatan segitiga 3 pole",
      className: "tri-svg",
    },
    svg("polygon", { points: "190,38 74,214 306,214", className: "tri-boundary" }),
    svg("circle", { cx: 190, cy: 156, r: 52, className: "tri-zone" }),
    svg("text", { x: 190, y: 135, "text-anchor": "middle", className: "tri-zone-tag", text: "AREA UJI" }),
    areaText,
    sideText,
    poleRefs.map((r) => r.group)
  );

  container.replaceChildren(svgRoot);
  return { svgRoot, areaText, sideText, poles: poleRefs };
}
