/** Safe DOM/SVG element builders, unified stroke icon set, and reduced-motion helpers. */

const SVG_NS = "http://www.w3.org/2000/svg";

export function prefersReducedMotion() {
  return typeof window !== "undefined" &&
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export function el(tag, attrs = null, ...children) {
  const node = document.createElement(tag);
  if (attrs) {
    for (const [k, v] of Object.entries(attrs)) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "className") {
        node.className = v;
      } else if (k === "value") {
        node.value = String(v);
        node.setAttribute("value", String(v));
      } else if (k === "checked") {
        node.checked = Boolean(v);
        if (v) node.setAttribute("checked", "");
      } else if (k === "text") {
        node.textContent = String(v);
      } else if (k === "dataset" && typeof v === "object") {
        for (const [dk, dv] of Object.entries(v)) {
          if (dv !== undefined && dv !== null) node.dataset[dk] = String(dv);
        }
      } else if (k === "style" && typeof v === "object") {
        for (const [sk, sv] of Object.entries(v)) {
          node.style.setProperty(sk, String(sv));
        }
      } else if (k.startsWith("on") && typeof v === "function") {
        node.addEventListener(k.slice(2).toLowerCase(), v);
      } else if (v === true) {
        node.setAttribute(k, "");
      } else {
        node.setAttribute(k, String(v));
      }
    }
  }
  appendChildren(node, children);
  return node;
}

export function svg(tag, attrs = null, ...children) {
  const node = document.createElementNS(SVG_NS, tag);
  if (attrs) {
    for (const [k, v] of Object.entries(attrs)) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "className") {
        node.setAttribute("class", String(v));
      } else if (k === "text") {
        node.textContent = String(v);
      } else {
        node.setAttribute(k, String(v));
      }
    }
  }
  appendChildren(node, children);
  return node;
}

function appendChildren(parent, children) {
  for (const child of children) {
    if (child === null || child === undefined || child === false) continue;
    if (Array.isArray(child)) {
      appendChildren(parent, child);
    } else if (typeof child === "string" || typeof child === "number") {
      parent.appendChild(document.createTextNode(String(child)));
    } else {
      parent.appendChild(child);
    }
  }
}

