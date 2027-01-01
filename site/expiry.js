/* When does the money run out? The averages of a trading report, replayed trade by trade.
   Everything is worked out in the browser; nothing is sent or stored. */
(function () {
  "use strict";
  const WEEKS = 260, RUNS = 5000, LEFT = .1;      // five years; own money has run out when a tenth of it is left
  const MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

  /* One report is a sample. With 60 trades behind it a win rate of 46% could be 40% or 52%,
     so every replay draws its own from what the report allows (Beta), then plays it out. */
  function replay(o) {
    let s = 20270101;
    const r = () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    const normal = () => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(6.283185307179586 * r());
    const gamma = (a) => {
      if (a < 1) return gamma(a + 1) * Math.pow(1 - r(), 1 / a);
      const d = a - 1 / 3, c = 1 / Math.sqrt(9 * d);
      for (;;) { const x = normal(), v = Math.pow(1 + c * x, 3); if (v > 0 && Math.log(1 - r()) < .5 * x * x + d - d * v + d * Math.log(v)) return d * v; }
    };
    const T = Math.max(1, Math.ceil(o.week * WEEKS)), runs = RUNS;
    const up = o.shrink ? Math.log(1 + o.win / o.money) : o.win / o.money;
    const down = o.shrink ? Math.log(Math.max(1e-9, 1 - o.loss / o.money)) : -o.loss / o.money;
    const start = o.shrink ? 0 : 1, floor = o.room > 0 ? Math.max(.001, 1 - o.room / o.money) : LEFT, end = (o.shrink ? Math.log(floor) : floor) + 1e-9;
    const hits = new Float64Array(runs), c4 = new Float64Array(5), c16 = new Float64Array(17);
    const chances = (n, p, out) => { let q = Math.pow(1 - p, n), c = q; for (let k = 0; k <= n; k++) { out[k] = c; q *= (n - k) / (k + 1) * p / (1 - p); c += q; } };
    const pick = (table, n) => { const q = r(); let w = 0; while (w < n && q > table[w]) w++; return w; };
    for (let i = 0; i < runs; i++) {
      let p = o.wins;
      if (o.seen > 0) { const a = gamma(o.wins * o.seen + .5), b = gamma((1 - o.wins) * o.seen + .5); p = a / (a + b); }
      const mean = p * up + (1 - p) * down, spread = p * (1 - p) * (up - down) * (up - down);
      const safe = mean > 0 ? end + spread / (2 * mean) * 9.21 : Infinity;      // ruin from up here: under 1 in 10,000
      p = Math.min(1 - 1e-9, p); chances(4, p, c4); chances(16, p, c16);
      let x = start, k = 0, hit = Infinity;
      while (k < T && x < safe) {
        // no run of losses can empty the account in fewer trades than this, so they can be played in one go
        const deep = Math.ceil((end - x) / down) - 1, n = deep >= 64 && deep * p * (1 - p) > 16 ? deep : deep >= 16 ? 16 : deep >= 4 ? 4 : 1;
        const won = n === 1 ? +(r() < p) : n === 4 ? pick(c4, 4) : n === 16 ? pick(c16, 16) : Math.min(n, Math.max(0, Math.round(n * p + Math.sqrt(n * p * (1 - p)) * normal())));
        k += n; x += won * up + (n - won) * down;
        if (x <= end) { hit = k; break; }
      }
      hits[i] = hit <= T ? hit : Infinity;
    }
    hits.sort();
    const at = (share) => hits[Math.min(runs - 1, Math.ceil(share * runs) - 1)] / o.week * 7;      // days from today
    const curve = []; let i = 0;
    for (let m = 0; m <= 60; m++) { const k = m * WEEKS / 60 * o.week; while (i < runs && hits[i] <= k) i++; curve.push(1 - i / runs); }
    return { runs: runs, half: at(.5), early: at(.25), late: at(.75), gone: 1 - curve[60], curve: curve };
  }
  const edge = (o) => o.wins * o.win - (1 - o.wins) * o.loss;

  /* What the page says about a result, in one place so that the picture and the words agree. */
  function read(o) {
    const r = replay(o), kind = r.half < Infinity ? "date" : r.gone >= .1 ? "open" : "none";
    return { r: r, kind: kind, edge: edge(o) };
  }
  function day(days, from) { const d = new Date(from || Date.now()); d.setDate(d.getDate() + Math.max(1, Math.round(days))); return d; }
  const long = (d) => d.getDate() + " " + MON[d.getMonth()] + " " + d.getFullYear();
  const short = (d) => String(d.getDate()).padStart(2, "0") + " " + MON[d.getMonth()].slice(0, 3).toUpperCase() + " " + d.getFullYear();

  /* The ink-jet code on a carton: a 5 by 7 dot face, one number per column, lowest bit on top. */
  const FACE = {
    "0": [62, 65, 65, 65, 62], "1": [0, 66, 127, 64, 0], "2": [98, 81, 73, 73, 70], "3": [34, 65, 73, 73, 54], "4": [24, 20, 18, 127, 16],
    "5": [39, 69, 69, 69, 57], "6": [60, 74, 73, 73, 48], "7": [1, 113, 9, 5, 3], "8": [54, 73, 73, 73, 54], "9": [6, 73, 73, 41, 30],
    A: [124, 18, 17, 18, 124], B: [127, 73, 73, 73, 54], C: [62, 65, 65, 65, 34], D: [127, 65, 65, 65, 62], E: [127, 73, 73, 73, 65], F: [127, 9, 9, 9, 1],
    G: [62, 65, 73, 73, 58], H: [127, 8, 8, 8, 127], I: [0, 65, 127, 65, 0], J: [32, 64, 65, 63, 1], K: [127, 8, 20, 34, 65], L: [127, 64, 64, 64, 64],
    M: [127, 2, 12, 2, 127], N: [127, 4, 8, 16, 127], O: [62, 65, 65, 65, 62], P: [127, 9, 9, 9, 6], Q: [62, 65, 81, 33, 94], R: [127, 9, 25, 41, 70],
    S: [38, 73, 73, 73, 50], T: [1, 1, 127, 1, 1], U: [63, 64, 64, 64, 63], V: [31, 32, 64, 32, 31], W: [63, 64, 56, 64, 63], X: [99, 20, 8, 20, 99],
    Y: [7, 8, 112, 8, 7], Z: [97, 81, 73, 69, 67], "/": [32, 16, 8, 4, 2], ".": [0, 96, 96, 0, 0], "+": [8, 8, 62, 8, 8], "-": [8, 8, 8, 8, 8], "%": [35, 19, 8, 100, 98]
  };
  function dots(text) {
    const out = []; let x = 0;
    for (const c of text.toUpperCase()) { const g = FACE[c]; if (g) g.forEach((b, i) => { for (let y = 0; y < 7; y++) if (b >> y & 1) out.push([x + i, y]); }); x += c === " " ? 4 : 6; }
    return { at: out, width: x - 1 };
  }

  window.EXPIRY = { replay: replay, read: read, edge: edge, dots: dots, day: day, short: short };
  const $ = (id) => document.getElementById(id), form = $("expiry");
  if (!form) return;

  const num = (id) => Math.max(0, parseFloat($(id).value) || 0);
  const cash = (x) => { const a = Math.abs(x); return "$" + (a < 10 ? a.toFixed(2).replace(/\.00$/, "") : Math.round(a).toLocaleString("en-US")); };
  const tidy = (x) => String(+x.toFixed(x < 1 ? 2 : 1));
  const of100 = (x) => Math.round(x * 100), lasts = (r) => r.gone > 0 ? Math.min(99, of100(1 - r.gone)) : 100;
  const prop = () => document.querySelector("[name=over]:checked").value === "prop";
  const input = () => ({ money: num("money"), week: Math.min(400, num("week")), wins: num("wins") <= 1 ? num("wins") : Math.min(100, num("wins")) / 100, win: num("win"), loss: num("loss"), seen: Math.round(num("seen")),
    shrink: document.querySelector("[name=size]:checked").value === "shrink", prop: prop(), room: prop() ? Math.min(num("room-left"), num("money")) : 0 });

  const css = {}, ink = (n) => css[n] || (css[n] = getComputedStyle(document.documentElement).getPropertyValue("--" + n).trim()), TYPE = "Overpass,\"Helvetica Neue\",sans-serif";

  /* The carton. Drawn on a canvas so that the picture people save is the one they see. */
  const art = Array.from(document.querySelectorAll("#mole path, #mole ellipse"), (n) => {
    const p = new Path2D(n.getAttribute("d") || ""), c = (n.getAttribute("fill").match(/--(\w+)/) || [])[1];
    if (n.tagName === "ellipse") p.ellipse(+n.getAttribute("cx"), +n.getAttribute("cy"), +n.getAttribute("rx"), +n.getAttribute("ry"), 0, 0, 7);
    return { p: p, c: c, rule: n.getAttribute("fill-rule") || "nonzero" };
  });
  function carton(canvas, W, H, scale, o, v, link) {
    canvas.width = Math.round(W * scale); canvas.height = Math.round(H * scale);
    const g = canvas.getContext("2d"), u = W / 1000;
    g.setTransform(scale * u, 0, 0, scale * u, 0, 0);
    const h = H / u, fill = (c, pts) => { g.fillStyle = c; g.beginPath(); pts.forEach((p, i) => g[i ? "lineTo" : "moveTo"](p[0], p[1])); g.closePath(); g.fill(); };
    fill(v.kind === "date" ? ink("yellow") : ink("sky"), [[0, 0], [1000, 0], [1000, h], [0, h]]);
    const L = 70, R = 790, top = 372, dx = 150, dy = -44, y1 = 212, y0 = 62, a = L + dx / 2, b = R + dx / 2;      // front, depth, ridge, seam
    fill("rgba(17,24,44,.16)", [[R + dx, top + dy], [1000, top + 30], [1000, h], [R + dx, h]]);
    fill(ink("white"), [[L, top], [R, top], [R, h], [L, h]]);
    fill(ink("rule"), [[R, top], [R + dx, top + dy], [R + dx, h], [R, h]]);
    fill(ink("day"), [[L, top], [R, top], [b, y1], [a, y1]]);
    fill(ink("steel"), [[R, top], [R + dx, top + dy], [b, y1]]);
    fill(ink("white"), [[a, y0], [b, y0], [b, y1], [a, y1]]);
    g.strokeStyle = "rgba(17,24,44,.14)"; g.lineWidth = 2;
    for (const y of [y0 + 12, y1 - 12]) { g.beginPath(); g.moveTo(a, y); g.lineTo(b, y); g.stroke(); }
    fill("rgba(17,24,44,.10)", [[a, y1 - 3], [b, y1 - 3], [b, y1 + 6], [a, y1 + 6]]);
    // the code
    const print = (text, x, y, pitch, room) => {
      const d = dots(text); pitch = Math.min(pitch, room / d.width); g.fillStyle = ink("ink"); let j = 7;
      for (const [cx, cy] of d.at) { j = j * 16807 % 2147483647; const q = (j % 100 - 50) / 900; g.beginPath(); g.arc(x + (cx + q + (6 - cy) * .05) * pitch, y + (cy - q) * pitch, pitch * (.43 + q * .5), 0, 7); g.fill(); }
    };
    const pc = (x) => tidy(x / o.money * 100) + "%";
    print(v.kind === "date" ? "EXP " + short(day(v.r.half)) : "NO EXPIRY FOUND", a + 34, y0 + 26, 7.4, b - a - 68);
    print(v.kind === "date" ? "1 OF 4 BY " + short(day(v.r.early)) : lasts(v.r) + " OF 100 LAST 5 YEARS", a + 34, y0 + 98, 3.5, b - a - 68);
    // the label: on the sloping roof, then on the front
    g.save(); g.transform(1, 0, -(a - L) / (top - y1), 1, L + (a - L) / (top - y1) * top, 0);
    g.fillStyle = ink("blue"); g.font = "700 40px " + TYPE; g.fillText("Candor RealityCheck", 40, top - 34);
    g.restore();
    const band = top + 196;
    fill(ink("blue"), [[L, band], [R, band - 26], [R, h], [L, h]]); fill(ink("blue-deep"), [[R, band - 26], [R + dx, band - 26 + dy], [R + dx, h], [R, h]]);
    g.fillStyle = ink("ink"); g.font = "800 " + (o.prop ? 63 : 69) + "px " + TYPE; g.fillText(o.prop ? "Prop firm account" : "Trading account", L + 40, top + 104);
    g.fillStyle = ink("white"); g.font = "500 33px " + TYPE;
    const words = ("Ingredients: " + of100(o.wins) + " winning trades in 100, average win " + pc(o.win) + ", average loss " + pc(o.loss) + ", " + tidy(o.week) + " trades a week" + (o.prop ? ", " + pc(o.room) + " room to lose" : "") + ".").split(" ");
    let line = "", y = band + 62; const width = 430;
    for (const w of words) { if (g.measureText(line + w).width > width) { g.fillText(line, L + 40, y); y += 43; line = ""; } line += w + " "; }
    g.fillText(line, L + 40, y);
    g.font = "700 33px " + TYPE; g.fillStyle = ink("yellow"); g.fillText("May contain traces of luck.", L + 40, y + 52);
    g.font = "500 25px " + TYPE; g.fillStyle = ink("day"); g.fillText("Typed in by the owner, not verified.", L + 40, y + 92);
    const skin = { fur: ink("white"), eye: ink("blue"), iron: ink("white"), flame: ink("yellow") };
    g.save(); g.translate(L + 426, band + 66); g.scale(1.5, 1.5); for (const s of art) { g.fillStyle = skin[s.c] || ink("white"); g.fill(s.p, s.rule); } g.restore();
    if (link) { fill(ink("ink"), [[0, h - 84], [1000, h - 84], [1000, h], [0, h]]); g.fillStyle = ink("white"); g.font = "600 34px " + TYPE; g.fillText("When does yours run out?", 40, h - 31); g.textAlign = "right"; g.fillStyle = ink("yellow"); g.fillText("candorrealitycheck.com/expiry", 960, h - 31); g.textAlign = "left"; }
  }

  window.EXPIRY.carton = carton;

  /* How many of a hundred replays still have money, month by month. */
  function curve(v) {
    const svg = $("alive"), W = Math.max(300, svg.clientWidth || 640), H = 218, l = 0, t = 34, b = H - 30, c = v.r.curve;
    let last = 60; while (last > 12 && c[last - 1] < .02) last--;
    const w = (W - l) / (last + 1); let g = "";
    for (let m = 0; m <= last; m++) { const hgt = c[m] * (b - t); g += '<rect x="' + (l + m * w + .75).toFixed(1) + '" y="' + t + '" width="' + Math.max(1, w - 1.5).toFixed(1) + '" height="' + (b - t) + '" class="was"/><rect x="' + (l + m * w + .75).toFixed(1) + '" y="' + (b - hgt).toFixed(1) + '" width="' + Math.max(1, w - 1.5).toFixed(1) + '" height="' + hgt.toFixed(1) + '" class="is"/>'; }
    const now = new Date(), step = last > 30 ? 12 : last > 15 ? 6 : 3;
    for (let m = 0; m <= last; m += step) { if (m && m * w > W - 70 && (m - step) * w > W - 134) break; const d = new Date(now.getFullYear(), now.getMonth() + m, 1); g += '<text x="' + (l + m * w + 1).toFixed(1) + '" y="' + (H - 9) + '"' + (m && m * w > W - 70 ? ' text-anchor="end" dx="' + w.toFixed(1) + '"' : "") + ">" + (m ? MON[d.getMonth()].slice(0, 3) + " " + d.getFullYear() : "Today") + "</text>"; }
    if (v.kind === "date") { const x = l + (v.r.half / 7 / (WEEKS / 60) + .5) * w, end = x > W * .6;
      g += '<path d="M' + x.toFixed(1) + " " + (t - 8) + "V" + b + '" class="line"/><text class="mark" x="' + (x + (end ? -7 : 7)).toFixed(1) + '" y="' + (t - 12) + '"' + (end ? ' text-anchor="end"' : "") + ">half are over</text>"; }
    svg.setAttribute("viewBox", "0 0 " + W + " " + H); svg.innerHTML = g;
    svg.setAttribute("aria-label", "Of 100 replays, " + of100(c[12]) + " are still going after one year, " + of100(c[24]) + " after two and " + of100(c[60]) + " after five.");
  }

  const MOVES = [
    ["If every trade were half the size", (o) => ({ win: o.win / 2, loss: o.loss / 2 })],
    ["If 5 more trades in 100 were winners", (o) => ({ wins: Math.min(.99, o.wins + .05) })],
    ["If losing trades were a fifth smaller", (o) => ({ loss: o.loss * .8 })],
    ["If you traded half as often", (o) => ({ week: o.week / 2 })]
  ];
  const later = (a, b) => { const m = Math.round((b - a) / 30.4); return m === 0 ? "about the same day" : (Math.abs(m) >= 24 ? tidy(Math.abs(m) / 12) + " years " : Math.abs(m) + (Math.abs(m) === 1 ? " month " : " months ")) + (m > 0 ? "later" : "sooner"); };
  let shown = null, timer = 0;

  function paint() {
    const box = $("carton"), W = Math.max(280, box.parentNode.clientWidth), o = shown.o, v = shown.v;
    box.style.height = Math.round(W * .93) + "px"; carton(box, W, Math.round(W * .93), Math.min(3, window.devicePixelRatio || 1), o, v, false);
    box.setAttribute("aria-label", v.kind === "date" ? "A milk carton for this trading account. The code printed on it says: expires " + long(day(v.r.half)) + "." : "A milk carton for this trading account. The code printed on it says: no expiry found.");
    curve(v);
  }
  function draw() {
    $("room-in").hidden = !prop(); $("own-next").hidden = prop(); $("prop-next").hidden = !prop(); if (prop() && !$("room-left").value) $("room-left").value = Math.round(num("money") * .1);
    const o = input(), all = document.querySelectorAll(".found"), miss = !o.money ? "Put in the money that is in the account now." : !o.week ? "Put in how many trades you make in a week." : !o.win && !o.loss ? "Put in your average winning and losing trade." : o.prop && !o.room ? "Put in how much you can still lose before the maximum loss."
      : !o.loss || o.wins >= 1 ? "Nobody can date an account that never loses. If your report shows no losing trades, look for the ones that are still open." : "";
    $("miss").textContent = miss; $("miss").hidden = !miss; all.forEach((n) => { n.hidden = !!miss; }); if (miss) return;
    const v = read(o), r = v.r, gone = of100(r.gone);
    shown = { o: o, v: v };
    $("when").textContent = v.kind === "date" ? long(day(r.half)) : "No date found";
    $("when-t").textContent = v.kind === "date" ? "By then half of " + r.runs.toLocaleString("en-US") + " replays have " + (o.prop ? "reached the maximum loss." : "run out of money.")
      : v.kind === "open" ? "In five years " + gone + " replays in 100 " + (o.prop ? "reach the maximum loss" : "run out") + ". More than half are still going." : gone < 1 ? "After five years almost every replay is still going." : "After five years " + lasts(r) + " replays in 100 are still going.";
    $("edge").textContent = Math.abs(v.edge) < .005 ? "On these averages a trade makes nothing and loses nothing. What is left is luck." : v.edge < 0 ? "On these averages every trade gives back " + cash(v.edge) + ", about " + cash(v.edge * o.week) + " a week."
      : "On these averages every trade brings " + cash(v.edge) + ". " + (gone ? "Bad luck still ends " + gone + " accounts in 100." : "That holds only if the averages do.");
    $("range").textContent = v.kind !== "date" ? (o.seen && o.seen < 200 ? "These averages come from " + o.seen + " trades. That few can look good by luck." : "") : "One replay in four is over by " + long(day(r.early)) + ". " + (r.late < Infinity ? "One in four is still going on " + long(day(r.late)) + "." : "One in four is still going after five years.");
    const d = day(r.half), two = (n) => String(n).padStart(2, "0"), home = $("home-link"); if (home) home.href = "tell.html#left=" + Math.round(o.money) + (v.kind === "date" ? "&day=" + d.getFullYear() + "-" + two(d.getMonth() + 1) + "-" + two(d.getDate()) : "");
    paint();
    const rows = $("moves"); rows.style.opacity = .45; clearTimeout(timer);
    timer = setTimeout(() => {
      rows.innerHTML = ""; rows.style.opacity = 1;
      for (const [name, change] of MOVES) {
        const n = replay(Object.assign({}, o, change(o))), tr = rows.appendChild(document.createElement("tr"));
        tr.appendChild(document.createElement("th")).textContent = name; tr.firstChild.scope = "row";
        const td = tr.appendChild(document.createElement("td")); td.textContent = n.half < Infinity ? long(day(n.half)) : "no date in five years";
        if (n.half < Infinity && r.half < Infinity) { const s = td.appendChild(document.createElement("span")); s.textContent = later(r.half, n.half); }
      }
    }, 60);
  }

  // a link to a stamp carries shares of the account, never the dollars
  const KEYS = { r: "room-left", m: "money", w: "week", p: "wins", a: "win", l: "loss", n: "seen" };
  function open() {
    const q = new URLSearchParams(location.hash.slice(1)); if (!q.get("l")) return;
    for (const k in KEYS) if (q.get(k) && isFinite(+q.get(k))) $(KEYS[k]).value = +q.get(k);
    document.querySelector('[name=size][value="' + (q.get("s") === "1" ? "shrink" : "same") + '"]').checked = true;
    document.querySelector('[name=over][value="' + (q.get("r") ? "prop" : "own") + '"]').checked = true;
    $("example").textContent = "Somebody shared this account as shares of $1,000. Put in your own numbers to get your date.";
  }
  const link = () => { const o = shown.o, f = (x) => String(+(x / o.money * 1000).toPrecision(5)); return location.origin + location.pathname + "#m=1000&w=" + tidy(o.week) + "&p=" + +(o.wins * 100).toFixed(1) + "&a=" + f(o.win) + "&l=" + f(o.loss) + "&n=" + o.seen + (o.shrink ? "&s=1" : "") + (o.prop ? "&r=" + f(o.room) : ""); };
  const said = (t) => { $("said").textContent = t; };
  $("save").addEventListener("click", () => {
    const c = document.createElement("canvas"); carton(c, 1080, 1080, 1, shown.o, shown.v, true);
    c.toBlob((blob) => {
      const file = window.File && new File([blob], "account-expiry.png", { type: "image/png" });
      if (file && navigator.canShare && navigator.canShare({ files: [file] }) && matchMedia("(pointer: coarse)").matches) { navigator.share({ files: [file] }).catch(() => {}); return; }
      const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "account-expiry.png"; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); said("Saved. It shows percentages, not your dollars.");
    }, "image/png");
  });
  $("copy").addEventListener("click", () => {
    const t = link(), done = () => said("Copied. The link carries percentages, not your dollars.");
    if (navigator.clipboard) navigator.clipboard.writeText(t).then(done, () => said(t)); else said(t);
  });
  let wait = 0;
  form.addEventListener("input", () => { $("example").hidden = true; clearTimeout(wait); wait = setTimeout(draw, 140); said(""); });
  form.addEventListener("submit", (e) => e.preventDefault());
  window.addEventListener("hashchange", () => { open(); draw(); });
  let wide = 0; window.addEventListener("resize", () => { if (shown && innerWidth !== wide) { wide = innerWidth; paint(); } });
  open(); draw(); if (document.fonts) Promise.all([document.fonts.load("800 69px Overpass"), document.fonts.load("600 33px Overpass")]).then(() => shown && paint());
})();
