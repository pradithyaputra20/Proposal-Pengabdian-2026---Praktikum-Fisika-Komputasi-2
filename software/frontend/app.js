/** Clean SCADA UI Controller · Safe DOM, Progressive Disclosure, Accessible Dialogs & Motion. */

import { el, icon, prefersReducedMotion, setMetricText } from "./dom.js";
import { renderTrendChart, renderSparkline } from "./charts.js";
import { renderSingleLineDiagram, renderNodeInspector, renderTriangleVisualizer } from "./sld.js";

const VIEW_TITLES = {
  grid: "Ringkasan Grid & SLD",
  ultrasonic: "Node Ultrasonik 3-Pole",
  simulator: "Lab Simulasi & Gangguan",
  trials: "Uji Lapangan (Sec. 8.3)",
  engineering: "Kesiapan Engineering & RAB",
};

const state = {
  activeView: "grid",
  activeEngTab: "rab",
  selectedSldNode: null,
  sldPinnedByUser: false,
  sldDismissedFaultKey: null,
  chartFilter: "all",
  eventSeverity: "ALL",
  eventsExpanded: false,
  events: [],
  trials: [],
  presets: {},
  requestedAcLoadW: 420,
  snapshot: null,
  history: [],
  engineering: null,
  poleInputs: {},
  cmdActiveIndex: 0,
  cmdFiltered: [],
};

const $ = (id) => document.getElementById(id);
const fmtIDR = (n) => "Rp" + Math.round(Number(n || 0)).toLocaleString("id-ID");
const fmtTime = (ts) => new Date(ts * 1000).toLocaleTimeString("id-ID", { hour12: false });

async function api(path, method = "GET", body = null) {
  const opts = { method, headers: {} };
  if (body !== null) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  try {
    const res = await fetch(path, opts);
    const data = await res.json().catch(() => ({}));
    return { ok: res.ok, status: res.status, data };
  } catch (err) {
    return { ok: false, status: 0, data: { error: String(err?.message || "Gagal menghubungi server lokal") } };
  }
}

/* ==========================================================================
   Toast & Dialog Helpers (MO14 Fast Exit + ARIA Expanded Sync)
   ========================================================================== */

function showToast(ok, message) {
  const region = $("toast-region");
  if (!region) return;

  const closeBtn = el(
    "button",
    {
      type: "button",
      className: "icon-btn",
      "aria-label": "Tutup notifikasi",
    },
    icon("x", 14)
  );

  const item = el(
    "div",
    { className: `toast-item ${ok ? "toast-ok" : "toast-err"}` },
    el(
      "div",
      { className: "alert-content" },
      icon(ok ? "check-circle" : "alert-triangle", 16),
      el("span", { text: message })
    ),
    closeBtn
  );

  let removed = false;
  const remove = () => {
    if (removed) return;
    removed = true;
    if (prefersReducedMotion()) {
      if (item.parentNode) item.parentNode.removeChild(item);
      return;
    }
    item.classList.add("is-leaving");
    setTimeout(() => {
      if (item.parentNode) item.parentNode.removeChild(item);
    }, 155);
  };
  closeBtn.addEventListener("click", remove);
  region.appendChild(item);
  setTimeout(remove, 5500);
}

function syncDialogTriggerAria(dlg, isOpen) {
  if (!dlg) return;
  const val = String(Boolean(isOpen));
  if (dlg.id === "mobile-nav-dialog" && $("mobile-menu-btn")) {
    $("mobile-menu-btn").setAttribute("aria-expanded", val);
  } else if (dlg.id === "sim-drawer" && $("quick-sim-open-btn")) {
    $("quick-sim-open-btn").setAttribute("aria-expanded", val);
  } else if (dlg.id === "cmd-dialog" && $("cmd-input")) {
    $("cmd-input").setAttribute("aria-expanded", val);
  }
}

function openDialog(dlg) {
  if (!dlg) return;
  if (typeof dlg.showModal === "function") {
    if (!dlg.open) dlg.showModal();
  } else {
    dlg.setAttribute("open", "");
  }
  syncDialogTriggerAria(dlg, true);
}

function closeDialog(dlg) {
  if (!dlg) return;
  if (typeof dlg.close === "function") {
    if (dlg.open) dlg.close();
  } else {
    dlg.removeAttribute("open");
  }
  syncDialogTriggerAria(dlg, false);
}

function setProgressBar(barId, fillId, pct, toneClass = null) {
  const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
  const track = $(barId);
  const fill = $(fillId);
  if (track) track.setAttribute("aria-valuenow", String(Math.round(clamped)));
  if (fill) {
    fill.style.setProperty("--progress", (clamped / 100).toFixed(4));
    if (toneClass) {
      fill.className = `progress-fill ${toneClass}`;
    }
  }
}

function setBadge(node, tone, labelText, iconName = null) {
  if (!node) return;
  node.className = `badge badge-${tone} tabular`;
  if (iconName) {
    node.replaceChildren(icon(iconName, 12), labelText);
  } else {
    node.textContent = labelText;
  }
}

/* ==========================================================================
   Navigation & Progressive View Switching
   ========================================================================== */

function switchView(viewId) {
  if (!VIEW_TITLES[viewId]) return;
  state.activeView = viewId;

  document.querySelectorAll(".workspace-view").forEach((sec) => {
    sec.classList.toggle("active", sec.id === `view-${viewId}`);
  });

  document.querySelectorAll(".sidebar-nav .nav-item").forEach((btn) => {
    const active = btn.dataset.view === viewId;
    btn.classList.toggle("active", active);
    if (active) btn.setAttribute("aria-current", "page");
    else btn.removeAttribute("aria-current");
  });

  document.querySelectorAll("[data-mobile-view]").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.mobileView === viewId);
  });

  const crumb = $("breadcrumb-current");
  if (crumb) crumb.textContent = VIEW_TITLES[viewId];

  const mainEl = $("main-content");
  if (mainEl) mainEl.scrollTop = 0;

  closeDialog($("mobile-nav-dialog"));
}

function switchEngSubTab(tabId) {
  state.activeEngTab = tabId;
  document.querySelectorAll("[data-eng-tab]").forEach((btn) => {
    const active = btn.dataset.engTab === tabId;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", String(active));
    btn.setAttribute("tabindex", active ? "0" : "-1");
  });
  document.querySelectorAll(".eng-subpanel").forEach((panel) => {
    const active = panel.id === `eng-panel-${tabId}`;
    panel.classList.toggle("active", active);
    if (active) panel.removeAttribute("hidden");
    else panel.setAttribute("hidden", "");
  });
}

/* ==========================================================================
   Live Telemetry Snapshot Rendering
   ========================================================================== */

function detectFaultNode(snap) {
  const { pv, mppt, battery, inverter, ultrasonic, safety } = snap;
  if (safety.estop_latched) return { node: "esp32", key: "estop" };
  if (inverter.overload_trip) return { node: "inverter", key: "inv_overload" };
  if (inverter.low_voltage_cutoff) return { node: "inverter", key: "inv_lvd" };
  if (battery.bms_alarm) return { node: "battery", key: `bms_${battery.bms_alarm_reason || "alarm"}` };
  if (mppt.voc_warning) return { node: "isolator", key: `voc_${pv.v_oc_cold_v}` };
  const timedOut = (ultrasonic.poles || []).filter((p) => p.link_status === "TIMEOUT").map((p) => p.pole_id);
  if (timedOut.length > 0) return { node: "rs485", key: `rs485_${timedOut.join(",")}` };
  return null;
}

function renderSldAndInspector() {
  const snap = state.snapshot;
  if (!snap) return;
  renderSingleLineDiagram($("sld-container"), snap, state.selectedSldNode, (pickedId) => {
    if (state.selectedSldNode === pickedId) {
      state.selectedSldNode = null;
      state.sldPinnedByUser = false;
      const curFault = detectFaultNode(state.snapshot);
      state.sldDismissedFaultKey = curFault ? curFault.key : null;
    } else {
      state.selectedSldNode = pickedId;
      state.sldPinnedByUser = true;
      state.sldDismissedFaultKey = null;
    }
    renderSldAndInspector();
  });
  renderNodeInspector($("sld-inspector"), snap, state.selectedSldNode, handleInspectorAction, () => {
    const curFault = detectFaultNode(state.snapshot);
    state.selectedSldNode = null;
    state.sldPinnedByUser = false;
    state.sldDismissedFaultKey = curFault ? curFault.key : null;
    renderSldAndInspector();
  });
}

