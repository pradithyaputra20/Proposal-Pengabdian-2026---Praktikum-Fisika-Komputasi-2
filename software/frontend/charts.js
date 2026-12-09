/** Safe DOM interactive multi-series SVG telemetry chart & KPI sparklines. */

import { el, svg, icon } from "./dom.js";

const fmtClock = (ts) =>
  ts ? new Date(ts * 1000).toLocaleTimeString("id-ID", { hour12: false }) : "--:--:--";

export function renderTrendChart(container, samples, filterMode = "all") {
  if (!container) return;

  if (!samples || samples.length === 0) {
    container._chartRefs = null;
    container.replaceChildren(
      el(
        "div",
        { className: "empty-state compact-empty" },
        icon("info", 20),
        el("p", { className: "empty-title", text: "Menunggu aliran sampel telemetri" }),
        el("p", { className: "empty-desc", text: "Server lokal mengirim pembacaan 1 Hz begitu koneksi SSE aktif." })
      )
    );
    return;
  }

  if (!container._chartRefs) {
    container._chartRefs = buildChartDOM(container);
  }

  const refs = container._chartRefs;
  refs.samples = samples;
  refs.filterMode = filterMode;

  const w = 640;
  const h = 216;
  const padL = 46;
  const padR = 40;
  const padT = 14;
  const padB = 24;
  const innerW = w - padL - padR;
  const innerH = h - padT - padB;

  const rawMaxPower = Math.max(2000, ...samples.map((s) => Math.max(s.pv_w || 0, s.ac_load_w || 0)));
  const maxPower = Math.ceil(rawMaxPower / 500) * 500;
  const count = samples.length;

  const xFor = (idx) => (count <= 1 ? padL + innerW : padL + (idx / (count - 1)) * innerW);
  const yPower = (val) => padT + innerH - (Math.max(0, val || 0) / maxPower) * innerH;
  const ySoc = (val) => padT + innerH - (Math.max(0, Math.min(100, val || 0)) / 100) * innerH;

  refs.geom = { w, h, padL, padR, padT, padB, innerW, innerH, maxPower, xFor, yPower, ySoc };

  // Update horizontal grid labels
  const fractions = [0, 0.25, 0.5, 0.75, 1];
  fractions.forEach((f, idx) => {
    const y = padT + innerH * (1 - f);
    const g = refs.gridRows[idx];
    g.line.setAttribute("x1", String(padL));
    g.line.setAttribute("x2", String(w - padR));
    g.line.setAttribute("y1", y.toFixed(1));
    g.line.setAttribute("y2", y.toFixed(1));
    g.leftLabel.setAttribute("x", String(padL - 8));
    g.leftLabel.setAttribute("y", (y + 3.5).toFixed(1));
    g.leftLabel.textContent = filterMode === "soc" ? "" : `${Math.round(maxPower * f)}W`;
    g.rightLabel.setAttribute("x", String(w - padR + 8));
    g.rightLabel.setAttribute("y", (y + 3.5).toFixed(1));
    g.rightLabel.textContent = filterMode === "power" ? "" : `${Math.round(100 * f)}%`;
  });

  const buildPath = (fnVal, yFn) => {
    if (count === 1) {
      const y = yFn(fnVal(samples[0])).toFixed(1);
      return `M${padL.toFixed(1)},${y} L${(padL + innerW).toFixed(1)},${y}`;
    }
    return samples
      .map((s, i) => `${i === 0 ? "M" : "L"}${xFor(i).toFixed(1)},${yFn(fnVal(s)).toFixed(1)}`)
      .join(" ");
  };

  const pvD = buildPath((s) => s.pv_w, yPower);
  const loadD = buildPath((s) => s.ac_load_w, yPower);
  const socD = buildPath((s) => s.battery_soc_pct, ySoc);

  const showPower = filterMode === "all" || filterMode === "power";
  const showSoc = filterMode === "all" || filterMode === "soc";

  if (showPower && count >= 1) {
    const firstX = (count === 1 ? padL : xFor(0)).toFixed(1);
    const lastX = xFor(count - 1).toFixed(1);
    const baseY = (padT + innerH).toFixed(1);
    refs.pvArea.setAttribute("d", `${pvD} L${lastX},${baseY} L${firstX},${baseY} Z`);
    refs.pvArea.setAttribute("visibility", "visible");
  } else {
    refs.pvArea.setAttribute("visibility", "hidden");
  }

  refs.pvPath.setAttribute("d", pvD);
  refs.pvPath.setAttribute("visibility", showPower ? "visible" : "hidden");

  refs.loadPath.setAttribute("d", loadD);
  refs.loadPath.setAttribute("visibility", showPower ? "visible" : "hidden");

  refs.socPath.setAttribute("d", socD);
  refs.socPath.setAttribute("visibility", showSoc ? "visible" : "hidden");

  refs.footLeft.textContent = count > 1 ? fmtClock(samples[0].ts) : "Awal";
  refs.footRight.textContent = `${fmtClock(samples[count - 1].ts)} (${count} sampel)`;

  const latest = samples[count - 1];
  refs.svgRoot.setAttribute(
    "aria-label",
    `Grafik tren real-time ${count} sampel. Terbaru PV ${Math.round(latest.pv_w || 0)} Watt, Beban AC ${Math.round(latest.ac_load_w || 0)} Watt, SOC Baterai ${(latest.battery_soc_pct || 0).toFixed(1)} persen.`
  );

  const activeIdx =
    refs.hoverIdx !== null && refs.hoverIdx < count ? refs.hoverIdx : count - 1;
  updateCrosshair(refs, activeIdx, refs.hoverIdx !== null);
}

