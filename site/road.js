/* Candor RealityCheck: the road. One small perspective drawing; the signs on it are ordinary HTML that grows from the same vanishing point. */
(function () {
  "use strict";
  const root = document.documentElement, css = getComputedStyle(root), ink = (n) => css.getPropertyValue("--" + n).trim();
  const still = window.matchMedia("(prefers-reduced-motion: reduce)"), tall = window.matchMedia("(min-height: 521px)");
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
  const EYE = 1.35, HALF = 6, LANE = 3;                       // metres: eye height, half the road, one lane

  /* A way of looking at the road. night: only what the headlights reach. day: all of it. */
  function Road(cv, tone) {
    const c = cv.getContext("2d"); let w = 0, h = 0, d = 1;
    const size = () => {
      const W = cv.clientWidth, H = cv.clientHeight, D = Math.min(2, window.devicePixelRatio || 1);
      if (W === w && H === h && D === d) return;
      w = W; h = H; d = D; cv.width = Math.round(W * D); cv.height = Math.round(H * D);
    };
    return function (z, hy, o) {
      size(); if (!w) return; o = o || {};
      const f = Math.max(w * .6, h * .78), cx = w / 2, fork = o.fork || Infinity, wall = o.wall || 0;
      const X = (x, q) => cx + f * x / q, Y = (q) => hy + f * EYE / q;
      const near = f * EYE / (h - hy + 30), far = 420;
      const away = (q) => Math.max(0, z + q - fork), bend = clamp(w / 1000, .5, 1), part = (q) => bend * (.16 * away(q) + .0021 * away(q) * away(q));
      const lit = (q) => tone.day ? clamp(1.1 - q / 500, .55, 1) : clamp(1.12 - q / 95, 0, 1);
      c.setTransform(d, 0, 0, d, 0, 0);
      let g = c.createLinearGradient(0, 0, 0, hy); g.addColorStop(0, tone.top); g.addColorStop(1, tone.low);
      c.fillStyle = g; c.fillRect(0, 0, w, hy + 1);
      c.fillStyle = tone.hill; c.beginPath(); c.moveTo(0, hy + 1);
      for (let i = 0; i <= 48; i++) { const t = i / 48, u = t * 6.3; c.lineTo(t * w, hy - f * (.021 + .016 * Math.sin(u * .9 + 1.2) + .011 * Math.sin(u * 2.3) + .004 * Math.sin(u * 5.1 + 2))); }
      c.lineTo(w, hy + 1); c.fill();
      c.fillStyle = tone.land; c.fillRect(0, hy, w, h - hy);
      const at = []; for (let q = near; q < far; q *= 1.13) at.push(q); at.push(far);
      // a band of the road from x1 to x2, following its own half after the fork (side -1, 0 or 1)
      const band = (x1, x2, side, from, to) => {
        const list = at.filter((q) => q > from && q < to); list.unshift(from); list.push(to);
        c.beginPath();
        list.forEach((q, i) => { const m = side * part(q); c[i ? "lineTo" : "moveTo"](X(x1 + m, q), Y(q)); });
        for (let i = list.length; i--;) { const q = list[i], m = side * part(q); c.lineTo(X(x2 + m, q), Y(q)); }
        c.closePath(); c.fill();
      };
      c.fillStyle = tone.road; band(-HALF, 0, -1, near, far); band(0, HALF, 1, near, far);
      const paint = (x, wide, side, colour, from, to) => {
        // split long lines so that they can fade with distance
        for (let a = from; a < to;) { const b = Math.min(to, a * 1.35), l = lit((a + b) / 2); if (l > .01) { c.globalAlpha = l; c.fillStyle = colour; band(x - wide / 2, x + wide / 2, side, a, b + .02 * b); } a = b; }
        c.globalAlpha = 1;
      };
      paint(-HALF + .35, .2, -1, tone.yellow, near, 200); paint(HALF - .35, .2, 1, tone.white, near, 200);
      const gap = 12, first = Math.floor((z + near) / gap) * gap;
      for (let k = first; k < z + 190; k += gap) {
        const a = Math.max(near, k - z), b = k + 3.6 - z; if (b <= near) continue;
        c.globalAlpha = lit(a); c.fillStyle = tone.white;
        if (c.globalAlpha < .01) continue;
        band(-LANE - .08, -LANE + .08, -1, a, b); band(LANE - .08, LANE + .08, 1, a, b);
        if (k < fork - 6) band(-.08, .08, 0, a, b);
      }
      c.globalAlpha = 1;
      if (tone.beam) {                                      // what the headlights put on the tarmac
        const r = Math.max(w * .42, 300); c.save(); c.translate(cx, h); c.scale(1, (h - hy) * 1.05 / r);
        g = c.createRadialGradient(0, 0, 0, 0, 0, r); g.addColorStop(0, tone.beam); g.addColorStop(1, tone.dark); c.fillStyle = g; c.fillRect(-r, -r, 2 * r, r); c.restore();
      }
      if (fork < z + 200) { const a = Math.max(near, fork - z); paint(-.35, .2, -1, tone.white, a, 200); paint(.35, .2, 1, tone.yellow, a, 200); }
      // markers at the roadside answer the headlights long before the road does
      for (let k = Math.ceil((z + 260) / 20) * 20; k > z + near * .6; k -= 20) {
        const q = k - z, m = part(q), s = f / q;
        for (const side of [-1, 1]) {
          const x = X(side * (HALF + 1.5 + m), q), y = Y(q); if (x < -40 || x > w + 40) continue;
          c.fillStyle = tone.post; c.globalAlpha = tone.day ? 1 : clamp(1.1 - q / 120, .12, 1); c.fillRect(x - .06 * s, y - 1.05 * s, .12 * s, 1.05 * s);
          c.globalAlpha = tone.day ? 1 : clamp(1.5 - q / 230, .25, 1); c.fillStyle = side < 0 ? tone.yellow : tone.white;
          c.fillRect(x - Math.max(.8, .07 * s), y - .98 * s, Math.max(1.6, .14 * s), Math.max(1.6, .3 * s));
        }
      }
      c.globalAlpha = 1;
      // the legs of the signs: each sign says where its plate is when it stands at its own distance
      (o.legs || []).forEach((l) => {
        const q = l.z - z; if (q < 1.2 || q > 240) return;
        const s = l.at / q, y = Y(q); c.globalAlpha = clamp(1.3 - q / 130, 0, 1); c.fillStyle = tone.leg;
        l.x.forEach((x) => { const px = cx + (x - cx) * s, t = Math.max(1, l.wide * s); c.fillRect(px - t / 2, hy + (l.top - l.hy) * s, t, y - hy - (l.top - l.hy) * s); });
        c.globalAlpha = 1;
      });
      // the lane that ends: red and white boards across the right half
      if (wall && wall - z < 230 && wall - z > 2) {
        const q = wall - z, s = f / q, m = part(q), x1 = X(m + .5, q), x2 = X(m + HALF - .2, q), y = Y(q);
        c.globalAlpha = clamp(1.25 - q / 120, 0, 1);
        c.fillStyle = tone.leg; for (const t of [.14, .86]) c.fillRect(mix(x1, x2, t) - .07 * s, y - 1.75 * s, .14 * s, 1.75 * s);
        for (const up of [1.72, 1.15, .58]) {
          c.save(); c.beginPath(); c.rect(x1, y - up * s, x2 - x1, .36 * s); c.clip();
          c.fillStyle = tone.white; c.fillRect(x1, y - up * s, x2 - x1, .36 * s); c.fillStyle = tone.red;
          const step = .62 * s, lean = .36 * s;
          for (let x = x1 - step; x < x2 + step; x += step * 2) { c.beginPath(); c.moveTo(x, y - (up - .36) * s); c.lineTo(x + lean, y - up * s); c.lineTo(x + lean + step, y - up * s); c.lineTo(x + step, y - (up - .36) * s); c.fill(); }
          c.restore();
        }
        c.globalAlpha = 1;
      }
    };
  }
  const NIGHT = { top: ink("night"), low: ink("dusk"), land: ink("night"), road: ink("road"), white: ink("white"), yellow: ink("yellow"), red: ink("red"), post: ink("steel"), leg: ink("leg"), hill: ink("hill"), beam: ink("beam"), dark: ink("beam-end") };
  const DAY = { day: 1, top: ink("sky"), low: ink("day"), land: ink("field"), road: ink("tar"), white: ink("white"), yellow: ink("yellow"), red: ink("red"), post: ink("white"), leg: ink("leg"), hill: ink("field-far") };

  /* A smooth way through fixed points that never runs backwards. */
  function path(p) {
    const n = p.length, s = [], m = [];
    for (let i = 0; i < n - 1; i++) s.push((p[i + 1][1] - p[i][1]) / (p[i + 1][0] - p[i][0]));
    m[0] = s[0]; m[n - 1] = s[n - 2];
    for (let i = 1; i < n - 1; i++) m[i] = s[i - 1] * s[i] <= 0 ? 0 : 2 * s[i - 1] * s[i] / (s[i - 1] + s[i]);
    return (x) => {
      let i = 0; x = clamp(x, p[0][0], p[n - 1][0]); while (i < n - 2 && x > p[i + 1][0]) i++;
      const k = p[i + 1][0] - p[i][0], t = (x - p[i][0]) / k, a = t * t, b = a * t;
      return (2 * b - 3 * a + 1) * p[i][1] + (b - 2 * a + t) * k * m[i] + (-2 * b + 3 * a) * p[i + 1][1] + (b - a) * k * m[i + 1];
    };
  }

  /* ---- The drive ---- */
  const drive = document.getElementById("dig"), cv = document.getElementById("scene");
  if (drive && cv && cv.getContext) {
    const road = Road(cv, NIGHT), stage = document.getElementById("stage"), layers = [...stage.querySelectorAll(".far")];
    const SIGNS = [[30, 30], [118, 26], [206, 26], [292, 15]], FORK = 289, WALL = 305;   // where each sign stands, and from how far it reads best
    const go = path([[0, 0], [.05, 3], [.15, 27], [.21, 88], [.29, 93], [.375, 97], [.44, 116], [.50, 176], [.58, 181], [.665, 185], [.73, 204], [.80, 274], [.87, 276], [1, 277.5]]);
    let plates = [], began = performance.now() > 2500 ? -1e4 : performance.now(), raf = 0, last = -1, W = 0, H = 0;   // a late start skips the arrival
    stage.classList.add("run");
    const live = () => root.classList.contains("live") && !still.matches && tall.matches;
    let sky0 = 0, sky1 = 0;                                   // where the horizon stands at the first sign, and at all the others
    const horizon = (p) => mix(sky0, sky1, clamp(p / .16, 0, 1));
    const measure = () => {
      W = cv.clientWidth; H = cv.clientHeight;
      const held = layers.map((l) => { const t = l.style.transform; l.style.transform = "none"; return t; }), base = stage.getBoundingClientRect();
      const low = (l) => Math.max(...[...l.querySelectorAll(".sign")].map((s) => s.getBoundingClientRect().bottom - base.top));
      sky0 = Math.min(H - 60, Math.max(H * .8, low(layers[0]) + 26)); sky1 = live() ? Math.min(H - 60, Math.max(H * .7, ...layers.slice(1).map((l) => low(l) + 40))) : sky0;
      plates = layers.map((l, i) => {
        const hy = i ? sky1 : sky0, x = [];
        let top = 0; l.querySelectorAll(".sign:not(.same)").forEach((s, n, all) => { const r = s.getBoundingClientRect(); if (!n) x.push(r.left - base.left + r.width * .1); x.push(r.right - base.left - r.width * (n === all.length - 1 ? .1 : -.02)); top = Math.max(top, r.bottom - base.top - 12); });
        l.style.transform = held[i]; l.style.transformOrigin = "50% " + hy + "px";
        return { z: SIGNS[i][0], at: SIGNS[i][1], hy: hy, x: x, top: top, wide: Math.max(7, W * .011) };
      });
    };
    const frame = (now) => {
      raf = 0;
      const r = drive.getBoundingClientRect(), p = live() ? clamp(-r.top / Math.max(1, r.height - H), 0, 1) : 0, t = clamp((now - began) / 1500, 0, 1);
      if (r.bottom < -50 && last === 1) return;
      const z = go(p) - 70 * Math.pow(1 - t, 3) * (live() ? 1 : 0), hy = horizon(p);
      road(z, hy, { fork: FORK, wall: WALL, legs: live() ? plates : plates.slice(0, 1) });
      layers.forEach((l, i) => {
        if (!live()) { l.style.visibility = l.style.transform = l.style.opacity = ""; return; }
        const q = plates[i].z - z, s = plates[i].at / q, on = q > 2.2 && q < 150;
        l.style.visibility = on ? "visible" : "hidden"; if (!on) return;
        l.style.transform = "translate3d(0," + (hy - plates[i].hy).toFixed(2) + "px,0) scale(" + s.toFixed(4) + ")";
        l.style.opacity = clamp((150 - q) / 60, 0, 1).toFixed(3);
      });
      last = p; if (t < 1 && live()) raf = requestAnimationFrame(frame);
    };
    const ask = () => { if (!raf) raf = requestAnimationFrame(frame); };
    measure(); frame(performance.now());
    window.addEventListener("scroll", ask, { passive: true });
    window.addEventListener("resize", () => { measure(); ask(); });
    if (document.fonts) document.fonts.ready.then(() => { measure(); ask(); });
  }

  /* ---- The same road in the morning, under the last sign ---- */
  const end = document.getElementById("last-scene");
  if (end && end.getContext) {
    const road = Road(end, DAY), plate = end.parentNode.querySelector(".sign"); let raf = 0;
    const frame = () => { raf = 0; const r = end.getBoundingClientRect(), v = window.innerHeight; if (r.top > v || r.bottom < 0) return; const s = plate.getBoundingClientRect(), z = still.matches ? 0 : (v - r.top) * .05, hy = Math.max(r.height * .66, s.bottom - r.top + 34);
      road(z, hy, { legs: [{ z: z + 24, at: 24, hy: hy, x: [s.left - r.left + s.width * .06, s.right - r.left - s.width * .06], top: s.bottom - r.top - 12, wide: Math.max(7, s.width * .012) }] }); };
    const ask = () => { if (!raf) raf = requestAnimationFrame(frame); };
    frame(); window.addEventListener("scroll", ask, { passive: true }); window.addEventListener("resize", ask); if (document.fonts) document.fonts.ready.then(ask);
  }
})();
