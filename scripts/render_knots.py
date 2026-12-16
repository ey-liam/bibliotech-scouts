"""Generador editorial 3D Z-sorted para diagramas paso a paso de nudos y amarres Scout."""

from pathlib import Path
import asyncio
from PIL import Image
from playwright.async_api import async_playwright

OUT_DIR = Path(r"C:\Users\liamc\bibliotech-scouts\img\knots")
FISH_SRC = Path(
    r"C:\Users\liamc\.gemini\antigravity\brain\dc865d9a-effc-4438-a5e0-8b8b7edae51e\fishermans_knot_diagram_v2_1797380067305.jpg"
)

HTML_RENDERER = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: #f8fafc; overflow: hidden; }
  canvas { display: block; width: 2100px; height: 1100px; }
</style>
</head>
<body>
<canvas id="c" width="2100" height="1100"></canvas>
<script>
const PALETTES = {
  purple: {
    outline: "#3b1764",
    hi: "#b794f4",
    mid: "#7c3aed",
    lo: "#4c1d95",
    braidLight: "rgba(245, 243, 255, 0.34)",
    braidDark: "rgba(46, 16, 101, 0.34)",
    shadow: "rgba(15, 23, 42, 0.22)",
  },
  gold: {
    outline: "#713f12",
    hi: "#fde047",
    mid: "#eab308",
    lo: "#a16207",
    braidLight: "rgba(254, 249, 195, 0.42)",
    braidDark: "rgba(113, 63, 18, 0.32)",
    shadow: "rgba(15, 23, 42, 0.22)",
  },
  wood: {
    outline: "#451a03",
    hi: "#d99b52",
    mid: "#b07136",
    lo: "#78471d",
    grain: "rgba(92, 45, 12, 0.22)",
    endCapLight: "#e6b87d",
    endCapRing: "#8c5324",
    shadow: "rgba(15, 23, 42, 0.22)",
  },
};

function mixHex(h1, h2, t) {
  const c1 = [parseInt(h1.slice(1,3),16), parseInt(h1.slice(3,5),16), parseInt(h1.slice(5,7),16)];
  const c2 = [parseInt(h2.slice(1,3),16), parseInt(h2.slice(3,5),16), parseInt(h2.slice(5,7),16)];
  const r = Math.round(c1[0] + (c2[0] - c1[0]) * t);
  const g = Math.round(c1[1] + (c2[1] - c1[1]) * t);
  const b = Math.round(c1[2] + (c2[2] - c1[2]) * t);
  return `rgb(${r},${g},${b})`;
}

function catmullRom3D(pts, closed = false) {
  if (pts.length < 2) return pts;
  const p = closed
    ? [pts[pts.length - 1], ...pts, pts[0], pts[1]]
    : [
        [2 * pts[0][0] - pts[1][0], 2 * pts[0][1] - pts[1][1], 2 * pts[0][2] - pts[1][2]],
        ...pts,
        [2 * pts[pts.length - 1][0] - pts[pts.length - 2][0], 2 * pts[pts.length - 1][1] - pts[pts.length - 2][1], 2 * pts[pts.length - 1][2] - pts[pts.length - 2][2]],
      ];

  const dense = [];
  for (let i = 1; i < p.length - 2; i++) {
    const p0 = p[i - 1], p1 = p[i], p2 = p[i + 1], p3 = p[i + 2];
    const dist = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
    const steps = Math.max(8, Math.ceil(dist / 2.2));
    for (let s = 0; s < steps; s++) {
      const t = s / steps;
      const t2 = t * t, t3 = t2 * t;
      const x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3);
      const y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3);
      const z = 0.5 * ((2 * p1[2]) + (-p0[2] + p2[2]) * t + (2 * p0[2] - 5 * p1[2] + 4 * p2[2] - p3[2]) * t2 + (-p0[2] + 3 * p1[2] - 3 * p2[2] + p3[2]) * t3);
      dense.push([x, y, z]);
    }
  }
  dense.push(p[p.length - 2]);
  return dense;
}

function buildRopeSegments(ox, oy, pts, opts = {}) {
  const { radius = 20, palette = "purple", splitAt = null, splitTo = "gold", closed = false, capStart = true, capEnd = true } = opts;
  const dense = catmullRom3D(pts.map(([x, y, z]) => [ox + x, oy + y, z]), closed);
  const n = dense.length;
  if (n < 2) return [];

  // Compute smooth vertex normals
  const norms = [];
  let accDist = [0];
  for (let i = 0; i < n; i++) {
    const prev = dense[i === 0 ? (closed ? n - 2 : 0) : i - 1];
    const next = dense[i === n - 1 ? (closed ? 1 : n - 1) : i + 1];
    let tx = next[0] - prev[0];
    let ty = next[1] - prev[1];
    const len = Math.hypot(tx, ty) || 1;
    tx /= len; ty /= len;
    norms.push([-ty, tx, tx, ty]);
    if (i > 0) accDist.push(accDist[i - 1] + Math.hypot(dense[i][0] - dense[i - 1][0], dense[i][1] - dense[i - 1][1]));
  }
  const totalLen = accDist[n - 1] || 1;

  const segs = [];
  for (let i = 0; i < n - 1; i++) {
    const a = dense[i], b = dense[i + 1];
    const na = norms[i], nb = norms[i + 1];
    const zMid = 0.5 * (a[2] + b[2]);
    const tMid = (accDist[i] + accDist[i + 1]) * 0.5 / totalLen;

    let blend = 0;
    if (splitAt !== null) {
      if (tMid > splitAt + 0.06) blend = 1;
      else if (tMid > splitAt - 0.06) blend = (tMid - (splitAt - 0.06)) / 0.12;
    }

    segs.push({
      kind: "rope",
      a, b, na, nb,
      zMid,
      radius,
      palette,
      splitTo,
      blend,
      sDist: accDist[i],
      segLen: Math.hypot(b[0] - a[0], b[1] - a[1]),
      isStart: !closed && capStart && i === 0,
      isEnd: !closed && capEnd && i === n - 2,
    });
  }
  return segs;
}