/** Single unified 24x24 geometric stroke icon set (stroke-width 1.75, round caps/joins). */
const ICON_PATHS = {
  grid: [
    ["rect", { x: 3, y: 3, width: 8, height: 8, rx: 1.5 }],
    ["rect", { x: 13, y: 3, width: 8, height: 5, rx: 1.5 }],
    ["rect", { x: 13, y: 10, width: 8, height: 11, rx: 1.5 }],
    ["rect", { x: 3, y: 13, width: 8, height: 8, rx: 1.5 }],
  ],
  radio: [
    ["circle", { cx: 12, cy: 12, r: 2 }],
    ["path", { d: "M16.24 7.76a6 6 0 0 1 0 8.49" }],
    ["path", { d: "M7.76 16.24a6 6 0 0 1 0-8.49" }],
    ["path", { d: "M19.07 4.93a10 10 0 0 1 0 14.14" }],
    ["path", { d: "M4.93 19.07a10 10 0 0 1 0-14.14" }],
  ],
  sliders: [
    ["line", { x1: 4, y1: 6, x2: 20, y2: 6 }],
    ["line", { x1: 4, y1: 12, x2: 20, y2: 12 }],
    ["line", { x1: 4, y1: 18, x2: 20, y2: 18 }],
    ["circle", { cx: 9, cy: 6, r: 2 }],
    ["circle", { cx: 15, cy: 12, r: 2 }],
    ["circle", { cx: 10, cy: 18, r: 2 }],
  ],
  clipboard: [
    ["rect", { x: 8, y: 2, width: 8, height: 4, rx: 1 }],
    ["path", { d: "M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2" }],
    ["path", { d: "M9 12h6" }],
    ["path", { d: "M9 16h4" }],
  ],
  shield: [
    ["path", { d: "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" }],
    ["path", { d: "m9 12 2 2 4-4" }],
  ],
  sun: [
    ["circle", { cx: 12, cy: 12, r: 4 }],
    ["path", { d: "M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" }],
  ],
  moon: [
    ["path", { d: "M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z" }],
  ],
  "octagon-alert": [
    ["polygon", { points: "7.86 2 16.14 2 22 7.86 22 16.14 16.14 22 7.86 22 2 16.14 2 7.86 7.86 2" }],
    ["line", { x1: 12, y1: 8, x2: 12, y2: 12 }],
    ["line", { x1: 12, y1: 16, x2: 12.01, y2: 16 }],
  ],
  "alert-triangle": [
    ["path", { d: "m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z" }],
    ["line", { x1: 12, y1: 9, x2: 12, y2: 13 }],
    ["line", { x1: 12, y1: 17, x2: 12.01, y2: 17 }],
  ],
  "check-circle": [
    ["circle", { cx: 12, cy: 12, r: 9 }],
    ["path", { d: "m8.5 12.5 2.3 2.3 4.7-4.8" }],
  ],
  "x-circle": [
    ["circle", { cx: 12, cy: 12, r: 9 }],
    ["path", { d: "m15 9-6 6M9 9l6 6" }],
  ],
  info: [
    ["circle", { cx: 12, cy: 12, r: 9 }],
    ["line", { x1: 12, y1: 16, x2: 12, y2: 12 }],
    ["line", { x1: 12, y1: 8, x2: 12.01, y2: 8 }],
  ],
  search: [
    ["circle", { cx: 11, cy: 11, r: 7 }],
    ["path", { d: "m20 20-3.5-3.5" }],
  ],
  menu: [
    ["line", { x1: 4, y1: 7, x2: 20, y2: 7 }],
    ["line", { x1: 4, y1: 12, x2: 20, y2: 12 }],
    ["line", { x1: 4, y1: 17, x2: 20, y2: 17 }],
  ],
  "panel-left": [
    ["rect", { x: 3, y: 3, width: 18, height: 18, rx: 2 }],
    ["line", { x1: 9, y1: 3, x2: 9, y2: 21 }],
  ],
  plus: [
    ["line", { x1: 12, y1: 5, x2: 12, y2: 19 }],
    ["line", { x1: 5, y1: 12, x2: 19, y2: 12 }],
  ],
  "chevron-right": [
    ["path", { d: "m9 18 6-6-6-6" }],
  ],
  "chevron-down": [
    ["path", { d: "m6 9 6 6 6-6" }],
  ],
  x: [
    ["path", { d: "M18 6 6 18M6 6l12 12" }],
  ],
  zap: [
    ["polygon", { points: "13 2 3 14 12 14 11 22 21 10 12 10 13 2" }],
  ],
  battery: [
    ["rect", { x: 2, y: 7, width: 16, height: 10, rx: 2 }],
    ["line", { x1: 22, y1: 11, x2: 22, y2: 13 }],
    ["line", { x1: 6, y1: 11, x2: 6, y2: 13 }],
    ["line", { x1: 10, y1: 11, x2: 10, y2: 13 }],
  ],
  cpu: [
    ["rect", { x: 6, y: 6, width: 12, height: 12, rx: 2 }],
    ["rect", { x: 9, y: 9, width: 6, height: 6, rx: 1 }],
    ["path", { d: "M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4" }],
  ],
  thermometer: [
    ["path", { d: "M14 4v10.54a4 4 0 1 1-4 0V4a2 2 0 0 1 4 0Z" }],
  ],
  clock: [
    ["circle", { cx: 12, cy: 12, r: 9 }],
    ["polyline", { points: "12 7 12 12 15.5 14" }],
  ],
  link: [
    ["path", { d: "M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71" }],
    ["path", { d: "M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71" }],
  ],
  "link-off": [
    ["path", { d: "m2 2 20 20" }],
    ["path", { d: "M18.84 12.25 20 11.1a5 5 0 0 0-7.07-7.07l-1.15 1.15" }],
    ["path", { d: "M5.16 11.75 4 12.9a5 5 0 0 0 7.07 7.07l1.15-1.15" }],
  ],
  "arrow-up-right": [
    ["path", { d: "M7 17 17 7M8 7h9v9" }],
  ],
  "arrow-down-right": [
    ["path", { d: "m7 7 10 10M17 8v9H8" }],
  ],
};

export function icon(name, size = 16, className = "") {
  const shapes = ICON_PATHS[name] || ICON_PATHS.info;
  return svg(
    "svg",
    {
      viewBox: "0 0 24 24",
      width: size,
      height: size,
      fill: "none",
      stroke: "currentColor",
      "stroke-width": "1.75",
      "stroke-linecap": "round",
      "stroke-linejoin": "round",
      "aria-hidden": "true",
      className: className ? `ui-icon ${className}` : "ui-icon",
    },
    shapes.map(([tag, attrs]) => svg(tag, attrs))
  );
}

/** Smooth 200ms count-up interpolation for noticeable metric transitions (static under reduced motion). */
export function setMetricText(node, targetValue, formatter, threshold = 5) {
  if (!node) return;
  const prevRaw = node.dataset.metricVal;
  const prev = prevRaw !== undefined ? Number(prevRaw) : null;
  node.dataset.metricVal = String(targetValue);

  if (
    prev === null ||
    Number.isNaN(prev) ||
    prefersReducedMotion() ||
    typeof requestAnimationFrame !== "function" ||
    Math.abs(targetValue - prev) < threshold
  ) {
    node.textContent = formatter(targetValue);
    return;
  }

  if (node._animFrame) cancelAnimationFrame(node._animFrame);
  const start = performance.now();
  const duration = 200;

  const step = (now) => {
    const t = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - t, 3); // cubic ease-out
    const cur = prev + (targetValue - prev) * eased;
    node.textContent = formatter(cur);
    if (t < 1) {
      node._animFrame = requestAnimationFrame(step);
    } else {
      node.textContent = formatter(targetValue);
      node._animFrame = null;
    }
  };
  node._animFrame = requestAnimationFrame(step);
}
