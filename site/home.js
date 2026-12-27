/* Candor RealityCheck, home page. Numbers come from sample.js, written by the engine. */
(function () {
  "use strict";
  const S = window.SAMPLE, $ = (id) => document.getElementById(id);
  const still = window.matchMedia("(prefers-reduced-motion: reduce)");
  const money = (x) => "$" + Math.round(Math.abs(x)).toLocaleString("en-US");
  const NUM = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
  const word = (n) => (n <= 10 ? NUM[n] : String(n));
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
    if (a.end === "P") return head + "it passes in " + days + ".";
    if (a.end === "O") return head + "it runs out of time, " + (a.up >= 0 ? money(a.up) + " up and short of the goal." : money(a.up) + " down.");
    return head + "it is over after " + days + (a.up > 0 ? ", with the account still " + money(a.up) + " up." : ", " + money(a.up) + " down.");
  }
  window.CANDOR = { attempt: attempt, sentence: sentence, money: money };

  function whenSeen(el, share, run) {
    if (!el) return;
    if (!window.IntersectionObserver || still.matches) { run(true); return; }
    const o = new IntersectionObserver((e) => { if (e.some((x) => x.isIntersecting)) { o.disconnect(); run(false); } }, { threshold: share });
    o.observe(el);
  }

  /* ---- 2. A hundred attempts per rule set: they pour in as they happen, then sort themselves ---- */
  const KINDS = [["passed", "Passed", "#4F8A5B"], ["trailing_drawdown", "Trailing floor", "#D9962B"], ["max_drawdown", "Maximum drawdown", "#40566A"],
    ["daily_loss_limit", "Daily loss limit", "#B5412C"], ["target_not_reached", "Ran out of days", "#AEB9B1"]];
  if (S && $("cores")) {
    const tubes = []; let only = -1;
    S.rows.forEach((r, ri) => {
      const sh = KINDS.map((k, i) => { const v = (r.o[k[0]] || 0) * 100; return { i: i, n: Math.floor(v), rest: v % 1 }; });
      const left = 100 - sh.reduce((n, q) => n + q.n, 0);
      sh.slice().sort((p, q) => q.rest - p.rest).slice(0, left).forEach((q) => q.n++);
      const told = sh.filter((q) => q.n), box = document.createElement("div");
      box.className = "core";
      box.innerHTML = '<div class="pct">' + r.p + '%</div><canvas class="tube" role="img" aria-label="' + told.map((q) => KINDS[q.i][1] + " " + q.n + " of 100").join(", ") +
        '"></canvas><div class="rng">Range ' + r.range + '</div><div class="nm">' + r.name + "</div>";
      $("cores").appendChild(box);
      const list = []; told.forEach((q) => { for (let n = 0; n < q.n; n++) list.push(q.i); });
      // The order they arrive in is a fixed shuffle: the outcome of one attempt says nothing about the next.
      let seed = 97 + ri * 31; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, order = list.map((_, i) => i);
      for (let i = 99; i > 0; i--) { const j = (rnd() * (i + 1)) | 0; const t = order[i]; order[i] = order[j]; order[j] = t; }
      tubes.push({ p: r.p, kind: list, order: order, cv: box.querySelector("canvas"), pct: box.querySelector(".pct"), t: 1e9, began: 0 });
    });
    const FALL = 430, GAP = 11, POUR = 99 * GAP + FALL, REST = 320, SORT = 620, SPREAD = 260, DONE = POUR + REST + SORT + SPREAD;
    const paint = (u) => {
      const w = u.cv.clientWidth, h = u.cv.clientHeight, d = Math.min(2, window.devicePixelRatio || 1); if (!w) return;
      if (u.cv.width !== Math.round(w * d)) { u.cv.width = Math.round(w * d); u.cv.height = Math.round(h * d); }
      const c = u.cv.getContext("2d"), cols = w > h ? 25 : 5, rows = 100 / cols, gap = cols === 5 ? 3 : 2, z = (w - gap * (cols - 1)) / cols, st = z + gap;
      c.setTransform(d, 0, 0, d, 0, 0); c.clearRect(0, 0, w, h);
      let landed = 0;
      for (let k = 0; k < 100; k++) {              // k: order of arrival
        const i = u.order[k], slot = 99 - k, ax = (slot % cols) * st, ay = ((slot / cols) | 0) * st, bx = (i % cols) * st, by = ((i / cols) | 0) * st;
        const f = clamp((u.t - k * GAP) / FALL); if (f <= 0) continue;
        const go = ease(clamp((u.t - POUR - REST - (i / 99) * SPREAD) / SORT));
        const x = ax + (bx - ax) * go, y = (ay - (1 - f * f) * (ay + z * 2)) * (1 - go) + by * go;
        if (f === 1 && u.kind[i] === 0) landed++;
        c.globalAlpha = only < 0 || only === u.kind[i] ? 1 : .16;
        c.fillStyle = KINDS[u.kind[i]][2]; c.fillRect(x, y, z, z);
      }
      u.pct.textContent = (u.t >= POUR ? u.p : landed) + "%";
    };
    let raf = 0;
    const run = (now) => { raf = 0; let more = false; tubes.forEach((u) => { if (u.began && u.t < DONE) { u.t = now - u.began; paint(u); more = more || u.t < DONE; } }); if (more) raf = requestAnimationFrame(run); };
    tubes.forEach((u, i) => {
      if (!still.matches && window.IntersectionObserver) u.t = 0;
      paint(u);
      whenSeen(u.cv, .3, (now) => { if (now) return; u.began = performance.now() + (u.cv.clientWidth > u.cv.clientHeight ? 0 : i * 90); if (!raf) raf = requestAnimationFrame(run); });
    });
    window.addEventListener("resize", () => tubes.forEach(paint));
    $("core-keys").innerHTML = KINDS.map((k, i) => '<button type="button" aria-pressed="false" data-k="' + i + '"><i style="background:' + k[2] + '"></i>' + k[1] + "</button>").join("");
    $("core-keys").addEventListener("click", (e) => {
      const b = e.target.closest("button"); if (!b) return;
      only = only === +b.dataset.k ? -1 : +b.dataset.k;
      $("core-keys").querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(only === +x.dataset.k)));
      tubes.forEach(paint);
    });
    const d = new Date(S.checked + "T00:00:00Z");
    $("checked").textContent = "All nine rule sets were checked against the firms' own pages on " +
      d.toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }) + ".";
  }

  /* ---- 3. The edge: 129 days, moved sideways by their own average ---- */
  if (S && $("edge") && $("swarm").getContext) {
    const cv = $("swarm"), LAB = { 100: "As it happened", 50: "Half the edge", 0: "No edge at all" }, avg = S.days.reduce((a, b) => a + b, 0) / S.days.length, far = Math.max(...S.days.map(Math.abs)) * 1.1;
    let keep = 1, shown = S.edge[0].p, goal = S.edge[0], raf = 0, was = 0, play = [];
    $("edge").innerHTML = S.edge.map((e, i) => '<button type="button" aria-pressed="' + !i + '" data-i="' + i + '">' + LAB[e.k] + "</button>").join("");
    const draw = () => {
      const w = cv.clientWidth, h = cv.clientHeight, d = Math.min(2, window.devicePixelRatio || 1); if (!w) return;
      cv.width = Math.round(w * d); cv.height = Math.round(h * d);
      const c = cv.getContext("2d"), r = w > 480 ? 6 : 3.6, X = (v) => w / 2 + v / far * (w / 2 - r), ground = h - 34, seat = {}, step = (r * 2 + 1.4) * far / (w / 2 - r);
      c.setTransform(d, 0, 0, d, 0, 0);
      c.fillStyle = "#16241D"; c.fillRect(0, ground + 2, w, 2);
      const m = X(avg * keep);
      c.fillStyle = "#4F6057"; c.font = "500 14px 'National Park', sans-serif"; c.textAlign = "left"; c.fillText("Worst day", 0, h - 10); c.textAlign = "right"; c.fillText("Best day", w, h - 10);
      S.days.forEach((v) => {
        const bin = Math.round(v / step), n = seat[bin] = (seat[bin] || 0) + 1, x = X(bin * step - avg * (1 - keep)), y = ground - r - (n - 1) * (r * 2 + 1.4);
        c.fillStyle = v - avg * (1 - keep) < 0 ? "#B5412C" : "#4F8A5B"; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill();
      });
      c.fillStyle = "#16241D"; c.fillRect(m - 1.5, 22, 3, ground - 20); c.font = "700 15px 'National Park', sans-serif"; c.textAlign = "center";
      c.fillText("Average day " + (Math.round(avg * keep) ? "+" : "") + money(avg * keep), m, 14);
    };
    const tick = (now) => {
      const dt = Math.min(.05, (now - was) / 1000 || .016), k = 1 - Math.exp(-dt * 6); was = now; raf = 0;
      keep += (goal.k / 100 - keep) * k; shown += (goal.p - shown) * k;
      if (Math.abs(goal.k / 100 - keep) < .002) { keep = goal.k / 100; shown = goal.p; }
      $("edge-n").textContent = Math.round(shown) + "%"; draw(); if (keep !== goal.k / 100) raf = requestAnimationFrame(tick);
    };
    const pick = (i) => {
      goal = S.edge[i]; $("edge").querySelectorAll("button").forEach((b, n) => b.setAttribute("aria-pressed", String(n === i)));
      if (still.matches) { keep = goal.k / 100; shown = goal.p; $("edge-n").textContent = shown + "%"; draw(); } else if (!raf) { was = performance.now(); raf = requestAnimationFrame(tick); }
    };
    $("edge").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) { play.forEach(clearTimeout); pick(+b.dataset.i); } });
    draw(); window.addEventListener("resize", draw); if (document.fonts) document.fonts.ready.then(draw);
    whenSeen(cv, .9, (now) => { if (now) pick(2); else play = [setTimeout(() => pick(1), 900), setTimeout(() => pick(2), 2300)]; });
  }

  /* ---- 4. What one pass costs: every failed attempt prints another slip ---- */
  const fee = $("fee"), odds = $("odds"), slips = $("slips");
  let printed = false, roll = 0, rollFrom = 0, rollTo = 0, rollAt = 0;
  function slip(won, f) {
    const g = won ? ["#2E5E3E", "#2E5E3E", "#8DB69A", "#fff"] : ["#fff", "#AEB9B1", "#C9D2C6", "#16241D"];
    return '<svg viewBox="0 0 58 70"><path d="M2 2h54v62l-6-5-6 5-6-5-6 5-6-5-6 5-6-5-6 5-6-5z" fill="' + g[0] + '" stroke="' + g[1] + '" stroke-width="2"/><path d="M12 16h34M12 24h20" stroke="' + g[2] +
      '" stroke-width="3"/><text x="29" y="46" fill="' + g[3] + '">' + money(f) + "</text></svg>";
  }
  function bill() {
    const f = Math.min(5000, Math.max(0, +fee.value || 0)), p = +odds.value / 100, k = 1 / p, whole = Math.max(1, Math.round(k)), few = Math.min(whole, 24);
    $("odds-v").textContent = odds.value + "%";
    const a = k >= 10 ? String(Math.round(k)) : String(Math.round(k * 10) / 10);
    $("bill-t").textContent = a + (a === "1" ? " attempt" : " attempts") + " at " + money(f) + " each, on average, up to and including the first pass.";
    $("bill-r").textContent = "After " + whole + (whole === 1 ? " attempt" : " attempts") + " there is still a " + Math.round(Math.pow(1 - p, whole) * 100) + "% chance of no pass at all.";
    while (slips.children.length > (printed ? few : 0)) slips.lastChild.remove();
    for (let i = 0, fresh = 0; printed && i < few; i++) {
      let s = slips.children[i];
      if (!s) { s = document.createElement("span"); s.style.animationDelay = fresh++ * 90 + "ms"; slips.appendChild(s); }
      s.innerHTML = slip(i === whole - 1, f);
    }
    rollTo = f * k; if (still.matches || !printed) { rollFrom = rollTo; $("bill-n").textContent = money(rollTo); return; }
    rollAt = performance.now(); const from = rollFrom;
    cancelAnimationFrame(roll);
    (function step(now) { const t = clamp((now - rollAt) / 420); rollFrom = from + (rollTo - from) * ease(t); $("bill-n").textContent = money(rollFrom); if (t < 1) roll = requestAnimationFrame(step); })(rollAt);
  }
  if (fee) { fee.addEventListener("input", bill); odds.addEventListener("input", bill); bill(); whenSeen(slips, .5, () => { printed = true; bill(); }); }

  /* ---- 5. The report opens like a report ---- */
  const pages = document.querySelector(".pages");
  whenSeen(pages, .35, () => pages.classList.add("open"));

  /* ---- 6. The legal notice, once per browser, before the app opens ---- */
  var KEY = "candor_gate_accept", VERSION = "2026-06-07", gate = $("legalGate"), next = "";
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
    if (location.hash === "#check") document.querySelector(".hero a[data-app]").click();   // sent here by the free tools
  }
})();
