/* The dig. Scrolling moves a mole down through every trade of the sample history, then
   through one evaluation, then through all 101 of them. Plain canvas, no libraries.
   All numbers come from sample.js; the path of an attempt comes from CANDOR.attempt. */
(function () {
  "use strict";
  const S = window.SAMPLE, C = window.CANDOR, $ = (id) => document.getElementById(id);
  const stage = $("stage"), cv = $("scene"), sym = $("mole");
  if (!S || !C || !stage || !cv.getContext) return;

  /* ---- small tools ---- */
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
  const part = (v, a, b) => clamp((v - a) / (b - a)), ease = (t) => t * t * (3 - 2 * t);
  const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const blend = (a, b, t) => { const p = rgb(a), q = rgb(b); return "rgb(" + p.map((v, i) => Math.round(mix(v, q[i], t))).join() + ")"; };
  const ramp = (a, b) => Array.from({ length: 17 }, (_, i) => blend(a, b, i / 16));
  const signed = (v) => (v < 0 ? "\u2212" : "+") + Math.abs(v).toLocaleString("en-US");
  const cash = (v) => (v < 0 ? "\u2212" : "+") + C.money(v);
  const INK = "#16241D", MIST = "#DDE8E0", DEEP = "#0E2119", ROWS = ["#163126", "#122A20"], HOLE = "#050F0A", LAMP = "#F4B62C", PALE = "#EAF1EC";
  const TONE = {                                   // dim, already read, by sign; each fades up to lamplight
    sym: ramp("#2C4D3F", "#E6D9AE"), up: ramp("#3E6856", "#FFF3D2"), dn: ramp("#3E6856", "#FFA27E"),
    symR: ramp("#416A59", "#E6D9AE"), upR: ramp("#74A683", "#FFF3D2"), dnR: ramp("#B96C55", "#FFA27E"),
    big: ramp("#1F4233", "#FFF3D2"), bigN: ramp("#1F4233", "#FF9A74")
  };
  const END = { P: "#86C08F", T: "#E3A23A", O: "#B4C0B9" };

  /* ---- the mole, drawn from the same shapes as the logo ---- */
  const shape = [...sym.querySelectorAll("path")].map((p) => new Path2D(p.getAttribute("d")));
  function mole(c, x, y, size, turn, face, swing, dark, flame) {
    const k = size / 168, fur = blend(PALE, INK, dark);
    c.save(); c.translate(x, y); c.scale(k * face, k);
    c.save(); c.rotate(turn); c.translate(-95, -120);
    c.fillStyle = fur; c.fill(shape[0]); c.fill(shape[1]);
    c.fillStyle = blend(HOLE, MIST, dark); c.beginPath(); c.ellipse(120.8, 60.8, 3, 2.1, 0, 0, 7); c.fill();
    c.restore();
    const co = Math.cos(turn), si = Math.sin(turn), px = 73.5 * co + 6 * si, py = 73.5 * si - 6 * co;
    c.translate(px, py); c.rotate(swing); c.translate(-168.5, -114);
    c.fillStyle = fur; c.fill(shape[2], "evenodd");
    c.translate(169, 154); c.scale(1, flame); c.translate(-169, -154);
    c.fillStyle = LAMP; c.fill(shape[3]); c.restore();
    return [x + k * face * (px - 29 * Math.sin(swing)), y + k * (py + 29 * Math.cos(swing))];
  }
  const FOOT = 66 / 168;                           // from the middle of the mole to its feet, for a size of 1

  const glow = document.createElement("canvas"); glow.width = glow.height = 256;
  (function () {
    const g = glow.getContext("2d"), r = g.createRadialGradient(128, 128, 0, 128, 128, 128);
    r.addColorStop(0, "rgba(255,226,150,.55)"); r.addColorStop(.3, "rgba(247,200,86,.24)"); r.addColorStop(1, "rgba(244,182,44,0)");
    g.fillStyle = r; g.fillRect(0, 0, 256, 256);
  })();
  const halo = (c, x, y, r, a) => { c.globalAlpha = a; c.drawImage(glow, x - r, y - r, 2 * r, 2 * r); c.globalAlpha = 1; };

  function fit(canvas, w, h) {
    let d = Math.min(window.devicePixelRatio || 1, 2);
    if (w * h * d * d > 4.2e6) d = Math.sqrt(4.2e6 / (w * h));
    canvas.width = Math.round(w * d); canvas.height = Math.round(h * d);
    const c = canvas.getContext("2d"); c.setTransform(d, 0, 0, d, 0, 0); return c;
  }

  /* ---- the wall: every closed trade, once, in order ---- */
  const N = S.results.length, sums = []; S.results.reduce((a, v, i) => (sums[i] = a + v), 0);
  const label = S.results.map(signed);
  function grid(W) {
    const wide = W > 760, cols = wide ? clamp(Math.round(W / 180), 5, 10) : 5;
    return { wide, cols, cw: W / cols, rh: wide ? 44 : 31, fs: wide ? 21 : 15, rows: Math.ceil(N / cols) };
  }
  // lights: [x, y, radius, strength]; `from` and `to` are screen heights; `readTo` is how many trades are read
  function wall(c, g, W, top, from, to, lights, readTo, holes, loop) {
    const r0 = Math.max(0, Math.floor((from - top) / g.rh)), r1 = Math.ceil((to - top) / g.rh), nums = [], syms = [];
    for (let r = r0; r < r1 && (loop || r < g.rows); r++) {
      c.fillStyle = ROWS[r % 2]; c.fillRect(0, top + r * g.rh, W, g.rh + .5);
    }
    c.save(); c.beginPath(); c.rect(0, from, W, to - from); c.clip();
    for (const l of lights) if (l[3] > .02) halo(c, l[0], l[1], l[2], l[3] * (l[4] || 1));
    c.restore();
    c.textBaseline = "alphabetic";
    for (let r = r0; r < r1 && (loop || r < g.rows); r++) for (let k = 0; k < g.cols; k++) {
      let i = r * g.cols + k; if (i >= N) { if (!loop) break; i %= N; }
      const x = k * g.cw, y = top + r * g.rh, cx = x + g.cw * .66, cy = y + g.rh / 2;
      if (holes && holes.some((h) => cx + g.cw * .42 > h[0] && x < h[2] && y + g.rh > h[1] && y < h[3])) continue;
      let b = 0;
      for (const l of lights) { const d = Math.hypot(cx - l[0], cy - l[1]) / l[2]; if (d < 1) b = Math.max(b, l[3] * Math.min(1, 1.5 * (1 - d))); }
      const t = Math.round(b * 16), read = i < readTo ? "R" : "", dn = S.results[i] < 0;
      nums.push([TONE[(dn ? "dn" : "up") + read][t], label[i], x + g.cw - g.cw * .09, y + g.rh * .68]);
      if (g.wide) syms.push([TONE["sym" + read][t], S.symbols[+S.book[i]], x + g.cw * .09, y + g.rh * .66]);
    }
    c.font = "700 " + g.fs + "px Besley, Georgia, serif"; c.textAlign = "right";
    for (const n of nums) { c.fillStyle = n[0]; c.fillText(n[1], n[2], n[3]); }
    c.font = "500 " + (g.fs * .68).toFixed(1) + "px 'National Park', sans-serif"; c.textAlign = "left";
    for (const n of syms) { c.fillStyle = n[0]; c.fillText(n[1], n[2], n[3]); }
  }

  /* ---- all 101 evaluations ---- */
  const WINDOW = S.rules.days, ROOM = S.rules.room, STORY = S.story, all = [], pile = {};
  for (let d = 1; d <= S.scene.length; d++) {
    const a = C.attempt(d), n = a.pts.length - 1, key = a.end + n;
    a.n = n; a.slot = pile[key] = (pile[key] || 0) + 1; all.push(a);
  }

  const root = document.documentElement.classList, track = $("track"), room = $("room"), tool = $("tool"), slider = $("start");
  const panels = [$("panel-1"), $("panel-2")], caps = [...room.querySelectorAll(".cap")];
  const still = window.matchMedia("(prefers-reduced-motion: reduce)");
  let c, g, W, H, V, live, sky, big, small, wallTop, base, chamber, yS, yF, pad, right, span, first, keysX, holes = [];

  function measure() {
    live = !still.matches; root.toggle("live", live); root.toggle("still", !live);
    W = stage.clientWidth; g = grid(W);
    const wide = g.wide;
    big = wide ? 124 : 80; small = wide ? 92 : 60;
    if (live) { H = stage.clientHeight; V = Math.min(H, $("svh").offsetHeight || H); }
    else { V = H = wide ? 520 : 430; cv.style.height = H + "px"; }
    c = fit(cv, W, H);
    sky = wide ? 330 : 165; base = sky + g.rows * g.rh;
    chamber = live ? (wide ? Math.max(250, V * .36) : Math.max(208, V * .32)) : 86;
    yS = chamber; yF = live ? (wide ? yS + V * .35 : Math.min(yS + V * .36, V - 214)) : H - 128;
    pad = wide ? Math.max(70, (W - 1120) / 2 + 36) : 38; right = wide ? pad + 30 : 34;
    span = live ? V * 4.6 : 0;
    const f = wide ? [.76, .8, .77, .25, .22, .36] : [.84, .84, .82, .19, .17, .4];
    keysX = [[0, f[0]], [.1, f[1]], [.35, f[2]], [.51, f[3]], [.76, f[4]], [.88, f[5]], [1, pad / W]];
    if (!live) { track.style.height = ""; return; }
    // The two signs hang in the wall, cut to whole cells.
    const wideCols = wide ? Math.max(3, Math.ceil(470 / g.cw)) : 3;
    holes = panels.map((p, i) => {
      p.style.width = wideCols * g.cw + "px"; p.style.height = "";
      const rows = Math.ceil((p.scrollHeight + 4) / g.rh), row = Math.round(g.rows * (i ? .52 : .13));
      p.style.height = rows * g.rh + "px";
      const x = i ? W - wideCols * g.cw : 0, y = sky + row * g.rh;
      p.style.left = x + "px"; return [x, y, x + wideCols * g.cw, y + rows * g.rh];
    });
    room.style.height = chamber + "px";
    tool.style.top = yF + (wide ? 104 : 74) + "px";
    track.style.height = base + span + H + "px";
    first = track.getBoundingClientRect().top + window.scrollY;
  }
  const X = (d) => pad + d * (W - pad - right) / WINDOW;
  const Y = (v) => yS + (g.wide ? 20 : 13) + clamp(v, 0, ROOM * 1.12) * (yF - yS - 20) / ROOM;
  function wallX(y) {
    const u = clamp((y - sky) / (base - sky)); let i = 1; while (i < keysX.length - 1 && u > keysX[i][0]) i++;
    const a = keysX[i - 1], b = keysX[i];
    return W * mix(a[1], b[1], ease(part(u, a[0], b[0]))) + Math.sin((y - sky) / 74) * W * .014 * ease(part(u, 0, .06)) * ease(part(u, 1, .92));
  }

  /* ---- state that moves ---- */
  let at = NaN, win = STORY, sel = STORY, dug = 99, digging = false, turn = 0, face = 1, swing = 0, sv = 0, lastX = 0, lastY = 0, shake = 0, wasOver = false;
  let bits = [], pointer = null, plight = 0, lit = 0, until = 0, raf = 0, last = 0, seen = true, step = -1;

  function crumbs(x, y, n, dx) {                   // the numbers it digs out
    for (let i = 0; i < n && bits.length < 46; i++) {
      const v = S.results[(Math.random() * N) | 0];
      bits.push({ x: x + (Math.random() - .5) * 30, y: y + (Math.random() - .5) * 20, vx: (Math.random() - .5) * 230 - dx * 120, vy: -90 - Math.random() * 190,
        t: 0, life: .55 + Math.random() * .5, s: Math.random() < .55 ? String(Math.abs(v)).slice(0, 1 + (Math.random() * 3 | 0)) : "", z: 4 + Math.random() * 5, a: Math.random() * 6, col: v < 0 ? "#FF9A74" : Math.random() < .5 ? "#9CCFA8" : "#FFF3D2" });
    }
  }

  function tunnel(points, width, edge) {
    if (points.length < 2) return;
    c.lineJoin = c.lineCap = "round"; c.beginPath(); points.forEach((p, i) => (i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])));
    if (edge) { c.strokeStyle = edge; c.lineWidth = width + 5; c.stroke(); }
    c.strokeStyle = HOLE; c.lineWidth = width; c.stroke();
  }
  function pathTo(a, t) {
    const pts = [], n = Math.min(Math.floor(t), a.n);
    for (let i = 0; i <= n; i++) pts.push([X(i), Y(a.pts[i].depth)]);
    if (t < a.n) { const p = a.pts[n], q = a.pts[n + 1]; pts.push([X(t), Y(mix(p.depth, q.depth, t - n))]); }
    return pts;
  }
  function tag(x, y, big, sub, side) {
    c.font = "700 " + (g.wide ? 17 : 15) + "px 'National Park', sans-serif"; c.textAlign = "left"; c.textBaseline = "alphabetic";
    let w = c.measureText(big).width; if (sub) { c.font = "500 13px 'National Park', sans-serif"; w = Math.max(w, c.measureText(sub).width); }
    const h = sub ? 47 : 29; w += 20;
    x = clamp(side < 0 ? x - w : x, 6, W - w - 6);
    c.fillStyle = LAMP; c.fillRect(x, y, w, h); c.fillStyle = INK;
    if (sub) { c.fillText(sub, x + 10, y + 18); c.font = "700 " + (g.wide ? 17 : 15) + "px 'National Park', sans-serif"; c.fillText(big, x + 10, y + 37); }
    else c.fillText(big, x + 10, y + 20.5);
  }

  /* ---- one frame ---- */
  function frame(now) {
    raf = 0;
    const dt = Math.min(.05, (now - last) / 1000 || .016); last = now;
    const goal = live ? -track.getBoundingClientRect().top : base;
    at = isNaN(at) || Math.abs(goal - at) > V * 3 ? goal : at + (goal - at) * (1 - Math.exp(-dt * 16));
    if (Math.abs(goal - at) < .4) at = goal;
    const cam = clamp(at, 0, base), q = live ? clamp((at - base) / span) : 1;
    lit = Math.min(1, lit + dt * 1.1); plight += ((pointer ? 1 : 0) - plight) * Math.min(1, dt * 8);
    c.clearRect(0, 0, W, H); c.save();
    if (shake > .01) { c.translate(Math.sin(now / 17) * shake * 7, Math.cos(now / 23) * shake * 9); shake *= Math.exp(-dt * 7); }

    const top = base - cam;                         // where the evaluation room starts on the screen
    let mx, my, size, want = 0, facing = 1, dark = 0, show = null, underground = true;

    /* the way down */
    // It starts on the surface, then settles a little below the middle of the screen while the wall goes by.
    const stand0 = sky - big * FOOT, eye = .56 * V, wait = Math.max(70, first + sky - eye), soft = (u) => (u + Math.sqrt(u * u + 14400)) / 2, soft0 = soft(-wait);
    const wy = stand0 + soft(Math.max(0, at + first) - wait) - soft0;
    const hit = base - stand0 + soft0 + wait - first, fall = live ? clamp((at - hit) / (base - hit) / .9) : 1;
    if (fall <= 0) {
      const slope = (wallX(wy + 8) - wallX(wy - 8)) / 16, deep = clamp((wy - stand0) / big);
      mx = wallX(Math.max(wy, sky)); my = wy - cam; size = big; dark = 1 - ease(clamp(deep * 1.4 - .2));
      facing = slope < -.25 ? -1 : 1; want = Math.atan2(1, Math.abs(slope)) * .62 * deep; underground = deep > .5;
      const n = clamp(Math.floor((wy - sky) / g.rh) + 1, 0, g.rows) * g.cols;
      if (deep > .9) show = [cash(sums[Math.min(n, N) - 1]), Math.min(n, N) + " trades read"];
    }
    if (top > -1 && cam < base) {
      const lights = [[lastX, lastY, (g.wide ? 330 : 200) * (.4 + .6 * lit), lit]];
      if (pointer && plight > .02) lights.push([pointer[0], pointer[1], 190, .7 * plight]);
      wall(c, g, W, sky - cam, Math.max(0, sky - cam), Math.min(H, top), lights, clamp(Math.floor((wy - sky) / g.rh) + 1, 0, g.rows) * g.cols, holes.map((h) => [h[0], h[1] - cam, h[2], h[3] - cam]));
      c.fillStyle = INK; c.fillRect(0, sky - cam - 1.5, W, 3);
      if (wy > sky) {
        const pts = [], end = Math.min(wy, base + 40); for (let y = Math.max(sky, cam - 60); y < end; y += 9) pts.push([wallX(y), y - cam]);
        if (wy < base) pts.push([wallX(wy), wy - cam]);
        c.save(); c.beginPath(); c.rect(0, sky - cam, W, base - sky); c.clip(); tunnel(pts, big * .6); c.restore();
      }
    }

    /* the evaluation */
    let over = null;
    if (top < H) {
      c.save(); c.translate(0, top);
      c.fillStyle = MIST; if (live) c.fillRect(0, 0, W, chamber);
      const toolOn = q > .935, F = part(q, .7, .915);
      const target = q < .44 ? STORY : q < .475 ? mix(STORY, STORY - 1, ease(part(q, .44, .47))) : q < .7 ? STORY - 1 : q < .915 ? 1 + 100 * F : sel;
      win += (target - win) * (1 - Math.exp(-dt * (toolOn ? 9 : 16))); if (Math.abs(win - target) < .003) win = target;
      const cw = X(1) - X(0), floorOn = live ? ease(part(q, .005, .05)) : 1, first = Math.floor(win) - 1;
      c.fillStyle = DEEP; c.fillRect(0, yS, W, H - yS + 60);
      c.fillStyle = ROWS[1]; c.fillRect(0, yS, W, yF - yS);
      // one column per trading day, with that day's result written down it
      const lx = lastX, ly = lastY - top, R = g.wide ? 260 : 150, fs = Math.min(cw * .82, 46), quiet = F > 0 ? 1 - .45 * Math.min(1, F * 5) : 1;
      for (let d = first - Math.ceil(pad / cw); X(d - win + 1) < W; d++) {
        const x = X(d - win + 1); if ((d % 2 + 2) % 2) { c.fillStyle = ROWS[0]; c.fillRect(x, yS, cw + .5, yF - yS); }
      }
      if (lastY > top) halo(c, lx, ly, R * 1.25, .85 * lit * (F > 0 && !toolOn ? .5 : 1));
      if (pointer && plight > .02) halo(c, pointer[0], pointer[1] - top, 170, .5 * plight);
      c.font = "800 " + fs.toFixed(1) + "px Besley, Georgia, serif"; c.textBaseline = "middle";
      for (let d = first - Math.ceil(pad / cw); X(d - win + 1) < W; d++) {
        const v = S.days[d]; if (v === undefined) continue;
        const x = X(d - win + 1) + cw / 2, up = v >= 0, y0 = up ? yS + 14 : yF - 14, my0 = up ? yS + 70 : yF - 70;
        let b = clamp(1.35 * (1 - Math.hypot(x - lx, my0 - ly) / R)) * lit;
        if (pointer) b = Math.max(b, plight * .7 * clamp(1.4 * (1 - Math.hypot(x - pointer[0], my0 - pointer[1] + top) / 190)));
        c.save(); c.translate(x, y0); c.rotate(Math.PI / 2); c.textAlign = up ? "left" : "right"; c.globalAlpha = quiet;
        c.fillStyle = TONE[up ? "big" : "bigN"][Math.round(b * 16)]; c.fillText(signed(v), 0, fs * .05); c.restore();
      }
      c.fillStyle = INK; c.fillRect(0, yS - 1.5, W, 3); if (live) c.fillRect(0, 0, W, 3);

      const fade = c.createLinearGradient(0, H - top - 130, 0, H - top);          // the light ends before the picture does
      fade.addColorStop(0, "rgba(14,33,25,0)"); fade.addColorStop(1, DEEP); c.fillStyle = fade; c.fillRect(0, Math.max(yF + 4, H - top - 130), W, 131);

      /* every purchase day at once */
      const sq = g.wide ? 9 : 5, gap = sq + (g.wide ? 1.5 : 1);
      const done = { P: 0, T: 0, O: 0 };
      if (F > 0) for (let j = 0; j < all.length; j++) {
        const a = all[j], t = clamp((F * 1.25 - j / all.length) / .25); if (t <= 0) break;
        const pts = pathTo(a, t * a.n); c.beginPath(); pts.forEach((p, i) => (i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])));
        c.globalAlpha = toolOn || !live ? .5 : .75; c.strokeStyle = END[a.end]; c.lineWidth = g.wide ? 1.8 : 1.1; c.lineJoin = "round"; c.stroke();
        if (t === 1) {
          done[a.end]++;
          const drop = 1 - ease(clamp(((F * 1.25 - j / all.length) / .25 - 1) * 3)), i = a.slot - 1;
          let px = X(a.n) - sq / 2, py;
          if (a.end === "P") py = yS - 3 - gap * (i + 1) - drop * 50; else if (a.end === "T") py = yF + 5 + gap * i - drop * 60; else { px = X(WINDOW) + (g.wide ? 16 : 9); py = yF - 4 - gap * (i + 1) - drop * 60; }
          c.globalAlpha = 1 - drop * .7; c.fillStyle = a.end === "P" ? "#3F7F50" : END[a.end]; c.fillRect(px, py, sq, sq);
          if (toolOn && j === sel - 1) { c.globalAlpha = 1; c.strokeStyle = a.end === "P" ? INK : "#fff"; c.lineWidth = 2; c.strokeRect(px - 1.5, py - 1.5, sq + 3, sq + 3); }
        }
        c.globalAlpha = 1;
      }

      if (F > 0) for (const k in done) { const n = tally[k]; if (n.textContent !== String(done[k])) n.textContent = done[k]; }

      /* the floor and the calendar */
      const edgeX = Math.max(20, (W - 1120) / 2);
      const hot = clamp(shake * 1.6);
      c.strokeStyle = blend(LAMP, "#FF6A3D", hot); c.lineWidth = 3 + hot * 4; c.setLineDash([14, 8]); c.lineCap = "butt";
      c.beginPath(); c.moveTo(0, yF); c.lineTo(W * floorOn, yF); c.stroke(); c.setLineDash([]);
      c.globalAlpha = floorOn; c.font = "500 " + (g.wide ? 14.5 : 13) + "px 'National Park', sans-serif"; c.textBaseline = "alphabetic"; c.textAlign = "left"; c.fillStyle = "#B9CCC1";
      if (F === 0) c.fillText("The floor: " + C.money(ROOM) + " below the best close", edgeX, yF + 24);
      c.textAlign = "center"; const dy = yF + (F > 0 ? (g.wide ? 94 : 62) : (g.wide ? 50 : 44));
      for (const d of [1, 5, 10, 15, 20]) c.fillText(d === 1 ? "Day 1" : d, X(d), mix(yF + (g.wide ? 50 : 44), dy, 1));
      c.globalAlpha = 1;

      /* the mole at work */
      const home = [X(0), yS - small * FOOT]; let a = null, t = 0, out = 0;
      if (toolOn || !live) {
        a = all[sel - 1]; if (digging) { dug += dt * (7 + a.n * .75); if (dug >= a.n) { dug = a.n; digging = false; } }
        t = Math.min(dug, a.n); out = a.end === "P" && !digging ? 1 : 0;
      } else if (q >= .47) {
        a = all[STORY - 2]; t = part(q, .475, .59) * a.n; out = ease(part(q, .59, .605));
        if (q > .655) { t = a.n * (1 - part(q, .66, .69)); }
      } else {
        a = all[STORY - 1]; t = q < .37 ? part(q, .06, .3) * a.n : a.n * (1 - part(q, .38, .43));
      }
      if (fall > 0) {
        size = small;
        if (fall < 1) {
          const f = clamp(fall * 1.02), y0 = base - 10 - cam - top;
          mx = X(0); my = top + mix(y0, home[1], f * f); dark = clamp(f * 6); size = mix(big, small, ease(clamp(f * 1.6))); want = (1 - f) * 1.1; underground = f < .12;
        } else if (t <= 0 || (q > .655 && q < .935 && live)) {
          const back = q > .655 && live ? 1 - ease(part(q, .655, .695)) : 0;
          mx = mix(X(0), X(all[STORY - 2].n), back); my = top + home[1]; dark = 1; facing = back > 0 && back < 1 ? -1 : 1; underground = false;
        } else {
          const pts = pathTo(a, t), p = pts[pts.length - 1], o = pts[pts.length - 2] || [p[0] - 1, p[1]];
          tunnel(pts, g.wide ? 30 : 18, toolOn || !live ? (a.end === "P" ? "#BFE3C6" : a.end === "T" ? "#FFD27A" : "#E3EAE5") : null);
          const into = ease(clamp(t / .8)) * (1 - out);
          mx = mix(mix(X(0), p[0], ease(clamp(t / .8))), p[0], out); my = top + mix(home[1], Math.min(p[1] - small * .06, yF - small * .12), into); dark = 1 - ease(clamp(into * 1.5 - .3));
          want = Math.atan2(p[1] - o[1], Math.max(8, p[0] - o[0])) * .5 * into; underground = into > .5;
          const v = a.pts[Math.round(t)].up; if (t > .4) show = [cash(v), ""];
          if (t >= a.n && a.end === "T") over = a;
          if (F === 0 && !toolOn && live) {
            const day = Math.round(t), left = Math.max(0, ROOM - mix(a.pts[Math.floor(t)].depth, a.pts[Math.min(a.n, Math.floor(t) + 1)].depth, t % 1)), y = yF + (g.wide ? 122 : 98);
            c.textAlign = "left"; c.textBaseline = "alphabetic"; c.font = "800 " + (g.wide ? 46 : Math.min(30, W * .068)) + "px Besley, Georgia, serif"; c.fillStyle = PALE;
            c.fillText("Day " + day, edgeX, y); const w = c.measureText("Day 20").width + (g.wide ? 44 : 22);
            c.fillStyle = left < 1 ? "#FF9A74" : left < 700 ? "#FFD27A" : "#8FC19C";
            c.fillText(left < 1 ? "Through the floor" : C.money(left) + " above the floor", g.wide ? edgeX + w : edgeX, g.wide ? y : y + 40);
          }
        }
      }
      c.restore();
    }
    if (over && !wasOver && live && now - born > 400) { shake = 1; crumbs(mx, my, 16, 0); }
    wasOver = !!over;

    /* crumbs, mole, lamp */
    for (let i = bits.length - 1; i >= 0; i--) {
      const b = bits[i]; b.t += dt; if (b.t > b.life) { bits.splice(i, 1); continue; }
      b.vy += 620 * dt; b.x += b.vx * dt; b.y += b.vy * dt;
      c.save(); c.globalAlpha = 1 - b.t / b.life; c.translate(b.x, b.y); c.rotate(b.a + b.t * 5); c.fillStyle = b.col;
      if (b.s) { c.font = "700 " + (g.wide ? 17 : 13) + "px Besley, serif"; c.textAlign = "center"; c.fillText(b.s, 0, 0); } else c.fillRect(-b.z / 2, -b.z / 2, b.z, b.z);
      c.restore();
    }
    if (mx !== undefined && isFinite(my)) {
      const vx = mx - lastMx, vy = my + cam - lastMy; lastMx = mx; lastMy = my + cam;
      turn += (want - turn) * Math.min(1, dt * 13); face += (facing - face) * Math.min(1, dt * 14);
      sv += (-swing * 70 - sv * 3.4 - clamp(vx, -30, 30) * 2.6 * Math.sign(face || 1) + Math.sin(now / 900) * .5) * dt; swing = clamp(swing + sv * dt, -.9, .9);
      const moved = Math.hypot(vx, vy); if (underground && moved > 1.2 && live) crumbs(mx + face * size * .2, my, Math.min(4, 1 + moved / 9 | 0), Math.sign(vx));
      const bob = underground && moved > .6 ? Math.sin(now / 52) * 1.6 : 0;
      const flame = .92 + .08 * Math.sin(now / 83) + .05 * Math.sin(now / 37);
      if (dark > .5) halo(c, lastX, lastY, size * 1.7, .8 * lit * dark);
      // Pale where it is dark, dark where it is light: the coat changes exactly at the surface.
      const coat = (d) => mole(c, mx, my + bob, size, turn, Math.abs(face) < .12 ? .12 : face, swing, d, lit < .35 ? lit * 2 * (.5 + .5 * Math.sin(now / 31)) : flame);
      const day = [[top, live ? chamber : yS]]; if (live) day.push([-999, sky - cam + 999]);
      const L = coat(0); c.save(); c.beginPath(); day.forEach((k) => c.rect(0, k[0], W, k[1])); c.clip(); coat(1); c.restore();
      halo(c, L[0], L[1], size * .62, .75 * lit);
      lastX = L[0]; lastY = L[1];
      if (show) {
        const up = dark > .5, s = mx > W * .72 ? -1 : 1;
        const ty = Math.max(8, my - size * (up ? .5 : .62) - (show[1] ? 24 : 6)), tx = mx + s * size * .62, x0 = s < 0 ? tx - 118 : tx;
        if (show[1] && holes.some((h) => x0 < h[2] && x0 + 118 > h[0] && ty + 50 > h[1] - cam && ty < h[3] - cam)) tag(mx - 56, my - size * 1.2, show[0], show[1], 1);
        else tag(tx, ty, show[0], show[1], s);
      }
    }
    c.restore();

    /* the words follow the scene */
    if (live) {
      panels.forEach((p, i) => { const y = holes[i][1] - cam; p.style.transform = "translate3d(0," + y.toFixed(1) + "px,0)"; p.style.visibility = y < H && y + 400 > 0 ? "visible" : "hidden"; });
      room.style.transform = "translate3d(0," + top.toFixed(1) + "px,0)"; room.style.visibility = top < H ? "visible" : "hidden";
      const s = fall < .93 ? -2 : q < .3 ? 0 : q < .405 ? 1 : q < .6 ? 2 : q < .69 ? 3 : 4;
      if (s !== step) { step = s; caps.forEach((k, i) => k.classList.toggle("on", i === s)); }
      const on = q > .935; if (on !== !tool.inert) { tool.inert = !on; tool.classList.toggle("on", on); if (on) choose(sel, true); }
    }
    if (seen && (now < until || at !== goal || bits.length || digging || shake > .01 || lit < 1)) raf = requestAnimationFrame(frame); else last = 0;
  }
  let lastMx = 0, lastMy = 0; const born = performance.now();
  function wake(ms) { until = Math.max(until, performance.now() + (ms || 1800)); if (!raf && seen) { last = performance.now(); raf = requestAnimationFrame(frame); } }

  /* ---- pick a day yourself ---- */
  function choose(d, animate) {
    sel = clamp(d, 1, all.length); slider.value = sel;
    dug = animate && live ? 0 : all[sel - 1].n; digging = dug === 0;
    $("verdict").textContent = C.sentence(sel, all[sel - 1]);
    slider.setAttribute("aria-valuetext", "Day " + sel);
    $("earlier").disabled = sel <= 1; $("later").disabled = sel >= all.length; wake();
  }
  slider.max = all.length;
  const count = (k) => all.filter((a) => a.end === k).length;
  $("ticks").innerHTML = S.scene.split("").map((k) => '<i class="' + k + '"></i>').join("");
  $("scene-keys").innerHTML = "<span><i class=\"P\"></i><span><b>" + count("P") + "</b> of " + all.length + " starts pass</span></span><span><i class=\"T\"></i><span><b>" + count("T") + "</b> hit the floor</span></span><span><i class=\"O\"></i><span><b>" + count("O") + "</b> run out of time</span></span>";
  if (!count("O")) $("scene-keys").lastChild.style.display = "none";
  const tally = {}; ["P", "T", "O"].forEach((k, i) => (tally[k] = $("scene-keys").querySelectorAll("b")[i]));
  slider.addEventListener("input", () => choose(+slider.value, false));
  slider.addEventListener("change", () => choose(+slider.value, true));
  $("later").addEventListener("click", () => choose(sel + 1, true));
  $("earlier").addEventListener("click", () => choose(sel - 1, true));

  stage.addEventListener("pointermove", (e) => { if (e.pointerType === "touch") return; const r = stage.getBoundingClientRect(); pointer = [e.clientX - r.left, e.clientY - r.top]; wake(); });
  stage.addEventListener("pointerleave", () => { pointer = null; wake(); });
  window.addEventListener("scroll", () => wake(), { passive: true });
  let wasW = 0, wasH = 0;
  function resize(force) {
    const w = stage.clientWidth, h = window.innerHeight;
    // A phone's address bar changes the height all the time; only a real change counts.
    if (!force && w === wasW && Math.abs(h - wasH) < 140) return;
    wasW = w; wasH = h; measure(); at = NaN; if (!live) { tool.inert = false; tool.classList.add("on"); choose(sel, false); } wake();
  }
  window.addEventListener("resize", () => resize(false));
  still.addEventListener && still.addEventListener("change", () => resize(true));
  if (window.IntersectionObserver) new IntersectionObserver((e) => { seen = e[e.length - 1].isIntersecting; if (seen) wake(); }).observe(stage);
  tool.inert = !still.matches; resize(true); wake(12000);
  if (document.fonts && document.fonts.load) Promise.all(["700 20px Besley", "800 40px Besley", "500 14px 'National Park'", "700 17px 'National Park'"].map((f) => document.fonts.load(f))).then(() => resize(true), () => {});
  window.addEventListener("load", () => resize(true));

  /* ---- the last room: the light comes on ---- */
  const end = $("last"), ev = $("last-scene");
  if (end && ev) {
    let ec, eg, ew, eh, power = 0, on = false, r2 = 0, t2 = 0, hand = null, hx = 0, hy = 0, gaps = [], es = 0, esv = 0;
    const size2 = () => {
      ew = end.clientWidth; eh = end.clientHeight; eg = grid(ew); ec = fit(ev, ew, eh); const b = end.getBoundingClientRect();
      gaps = [...end.querySelectorAll("h2,.btn")].map((n) => { const r = n.getBoundingClientRect(); return [r.left - b.left - 14, r.top - b.top - 6, r.right - b.left + 14, r.bottom - b.top + 6]; });
    };
    const draw2 = (now) => {
      r2 = 0; const dt = Math.min(.05, (now - t2) / 1000 || .016); t2 = now;
      power += ((on ? 1 : 0) - power) * Math.min(1, dt * (on ? 1.5 : 5)); if (still.matches) power = 1;
      const m = eg.wide ? 210 : 118, x = ew - (eg.wide ? Math.max(170, (ew - 1120) / 2 + 150) : 78), y = eh - m * FOOT - (eg.wide ? 60 : 26);
      esv += (-es * 26 - esv * 1.3 + (hand ? clamp((hand[0] - hx) / 260, -1, 1) * 4 : 0) + Math.sin(now / 800) * .35) * dt; es = clamp(es + esv * dt, -.5, .5);
      ec.fillStyle = HOLE; ec.fillRect(0, 0, ew, eh);
      const flick = on && power < .3 ? .55 + .45 * Math.sin(now / 29) : 1, R = Math.hypot(ew, eh) * (.12 + .78 * power);
      const lights = [[hx || x, hy || y, R, .15 + .85 * power * flick, .5]];
      if (hand) lights.push([hand[0], hand[1], 210, .8]);
      wall(ec, eg, ew, 0, 0, eh, lights, 0, gaps, true);
      ec.lineCap = "round"; ec.strokeStyle = HOLE; ec.lineWidth = m * .62; ec.beginPath();      // the way it came
      const tx = eg.wide ? ew * .97 : ew + 8; ec.moveTo(tx, -m); ec.bezierCurveTo(tx - m * .3, eh * .3, x + m * 1.1, eh * .42, x + m * .1, y); ec.stroke();
      ec.lineWidth = m * .8; ec.beginPath(); ec.moveTo(x + m * .12, y + m * .02); ec.lineTo(x - m * .1, y + m * .06); ec.stroke();
      const L = mole(ec, x, y, m, 0, -1, es, 0, power * flick + .1); hx = L[0]; hy = L[1]; halo(ec, hx, hy, m * .9 * power, .9 * flick);
      if (on && !still.matches && (power < .995 || hand || now < stop)) r2 = requestAnimationFrame(draw2);
    };
    let stop = 0; const go2 = () => { stop = performance.now() + 6000; if (!r2) { t2 = performance.now(); r2 = requestAnimationFrame(draw2); } };
    const again = () => { size2(); go2(); };
    again(); window.addEventListener("resize", again); if (document.fonts && document.fonts.ready) document.fonts.ready.then(again);
    end.addEventListener("pointermove", (e) => { if (e.pointerType === "touch") return; const b = end.getBoundingClientRect(); hand = [e.clientX - b.left, e.clientY - b.top]; go2(); });
    end.addEventListener("pointerleave", () => { hand = null; go2(); });
    if (window.IntersectionObserver) new IntersectionObserver((e) => { on = e[e.length - 1].intersectionRatio > .45; go2(); }, { threshold: [0, .45, .46] }).observe(end); else on = true;
  }
})();