function renderSnapshot(snap) {
  if (!snap || !snap.pv) return;
  state.snapshot = snap;
  const { pv, mppt, battery, inverter, environment, safety, schedule, ultrasonic } = snap;

  if (!inverter.overload_trip && !inverter.low_voltage_cutoff) {
    state.requestedAcLoadW = inverter.ac_load_w;
  }

  // Topbar Mode Segmented Buttons
  document.querySelectorAll("#mode-segmented .seg-btn").forEach((btn) => {
    const isActive = btn.dataset.mode === safety.mode;
    btn.classList.toggle("active", isActive);
    btn.setAttribute("aria-pressed", String(isActive));
  });

  // Safety & Interlock Contextual Banners
  $("estop-banner").classList.toggle("hidden", !safety.estop_latched);
  $("estop-reason-text").textContent = safety.estop_reason || "Semua aktuator ultrasonik diputus.";

  const hasInterlocks = Boolean(safety.active_interlocks && safety.active_interlocks.length > 0 && !safety.estop_latched);
  $("interlock-banner").classList.toggle("hidden", !hasInterlocks);
  $("interlock-text").textContent = (safety.active_interlocks || []).join(" · ");

  // Boot & Header Meta
  $("boot-badge").textContent = safety.booted_safe_off ? "Boot Safe-OFF Terverifikasi" : "Periksa Status Boot";
  $("live-tick-meta").textContent = `Siklus #${snap.tick || 0} · Jam Simulasi ${String(schedule.current_hour).padStart(2, "0")}:00`;
  setBadge(
    $("sld-mode-badge"),
    safety.estop_latched ? "danger" : safety.mode === "LOCKED_OFF" ? "neutral" : "ok",
    safety.estop_latched ? "E-STOP" : safety.mode,
    safety.estop_latched ? "octagon-alert" : "shield"
  );

  // KPI 1: Hero Solar PV
  $("pv-irradiance-pill").textContent = `${pv.irradiance_wm2.toFixed(0)} W/m²`;
  setMetricText($("kpi-pv-w"), pv.p_pv_w, (v) => `${Math.round(v)} W`, 12);

  if (mppt.voc_warning) {
    setBadge($("kpi-pv-voc-badge"), "danger", `Voc ${pv.v_oc_cold_v.toFixed(1)}V (>250V)`, "x-circle");
  } else if (pv.voc_margin_to_250v < 25) {
    setBadge($("kpi-pv-voc-badge"), "warn", `Margin 250V: +${pv.voc_margin_to_250v.toFixed(1)} V`, "alert-triangle");
  } else {
    setBadge($("kpi-pv-voc-badge"), "ok", `Margin 250V: +${pv.voc_margin_to_250v.toFixed(1)} V`, "check-circle");
  }
  $("kpi-pv-daily").textContent = `Est. ${pv.estimated_daily_kwh.toFixed(2)} kWh/hari`;
  $("kpi-pv-vmp").textContent = `${pv.v_mp_string_v.toFixed(1)} V`;
  $("kpi-pv-imp").textContent = `${pv.i_mp_a.toFixed(1)} A`;
  $("kpi-pv-voc-cold").textContent = `${pv.v_oc_cold_v.toFixed(1)} V`;

  // KPI 2: Battery Bank & MPPT
  setBadge(
    $("mppt-state-pill"),
    mppt.voc_warning ? "danger" : mppt.state === "NIGHT_IDLE" ? "neutral" : "ok",
    mppt.state,
    mppt.voc_warning ? "x-circle" : "check-circle"
  );
  setMetricText($("kpi-bat-soc"), battery.soc_pct, (v) => `${v.toFixed(1)}%`, 2);
  $("kpi-bat-v").textContent = `${battery.voltage_v.toFixed(2)} V`;

  const curSign = battery.current_a >= 0 ? "+" : "";
  setBadge(
    $("kpi-bat-current-badge"),
    battery.bms_alarm ? "danger" : battery.current_a >= 0 ? "ok" : "neutral",
    `${curSign}${battery.current_a.toFixed(1)} A`,
    battery.current_a >= 0 ? "arrow-up-right" : "arrow-down-right"
  );

  const socTone = battery.soc_pct <= 20 ? "fill-danger" : battery.soc_pct < 35 ? "fill-warn" : "fill-ok";
  setProgressBar("soc-progressbar", "soc-bar-fill", battery.soc_pct, socTone);

  $("kpi-bat-kwh").textContent = `${battery.usable_kwh_remaining.toFixed(2)} kWh`;
  $("kpi-bat-temp").textContent = `${battery.temp_c.toFixed(1)} °C`;
  $("kpi-bat-series-warn").textContent = battery.series_verified_by_vendor
    ? "Verifikasi tertulis seri 4×12V vendor tercatat"
    : "Seri 4×12V menunggu verifikasi tertulis produsen BMS";
  $("series-verified-toggle").checked = Boolean(battery.series_verified_by_vendor);

  // KPI 3: Inverter AC
  if (inverter.overload_trip) {
    setBadge($("inv-status-pill"), "danger", "OVERLOAD TRIP", "x-circle");
  } else if (inverter.low_voltage_cutoff) {
    setBadge($("inv-status-pill"), "warn", "LOW SOC CUTOFF", "alert-triangle");
  } else {
    setBadge($("inv-status-pill"), "ok", "NORMAL", "check-circle");
  }
  setMetricText($("kpi-inv-w"), inverter.ac_load_w, (v) => `${Math.round(v)} W`, 12);
  const invPct = Math.min(100, (inverter.ac_load_w / 2000) * 100);
  $("kpi-inv-util").textContent = `${Math.round(invPct)}% dari 2 kW`;
  setProgressBar(
    "inv-progressbar",
    "inv-bar-fill",
    invPct,
    inverter.overload_trip ? "fill-danger" : invPct > 85 ? "fill-warn" : "fill-brand"
  );
  $("kpi-inv-idc").textContent = `${inverter.dc_input_current_a.toFixed(1)} A`;
  $("kpi-cable-drop").textContent = `${inverter.cable_voltage_drop_v.toFixed(3)} V`;
  $("kpi-inv-runtime").textContent = inverter.estimated_runtime_h
    ? `${inverter.estimated_runtime_h.toFixed(1)} jam`
    : "Net Charge";

  // KPI 4: Environment & Ultrasonic Summary
  setBadge(
    $("poles-active-pill"),
    ultrasonic.active_poles > 0 ? "ok" : "neutral",
    `${ultrasonic.active_poles}/3 Aktif`,
    ultrasonic.active_poles > 0 ? "radio" : null
  );
  $("nav-poles-badge").textContent = `${ultrasonic.active_poles}/3`;
  $("kpi-amb-temp").textContent = `${environment.ambient_temp_c.toFixed(1)} °C`;
  $("kpi-hum").textContent = `${environment.air_humidity_pct.toFixed(0)}% RH`;
  $("kpi-soil").textContent = `${environment.soil_moisture_pct.toFixed(0)}%`;
  $("kpi-enc-temp").textContent = `${environment.enclosure_temp_c.toFixed(1)} °C`;
  $("kpi-pole-w").textContent = `${ultrasonic.total_power_w.toFixed(1)} W`;

  // Full-Bleed Energy Balance Ribbon (true physics net battery power = V_bat * I_bat)
  const netBatW = battery.voltage_v * battery.current_a;
  const totalConsumption = inverter.ac_load_w + ultrasonic.total_power_w;
  if (battery.bms_alarm) {
    $("balance-net-text").textContent = `Defisit ${Math.round(netBatW)} W · Charge Diputus BMS`;
  } else if (mppt.voc_warning) {
    $("balance-net-text").textContent = `Defisit ${Math.round(netBatW)} W · Lockout Voc >250V`;
  } else if (netBatW >= 0) {
    $("balance-net-text").textContent = `Surplus +${Math.round(netBatW)} W ke Baterai`;
  } else {
    $("balance-net-text").textContent = `Defisit ${Math.round(netBatW)} W dari Baterai`;
  }
  $("balance-load-text").textContent = `${Math.round(totalConsumption)} W (${Math.round(inverter.ac_load_w)}W AC + ${ultrasonic.total_power_w.toFixed(1)}W Pole)`;
  $("balance-safety-text").textContent = safety.estop_latched
    ? "E-Stop Aktif · Aktuator Terkunci"
    : hasInterlocks
      ? `${safety.active_interlocks.length} Interlock Aktif`
      : "Semua Interlock Normal";

  // Auto-open faulted SLD node if user hasn't manually pinned another node or dismissed this fault
  const faultInfo = detectFaultNode(snap);
  if (!faultInfo) {
    state.sldDismissedFaultKey = null;
  } else if (!state.sldPinnedByUser && state.sldDismissedFaultKey !== faultInfo.key) {
    state.selectedSldNode = faultInfo.node;
  }

  renderSldAndInspector();

  // Ultrasonic View Updates
  $("experimental-notice-text").textContent = String(ultrasonic.experimental_notice || "").replace(/—/g, "·");
  if (document.activeElement !== $("triangle-side-input")) {
    $("triangle-side-input").value = String(ultrasonic.triangle_side_m);
    $("triangle-side-label").textContent = `${ultrasonic.triangle_side_m} m`;
    $("triangle-area-val").textContent = `${ultrasonic.triangle_area_m2.toFixed(2)} m²`;
  }

  const schedInputs = [$("sched-start"), $("sched-end"), $("sched-now")];
  const editingSched = schedInputs.some(
    (inp) => inp && (document.activeElement === inp || inp.getAttribute("aria-invalid") === "true")
  );
  if (!editingSched) {
    $("sched-start").value = String(schedule.start_hour);
    $("sched-end").value = String(schedule.end_hour);
    $("sched-now").value = String(schedule.current_hour);
  }

  const schedLabel = `${String(schedule.start_hour).padStart(2, "0")}:00–${String(schedule.end_hour).padStart(2, "0")}:00 · ${
    schedule.window_active ? "AKTIF" : "TUTUP"
  }`;
  setBadge(
    $("schedule-window-pill"),
    schedule.window_active ? "ok" : "neutral",
    schedLabel,
    schedule.window_active ? "check-circle" : "clock"
  );

  renderTriangleVisualizer($("triangle-svg-container"), ultrasonic);
  renderPoleControls(ultrasonic.poles || []);
  renderFaultLists(ultrasonic.poles || []);

  // Deduplicated 1 Hz ring buffer update (prevents duplicate timestamp stretching)
  const sample = {
    ts: snap.timestamp,
    pv_w: pv.p_pv_w,
    ac_load_w: inverter.ac_load_w,
    battery_soc_pct: battery.soc_pct,
  };
  const last = state.history[state.history.length - 1];
  if (last && Math.abs((last.ts || 0) - (sample.ts || 0)) < 0.05) {
    state.history[state.history.length - 1] = sample;
  } else {
    state.history.push(sample);
    if (state.history.length > 90) state.history.shift();
  }

  renderTrendChart($("trend-chart-container"), state.history, state.chartFilter);
  renderSparkline(
    $("spark-pv"),
    state.history.slice(-30).map((s) => s.pv_w || 0),
    1800,
    "spark-brand"
  );
}