function buildChartDOM(container) {
  const readoutTime = el("span", { className: "chart-ro-time tabular", text: "--:--:--" });
  const readoutPv = el("span", { className: "chart-ro-item ro-pv tabular", text: "PV: -- W" });
  const readoutLoad = el("span", { className: "chart-ro-item ro-load tabular", text: "AC: -- W" });
  const readoutSoc = el("span", { className: "chart-ro-item ro-soc tabular", text: "SOC: --%" });

  const readoutBar = el(
    "div",
    { className: "chart-readout-bar" },
    readoutTime,
    el("div", { className: "chart-ro-metrics" }, readoutPv, readoutLoad, readoutSoc)
  );

  const gridRows = [0, 1, 2, 3, 4].map(() => {
    const line = svg("line", { className: "chart-grid-line" });
    const leftLabel = svg("text", { "text-anchor": "end", className: "chart-axis-text tabular" });
    const rightLabel = svg("text", { "text-anchor": "start", className: "chart-axis-text chart-axis-soc tabular" });
    return { line, leftLabel, rightLabel };
  });

  const pvArea = svg("path", { className: "chart-area-pv" });
  const pvPath = svg("path", { className: "chart-line-pv" });
  const loadPath = svg("path", { className: "chart-line-load" });
  const socPath = svg("path", { className: "chart-line-soc" });

  const crossLine = svg("line", { y1: 14, y2: 192, className: "chart-crosshair", visibility: "hidden" });
  const dotPv = svg("circle", { r: 4, className: "chart-dot dot-pv", visibility: "hidden" });
  const dotLoad = svg("circle", { r: 3.5, className: "chart-dot dot-load", visibility: "hidden" });
  const dotSoc = svg("circle", { r: 3.5, className: "chart-dot dot-soc", visibility: "hidden" });

  const footLeft = svg("text", { x: 46, y: 210, "text-anchor": "start", className: "chart-axis-text tabular" });
  const footRight = svg("text", { x: 600, y: 210, "text-anchor": "end", className: "chart-axis-text tabular" });

  const hitRect = svg("rect", {
    x: 46,
    y: 14,
    width: 554,
    height: 178,
    fill: "transparent",
    className: "chart-hit-surface",
  });

  const svgRoot = svg(
    "svg",
    {
      viewBox: "0 0 640 216",
      role: "img",
      tabindex: "0",
      "aria-label": "Grafik tren telemetri",
      className: "chart-svg",
    },
    gridRows.map((r) => [r.line, r.leftLabel, r.rightLabel]),
    pvArea,
    pvPath,
    loadPath,
    socPath,
    crossLine,
    dotPv,
    dotLoad,
    dotSoc,
    footLeft,
    footRight,
    hitRect
  );

  const refs = {
    svgRoot,
    readoutTime,
    readoutPv,
    readoutLoad,
    readoutSoc,
    gridRows,
    pvArea,
    pvPath,
    loadPath,
    socPath,
    crossLine,
    dotPv,
    dotLoad,
    dotSoc,
    footLeft,
    footRight,
    samples: [],
    filterMode: "all",
    hoverIdx: null,
    geom: null,
  };

  const idxFromClientX = (clientX) => {
    if (!refs.geom || refs.samples.length === 0) return null;
    const rect = svgRoot.getBoundingClientRect();
    if (!rect.width) return null;
    const svgX = ((clientX - rect.left) / rect.width) * refs.geom.w;
    const clamped = Math.max(refs.geom.padL, Math.min(refs.geom.w - refs.geom.padR, svgX));
    const ratio = (clamped - refs.geom.padL) / refs.geom.innerW;
    return Math.round(ratio * Math.max(0, refs.samples.length - 1));
  };

  svgRoot.addEventListener("pointermove", (e) => {
    const idx = idxFromClientX(e.clientX);
    if (idx !== null) {
      refs.hoverIdx = idx;
      updateCrosshair(refs, idx, true);
    }
  });

  svgRoot.addEventListener("pointerleave", () => {
    refs.hoverIdx = null;
    if (refs.samples.length > 0) {
      updateCrosshair(refs, refs.samples.length - 1, false);
    }
  });

  svgRoot.addEventListener("keydown", (e) => {
    if (!refs.samples.length) return;
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      e.preventDefault();
      const cur = refs.hoverIdx !== null ? refs.hoverIdx : refs.samples.length - 1;
      const next =
        e.key === "ArrowLeft"
          ? Math.max(0, cur - 1)
          : Math.min(refs.samples.length - 1, cur + 1);
      refs.hoverIdx = next;
      updateCrosshair(refs, next, true);
    } else if (e.key === "Escape") {
      refs.hoverIdx = null;
      updateCrosshair(refs, refs.samples.length - 1, false);
    }
  });

  const wrapper = el("div", { className: "chart-shell" }, readoutBar, svgRoot);
  container.replaceChildren(wrapper);
  return refs;
}