function buildWoodPole(ox, oy, x1, y1, x2, y2, z, radius = 36, capRight = true, capLeft = false) {
  const dx = x2 - x1, dy = y2 - y1;
  const len = Math.hypot(dx, dy) || 1;
  const tx = dx / len, ty = dy / len;
  const nx = -ty, ny = tx;
  const steps = Math.max(12, Math.ceil(len / 8));
  const segs = [];
  for (let i = 0; i < steps; i++) {
    const t0 = i / steps, t1 = (i + 1) / steps;
    const a = [ox + x1 + dx * t0, oy + y1 + dy * t0, z];
    const b = [ox + x1 + dx * t1, oy + y1 + dy * t1, z];
    segs.push({
      kind: "wood",
      a, b, tx, ty, nx, ny, zMid: z, radius,
      sDist: len * t0,
      isStart: i === 0,
      isEnd: i === steps - 1,
      capRight: capRight && i === steps - 1,
      capLeft: capLeft && i === 0,
    });
  }
  return segs;
}

function drawRopeSegment(ctx, seg, drawShadowsOnly) {
  const { a, b, na, nb, radius, palette, splitTo, blend, sDist, isStart, isEnd, zMid } = seg;
  const pA = PALETTES[palette];
  const pB = PALETTES[splitTo] || pA;

  const outline = blend === 0 ? pA.outline : (blend === 1 ? pB.outline : mixHex(pA.outline, pB.outline, blend));
  const hi = blend === 0 ? pA.hi : (blend === 1 ? pB.hi : mixHex(pA.hi, pB.hi, blend));
  const mid = blend === 0 ? pA.mid : (blend === 1 ? pB.mid : mixHex(pA.mid, pB.mid, blend));
  const lo = blend === 0 ? pA.lo : (blend === 1 ? pB.lo : mixHex(pA.lo, pB.lo, blend));

  const tx = 0.5 * (na[2] + nb[2]);
  const ty = 0.5 * (na[3] + nb[3]);
  const ax = a[0] - tx * (isStart ? 0 : 0.7);
  const ay = a[1] - ty * (isStart ? 0 : 0.7);
  const bx = b[0] + tx * (isEnd ? 0 : 0.7);
  const by = b[1] + ty * (isEnd ? 0 : 0.7);

  if (drawShadowsOnly) {
    if (zMid <= -0.5) return;
    ctx.save();
    ctx.fillStyle = zMid > 0.5 ? "rgba(15, 23, 42, 0.12)" : "rgba(15, 23, 42, 0.06)";
    const sr = radius + 4.5;
    const sx = 2, sy = 5;
    ctx.beginPath();
    ctx.moveTo(ax + na[0] * sr + sx, ay + na[1] * sr + sy);
    ctx.lineTo(bx + nb[0] * sr + sx, by + nb[1] * sr + sy);
    ctx.lineTo(bx - nb[0] * sr + sx, by - nb[1] * sr + sy);
    ctx.lineTo(ax - na[0] * sr + sx, ay - na[1] * sr + sy);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
    return;
  }

  const outR = radius + 2.8;

  // Outline body quad (with rounded ends ONLY at real rope ends)
  ctx.fillStyle = outline;
  ctx.beginPath();
  ctx.moveTo(ax + na[0] * outR, ay + na[1] * outR);
  ctx.lineTo(bx + nb[0] * outR, by + nb[1] * outR);
  ctx.lineTo(bx - nb[0] * outR, by - nb[1] * outR);
  ctx.lineTo(ax - na[0] * outR, ay - na[1] * outR);
  ctx.closePath();
  ctx.fill();

  if (isStart) {
    ctx.beginPath();
    ctx.arc(a[0], a[1], outR, 0, Math.PI * 2);
    ctx.fill();
  }
  if (isEnd) {
    ctx.beginPath();
    ctx.arc(b[0], b[1], outR, 0, Math.PI * 2);
    ctx.fill();
  }

  // Cylindrical shaded rope core
  const mx = 0.5 * (a[0] + b[0]), my = 0.5 * (a[1] + b[1]);
  const nx = 0.5 * (na[0] + nb[0]), ny = 0.5 * (na[1] + nb[1]);
  const grad = ctx.createLinearGradient(mx + nx * radius, my + ny * radius, mx - nx * radius, my - ny * radius);
  grad.addColorStop(0.0, lo);
  grad.addColorStop(0.35, mid);
  grad.addColorStop(0.7, hi);
  grad.addColorStop(1.0, mid);

  ctx.fillStyle = grad;
  ctx.beginPath();
  ctx.moveTo(ax + na[0] * radius, ay + na[1] * radius);
  ctx.lineTo(bx + nb[0] * radius, by + nb[1] * radius);
  ctx.lineTo(bx - nb[0] * radius, by - nb[1] * radius);
  ctx.lineTo(ax - na[0] * radius, ay - na[1] * radius);
  ctx.closePath();
  ctx.fill();

  if (isStart) {
    ctx.fillStyle = hi;
    ctx.beginPath();
    ctx.arc(a[0], a[1], radius, 0, Math.PI * 2);
    ctx.fill();
  }
  if (isEnd) {
    ctx.fillStyle = mid;
    ctx.beginPath();
    ctx.arc(b[0], b[1], radius, 0, Math.PI * 2);
    ctx.fill();
  }

  // Braided rope chevron strand detail
  const phase = sDist % 13;
  if (phase < 3.6) {
    const innerR = radius * 0.84;
    ctx.strokeStyle = pA.braidDark;
    ctx.lineWidth = Math.max(1.8, radius * 0.14);
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(mx + nx * innerR - tx * 3.5, my + ny * innerR - ty * 3.5);
    ctx.lineTo(mx + tx * 4.5, my + ty * 4.5);
    ctx.lineTo(mx - nx * innerR - tx * 3.5, my - ny * innerR - ty * 3.5);
    ctx.stroke();

    ctx.strokeStyle = pA.braidLight;
    ctx.lineWidth = Math.max(1.4, radius * 0.1);
    ctx.beginPath();
    ctx.moveTo(mx + nx * innerR * 0.72 - tx * 1.2, my + ny * innerR * 0.72 - ty * 1.2);
    ctx.lineTo(mx + tx * 6.0, my + ty * 6.0);
    ctx.stroke();
  }
}