function handleInspectorAction(action) {
  if (!action) return;
  if (action.view) {
    switchView(action.view);
  } else if (action.preset) {
    applyScenarioPreset(action.preset);
  } else if (action.focusId) {
    const target = $(action.focusId);
    if (target) target.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
}

/* ==========================================================================
   3-Pole RS485 Controls (Persistent DOM + Live Parameter Apply + Validation)
   ========================================================================== */

function renderPoleControls(poles) {
  const container = $("pole-cards-container");
  if (!container) return;

  if (!container._poleRefs && poles.length > 0) {
    const refs = {};
    const cards = poles.map((p) => {
      const saved = state.poleInputs[p.pole_id] || { freq: p.freq_khz, duty: p.duty_pct };
      const freqId = `pole-freq-${p.pole_id}`;
      const dutyId = `pole-duty-${p.pole_id}`;

      const linkBadge = el("span", { className: "badge badge-ok" });
      const stateBadge = el("span", { className: "badge badge-neutral" });
      const toggleBtn = el("button", { type: "button", className: "btn btn-primary btn-sm" });
      const applyTuneBtn = el(
        "button",
        { type: "button", className: "btn btn-secondary btn-sm" },
        "Simpan Parameter"
      );
      const metaLine = el("div", { className: "pole-meta-line tabular" });
      const errorText = el("p", { className: "field-error hidden", role: "alert" });

      const freqInput = el("input", {
        type: "number",
        id: freqId,
        step: "0.5",
        min: "20",
        max: "60",
        value: saved.freq,
      });
      const dutyInput = el("input", {
        type: "number",
        id: dutyId,
        step: "5",
        min: "10",
        max: "90",
        value: saved.duty,
      });

      const slot = {
        linkBadge,
        stateBadge,
        toggleBtn,
        metaLine,
        freqInput,
        dutyInput,
        currentActuatorOn: Boolean(p.actuator_on),
      };

      const validatePoleInputs = () => {
        const fv = Number(freqInput.value);
        const dv = Number(dutyInput.value);
        const badFreq = freqInput.value.trim() === "" || Number.isNaN(fv) || fv < 20 || fv > 60;
        const badDuty = dutyInput.value.trim() === "" || Number.isNaN(dv) || dv < 10 || dv > 90;
        freqInput.setAttribute("aria-invalid", String(badFreq));
        dutyInput.setAttribute("aria-invalid", String(badDuty));
        if (badFreq || badDuty) {
          errorText.textContent = badFreq
            ? "Frekuensi harus berada pada rentang 20–60 kHz."
            : "Duty cycle harus berada pada rentang 10–90%.";
          errorText.classList.remove("hidden");
          return null;
        }
        errorText.classList.add("hidden");
        return { freq: fv, duty: dv };
      };

      freqInput.addEventListener("input", () => {
        freqInput.dataset.dirty = "true";
        state.poleInputs[p.pole_id] = { ...(state.poleInputs[p.pole_id] || {}), freq: freqInput.value };
        validatePoleInputs();
      });
      dutyInput.addEventListener("input", () => {
        dutyInput.dataset.dirty = "true";
        state.poleInputs[p.pole_id] = { ...(state.poleInputs[p.pole_id] || {}), duty: dutyInput.value };
        validatePoleInputs();
      });

      const sendPoleCommand = async (enableFlag, isTuneOnly = false) => {
        if (slot.busy) return;
        const valid = validatePoleInputs();
        if ((enableFlag || isTuneOnly) && !valid) {
          showToast(false, `${p.pole_id}: Periksa rentang frekuensi (20–60 kHz) dan duty (10–90%).`);
          return;
        }
        slot.busy = true;
        try {
          const res = await api("/api/control/pole", "POST", {
            pole_id: p.pole_id,
            enable: enableFlag,
            freq_khz: valid ? valid.freq : Number(freqInput.value) || 32,
            duty_pct: valid ? valid.duty : Number(dutyInput.value) || 50,
          });
          if (res.ok) {
            delete freqInput.dataset.dirty;
            delete dutyInput.dataset.dirty;
          }
          if (res.data.snapshot) renderSnapshot(res.data.snapshot);
          if (isTuneOnly && res.ok) {
            showToast(true, `${p.pole_id}: Parameter diset ke ${valid.freq} kHz · ${valid.duty}% duty.`);
          } else if (res.data.decision) {
            showToast(res.data.decision.allowed, `${res.data.decision.code}: ${res.data.decision.reason}`);
          }
          await refreshEvents();
        } finally {
          slot.busy = false;
        }
      };

      toggleBtn.addEventListener("click", () => {
        const nextEnable = toggleBtn.dataset.nextEnable === "true";
        return sendPoleCommand(nextEnable, false);
      });

      applyTuneBtn.addEventListener("click", () =>
        sendPoleCommand(Boolean(slot.currentActuatorOn), true)
      );

      const card = el(
        "div",
        { className: "pole-card", dataset: { poleCard: p.pole_id } },
        el(
          "div",
          { className: "pole-row-main" },
          el(
            "div",
            { className: "pole-id-cluster" },
            el("strong", { text: p.pole_id }),
            el("span", { className: "kpi-secondary tabular", text: `Modbus #${p.modbus_addr}` }),
            linkBadge,
            stateBadge
          ),
          toggleBtn
        ),
        metaLine,
        el(
          "details",
          { className: "pole-tune-details" },
          el(
            "summary",
            { className: "pole-tune-summary" },
            icon("chevron-down", 14, "accordion-chevron"),
            el("span", { text: "Konfigurasi Frekuensi & Duty Cycle" })
          ),
          el(
            "div",
            { className: "pole-tune-body" },
            el(
              "div",
              { className: "pole-tune-grid" },
              el("div", { className: "field-group" }, el("label", { for: freqId, text: "Frekuensi (20–60 kHz)" }), freqInput),
              el("div", { className: "field-group" }, el("label", { for: dutyId, text: "Duty Cycle (10–90%)" }), dutyInput)
            ),
            errorText,
            el("div", { className: "pole-tune-actions" }, applyTuneBtn)
          )
        )
      );

      refs[p.pole_id] = slot;
      return card;
    });

    container._poleRefs = refs;
    container.replaceChildren(...cards);
  }

  const refs = container._poleRefs || {};
  for (const p of poles) {
    const r = refs[p.pole_id];
    if (!r) continue;
    r.currentActuatorOn = Boolean(p.actuator_on);
    const online = p.link_status === "ONLINE";
    setBadge(r.linkBadge, online ? "ok" : "danger", p.link_status, online ? "check-circle" : "x-circle");
    setBadge(
      r.stateBadge,
      p.actuator_on ? "ok" : "neutral",
      p.actuator_on ? `ON · ${p.power_draw_w}W · ${p.freq_khz}kHz` : "STANDBY OFF",
      p.actuator_on ? "radio" : null
    );
    r.metaLine.textContent = `Suhu Driver: ${p.driver_temp_c}°C · Frame TX: ${p.tx_frames} · CRC Error: ${p.crc_errors}`;
    r.toggleBtn.textContent = p.actuator_on ? "Matikan Pole" : "Aktifkan Pole";
    r.toggleBtn.className = `btn btn-sm ${p.actuator_on ? "btn-danger" : "btn-primary"}`;
    r.toggleBtn.dataset.nextEnable = String(!p.actuator_on);

    if (
      document.activeElement !== r.freqInput &&
      r.freqInput.dataset.dirty !== "true" &&
      r.freqInput.getAttribute("aria-invalid") !== "true"
    ) {
      r.freqInput.value = String(p.freq_khz);
    }
    if (
      document.activeElement !== r.dutyInput &&
      r.dutyInput.dataset.dirty !== "true" &&
      r.dutyInput.getAttribute("aria-invalid") !== "true"
    ) {
      r.dutyInput.value = String(p.duty_pct);
    }
  }
}

function renderFaultLists(poles) {
  const targets = [$("fault-injection-list"), $("drawer-fault-list")].filter(Boolean);
  for (const target of targets) {
    if (!target._faultRefs && poles.length > 0) {
      const refs = {};
      const rows = poles.map((p) => {
        const badge = el("span", { className: "badge" });
        const meta = el("div", { className: "pole-meta-line tabular" });
        const btnLabel = el("span", { text: "Putus RS485" });
        const btnIconWrap = el("span", { className: "ui-icon-slot" }, icon("link-off", 13));
        const btn = el(
          "button",
          {
            type: "button",
            className: "btn btn-sm btn-danger",
            dataset: { nextFault: "true", faultPole: p.pole_id },
            onClick: async () => {
              const nextFault = btn.dataset.nextFault === "true";
              const res = await api("/api/sim/pole-fault", "POST", {
                pole_id: p.pole_id,
                faulted: nextFault,
              });
              if (res.data?.snapshot) renderSnapshot(res.data.snapshot);
              showToast(
                true,
                nextFault
                  ? `${p.pole_id}: Simulasi putus kabel RS485 diaktifkan (tunggu >3 detik untuk auto-cutoff).`
                  : `${p.pole_id}: Koneksi kabel RS485 dipulihkan.`
              );
              refreshEvents();
            },
          },
          btnIconWrap,
          btnLabel
        );

        refs[p.pole_id] = { badge, meta, btn, btnLabel, btnIconWrap };
        return el(
          "div",
          { className: "pole-card" },
          el(
            "div",
            { className: "pole-row-main" },
            el("div", null, el("div", { className: "pole-id-cluster" }, el("strong", { text: p.pole_id }), badge), meta),
            btn
          )
        );
      });
      target._faultRefs = refs;
      target.replaceChildren(...rows);
    }

    const refs = target._faultRefs || {};
    for (const p of poles) {
      const r = refs[p.pole_id];
      if (!r) continue;
      const online = p.link_status === "ONLINE";
      setBadge(r.badge, online ? "ok" : "danger", p.link_status, online ? "link" : "link-off");
      r.meta.textContent = `Aktuator: ${p.actuator_on ? "ON" : "OFF"} · CRC Error: ${p.crc_errors}`;
      r.btn.className = `btn btn-sm ${p.fault_injected ? "btn-primary" : "btn-danger"}`;
      r.btn.dataset.nextFault = String(!p.fault_injected);
      r.btnLabel.textContent = p.fault_injected ? "Pulihkan RS485" : "Putus RS485";
      r.btnIconWrap.replaceChildren(icon(p.fault_injected ? "link" : "link-off", 13));
    }
  }
}

/* ==========================================================================
   Events Log (Filtered + Progressive Top-5 Disclosure)
   ========================================================================== */

async function refreshEvents() {
  const res = await api("/api/events?limit=40");
  if (!res.ok || !Array.isArray(res.data.events)) return;
  state.events = res.data.events;
  renderEventsTable();
}

function renderEventsTable() {
  const tbody = $("events-tbody");
  const emptyBox = $("events-empty");
  const expandBtn = $("events-expand-btn");
  if (!tbody || !emptyBox) return;

  const filtered =
    state.eventSeverity === "ALL"
      ? state.events
      : state.events.filter((ev) => ev.severity === state.eventSeverity);

  if (expandBtn) {
    if (filtered.length <= 5) {
      expandBtn.classList.add("hidden");
    } else {
      expandBtn.classList.remove("hidden");
      expandBtn.textContent = state.eventsExpanded
        ? "Ringkas 5 Terbaru"
        : `Tampilkan Semua (${filtered.length})`;
    }
  }

  if (filtered.length === 0) {
    tbody.replaceChildren();
    emptyBox.classList.remove("hidden");
    emptyBox.replaceChildren(
      icon("info", 20),
      el("p", { className: "empty-title", text: "Tidak ada log dengan filter ini" }),
      el("p", { className: "empty-desc", text: "Ubah filter tingkat keparahan untuk melihat riwayat kejadian lainnya." }),
      state.eventSeverity !== "ALL"
        ? el(
            "button",
            {
              type: "button",
              className: "btn btn-secondary btn-sm",
              onClick: () => setEventSeverityFilter("ALL"),
            },
            "Tampilkan Semua Severity"
          )
        : null
    );
    return;
  }

  emptyBox.classList.add("hidden");
  const visible = state.eventsExpanded ? filtered : filtered.slice(0, 5);

  const sevMeta = (sev) => {
    if (sev === "CRITICAL") return { tone: "danger", ic: "octagon-alert" };
    if (sev === "WARNING") return { tone: "warn", ic: "alert-triangle" };
    return { tone: "neutral", ic: "info" };
  };

  const rows = visible.map((ev) => {
    const meta = sevMeta(ev.severity);
    const badge = el("span", { className: "badge" });
    setBadge(badge, meta.tone, ev.severity, meta.ic);
    return el(
      "tr",
      null,
      el("td", { className: "tabular", text: fmtTime(ev.ts) }),
      el("td", null, badge),
      el("td", null, el("code", { text: ev.code })),
      el("td", { text: ev.message })
    );
  });

  tbody.replaceChildren(...rows);
}

function setEventSeverityFilter(sev) {
  state.eventSeverity = sev;
  document.querySelectorAll("#event-filter-group .seg-btn").forEach((b) => {
    const active = b.dataset.evSev === sev;
    b.classList.toggle("active", active);
    b.setAttribute("aria-pressed", String(active));
  });
  renderEventsTable();
}

/* ==========================================================================
   Field Effectiveness Trials (Section 8.3 · Exact Zero/Control=0 Semantics)
   ========================================================================== */

async function refreshTrials() {
  const res = await api("/api/field-trials");
  if (!res.ok || !Array.isArray(res.data.trials)) return;
  state.trials = res.data.trials;
  renderTrialsView();
}

function renderTrialsView() {
  const trials = state.trials;
  $("nav-trials-badge").textContent = String(trials.length);
  $("trials-total-count").textContent = String(trials.length);

  const tbody = $("trials-tbody");
  const emptyBox = $("trials-empty");

  if (trials.length === 0) {
    $("trials-avg-diff").textContent = "--";
    $("trials-last-species").textContent = "Belum ada data";
    tbody.replaceChildren();
    emptyBox.classList.remove("hidden");
    emptyBox.replaceChildren(
      icon("clipboard", 22),
      el("p", { className: "empty-title", text: "Belum ada catatan uji lapangan" }),
      el("p", { className: "empty-desc", text: "Catat hasil pengamatan petak perlakuan vs petak kontrol sesuai Section 8.3." }),
      el(
        "button",
        {
          type: "button",
          className: "btn btn-primary btn-sm",
          onClick: () => openTrialModal(),
        },
        "+ Catat Uji Pertama"
      )
    );
    return;
  }

  emptyBox.classList.add("hidden");
  $("trials-last-species").textContent = trials[0].species_target;

  const validControlTrials = trials.filter((t) => Number(t.pest_control_plot) > 0);
  if (validControlTrials.length === 0) {
    $("trials-avg-diff").textContent = "--";
  } else {
    const pctList = validControlTrials.map(
      (t) => ((t.pest_control_plot - t.pest_after_treatment) / t.pest_control_plot) * 100
    );
    const avgPct = pctList.reduce((a, b) => a + b, 0) / pctList.length;
    if (Math.abs(avgPct) < 0.05) {
      $("trials-avg-diff").textContent = "0.0% hama";
    } else {
      $("trials-avg-diff").textContent = `${avgPct > 0 ? "-" : "+"}${Math.abs(avgPct).toFixed(1)}% hama`;
    }
  }

  const rows = trials.map((t) => {
    const deltaBadge = el("span", { className: "badge" });
    if (Number(t.pest_control_plot) <= 0) {
      setBadge(deltaBadge, "neutral", "Kontrol 0", "info");
    } else {
      const diff = t.pest_control_plot - t.pest_after_treatment;
      const pctNum = (diff / t.pest_control_plot) * 100;
      if (diff === 0) {
        setBadge(deltaBadge, "neutral", "0.0%", null);
      } else if (diff > 0) {
        setBadge(deltaBadge, "ok", `-${Math.abs(pctNum).toFixed(1)}%`, "arrow-down-right");
      } else {
        setBadge(deltaBadge, "warn", `+${Math.abs(pctNum).toFixed(1)}%`, "arrow-up-right");
      }
    }

    return el(
      "tr",
      null,
      el("td", null, el("strong", { text: t.species_target })),
      el("td", { className: "tabular", text: `${t.freq_khz} kHz · ${t.spl_db} dB · ${t.distance_m} m` }),
      el("td", { text: t.weather }),
      el("td", { className: "num-col tabular", text: String(t.pest_before) }),
      el("td", { className: "num-col tabular", text: String(t.pest_after_treatment) }),
      el("td", { className: "num-col tabular", text: String(t.pest_control_plot) }),
      el("td", null, deltaBadge),
      el("td", { text: t.notes || "-" })
    );
  });

  tbody.replaceChildren(...rows);
}

/* ==========================================================================
   Engineering Readiness, RAB, Checklists & FMEA (Persistent DOM · Focus-Safe)
   ========================================================================== */

async function refreshEngineering() {
  const res = await api("/api/engineering");
  if (!res.ok || !res.data?.rab) return;
  renderEngineeringBundle(res.data);
}

function renderEngineeringBundle(eng) {
  if (!eng?.rab) return;
  state.engineering = eng;

  const rab = eng.rab;
  const ceiling = 25_000_000;
  const rabPct = (rab.projected_total_idr / ceiling) * 100;

  setBadge(
    $("rab-status-pill"),
    rab.over_budget ? "danger" : "ok",
    rab.over_budget ? "MELEBIHI PLAFON" : "Dalam Plafon",
    rab.over_budget ? "x-circle" : "check-circle"
  );
  setMetricText($("eng-rab-projected"), rab.projected_total_idr, (v) => fmtIDR(v), 5000);
  $("eng-rab-remaining").textContent = rab.over_budget
    ? `Melebihi plafon ${fmtIDR(Math.abs(rab.remaining_idr))}`
    : `Sisa plafon ${fmtIDR(rab.remaining_idr)}`;
  setProgressBar(
    "rab-progressbar",
    "rab-bar-fill",
    rabPct,
    rab.over_budget ? "fill-danger" : rabPct > 94 ? "fill-warn" : "fill-brand"
  );

  $("rab-summary-bar").replaceChildren(
    el("span", null, "Baseline: ", el("strong", { text: fmtIDR(rab.target_total_idr) })),
    el("span", null, "Proyeksi: ", el("strong", { text: fmtIDR(rab.projected_total_idr) })),
    el("span", null, "Sisa: ", el("strong", { text: fmtIDR(rab.remaining_idr) }))
  );

  // Persistent RAB Table Rows (preserves focus & in-flight typing across sibling rows!)
  const rabTbody = $("rab-tbody");
  if (rabTbody) {
    if (!rabTbody._rabRefs || rabTbody._rabRefs.size !== rab.items.length) {
      const refMap = new Map();
      const rabRows = rab.items.map((r) => {
        const inp = el("input", {
          type: "number",
          step: "10000",
          min: "0",
          placeholder: "Isi quotation...",
          value: r.actual_cost_idr ?? "",
          "aria-label": `Quotation aktual untuk ${r.component} dalam Rupiah`,
          style: { "max-width": "160px" },
        });

        inp.addEventListener("input", () => {
          inp.dataset.dirty = "true";
          inp.setAttribute("aria-invalid", "false");
        });

        inp.addEventListener("change", async () => {
          const raw = inp.value.trim();
          if (raw !== "" && (Number.isNaN(Number(raw)) || Number(raw) < 0)) {
            inp.setAttribute("aria-invalid", "true");
            showToast(false, `Nilai quotation ${r.component} tidak boleh negatif.`);
            return;
          }
          inp.setAttribute("aria-invalid", "false");
          const upd = await api("/api/engineering/rab", "PATCH", {
            item_no: r.item_no,
            actual_cost_idr: raw === "" ? null : Number(raw),
          });
          delete inp.dataset.dirty;
          if (upd.ok) {
            showToast(true, `Quotation komponen #${r.item_no} diperbarui.`);
            if (upd.data?.engineering) {
              renderEngineeringBundle(upd.data.engineering);
            } else {
              await refreshEngineering();
            }
          }
        });

        refMap.set(r.item_no, { inp });
        return el(
          "tr",
          null,
          el("td", { className: "tabular", text: String(r.item_no) }),
          el("td", null, el("strong", { text: r.component })),
          el("td", { className: "tabular", text: r.qty }),
          el("td", { className: "num-col tabular", text: fmtIDR(r.target_cost_idr) }),
          el("td", null, inp),
          el("td", { className: "kpi-secondary", text: r.source_note })
        );
      });
      rabTbody._rabRefs = refMap;
      rabTbody.replaceChildren(...rabRows);
    } else {
      for (const r of rab.items) {
        const slot = rabTbody._rabRefs.get(r.item_no);
        if (!slot) continue;
        if (
          document.activeElement !== slot.inp &&
          slot.inp.dataset.dirty !== "true" &&
          slot.inp.getAttribute("aria-invalid") !== "true"
        ) {
          slot.inp.value = r.actual_cost_idr ?? "";
        }
      }
    }
  }

  // Persistent Commissioning Checklist (preserves keyboard Space/Tab focus!)
  const commTotal = eng.commissioning.length || 1;
  const passedCount = eng.commissioning.filter((c) => c.passed).length;
  const commPct = Math.round((passedCount / commTotal) * 100);
  setBadge(
    $("comm-progress-pill"),
    passedCount === commTotal ? "ok" : "neutral",
    `${passedCount}/${eng.commissioning.length} Lulus`,
    passedCount === commTotal ? "check-circle" : null
  );
  setMetricText($("eng-comm-pct"), commPct, (v) => `${Math.round(v)}%`, 1);
  setProgressBar("comm-progressbar", "comm-bar-fill", commPct, "fill-ok");

  const commHost = $("commissioning-list");
  if (commHost) {
    if (!commHost._commRefs || commHost._commRefs.size !== eng.commissioning.length) {
      const refMap = new Map();
      const commNodes = eng.commissioning.map((c) => {
        const chkId = `comm-chk-${c.item_no}`;
        const chk = el("input", {
          type: "checkbox",
          id: chkId,
          checked: Boolean(c.passed),
          onChange: async () => {
            await api("/api/engineering/commissioning", "PATCH", {
              item_no: c.item_no,
              passed: chk.checked,
            });
            await refreshEngineering();
          },
        });
        refMap.set(c.item_no, { chk });
        return el(
          "label",
          { className: "check-item", for: chkId },
          chk,
          el(
            "div",
            null,
            el("strong", { text: `${c.item_no}. ${c.title}` }),
            el("div", { className: "check-item-sub", text: c.criteria })
          )
        );
      });
      commHost._commRefs = refMap;
      commHost.replaceChildren(...commNodes);
    } else {
      for (const c of eng.commissioning) {
        const slot = commHost._commRefs.get(c.item_no);
        if (slot) slot.chk.checked = Boolean(c.passed);
      }
    }
  }

  // Persistent Open Items Checklist (preserves keyboard Space/Tab focus!)
  const openTotal = eng.open_items.length || 1;
  const closedCount = eng.open_items.filter((o) => o.closed).length;
  const openPct = Math.round((closedCount / openTotal) * 100);
  setBadge(
    $("open-progress-pill"),
    closedCount === openTotal ? "ok" : "warn",
    `${closedCount}/${eng.open_items.length} Ditutup`,
    closedCount === openTotal ? "check-circle" : "alert-triangle"
  );
  setMetricText($("eng-open-pct"), openPct, (v) => `${Math.round(v)}%`, 1);
  setProgressBar("open-progressbar", "open-bar-fill", openPct, "fill-brand");

  $("nav-eng-badge").textContent = `${passedCount + closedCount}/${eng.commissioning.length + eng.open_items.length}`;

  const openHost = $("open-items-list");
  if (openHost) {
    if (!openHost._openRefs || openHost._openRefs.size !== eng.open_items.length) {
      const refMap = new Map();
      const openNodes = eng.open_items.map((o) => {
        const chkId = `open-chk-${o.item_no}`;
        const chk = el("input", {
          type: "checkbox",
          id: chkId,
          checked: Boolean(o.closed),
          onChange: async () => {
            await api("/api/engineering/open-items", "PATCH", {
              item_no: o.item_no,
              closed: chk.checked,
            });
            await refreshEngineering();
          },
        });
        refMap.set(o.item_no, { chk });
        return el(
          "label",
          { className: "check-item", for: chkId },
          chk,
          el(
            "div",
            null,
            el("strong", { text: `${o.item_no}. ${o.title}` }),
            el("div", { className: "check-item-sub", text: o.action_required })
          )
        );
      });
      openHost._openRefs = refMap;
      openHost.replaceChildren(...openNodes);
    } else {
      for (const o of eng.open_items) {
        const slot = openHost._openRefs.get(o.item_no);
        if (slot) slot.chk.checked = Boolean(o.closed);
      }
    }
  }

  // FMEA Table (read-only)
  const fmeaList = eng.fmea || [];
  const maxRpn = fmeaList.length ? Math.max(...fmeaList.map((f) => f.rpn)) : 0;
  const highRiskCount = fmeaList.filter((f) => f.rpn >= 200).length;
  setBadge($("eng-fmea-max"), highRiskCount > 0 ? "danger" : "warn", `RPN Maks ${maxRpn}`, "alert-triangle");
  $("eng-fmea-high-count").textContent = `${highRiskCount} Risiko Tinggi`;

  const fmeaTbody = $("fmea-tbody");
  if (fmeaTbody && !fmeaTbody._fmeaRendered) {
    const fmeaRows = fmeaList.map((f) => {
      const rpnBadge = el("span", { className: "badge" });
      setBadge(
        rpnBadge,
        f.rpn >= 200 ? "danger" : "warn",
        String(f.rpn),
        f.rpn >= 200 ? "octagon-alert" : "alert-triangle"
      );
      return el(
        "tr",
        null,
        el("td", null, el("strong", { text: f.failure_mode })),
        el("td", { text: f.impact }),
        el("td", { className: "num-col tabular", text: String(f.s) }),
        el("td", { className: "num-col tabular", text: String(f.o) }),
        el("td", { className: "num-col tabular", text: String(f.d) }),
        el("td", null, rpnBadge),
        el("td", { text: f.mitigation })
      );
    });
    fmeaTbody._fmeaRendered = true;
    fmeaTbody.replaceChildren(...fmeaRows);
  }
}

/* ==========================================================================
   Simulation Helpers & Command Palette (Ctrl+K Combobox)
   ========================================================================== */

async function applyScenarioPreset(presetKey) {
  const presetMeta = state.presets[presetKey];
  if (presetMeta && presetMeta.requested_ac_load_w !== undefined) {
    state.requestedAcLoadW = Number(presetMeta.requested_ac_load_w);
  }
  const res = await api("/api/sim/scenario", "POST", { preset: presetKey });
  if (res.ok && res.data.snapshot) {
    state.sldPinnedByUser = false;
    state.sldDismissedFaultKey = null;
    renderSnapshot(res.data.snapshot);
    syncSimSlidersFromSnap(res.data.snapshot);
    showToast(true, `Preset simulasi ${presetMeta?.label || presetKey} diterapkan.`);
    refreshEvents();
  } else {
    showToast(false, res.data?.error || "Gagal menerapkan skenario.");
  }
}

function syncSimSlidersFromSnap(snap) {
  if (!snap?.pv) return;
  $("sim-irr").value = String(snap.pv.irradiance_wm2);
  $("val-irr").textContent = String(snap.pv.irradiance_wm2);
  $("sim-cell-t").value = String(snap.pv.cell_temp_c);
  $("val-cell-t").textContent = String(snap.pv.cell_temp_c);
  $("sim-cold-t").value = String(snap.pv.cold_design_temp_c);
  $("val-cold-t").textContent = String(snap.pv.cold_design_temp_c);

  const acVal = Math.round(
    snap.inverter.overload_trip || snap.inverter.low_voltage_cutoff
      ? state.requestedAcLoadW
      : snap.inverter.ac_load_w
  );
  $("sim-ac-load").value = String(acVal);
  $("val-ac-load").textContent = String(acVal);

  $("sim-bat-t").value = String(snap.battery.temp_c);
  $("val-bat-t").textContent = String(snap.battery.temp_c);
  const roundedSoc = Math.round(snap.battery.soc_pct);
  $("sim-soc").value = String(roundedSoc);
  $("val-soc").textContent = String(roundedSoc);

  $("sched-start").value = String(snap.schedule.start_hour);
  $("sched-end").value = String(snap.schedule.end_hour);
  $("sched-now").value = String(snap.schedule.current_hour);
  updateSimThresholdHint();
}

function updateSimThresholdHint() {
  const hint = $("sim-threshold-hint");
  if (!hint) return;
  const ac = Number($("sim-ac-load").value);
  const bt = Number($("sim-bat-t").value);
  const soc = Number($("sim-soc").value);
  const warns = [];
  if (ac > 2000) warns.push(`Beban AC ${ac}W melampaui kapasitas 2.000W (akan memicu OVERLOAD TRIP).`);
  if (bt > 45) warns.push(`Suhu baterai ${bt}°C melampaui batas 45°C (akan memicu BMS Interlock).`);
  if (soc <= 20) warns.push(`SOC ${soc}% berada pada batas cut-off DoD 80% (inverter diputus).`);

  if (warns.length > 0) {
    hint.textContent = warns.join(" ");
    hint.classList.remove("hidden");
  } else {
    hint.classList.add("hidden");
  }
}

const COMMAND_ITEMS = [
  { id: "cmd-v-grid", label: "Buka Ringkasan Grid & SLD", cat: "Navigasi", run: () => switchView("grid") },
  { id: "cmd-v-us", label: "Buka Node Ultrasonik 3-Pole", cat: "Navigasi", run: () => switchView("ultrasonic") },
  { id: "cmd-v-sim", label: "Buka Lab Simulasi & Gangguan", cat: "Navigasi", run: () => switchView("simulator") },
  { id: "cmd-v-trials", label: "Buka Log Uji Efektivitas Lapangan", cat: "Navigasi", run: () => switchView("trials") },
  { id: "cmd-v-eng", label: "Buka Kesiapan Engineering & RAB", cat: "Navigasi", run: () => switchView("engineering") },
  { id: "cmd-e-fmea", label: "Lihat Matriks Risiko FMEA (Tabel 7)", cat: "Engineering", run: () => { switchView("engineering"); switchEngSubTab("fmea"); } },
  { id: "cmd-p-sunny", label: "Terapkan Skenario: Siang Cerah (Baseline)", cat: "Simulasi", run: () => applyScenarioPreset("SUNNY_NOON") },
  { id: "cmd-p-overload", label: "Terapkan Skenario: Pompa Overload (>2 kW)", cat: "Simulasi", run: () => applyScenarioPreset("PUMP_OVERLOAD") },
  { id: "cmd-p-overtemp", label: "Terapkan Skenario: Baterai Overtemp (>45°C)", cat: "Simulasi", run: () => applyScenarioPreset("BATTERY_OVERTEMP") },
  { id: "cmd-m-locked", label: "Set Mode Kendali: LOCKED_OFF", cat: "Kontrol", run: () => requestModeChange("LOCKED_OFF") },
  { id: "cmd-m-manual", label: "Set Mode Kendali: MANUAL", cat: "Kontrol", run: () => requestModeChange("MANUAL") },
  { id: "cmd-m-sched", label: "Set Mode Kendali: SCHEDULED", cat: "Kontrol", run: () => requestModeChange("SCHEDULED") },
  { id: "cmd-theme", label: "Ganti Tema Terang / Gelap SCADA", cat: "Tampilan", run: () => toggleTheme() },
];

function renderCommandList(query = "") {
  const q = query.trim().toLowerCase();
  state.cmdFiltered = COMMAND_ITEMS.filter(
    (c) => !q || c.label.toLowerCase().includes(q) || c.cat.toLowerCase().includes(q)
  );
  state.cmdActiveIndex = 0;
  syncCommandOptions();
}

function syncCommandOptions() {
  const listbox = $("cmd-listbox");
  const inp = $("cmd-input");
  if (!listbox || !inp) return;

  if (state.cmdFiltered.length === 0) {
    inp.removeAttribute("aria-activedescendant");
    listbox.replaceChildren(
      el("li", { role: "presentation", className: "cmd-empty", text: "Tidak ada perintah yang cocok." })
    );
    return;
  }

  const items = state.cmdFiltered.map((cmd, idx) => {
    const selected = idx === state.cmdActiveIndex;
    if (selected) inp.setAttribute("aria-activedescendant", cmd.id);
    return el(
      "li",
      {
        id: cmd.id,
        role: "option",
        "aria-selected": String(selected),
        className: "cmd-option",
        onClick: () => {
          closeDialog($("cmd-dialog"));
          cmd.run();
        },
      },
      el("span", { text: cmd.label }),
      el("span", { className: "cmd-option-cat", text: cmd.cat })
    );
  });

  listbox.replaceChildren(...items);
}

/* ==========================================================================
   Mode, Theme & Static Event Wiring
   ========================================================================== */

async function requestModeChange(mode) {
  const res = await api("/api/control/mode", "POST", { mode });
  if (res.data?.snapshot) renderSnapshot(res.data.snapshot);
  if (!res.ok && res.data?.decision) {
    showToast(false, `${res.data.decision.code}: ${res.data.decision.reason}`);
  } else if (res.ok) {
    showToast(true, `Mode sistem diubah ke ${mode}.`);
  }
  refreshEvents();
}

function toggleTheme() {
  const html = document.documentElement;
  const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
  html.setAttribute("data-theme", next);
  const isDark = next === "dark";
  $("theme-icon-moon").classList.toggle("hidden", isDark);
  $("theme-icon-sun").classList.toggle("hidden", !isDark);
  $("theme-toggle").setAttribute(
    "aria-label",
    isDark ? "Beralih ke mode tampilan terang" : "Ganti ke mode tampilan gelap SCADA"
  );
  try {
    localStorage.setItem("grid_ui_theme", next);
  } catch {
    // ignore storage quota errors
  }
}

function syncSidebarCollapseAria(collapsed) {
  const btn = $("sidebar-collapse-btn");
  if (!btn) return;
  btn.setAttribute("aria-expanded", String(!collapsed));
  btn.setAttribute(
    "aria-label",
    collapsed ? "Perluas bilah sisi navigasi" : "Ciutkan bilah sisi navigasi"
  );
}

function openTrialModal() {
  const errEl = $("trial-form-error");
  if (errEl) errEl.classList.add("hidden");
  [
    "trial-species",
    "trial-freq",
    "trial-spl",
    "trial-dist",
    "trial-weather",
    "trial-before",
    "trial-after",
    "trial-control",
  ].forEach((id) => {
    const inp = $(id);
    if (inp) inp.setAttribute("aria-invalid", "false");
  });
  openDialog($("trial-dialog"));
}

function wireStaticListeners() {
  // Restore persisted theme & sidebar state
  try {
    const savedTheme = localStorage.getItem("grid_ui_theme");
    if (savedTheme === "dark") toggleTheme();
    if (localStorage.getItem("grid_sidebar_collapsed") === "1") {
      document.body.classList.add("sidebar-collapsed");
      syncSidebarCollapseAria(true);
    }
  } catch {
    // ignore
  }

  // Primary Sidebar Navigation & Jump Links
  document.querySelectorAll(".sidebar-nav .nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });
  document.querySelectorAll("[data-mobile-view]").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.mobileView));
  });
  document.querySelectorAll("[data-jump-view]").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.jumpView));
  });

  // Sidebar Collapse Toggle
  $("sidebar-collapse-btn").addEventListener("click", () => {
    const collapsed = document.body.classList.toggle("sidebar-collapsed");
    syncSidebarCollapseAria(collapsed);
    try {
      localStorage.setItem("grid_sidebar_collapsed", collapsed ? "1" : "0");
    } catch {
      // ignore
    }
  });

  // Mobile Menu Drawer
  $("mobile-menu-btn").addEventListener("click", () => openDialog($("mobile-nav-dialog")));
  $("mobile-nav-close").addEventListener("click", () => closeDialog($("mobile-nav-dialog")));

  // Quick Scenario Drawer
  const openSimDrawer = () => openDialog($("sim-drawer"));
  $("quick-sim-open-btn").addEventListener("click", openSimDrawer);
  $("ribbon-sim-btn").addEventListener("click", openSimDrawer);
  $("sim-drawer-close").addEventListener("click", () => closeDialog($("sim-drawer")));
  $("drawer-full-sim-btn").addEventListener("click", () => {
    closeDialog($("sim-drawer"));
    switchView("simulator");
  });

  // Sync aria-expanded when native dialogs close via Escape + backdrop click
  ["estop-dialog", "trial-dialog", "sim-drawer", "cmd-dialog", "mobile-nav-dialog"].forEach((id) => {
    const dlg = $(id);
    if (!dlg) return;
    dlg.addEventListener("close", () => syncDialogTriggerAria(dlg, false));
    if (id !== "estop-dialog") {
      dlg.addEventListener("click", (e) => {
        if (e.target === dlg) closeDialog(dlg);
      });
    }
  });

  // Command Palette (Ctrl+K / Cmd+K)
  const openCmdPalette = () => {
    $("cmd-input").value = "";
    renderCommandList("");
    openDialog($("cmd-dialog"));
    $("cmd-input").focus();
  };
  $("cmd-open-btn").addEventListener("click", openCmdPalette);
  $("cmd-close-btn").addEventListener("click", () => closeDialog($("cmd-dialog")));

  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      openCmdPalette();
    }
  });

  $("cmd-input").addEventListener("input", (e) => renderCommandList(e.target.value));
  $("cmd-input").addEventListener("keydown", (e) => {
    const len = state.cmdFiltered.length;
    if (!len) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      state.cmdActiveIndex = (state.cmdActiveIndex + 1) % len;
      syncCommandOptions();
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      state.cmdActiveIndex = (state.cmdActiveIndex - 1 + len) % len;
      syncCommandOptions();
    } else if (e.key === "Enter") {
      e.preventDefault();
      const chosen = state.cmdFiltered[state.cmdActiveIndex];
      if (chosen) {
        closeDialog($("cmd-dialog"));
        chosen.run();
      }
    }
  });

  // Theme Toggle
  $("theme-toggle").addEventListener("click", toggleTheme);

  // Mode Segmented Control
  document.querySelectorAll("#mode-segmented .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => requestModeChange(btn.dataset.mode));
  });

  // E-Stop Trigger & Focus-Trapped Confirmation Dialog
  $("estop-btn").addEventListener("click", async () => {
    const res = await api("/api/control/estop", "POST", {
      action: "trigger",
      reason: "Emergency Stop ditekan dari Dashboard",
    });
    if (res.data?.snapshot) renderSnapshot(res.data.snapshot);
    showToast(false, "EMERGENCY STOP AKTIF: Semua aktuator ultrasonik diputus.");
    await refreshEvents();
  });

  $("estop-reset-open").addEventListener("click", () => openDialog($("estop-dialog")));
  $("estop-cancel-btn").addEventListener("click", () => closeDialog($("estop-dialog")));
  $("estop-close-x").addEventListener("click", () => closeDialog($("estop-dialog")));
  $("estop-confirm-btn").addEventListener("click", async () => {
    const res = await api("/api/control/estop", "POST", { action: "reset", confirm: true });
    closeDialog($("estop-dialog"));
    if (res.data?.snapshot) renderSnapshot(res.data.snapshot);
    showToast(true, "E-Stop direset. Sistem berada pada mode aman LOCKED_OFF.");
    await refreshEvents();
  });

  // Chart Series Filter (updates aria-pressed)
  document.querySelectorAll("#chart-filter-group .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.chartFilter = btn.dataset.chartFilter;
      document.querySelectorAll("#chart-filter-group .seg-btn").forEach((b) => {
        const active = b === btn;
        b.classList.toggle("active", active);
        b.setAttribute("aria-pressed", String(active));
      });
      renderTrendChart($("trend-chart-container"), state.history, state.chartFilter);
    });
  });

  // Audit Log Filter & Progressive Expand
  document.querySelectorAll("#event-filter-group .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => setEventSeverityFilter(btn.dataset.evSev));
  });
  $("events-expand-btn").addEventListener("click", () => {
    state.eventsExpanded = !state.eventsExpanded;
    renderEventsTable();
  });

  // Engineering Sub-Tabs (Click + Arrow Keys + Home/End)
  const engTabBtns = Array.from(document.querySelectorAll("[data-eng-tab]"));
  engTabBtns.forEach((btn, idx) => {
    btn.addEventListener("click", () => switchEngSubTab(btn.dataset.engTab));
    btn.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
        e.preventDefault();
        const nextIdx =
          e.key === "ArrowRight"
            ? (idx + 1) % engTabBtns.length
            : (idx - 1 + engTabBtns.length) % engTabBtns.length;
        engTabBtns[nextIdx].focus();
        switchEngSubTab(engTabBtns[nextIdx].dataset.engTab);
      }
    });
  });

  // Triangle Geometry Slider
  $("triangle-side-input").addEventListener("input", (e) => {
    const s = Number(e.target.value);
    $("triangle-side-label").textContent = `${s} m`;
    $("triangle-area-val").textContent = `${((Math.sqrt(3) / 4) * s * s).toFixed(2)} m²`;
  });
  $("triangle-side-input").addEventListener("change", async (e) => {
    const res = await api("/api/control/geometry", "POST", { triangle_side_m: Number(e.target.value) });
    if (res.data?.snapshot) renderSnapshot(res.data.snapshot);
  });

  // Schedule Form (Validated + live clear on input)
  ["sched-start", "sched-end", "sched-now"].forEach((id) => {
    $(id).addEventListener("input", () => {
      $(id).setAttribute("aria-invalid", "false");
    });
  });

  $("schedule-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errEl = $("schedule-form-error");
    const inputs = [$("sched-start"), $("sched-end"), $("sched-now")];
    let invalid = false;
    inputs.forEach((inp) => {
      const v = Number(inp.value);
      const bad = inp.value.trim() === "" || !Number.isInteger(v) || v < 0 || v > 23;
      inp.setAttribute("aria-invalid", String(bad));
      if (bad) invalid = true;
    });

    if (invalid) {
      errEl.textContent = "Jam mulai, selesai, dan jam simulasi harus berupa bilangan bulat 0–23.";
      errEl.classList.remove("hidden");
      return;
    }
    errEl.classList.add("hidden");

    const res = await api("/api/control/schedule", "POST", {
      start_hour: Number($("sched-start").value),
      end_hour: Number($("sched-end").value),
      current_hour: Number($("sched-now").value),
    });
    if (res.data?.snapshot) renderSnapshot(res.data.snapshot);
    showToast(true, "Jadwal operasi & jam simulasi berhasil diperbarui.");
  });

  // Field Trial Modal Form (Validated + clean reset on open + live clear on input)
  $("open-trial-modal-btn").addEventListener("click", openTrialModal);
  $("trial-close-x").addEventListener("click", () => closeDialog($("trial-dialog")));
  $("trial-cancel-btn").addEventListener("click", () => closeDialog($("trial-dialog")));

  [
    "trial-species",
    "trial-freq",
    "trial-spl",
    "trial-dist",
    "trial-weather",
    "trial-before",
    "trial-after",
    "trial-control",
  ].forEach((id) => {
    $(id).addEventListener("input", () => {
      $(id).setAttribute("aria-invalid", "false");
    });
  });

  $("trial-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errEl = $("trial-form-error");
    const spEl = $("trial-species");
    const fqEl = $("trial-freq");
    const splEl = $("trial-spl");
    const dstEl = $("trial-dist");
    const wtEl = $("trial-weather");
    const bfEl = $("trial-before");
    const afEl = $("trial-after");
    const ctEl = $("trial-control");

    const checks = [
      [spEl, spEl.value.trim().length < 2, "Nama spesies target wajib diisi (minimal 2 karakter)."],
      [fqEl, Number(fqEl.value) < 20 || Number(fqEl.value) > 60, "Frekuensi uji harus berada pada 20–60 kHz."],
      [splEl, Number(splEl.value) <= 0 || Number(splEl.value) > 150, "Nilai SPL harus berada pada rentang 1–150 dB."],
      [dstEl, Number(dstEl.value) <= 0, "Jarak pengamatan harus lebih besar dari 0 meter."],
      [wtEl, wtEl.value.trim().length < 2, "Kondisi cuaca wajib diisi."],
      [bfEl, Number(bfEl.value) < 0 || bfEl.value.trim() === "", "Populasi sebelum tidak boleh negatif."],
      [afEl, Number(afEl.value) < 0 || afEl.value.trim() === "", "Populasi sesudah tidak boleh negatif."],
      [ctEl, Number(ctEl.value) < 0 || ctEl.value.trim() === "", "Populasi petak kontrol tidak boleh negatif."],
    ];

    let firstError = null;
    for (const [inputNode, isBad, msg] of checks) {
      inputNode.setAttribute("aria-invalid", String(isBad));
      if (isBad && !firstError) firstError = msg;
    }

    if (firstError) {
      errEl.textContent = firstError;
      errEl.classList.remove("hidden");
      return;
    }
    errEl.classList.add("hidden");

    const res = await api("/api/field-trials", "POST", {
      species_target: spEl.value.trim(),
      freq_khz: Number(fqEl.value),
      spl_db: Number(splEl.value),
      distance_m: Number(dstEl.value),
      weather: wtEl.value.trim(),
      pest_before: Number(bfEl.value),
      pest_after_treatment: Number(afEl.value),
      pest_control_plot: Number(ctEl.value),
      notes: $("trial-notes").value.trim(),
    });

    if (res.ok) {
      spEl.value = "";
      $("trial-notes").value = "";
      closeDialog($("trial-dialog"));
      showToast(true, "Data uji efektivitas lapangan berhasil dicatat.");
      await refreshTrials();
    } else {
      errEl.textContent = res.data?.error || "Gagal menyimpan data uji lapangan.";
      errEl.classList.remove("hidden");
    }
  });

  // Simulation Presets (both in Lab view and Quick Drawer)
  document.querySelectorAll(".preset-btn").forEach((btn) => {
    btn.addEventListener("click", () => applyScenarioPreset(btn.dataset.preset));
  });

  // Simulation Sliders
  const sliderBindings = [
    ["sim-irr", "val-irr"],
    ["sim-cell-t", "val-cell-t"],
    ["sim-cold-t", "val-cold-t"],
    ["sim-ac-load", "val-ac-load"],
    ["sim-bat-t", "val-bat-t"],
    ["sim-soc", "val-soc"],
  ];
  sliderBindings.forEach(([inpId, lblId]) => {
    $(inpId).addEventListener("input", () => {
      $(lblId).textContent = $(inpId).value;
      updateSimThresholdHint();
    });
  });

  $("sim-params-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const reqLoad = Number($("sim-ac-load").value);
    state.requestedAcLoadW = reqLoad;
    const res = await api("/api/sim/scenario", "POST", {
      irradiance_wm2: Number($("sim-irr").value),
      cell_temp_c: Number($("sim-cell-t").value),
      cold_design_temp_c: Number($("sim-cold-t").value),
      requested_ac_load_w: reqLoad,
      battery_temp_c: Number($("sim-bat-t").value),
      soc_pct: Number($("sim-soc").value),
    });
    if (res.ok && res.data?.snapshot) {
      state.sldPinnedByUser = false;
      state.sldDismissedFaultKey = null;
      renderSnapshot(res.data.snapshot);
      syncSimSlidersFromSnap(res.data.snapshot);
      showToast(true, "Parameter simulasi fisika diterapkan.");
      refreshEvents();
    }
  });

  // BMS 4x12V Series Verification Checkbox
  $("series-verified-toggle").addEventListener("change", async (e) => {
    const res = await api("/api/sim/scenario", "POST", {
      series_verified_by_vendor: e.target.checked,
    });
    if (res.data?.snapshot) renderSnapshot(res.data.snapshot);
    showToast(
      true,
      e.target.checked
        ? "Status verifikasi seri 4×12V ditandai terverifikasi."
        : "Status verifikasi seri 4×12V dikembalikan ke menunggu vendor."
    );
  });
}