function updateCrosshair(refs, idx, showGuide) {
  const s = refs.samples[idx];
  if (!s || !refs.geom) return;
  const { xFor, yPower, ySoc } = refs.geom;
  const x = xFor(idx);

  refs.readoutTime.textContent = `${showGuide ? "Inspeksi" : "Terbaru"} · ${fmtClock(s.ts)}`;
  refs.readoutPv.textContent = `PV ${Math.round(s.pv_w || 0)} W`;
  refs.readoutLoad.textContent = `Beban ${Math.round(s.ac_load_w || 0)} W`;
  refs.readoutSoc.textContent = `SOC ${(s.battery_soc_pct || 0).toFixed(1)}%`;

  const showPower = refs.filterMode === "all" || refs.filterMode === "power";
  const showSoc = refs.filterMode === "all" || refs.filterMode === "soc";

  if (!showGuide) {
    refs.crossLine.setAttribute("visibility", "hidden");
    refs.dotPv.setAttribute("visibility", "hidden");
    refs.dotLoad.setAttribute("visibility", "hidden");
    refs.dotSoc.setAttribute("visibility", "hidden");
    return;
  }

  refs.crossLine.setAttribute("x1", x.toFixed(1));
  refs.crossLine.setAttribute("x2", x.toFixed(1));
  refs.crossLine.setAttribute("visibility", "visible");

  refs.dotPv.setAttribute("cx", x.toFixed(1));
  refs.dotPv.setAttribute("cy", yPower(s.pv_w).toFixed(1));
  refs.dotPv.setAttribute("visibility", showPower ? "visible" : "hidden");

  refs.dotLoad.setAttribute("cx", x.toFixed(1));
  refs.dotLoad.setAttribute("cy", yPower(s.ac_load_w).toFixed(1));
  refs.dotLoad.setAttribute("visibility", showPower ? "visible" : "hidden");

  refs.dotSoc.setAttribute("cx", x.toFixed(1));
  refs.dotSoc.setAttribute("cy", ySoc(s.battery_soc_pct).toFixed(1));
  refs.dotSoc.setAttribute("visibility", showSoc ? "visible" : "hidden");
}

/** Compact inline KPI sparkline (aria-hidden, explicit numeric domain). */
export function renderSparkline(container, values, maxFloor = 100, toneClass = "spark-brand") {
  if (!container) return;
  if (!values || values.length < 2) {
    container.replaceChildren();
    return;
  }
  const w = 128;
  const h = 30;
  const maxVal = Math.max(maxFloor, ...values);
  const count = values.length;
  const xFor = (i) => (i / (count - 1)) * w;
  const yFor = (v) => 3 + (h - 6) * (1 - Math.max(0, v) / maxVal);
  const d = values.map((v, i) => `${i === 0 ? "M" : "L"}${xFor(i).toFixed(1)},${yFor(v).toFixed(1)}`).join(" ");

  if (!container._sparkPath) {
    const path = svg("path", { d, className: `spark-line ${toneClass}` });
    const root = svg(
      "svg",
      { viewBox: `0 0 ${w} ${h}`, className: "spark-svg", "aria-hidden": "true" },
      path
    );
    container._sparkPath = path;
    container.replaceChildren(root);
  } else {
    container._sparkPath.setAttribute("d", d);
    container._sparkPath.setAttribute("class", `spark-line ${toneClass}`);
  }
}