function drawWoodSegment(ctx, seg) {
  const { a, b, tx, ty, nx, ny, radius, sDist, isStart, isEnd, capRight, capLeft } = seg;
  const pw = PALETTES.wood;
  const outR = radius + 3.2;
  const ax = a[0] - tx * (isStart ? 0 : 0.8);
  const ay = a[1] - ty * (isStart ? 0 : 0.8);
  const bx = b[0] + tx * (isEnd ? 0 : 0.8);
  const by = b[1] + ty * (isEnd ? 0 : 0.8);

  // Dark contour
  ctx.fillStyle = pw.outline;
  ctx.beginPath();
  ctx.moveTo(ax + nx * outR, ay + ny * outR);
  ctx.lineTo(bx + nbOr(nx) * outR, by + ny * outR);
  ctx.lineTo(bx - nx * outR, by - ny * outR);
  ctx.lineTo(ax - nx * outR, ay - ny * outR);
  ctx.closePath();
  ctx.fill();

  const mx = 0.5 * (a[0] + b[0]), my = 0.5 * (a[1] + b[1]);
  const grad = ctx.createLinearGradient(mx + nx * radius, my + ny * radius, mx - nx * radius, my - ny * radius);
  grad.addColorStop(0.0, pw.lo);
  grad.addColorStop(0.32, pw.mid);
  grad.addColorStop(0.68, pw.hi);
  grad.addColorStop(1.0, pw.mid);
  ctx.fillStyle = grad;
  ctx.beginPath();
  ctx.moveTo(ax + nx * radius, ay + ny * radius);
  ctx.lineTo(bx + nx * radius, by + ny * radius);
  ctx.lineTo(bx - nx * radius, by - ny * radius);
  ctx.lineTo(ax - nx * radius, ay - ny * radius);
  ctx.closePath();
  ctx.fill();

  // Longitudinal wood grain streaks
  ctx.strokeStyle = pw.grain;
  ctx.lineWidth = 2.0;
  for (const frac of [-0.48, 0.14, 0.52]) {
    if (Math.sin(sDist * 0.05 + frac * 7) > -0.25) {
      ctx.beginPath();
      ctx.moveTo(ax + nx * radius * frac, ay + ny * radius * frac);
      ctx.lineTo(bx + nx * radius * frac, by + ny * radius * frac);
      ctx.stroke();
    }
  }

  // Cut end wood rings
  const drawEndRings = (px, py) => {
    const angle = Math.atan2(ny, nx);
    ctx.save();
    ctx.translate(px, py);
    ctx.rotate(angle);
    ctx.fillStyle = pw.outline;
    ctx.beginPath();
    ctx.ellipse(0, 0, radius + 3.2, (radius + 3.2) * 0.42, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = pw.endCapLight;
    ctx.beginPath();
    ctx.ellipse(0, 0, radius, radius * 0.4, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = pw.endCapRing;
    ctx.lineWidth = 1.8;
    for (const rFrac of [0.68, 0.36]) {
      ctx.beginPath();
      ctx.ellipse(0, 0, radius * rFrac, radius * 0.4 * rFrac, 0, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.restore();
  };

  if (capLeft) drawEndRings(a[0], a[1]);
  if (capRight) drawEndRings(b[0], b[1]);
  if (isStart && !capLeft) {
    ctx.fillStyle = pw.outline;
    ctx.beginPath();
    ctx.arc(a[0], a[1], outR, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = pw.mid;
    ctx.beginPath();
    ctx.arc(a[0], a[1], radius, 0, Math.PI * 2);
    ctx.fill();
  }
  if (isEnd && !capRight) {
    ctx.fillStyle = pw.outline;
    ctx.beginPath();
    ctx.arc(b[0], b[1], outR, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = pw.mid;
    ctx.beginPath();
    ctx.arc(b[0], b[1], radius, 0, Math.PI * 2);
    ctx.fill();
  }
}

function nbOr(v) { return v; }

function drawArrow(ctx, x1, y1, x2, y2, curve = 0) {
  ctx.save();
  ctx.strokeStyle = "#38bdf8";
  ctx.fillStyle = "#38bdf8";
  ctx.lineWidth = 4.2;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  const mx = 0.5 * (x1 + x2), my = 0.5 * (y1 + y2) + curve;
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  if (curve) ctx.quadraticCurveTo(mx, my, x2, y2);
  else ctx.lineTo(x2, y2);
  ctx.stroke();
  const angle = Math.atan2(y2 - my, x2 - mx);
  const hl = 13;
  ctx.beginPath();
  ctx.moveTo(x2, y2);
  ctx.lineTo(x2 - hl * Math.cos(angle - 0.52), y2 - hl * Math.sin(angle - 0.52));
  ctx.lineTo(x2 - hl * Math.cos(angle + 0.52), y2 - hl * Math.sin(angle + 0.52));
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

function drawPanelChrome(ctx) {
  const bg = ctx.createLinearGradient(0, 0, 2100, 1100);
  bg.addColorStop(0, "#f8fafc");
  bg.addColorStop(1, "#f1f5f9");
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, 2100, 1100);

  // Subtle dividers
  ctx.strokeStyle = "#dde5f0";
  ctx.lineWidth = 2;
  for (const x of [700, 1400]) {
    ctx.beginPath();
    ctx.moveTo(x, 42);
    ctx.lineTo(x, 1058);
    ctx.stroke();
  }

  // Step number badges
  [1, 2, 3].forEach((num, idx) => {
    const bx = idx * 700 + 76;
    const by = 84;
    ctx.fillStyle = "#28374b";
    ctx.beginPath();
    ctx.arc(bx, by, 28, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#ffffff";
    ctx.font = "800 30px 'Plus Jakarta Sans', 'Segoe UI', sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(String(num), bx, by + 1.5);
  });

  // Transition arrows on vertical dividers
  for (const ax of [700, 1400]) {
    ctx.save();
    ctx.fillStyle = "#f4f7fb";
    ctx.beginPath();
    ctx.arc(ax, 570, 28, 0, Math.PI * 2);
    ctx.fill();
    drawArrow(ctx, ax - 18, 570, ax + 18, 570, 0);
    ctx.restore();
  }
}

function renderScene(items, overlays = []) {
  const canvas = document.getElementById("c");
  const ctx = canvas.getContext("2d");
  drawPanelChrome(ctx);

  let segs = [];
  for (const it of items) segs.push(...it);
  segs.sort((a, b) => a.zMid - b.zMid);

  // Pass 1: subtle drop shadows slightly below upper ropes
  for (const s of segs) {
    if (s.kind === "rope" && s.zMid > 0) drawRopeSegment(ctx, s, true);
  }
  // Pass 2: all segments strictly back-to-front by zMid
  for (const s of segs) {
    if (s.kind === "wood") drawWoodSegment(ctx, s);
    else drawRopeSegment(ctx, s, false);
  }

  for (const ov of overlays) {
    drawArrow(ctx, ov[0], ov[1], ov[2], ov[3], ov[4] || 0);
  }
}

const KNOT_SCENES = {
  rizo: () => {
    const cy = 570;
    const P = [350, 1050, 1750];
    const items = [
      // Panel 1: Clean smooth half-knot (right gold smoothly crosses OVER left purple and hooks BEHIND without sharp elbow)
      buildRopeSegments(P[0], cy, [[-215, 130, 0], [-100, 62, -1.2], [0, 0, -1.5], [100, -64, -0.8], [205, -135, 0.2]], { radius: 18, palette: "purple" }),
      buildRopeSegments(P[0], cy, [[215, 130, 0.8], [100, 62, 1.5], [12, 8, 1.6], [-46, -24, 0.6], [-48, -62, -1.8], [-165, -145, 0.8]], { radius: 18, palette: "gold" }),

      // Panel 2: Open interlocking U-bights (zero collision! Purple hairpin sits on left->right; Gold loops inside on right and wraps OVER both Purple left legs!)
      buildRopeSegments(P[1], cy, [[-238, -42, -1.6], [-58, -42, -1.6], [42, -42, 1.6], [118, 0, 1.6], [42, 42, 1.6], [-58, 42, -1.6], [-238, 42, -1.6]], { radius: 18, palette: "purple" }),
      buildRopeSegments(P[1], cy, [[238, -24, -0.8], [88, -24, -1.8], [15, -20, 0.2], [-56, -54, 1.8], [-115, 0, 1.8], [-56, 54, 1.8], [15, 20, 0.2], [88, 24, -1.8], [238, 24, -0.8]], { radius: 18, palette: "gold" }),

      // Panel 3: Finished flat symmetrical Reef Knot tightened cleanly (working tips exit parallel to own standing line on each side!)
      buildRopeSegments(P[2], cy, [[-238, -32, -1.6], [-48, -32, -1.6], [36, -34, 1.6], [102, 0, 1.6], [36, 34, 1.6], [-48, 32, -1.6], [-212, 32, -1.6]], { radius: 18, palette: "purple" }),
      buildRopeSegments(P[2], cy, [[212, -20, -0.8], [76, -18, -1.8], [12, -14, 0.2], [-48, -44, 1.8], [-98, 0, 1.8], [-48, 44, 1.8], [12, 14, 0.2], [76, 18, -1.8], [238, 20, -0.8]], { radius: 18, palette: "gold" }),
    ];
    return { items, overlays: [] };
  },

  escota: () => {
    const cy = 570;
    const P = [350, 1050, 1750];
    const pLoop = [[-235, -56, 0], [-25, -56, 0], [56, 0, 0], [-25, 56, 0], [-235, 56, 0]];
    const items = [
      // Panel 1: Thick purple U-bight + thin gold coming UP through center of eye
      buildRopeSegments(P[0], cy, pLoop, { radius: 24, palette: "purple" }),
      buildRopeSegments(P[0], cy, [[235, 118, -1.5], [90, 82, -1.8], [-10, 56, -1.8], [-22, 0, 1.4], [-42, -62, 1.8], [-75, -135, 1.8]], { radius: 15, palette: "gold" }),

      // Panel 2: Thin gold crosses front of top purple leg and wraps cleanly BEHIND both purple legs
      buildRopeSegments(P[1], cy, pLoop, { radius: 24, palette: "purple" }),
      buildRopeSegments(P[1], cy, [[235, 62, -1.4], [25, 42, -1.8], [-28, -5, 1.4], [-65, -58, 1.8], [-115, -58, -1.8], [-122, 0, -2.0], [-115, 65, -1.8], [-65, 145, 0.8]], { radius: 15, palette: "gold" }),

      // Panel 3: Smooth Sheet Bend tightened: front crossing bar at z=+2.8 clearly OVER tucked tip at z=+0.9 -> 1 standing gold right, 1 tip left
      buildRopeSegments(P[2], cy, pLoop, { radius: 24, palette: "purple" }),
      buildRopeSegments(P[2], cy, [
        [245, 54, -1.4], [20, 42, -1.8], [-26, -2, 2.8], [-68, -58, 2.8],
        [-114, -56, -1.8], [-124, 0, -2.0], [-114, 58, -1.8],
        [-68, 92, 1.2], [-34, 62, 1.4], [-22, 14, 0.9], [-44, -44, 0.9], [-112, -138, 1.0]
      ], { radius: 15, palette: "gold" }),
    ];
    return { items, overlays: [[P[0] - 25, cy - 110, P[0] - 75, cy - 165, -10], [P[1] - 60, cy + 165, P[1] - 22, cy + 25, 25]] };
  },

  ballestrinque: () => {
    const cy = 565;
    const P = [350, 1050, 1750];
    const items = [
      // Panel 1: First wrap around pole and diagonal crossover across front toward bottom-right
      buildWoodPole(P[0], cy, -245, 0, 245, 0, 0, 44, true, false),
      buildRopeSegments(P[0], cy, [[-115, 225, -1.6], [-102, 55, -1.8], [-76, -68, -1.2], [-35, -54, 2.6], [58, 54, 2.6], [96, 128, 1.6]], { radius: 18, palette: "purple", splitAt: 0.78 }),

      // Panel 2: Second wrap around behind right side of pole, emerging top-right ready to tuck under diagonal
      buildWoodPole(P[1], cy, -245, 0, 245, 0, 0, 44, true, false),
      buildRopeSegments(P[1], cy, [[-115, 225, -1.6], [-102, 55, -1.8], [-74, -68, -1.2], [-35, -54, 2.6], [52, 54, 2.6], [78, 66, -1.6], [92, 0, -2.0], [72, -68, -1.2], [45, -110, 1.2]], { radius: 18, palette: "purple", splitAt: 0.74 }),

      // Panel 3: Gold working tip passes CLEARLY UNDERNEATH (+1.0 < +2.8) the diagonal front bridge (+2.8)
      buildWoodPole(P[2], cy, -245, 0, 245, 0, 0, 44, true, false),
      buildRopeSegments(P[2], cy, [[-105, 225, -1.6], [-92, 55, -1.8], [-64, -68, -1.2], [-28, -52, 2.8], [44, 54, 2.8], [70, 66, -1.6], [84, 0, -2.0], [64, -68, -1.2], [35, -48, 1.0], [-10, 45, 1.0], [28, 220, 1.2]], { radius: 18, palette: "purple", splitAt: 0.72 }),
    ];
    return { items, overlays: [[P[1] + 55, cy - 135, P[1] + 5, cy - 10, -22]] };
  },

  as_guia: () => {
    const cy = 570;
    const P = [350, 1050, 1750];
    const items = [
      // Panel 1: Vertical standing line S -> small clockwise hole O (front rim OVER S) -> big lower loop
      buildRopeSegments(P[0], cy, [[-38, -245, -1.2], [-38, -110, -1.4], [-38, -55, -1.2], [18, -28, -0.4], [64, -68, 0.8], [22, -108, 1.6], [-38, -92, 2.0], [-95, 10, 0.8], [-102, 165, 0.2], [0, 232, 0.2], [102, 165, 0.2], [82, 12, 0.8]], { radius: 17, palette: "purple", splitAt: 0.84 }),

      // Panel 2: Gold snake rises UP from under bottom rim (+z inside hole), crosses BEHIND upper S, bends around left side
      buildRopeSegments(P[1], cy, [[-38, -245, -1.2], [-38, -115, -1.2], [-38, -55, -1.0], [22, -28, -0.2], [68, -70, 0.8], [22, -110, 1.6], [-38, -92, 2.0], [-95, 10, 0.8], [-102, 165, 0.2], [0, 232, 0.2], [100, 160, 0.2], [80, 25, -1.4], [20, -25, -1.8], [16, -72, 2.2], [10, -112, 2.3], [-15, -160, -2.2], [-72, -142, 1.4]], { radius: 17, palette: "purple", splitAt: 0.72 }),

      // Panel 3: Neat tightened Bowline — open clear spacing around nipping collar so S, O, and G_down are cleanly distinct
      buildRopeSegments(P[2], cy, [[-38, -248, -0.8], [-38, -140, 1.0], [-36, -98, -1.2], [-18, -42, -1.2], [28, -40, -0.4], [62, -68, 1.2], [18, -98, 2.4], [-36, -86, 2.4], [-86, 18, 0.8], [-94, 168, 0.2], [0, 232, 0.2], [94, 168, 0.2], [72, 35, -1.2], [28, -32, -1.6], [22, -72, 1.6], [16, -124, 2.0], [-22, -162, -2.0], [-64, -124, 2.6], [-12, -84, 1.4], [-4, -22, -1.6], [8, 78, -0.8]], { radius: 17, palette: "purple", splitAt: 0.65 }),
    ];
    return { items, overlays: [[P[1] - 82, cy - 125, P[1] - 12, cy - 70, 18]] };
  },

  margarita: () => {
    const cy = 570;
    const P = [350, 1050, 1750];
    const items = [
      // Panel 1: Continuous purple S-fold
      buildRopeSegments(P[0], cy, [[-245, -66, 0], [115, -66, 0], [174, -33, 0], [115, 0, 0], [-115, 0, 0], [-174, 33, 0], [-115, 66, 0], [245, 66, 0]], { radius: 16, palette: "purple" }),

      // Panel 2: Smooth continuous left half-hitch hugging left ear
      buildRopeSegments(P[1], cy, [
        [-245, 16, 1.6], [-175, 16, 1.8], [-115, 16, 2.0], [-104, 52, 1.6], [-122, 90, -0.8], [-152, 86, -1.8], [-152, 0, -1.8], [-146, -64, -1.6], [-100, -66, 0],
        [115, -66, 0], [174, -33, 0], [115, 0, 0], [-115, 0, 0], [-176, 33, 0.4], [-115, 66, 0], [245, 66, 0]
      ], { radius: 16, palette: "purple" }),

      // Panel 3: Both continuous rounded half-hitches gripping LEFT and RIGHT ears symmetrically
      buildRopeSegments(P[2], cy, [
        [-245, 14, 1.6], [-178, 14, 1.8], [-114, 14, 2.0], [-104, 52, 1.6], [-122, 88, -0.8], [-150, 84, -1.8], [-150, -4, -1.8], [-142, -62, -1.6], [-95, -64, 0],
        [120, -64, 0], [182, -32, 0.4], [120, 0, 0], [-120, 0, 0], [-182, 32, 0.4], [-120, 64, 0],
        [95, 64, 0], [142, 62, -1.6], [150, 4, -1.8], [150, -84, -1.8], [122, -88, -0.8], [104, -52, 1.6], [114, -14, 2.0], [178, -14, 1.8], [245, -14, 1.6]
      ], { radius: 16, palette: "purple" }),
    ];
    return { items, overlays: [[P[1] + 205, cy - 102, P[1] + 158, cy - 30, -25]] };
  },

  tensor: () => {
    const cy = 570;
    const P = [350, 1050, 1750];
    const items = [
      // Panel 1: Smooth wrap around vertical peg and return parallel below
      buildWoodPole(P[0], cy, 195, -175, 195, 175, 0, 26, false, false),
      buildRopeSegments(P[0], cy, [[-245, -34, 0], [180, -34, 1.4], [240, 0, -1.8], [180, 34, 1.4], [-75, 34, 1.4]], { radius: 16, palette: "purple", splitAt: 0.72 }),

      // Panel 2: 2 clean spaced internal coils around ONLY upper standing line
      buildWoodPole(P[1], cy, 195, -175, 195, 175, 0, 26, false, false),
      buildRopeSegments(P[1], cy, [
        [-245, -34, 0], [180, -34, 1.4], [240, 0, -1.8], [180, 34, 1.4],
        [98, 34, 1.2], [74, -54, -1.6], [48, -50, 1.9], [46, 36, 1.4],
        [20, -54, -1.6], [-4, -50, 1.9], [-4, 42, 1.4], [-92, 42, 1.2]
      ], { radius: 16, palette: "purple", splitAt: 0.56 }),

      // Panel 3: 2 internal coils + 1 clear spaced outside locking half-hitch
      buildWoodPole(P[2], cy, 195, -175, 195, 175, 0, 26, false, false),
      buildRopeSegments(P[2], cy, [
        [-245, -34, 0], [180, -34, 1.4], [240, 0, -1.8], [180, 34, 1.4],
        [106, 34, 1.2], [82, -54, -1.6], [56, -50, 1.9], [54, 34, 1.4],
        [28, -54, -1.6], [4, -50, 1.9], [2, 34, 1.4],
        [-38, 30, 1.4], [-64, -54, -1.6], [-92, -48, 1.9], [-82, 24, 2.3], [-145, 114, 1.2]
      ], { radius: 16, palette: "purple", splitAt: 0.48 }),
    ];
    return { items, overlays: [] };
  },

  amarre_cuadrado: () => {
    const cy = 570;
    const P = [350, 1050, 1750];
    const items = [];
    for (let i = 0; i < 3; i++) {
      items.push(buildWoodPole(P[i], cy, 0, -240, 0, 240, 0, 34, false, false));
      items.push(buildWoodPole(P[i], cy, -240, 0, 240, 0, 2.0, 32, true, false));
    }

    // Panel 1: Clove hitch on vertical pole below horizontal pole
    items.push(buildRopeSegments(P[0], cy, [[-52, 165, -1.4], [-42, 72, 1.8], [40, 102, 1.8], [46, 70, -1.4], [0, 56, -1.6], [-42, 72, 1.0], [32, 74, 1.0], [12, 165, 1.2]], { radius: 13, palette: "purple" }));

    // Helper for clean non-clipping 3 square wraps around outside corners (+3.6 front horizontal, -1.6 behind vertical)
    const addSquareWraps = (px) => {
      for (const offset of [0, 12, 24]) {
        const w = 44 + offset;
        const h = 44 + offset;
        items.push(buildRopeSegments(px, cy, [
          [-w, -h, 3.2], [-w, 0, 3.6], [-w, h, 3.2], [0, h, -1.6], [w, h, 3.2], [w, 0, 3.6], [w, -h, 3.2], [0, -h, -1.6]
        ], { radius: 10.5, palette: "purple", closed: true }));
      }
      // Subtle lower clove connection lead
      items.push(buildRopeSegments(px, cy, [[-44, 165, -1.4], [-38, 92, 1.4], [38, 115, 1.4], [38, 86, -1.4], [44, 44, 1.8]], { radius: 11, palette: "purple" }));
    };

    addSquareWraps(P[1]);
    addSquareWraps(P[2]);

    // Panel 3 ONLY: 2 clean GOLDEN frapping turns tightly compressing BETWEEN both poles (z=+1.0 ALWAYS -> behind horizontal pole z=+2.0, in front of vertical pole z=0, zero overlap artifacts)
    for (const r of [40, 52]) {
      items.push(buildRopeSegments(P[2], cy, [
        [-r, -r, 1.0], [0, -r, 1.0], [r, -r, 1.0], [r, 0, 1.0], [r, r, 1.0], [0, r, 1.0], [-r, r, 1.0], [-r, 0, 1.0]
      ], { radius: 10.5, palette: "gold", closed: true }));
    }

    return { items, overlays: [] };
  },

  amarre_diagonal: () => {
    const cy = 570;
    const P = [350, 1050, 1750];
    const items = [];
    for (let i = 0; i < 3; i++) {
      items.push(buildWoodPole(P[i], cy, -185, 185, 185, -185, 0, 32, true, false));
      items.push(buildWoodPole(P[i], cy, -185, -185, 185, 185, 2.0, 32, true, false));
    }

    // Panel 1: Timber hitch embracing both crossed poles around crotch
    items.push(buildRopeSegments(P[0], cy, [
      [-65, -45, 3.6], [0, -78, 3.6], [68, -32, 3.6], [52, 56, -1.6], [-56, 56, -1.6], [-62, -25, 3.8], [0, 72, 3.8], [135, 12, 3.8]
    ], { radius: 13, palette: "purple" }));

    // Clean compact X-crotch wraps
    const addXWraps = (px) => {
      for (const s of [34, 43, 52]) {
        items.push(buildRopeSegments(px, cy, [
          [-s * 0.78, -20, 3.4], [0, -s, -1.6], [s * 0.78, -20, 3.4], [s * 0.78, 20, 3.4], [0, s, -1.6], [-s * 0.78, 20, 3.4]
        ], { radius: 9.5, palette: "purple", closed: true }));
        items.push(buildRopeSegments(px, cy, [
          [-20, -s * 0.78, 3.8], [-s, 0, -2.0], [-20, s * 0.78, 3.8], [20, s * 0.78, 3.8], [s, 0, -2.0], [20, -s * 0.78, 3.8]
        ], { radius: 9.5, palette: "purple", closed: true }));
      }
    };

    addXWraps(P[1]);
    addXWraps(P[2]);

    // Panel 3 ONLY: Prominent GOLDEN frapping turns squeezing in a circle between the poles across all 4 V-crotches
    for (const r of [60, 72]) {
      items.push(buildRopeSegments(P[2], cy, [
        [0, -r, 4.4], [r * 0.7, -r * 0.7, 1.0], [r, 0, 4.4], [r * 0.7, r * 0.7, 1.0],
        [0, r, 4.4], [-r * 0.7, r * 0.7, 1.0], [-r, 0, 4.4], [-r * 0.7, -r * 0.7, 1.0]
      ], { radius: 10, palette: "gold", closed: true }));
    }
    return { items, overlays: [] };
  },

  amarre_tripode: () => {
    const cy = 570;
    const P = [350, 1050, 1750];
    const items = [];

    // Panel 1: 3 parallel horizontal wooden poles + Clove hitch on outer top pole
    for (const [py, dx] of [[-95, -15], [0, 15], [95, -15]]) {
      items.push(buildWoodPole(P[0], cy, -210 + dx, py, 210 + dx, py, 0, 26, true, false));
    }
    items.push(buildRopeSegments(P[0], cy, [[-95, -175, -1.4], [-72, -124, -1.2], [-42, -66, 2.2], [-18, -64, -1.2], [12, -124, -1.2], [-10, -96, 1.0], [28, -22, 1.2]], { radius: 12, palette: "purple" }));

    // Panel 2: Figure-of-eight continuous weave across all 3 horizontal poles with clean trailing tail
    for (const [py, dx] of [[-95, -15], [0, 15], [95, -15]]) {
      items.push(buildWoodPole(P[1], cy, -210 + dx, py, 210 + dx, py, 0, 26, true, false));
    }
    const wPts = [[-130, -160, -1.4], [-108, -124, -1.2]];
    for (let k = 0; k < 4; k++) {
      const xBase = -95 + k * 54;
      wPts.push([xBase, -95, 1.6], [xBase + 16, 0, -1.6], [xBase + 30, 95, 1.6], [xBase + 38, 124, 1.0], [xBase + 48, 124, -1.6], [xBase + 46, 95, -1.6], [xBase + 32, 0, 1.6], [xBase + 52, -95, -1.6], [xBase + 56, -124, 1.0]);
    }
    wPts.push([128, -158, 1.2]);
    items.push(buildRopeSegments(P[1], cy, wPts, { radius: 12, palette: "purple" }));

    // Panel 3: Standing 3-legged tripod apex + racks + GOLDEN frapping turns cleanly BETWEEN adjacent poles
    items.push(buildWoodPole(P[2], cy, -18, -220, 18, 225, -1.0, 24, true, false));
    items.push(buildWoodPole(P[2], cy, 45, -210, -175, 220, 1.0, 24, true, false));
    items.push(buildWoodPole(P[2], cy, -45, -210, 175, 220, 2.0, 24, true, false));

    for (const dy of [-114, -98, -82]) {
      items.push(buildRopeSegments(P[2], cy, [[-52, dy, 3.2], [0, dy + 6, 3.2], [52, dy, 3.2], [44, dy - 8, -2.0], [-44, dy - 8, -2.0]], { radius: 10.5, palette: "purple", closed: true }));
    }
    for (const gx of [-22, 22]) {
      items.push(buildRopeSegments(P[2], cy, [[gx, -128, 3.8], [gx + 7, -96, 3.8], [gx, -64, 3.8], [gx - 7, -96, -2.4]], { radius: 9.5, palette: "gold", closed: true }));
    }
    return { items, overlays: [] };
  },
};

window.renderKnot = (id) => {
  const fn = KNOT_SCENES[id];
  if (!fn) throw new Error("Unknown knot: " + id);
  const { items, overlays } = fn();
  renderScene(items, overlays);
};
</script>
</body>
</html>
"""


async def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # 1. Convert validated Fishermans Knot (pescador) matching exact 1050x550 aspect cleanly
    fish = Image.open(FISH_SRC).convert("RGB")
    fw, fh = fish.size
    target_h = round(fw * 550 / 1050)
    # Keep top badges (crop slightly more from bottom blank space than top)
    crop_top = max(0, (fh - target_h) // 4)
    fish_cropped = fish.crop((0, crop_top, fw, min(fh, crop_top + target_h)))
    fish_resized = fish_cropped.resize((1050, 550), Image.Resampling.LANCZOS)
    fish_out = OUT_DIR / "pescador.webp"
    fish_resized.save(fish_out, "WEBP", quality=88, method=6)
    print(f"OK pescador.webp ({fish_out.stat().st_size} bytes)")

    # 2. Render the 9 parametric 3D knots via Chromium HTML5 Canvas 2x -> LANCZOS 1050x550 .webp
    tmp_html = OUT_DIR / "_renderer.html"
    tmp_html.write_text(HTML_RENDERER, encoding="utf-8")

    ids = [
        "rizo",
        "escota",
        "ballestrinque",
        "as_guia",
        "margarita",
        "tensor",
        "amarre_cuadrado",
        "amarre_diagonal",
        "amarre_tripode",
    ]
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 2100, "height": 1100}, device_scale_factor=1)
        await page.goto(tmp_html.as_uri())
        for kid in ids:
            await page.evaluate(f"window.renderKnot('{kid}')")
            png_tmp = OUT_DIR / f"_{kid}.png"
            await page.locator("#c").screenshot(path=str(png_tmp))
            im = Image.open(png_tmp).convert("RGB")
            im_sm = im.resize((1050, 550), Image.Resampling.LANCZOS)
            out_webp = OUT_DIR / f"{kid}.webp"
            im_sm.save(out_webp, "WEBP", quality=88, method=6)
            png_tmp.unlink()
            print(f"OK {kid}.webp ({out_webp.stat().st_size} bytes)")
        await browser.close()
    tmp_html.unlink()


if __name__ == "__main__":
    asyncio.run(main())
