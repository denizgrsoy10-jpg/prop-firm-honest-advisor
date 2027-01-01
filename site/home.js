/* Candor RealityCheck, home page. Numbers come from sample.js, written by the engine. */
(function () {
  "use strict";
  const S = window.SAMPLE, $ = (id) => document.getElementById(id);
  const still = window.matchMedia("(prefers-reduced-motion: reduce)");
  const money = (x) => "$" + Math.round(Math.abs(x)).toLocaleString("en-US");
  const NUM = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
  const word = (n) => (n <= 10 ? NUM[n] : String(n)), first = (t) => t.charAt(0).toUpperCase() + t.slice(1);
  const clamp = (v) => Math.min(1, Math.max(0, v)), ease = (t) => t * t * (3 - 2 * t);

  /* ---- 1. One futures evaluation, bought on a day you choose ---- */
  const TARGET = S ? S.rules.target : 0, ROOM = S ? S.rules.room : 0, WINDOW = S ? S.rules.days : 0;
  function attempt(day) {
    let up = 0, top = 0; const pts = [{ d: 0, depth: 0, up: 0 }];
    for (let i = 0; i < WINDOW; i++) {
      up += S.days[day - 1 + i];
      top = Math.max(top, up);
      pts.push({ d: i + 1, depth: top - up, up: up });
      if (up < top - ROOM) return { end: "T", pts: pts, up: up };
      if (up >= TARGET) return { end: "P", pts: pts, up: up };
    }
    return { end: "O", pts: pts, up: up };
  }
  window.CANDOR_ATTEMPT = attempt;               // used by the test that compares it with the engine

  function sentence(day, a) {
    const n = a.pts.length - 1, days = word(n) + (n === 1 ? " trading day" : " trading days"), head = "Bought on day " + day + ", ";
    if (a.end === "P") return head + "it passes in " + days + ", " + money(a.up) + " up.";
    if (a.end === "O") return head + "it runs out of time, " + (a.up >= 0 ? money(a.up) + " up and short of the goal." : money(a.up) + " down.");
    return head + "it is over after " + days + (a.up > 0 ? ", with the account still " + money(a.up) + " up." : ", " + money(a.up) + " down.");
  }
  window.CANDOR = { attempt: attempt, sentence: sentence, money: money };

  const start = $("start");
  if (S && start) {
    const WORD = { P: "Passed", T: "Over", O: "Out of time" }, sign = $("result"), ticks = $("ticks");
    ticks.innerHTML = [...S.scene].map((e) => '<i class="' + e + '"></i>').join("");
    const marks = [...ticks.children];
    // The account against the floor that its own best close drags up. Both are in dollars made since day one.
    const draw = (a) => {
      const L = 8, R = 548, T = 26, B = 284, low = -ROOM * 1.25, high = TARGET * 1.14, X = (d) => L + d / WINDOW * (R - L), Y = (v) => B - (v - low) / (high - low) * (B - T);
      let top = 0, floor = ""; const line = a.pts.map((p, i) => (i ? "L" : "M") + X(p.d).toFixed(1) + " " + Y(Math.max(low, p.up)).toFixed(1)).join("");
      a.pts.forEach((p, i) => { const was = top; top = Math.max(top, p.up); floor += i ? "L" + X(p.d).toFixed(1) + " " + Y(was - ROOM).toFixed(1) + "L" + X(p.d).toFixed(1) + " " + Y(top - ROOM).toFixed(1) : "M" + X(0) + " " + Y(-ROOM).toFixed(1); });
      const z = a.pts[a.pts.length - 1], zx = X(z.d), zy = Y(Math.max(low, z.up)), fy = Y(top - ROOM);
      $("profile").innerHTML = '<path class="goal" d="M' + L + " " + Y(TARGET).toFixed(1) + "H" + R + '"/><text x="' + (R + 10) + '" y="' + (Y(TARGET) + 6).toFixed(1) + '">Goal</text>' +
        '<path class="floor" d="' + floor + '"/><path class="track" d="' + line + '"/><circle cx="' + zx.toFixed(1) + '" cy="' + zy.toFixed(1) + '" r="10"/>' +
        '<text class="low" x="' + Math.min(R - 40, zx + 16).toFixed(1) + '" y="' + (fy + (a.end === "T" ? -10 : 20)).toFixed(1) + '">Floor</text>';
    };
    const show = () => {
      const day = +start.value, a = attempt(day);
      $("word").textContent = WORD[a.end]; $("verdict").textContent = sentence(day, a);
      sign.classList.toggle("red", a.end !== "P"); draw(a);
      marks.forEach((m, i) => m.classList.toggle("on", i === day - 1));
      start.setAttribute("aria-valuetext", sentence(day, a));
    };
    const step = (n) => { start.value = +start.value + n; show(); };
    start.addEventListener("input", show); $("earlier").addEventListener("click", () => step(-1)); $("later").addEventListener("click", () => step(1));
    show();
  }

  /* ---- 2. Nine limits. The switch takes the trader's edge away from all of them at once ---- */
  const ENDS = [["passed", "pass"], ["trailing_drawdown", "end at the trailing floor"], ["max_drawdown", "end at the maximum drawdown"],
    ["daily_loss_limit", "end at the daily loss limit"], ["target_not_reached", "run out of days"]];
  const shares = (o) => {                        // whole numbers that add up to 100
    const sh = ENDS.map((k, i) => { const v = (o[k[0]] || 0) * 100; return { i: i, n: Math.floor(v), rest: v % 1 }; }), left = 100 - sh.reduce((n, q) => n + q.n, 0);
    sh.slice().sort((p, q) => q.rest - p.rest).slice(0, left).forEach((q) => q.n++); return sh;
  };
  window.CANDOR.shares = shares;
  if (S && $("limits-row")) {
    const signs = [...$("limits-row").querySelectorAll("button")], nums = signs.map((b) => b.querySelector("b")), tabs = [...$("edge").querySelectorAll("button")];
    let level = 0, pick = 0, run = 0;
    const tell = () => {
      const r = S.rows[pick], sh = shares(level ? r.fade[level - 1].o : r.o), lost = sh.slice(1).filter((q) => q.n).sort((a, b) => b.n - a.n), [lo, hi] = r.range.replace("%", "").split("–");
      $("d-name").textContent = r.name;
      $("d-bar").innerHTML = sh.filter((q) => q.n).map((q) => '<i class="e' + q.i + '" style="flex-grow:' + q.n + '"></i>').join("");
      $("d-ends").textContent = sh[0].n + " of 100 pass. " + lost.map((q) => q.n + " " + (q.n === 1 ? ENDS[q.i][1].replace(/^end/, "ends").replace(/^run/, "runs") : ENDS[q.i][1])).join(", ") + ".";
      $("d-range").textContent = level ? "The days swing as much as before. Only the average gain is " + (level === 1 ? "half as big." : "gone.")
        : S.days.length + " days can only narrow it down to somewhere between " + lo + " and " + hi + ".";
      signs.forEach((b, i) => b.setAttribute("aria-pressed", String(i === pick)));
    };
    signs.forEach((b, i) => b.addEventListener("click", () => { pick = i; tell(); }));
    const roll = (to) => {                       // the numbers change one sign after another, like boards being turned
      const from = nums.map((n) => +n.textContent), goal = S.rows.map((r) => (to ? r.fade[to - 1].p : r.p)), began = performance.now();
      level = to; cancelAnimationFrame(run); tell();
      tabs.forEach((b, i) => b.setAttribute("aria-pressed", String(i === to)));
      if (still.matches) { nums.forEach((n, i) => { n.textContent = goal[i]; }); return; }
      (function go(now) {
        let more = false;
        nums.forEach((n, i) => { const t = clamp((now - began - i * 55) / 520); n.textContent = Math.round(from[i] + (goal[i] - from[i]) * ease(t)); more = more || t < 1; });
        if (more) run = requestAnimationFrame(go);
      })(began);
    };
    tabs.forEach((b, i) => b.addEventListener("click", () => roll(i)));
    const d = new Date(S.checked + "T00:00:00Z");
    $("checked").textContent = "All nine rule sets were checked against the firms’ own pages on " +
      d.toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }) + ".";
    tell();
  }

  /* ---- 3. The toll board: what one pass costs ---- */
  const DOTS = { 0: "0E11191513110E", 1: "040C040404040E", 2: "0E11010204081F", 3: "1F02040201110E", 4: "02060A121F0202", 5: "1F101E0101110E", 6: "0608101E11110E", 7: "1F010204080808", 8: "0E11110E11110E", 9: "0E11110F01020C", "$": "040F140E051E04", ",": "00000000060204" };
  const fee = $("fee"), odds = $("odds"), led = $("led");
  let shown = 0, roll = 0;
  function board(text) {
    const w = led.clientWidth, h = led.clientHeight, d = Math.min(2, window.devicePixelRatio || 1); if (!w || !led.getContext) return;
    led.width = Math.round(w * d); led.height = Math.round(h * d);
    const c = led.getContext("2d"), css = getComputedStyle(document.documentElement), wide = [...text].reduce((n, k) => n + (k === "," ? 4 : 6), -1);
    const z = Math.min(h / 7, w / Math.max(wide, 33)), cols = Math.floor(w / z), rows = 7, top = (h - rows * z) / 2, on = new Set();
    let x = 0;
    for (const k of text) { const g = DOTS[k] || ""; for (let r = 0; r < 7; r++) { const bits = parseInt(g.substr(r * 2, 2), 16); for (let b = 0; b < 5; b++) if (bits >> (4 - b) & 1) on.add((x + b - (k === "," ? 1 : 0)) + "," + r); } x += k === "," ? 4 : 6; }
    c.setTransform(d, 0, 0, d, 0, 0); c.clearRect(0, 0, w, h);
    const lamp = css.getPropertyValue("--amber").trim(), off = css.getPropertyValue("--unlit").trim();
    for (let r = 0; r < rows; r++) for (let q = 0; q < cols; q++) { const lit = on.has(q + "," + r); c.fillStyle = lit ? lamp : off; c.beginPath(); c.arc((q + .5) * z, top + (r + .5) * z, z * (lit ? .43 : .3), 0, 7); c.fill(); }
  }
  function bill() {
    const f = Math.min(5000, Math.max(0, +fee.value || 0)), p = +odds.value / 100, k = 1 / p, whole = Math.max(1, Math.round(k));
    $("odds-v").textContent = odds.value + "%";
    const a = k >= 10 ? String(Math.round(k)) : String(Math.round(k * 10) / 10), few = a.length === 1 ? first(word(+a)) : a;
    $("bill-t").textContent = few + (a === "1" ? " attempt" : " attempts") + " at " + money(f) + " each, on average, up to and including the first pass.";
    $("bill-r").textContent = "After " + whole + (whole === 1 ? " attempt" : " attempts") + " there is still a " + Math.round(Math.pow(1 - p, whole) * 100) + "% chance of no pass at all.";
    $("bill-n").textContent = money(f * k);
    const from = shown || f * k, to = f * k, began = performance.now(); cancelAnimationFrame(roll);
    if (still.matches || from === to) { shown = to; board(money(to)); return; }
    (function go(now) { const t = clamp((now - began) / 380); shown = from + (to - from) * ease(t); board(money(shown)); if (t < 1) roll = requestAnimationFrame(go); })(began);
  }
  if (fee) { fee.addEventListener("input", bill); odds.addEventListener("input", bill); bill(); window.addEventListener("resize", () => board(money(shown))); }

  /* ---- 4. The legal notice, once per browser, before the app opens ---- */
  var KEY = "candor_gate_accept", VERSION = "2026-12-27", gate = $("legalGate"), next = "";
  function accepted() { try { return JSON.parse(localStorage.getItem(KEY) || "{}").v === VERSION; } catch (e) { return false; } }
  if (gate && gate.showModal) {
    var boxes = [$("gateAdvice"), $("gateTerms"), $("gatePrivacy")], enter = $("gateEnter");
    var sync = function () { enter.disabled = !boxes.every(function (b) { return b.checked; }); };
    boxes.forEach(function (b) { b.addEventListener("change", sync); });
    document.querySelectorAll("a[data-app]").forEach(function (a) {
      a.addEventListener("click", function (e) {
        if (accepted() || e.metaKey || e.ctrlKey) return;
        e.preventDefault(); next = a.href; sync(); gate.showModal();
      });
    });
    enter.addEventListener("click", function () {
      if (enter.disabled) return;
      try { localStorage.setItem(KEY, JSON.stringify({ v: VERSION, t: new Date().toISOString(), advice: true, terms: true, privacy: true })); } catch (e) { /* private mode */ }
      gate.close(); location.href = next;
    });
    $("gateClose").addEventListener("click", function () { gate.close(); });
    if (location.hash === "#check") document.querySelector(".exit a[data-app]").click();   // sent here by the free tools
  }
  const menu = document.querySelector(".menu");
  if (menu) menu.addEventListener("click", (e) => { if (e.target.closest("a")) menu.open = false; });
})();