/* ==========================================================================
   SSE Live Stream & Parallel Initial Bootstrap (No Client Waterfall)
   ========================================================================== */

function connectStream() {
  const badge = $("stream-badge");
  const dot = $("stream-dot");
  if (typeof EventSource !== "function") return;

  const es = new EventSource("/api/stream");
  es.onopen = () => {
    badge.textContent = "LIVE 1 Hz SSE";
    dot.className = "status-dot dot-ok";
  };
  es.onmessage = (ev) => {
    try {
      const snap = JSON.parse(ev.data);
      renderSnapshot(snap);
    } catch {
      // ignore malformed SSE frame
    }
  };
  es.onerror = () => {
    badge.textContent = "Menyambung ulang...";
    dot.className = "status-dot dot-warn";
  };
}

async function bootstrapData() {
  // Single parallel bootstrap · zero sequential client request waterfall
  const [cur, hist, presetsRes] = await Promise.all([
    api("/api/telemetry/current"),
    api("/api/telemetry/history?limit=90"),
    api("/api/sim/presets"),
    refreshEvents(),
    refreshTrials(),
    refreshEngineering(),
  ]);

  if (presetsRes.ok && presetsRes.data?.presets) {
    state.presets = presetsRes.data.presets;
  }

  if (hist.ok && Array.isArray(hist.data.samples)) {
    state.history = hist.data.samples;
  }

  if (cur.ok && cur.data?.pv) {
    renderSnapshot(cur.data);
    syncSimSlidersFromSnap(cur.data);
    return;
  }

  // Actionable error + retry state if initial bootstrap fails
  if (!state.snapshot) {
    renderTrendChart($("trend-chart-container"), state.history, state.chartFilter);
    const sldHost = $("sld-container");
    if (sldHost) {
      sldHost._sldRefs = null;
      sldHost.replaceChildren(
        el(
          "div",
          { className: "empty-state" },
          icon("alert-triangle", 22),
          el("p", { className: "empty-title", text: "Gagal memuat telemetri awal" }),
          el("p", {
            className: "empty-desc",
            text: "Pastikan server lokal Python (run_local.py) sedang berjalan pada port aktif.",
          }),
          el(
            "button",
            {
              type: "button",
              className: "btn btn-primary btn-sm",
              onClick: () => bootstrapData(),
            },
            "Muat Ulang Data"
          )
        )
      );
    }
  }
}

async function init() {
  wireStaticListeners();
  await bootstrapData();
  connectStream();
  setInterval(refreshEvents, 5000);
}

init();
