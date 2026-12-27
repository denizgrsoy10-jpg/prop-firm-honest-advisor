/* Candor RealityCheck, home page. Numbers come from sample.js, written by the engine. */
(function () {
  "use strict";
  var S = window.SAMPLE, $ = function (id) { return document.getElementById(id); };
  var still = window.matchMedia("(prefers-reduced-motion: reduce)");
  var money = function (x) { return "$" + Math.round(Math.abs(x)).toLocaleString("en-US"); };
  var NUM = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
  var word = function (n) { return n <= 10 ? NUM[n] : String(n); };

  /* ---- 1. The mole: one futures evaluation, bought on a day you choose ---- */
  var TARGET = 3000, ROOM = 2000, WINDOW = 21;
  function attempt(day) {
    var up = 0, top = 0, pts = [{ d: 0, depth: 0, up: 0 }], i;
    for (i = 0; i < WINDOW; i++) {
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
    var n = a.pts.length - 1, days = word(n) + (n === 1 ? " trading day" : " trading days");
    var head = "Bought on day " + day + ", ";
    if (a.end === "P") return head + "it passes in " + days + ".";
    if (a.end === "O") return head + "it runs out of time, " + (a.up >= 0 ? money(a.up) + " up and short of the goal." : money(a.up) + " down.");
    return head + "it is over after " + days + (a.up > 0 ? ", with the account still " + money(a.up) + " up." : ", " + money(a.up) + " down.");
  }

  var scene = $("scene"), slider = $("start"), raf = 0;
  var W, H, wide, sky, floor, pad, right, CW;
  function x(d) { return pad + d * (W - pad - right) / WINDOW; }
  function y(v) { return sky + 18 + Math.min(v, ROOM * 1.1) * (floor - sky - 18) / ROOM; }
  function pile(px, s) {                          // a new best close: a small pile of data
    var out = "", r, c;
    for (r = 0; r < 3; r++) for (c = 0; c < 3 - r; c++)
      out += '<rect x="' + (px + (c - (3 - r) / 2) * s * 1.16).toFixed(1) + '" y="' + (sky - (r + 1) * s * 1.16).toFixed(1) + '" width="' + s + '" height="' + s + '" fill="#2E5E3E"/>';
    return out;
  }

  /* The ground is the trader's own history: every closed trade, in order, row by row. */
  function ground() {
    W = Math.max(320, scene.clientWidth); H = scene.clientHeight; wide = W > 760;
    sky = wide ? 112 : 96; floor = H - (wide ? 84 : 74);
    pad = wide ? Math.max(40, (W - 1120) / 2 + 20) : 26; right = wide ? pad + 60 : 46;
    var rh = wide ? 25 : 21, cols = wide ? Math.round(W / 118) : 6, cw = W / cols, k = 0, s = "", dim = "", rows = Math.ceil((floor - sky) / rh), r, c;
    CW = cw;
    s += '<rect width="' + W + '" height="' + sky + '" fill="#DDE8E0"/>';
    for (r = 0; r < rows; r++) {
      var top = sky + r * rh, h = Math.min(rh, floor - top);
      s += '<rect y="' + top + '" width="' + W + '" height="' + (h + .5) + '" fill="' + (r % 2 ? "#122A20" : "#163126") + '"/>';
      if (h < rh * .8) continue;
      for (c = 0; c < cols; c++, k++) {
        var t = k % S.results.length, v = S.results[t], sym = S.symbols[+S.book[t]];
        dim += '<text x="' + (c * cw + 10).toFixed(0) + '" y="' + (top + rh * .69).toFixed(1) + '">' + (wide ? '<tspan class="sy">' + sym + "</tspan>" : "") +
          '<tspan x="' + ((c + 1) * cw - 10).toFixed(0) + '" text-anchor="end" class="' + (v < 0 ? "ng" : "ps") + '">' + (v < 0 ? "\u2212" : "+") + Math.abs(v) + "</tspan></text>";
      }
    }
    s += '<rect y="' + floor + '" width="' + W + '" height="' + (H - floor) + '" fill="#0E2119"/>';
    var defs = '<defs><radialGradient id="glow"><stop offset="0" stop-color="#FFE19A" stop-opacity=".5"/><stop offset=".5" stop-color="#F4B62C" stop-opacity=".16"/><stop offset="1" stop-color="#F4B62C" stop-opacity="0"/></radialGradient>' +
      '<radialGradient id="beam"><stop offset="0" stop-color="#fff"/><stop offset=".55" stop-color="#fff" stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>' +
      '<mask id="lit" maskUnits="userSpaceOnUse" x="0" y="0" width="' + W + '" height="' + H + '"><circle id="beam-c" r="' + (wide ? 190 : 120) + '" fill="url(#beam)"/></mask></defs>';
    var days = "", d;
    for (d = 1; d <= WINDOW; d++) if (d === 1 || d % 5 === 0) days += '<path d="M' + x(d).toFixed(0) + " " + floor + 'v7" stroke="#F4B62C" stroke-width="2"/><text class="day" x="' + x(d).toFixed(0) + '" y="' + (floor + 22) + '">' + (d === 1 ? "Day 1" : d) + "</text>";
    scene.innerHTML = '<svg viewBox="0 0 ' + W + " " + H + '" preserveAspectRatio="none">' + defs + s +
      '<g class="nums">' + dim + '</g><g class="nums lit" mask="url(#lit)">' + dim + "</g>" +
      '<path d="M0 ' + sky + "H" + W + '" stroke="#16241D" stroke-width="3"/>' +
      '<path d="M0 ' + floor + "H" + W + '" stroke="#F4B62C" stroke-width="3" stroke-dasharray="14 8"/>' + days + '<g id="dyn"></g>' +
      '<text class="note" x="' + (wide ? pad : 16) + '" y="' + (floor + (wide ? 54 : 48)) + '">The floor: $2,000 below the best close</text>' +
      '<text class="head" x="' + (wide ? pad : 16) + '" y="20">' + (wide ? "The top line is the best close so far. Each pile marks a new one." : "Top line: the best close so far") + "</text></svg>";
  }

  function draw(day, animate) {
    var a = attempt(day), p = a.pts, big = wide ? 25 : 19, i, s = "", m = wide ? 92 : 68;
    for (i = 1; i < p.length; i++) if (p[i].depth === 0 && !(a.end === "P" && i === p.length - 1)) s += '<g class="pile" data-d="' + p[i].d + '">' + pile(x(p[i].d), wide ? 8 : 5.5) + "</g>";
    var t = p.map(function (k, n) { return (n ? "L" : "M") + x(k.d).toFixed(1) + " " + y(k.depth).toFixed(1); }).join("");
    s += '<path d="' + t + '" class="tun" fill="none" stroke="#050F0A" stroke-width="' + big + '" stroke-linejoin="round" stroke-linecap="round"/><g id="digger"></g>';
    $("dyn").innerHTML = s;
    scene.setAttribute("aria-label", "A mole digs through a trade history. " + sentence(day, a));

    var tun = scene.querySelector(".tun"), len = tun.getTotalLength(), dig = $("digger"), beam = $("beam-c"), piles = scene.querySelectorAll(".pile");
    tun.style.strokeDasharray = len;
    function at(f) {
      var q = tun.getPointAtLength(len * f), done = f >= 1, last = p[p.length - 1], n;
      tun.style.strokeDashoffset = len * (1 - f);
      for (n = 0; n < piles.length; n++) piles[n].style.opacity = x(+piles[n].dataset.d) <= q.x + 1 ? 1 : 0;
      var out = done && a.end === "P", top = out ? sky - m * .8 : Math.min(q.y - m * .56, floor + big * .4 - m * .8);
      var lx = q.x + m * .30, ly = top + m * .62;
      beam.setAttribute("cx", lx); beam.setAttribute("cy", ly);
      dig.innerHTML = '<circle cx="' + lx + '" cy="' + ly + '" r="' + (m * 1.9) + '" fill="url(#glow)"/>' +
        '<svg x="' + (q.x - m * .55) + '" y="' + top + '" width="' + m + '" height="' + m * .9 + '" viewBox="30 38 168 150" style="--eye:' + (out ? "#DDE8E0;--fur:#16241D;--iron:#16241D" : "#050F0A;--fur:#EAF1EC;--iron:#EAF1EC") + '"><use href="#mole"/></svg>';
      if (done) {
        var txt = (last.up >= 0 ? "+" : "\u2212") + money(last.up), tw = txt.length * 9.6 + 18, tx = q.x + m * .55, ty = out ? sky - 62 : Math.max(sky + 12, top - 6);
        if (tx > W - tw - 6) { tx = W - tw - 6; ty = Math.max(sky + 6, top - 34); }
        dig.innerHTML += '<rect x="' + tx + '" y="' + ty + '" width="' + tw + '" height="28" rx="3" fill="#F4B62C"/><text x="' + (tx + tw / 2) + '" y="' + (ty + 19.500) + '" class="tag">' + txt + "</text>";
      }
    }
    cancelAnimationFrame(raf);
    if (!animate || still.matches) at(1);
    else {
      var t0 = performance.now(), dur = 350 + 55 * p.length;
      (function step(now) { var f = Math.min(1, Math.max(0, (now - t0) / dur)); at(1 - Math.pow(1 - f, 2)); if (f < 1) raf = requestAnimationFrame(step); })(t0);
    }
    $("verdict").textContent = sentence(day, a);
    slider.setAttribute("aria-valuetext", "Day " + day);
    $("earlier").disabled = day <= +slider.min; $("later").disabled = day >= +slider.max;
  }

  if (S && scene) {
    var n = S.scene.length, c = { P: 0, T: 0, O: 0 };
    slider.max = n;
    $("ticks").innerHTML = S.scene.split("").map(function (k) { c[k]++; return '<i class="' + k + '"></i>'; }).join("");
    $("scene-keys").innerHTML = '<span><i style="background:#86C08F"></i>' + c.P + " of " + n + " days pass</span><span><i style=\"background:var(--trailing)\"></i>" + c.T + ' hit the floor</span><span><i style="background:var(--time)"></i>' + c.O + " run out of time</span>";
    var go = function (d, an) { slider.value = d; draw(+slider.value, an); };
    slider.addEventListener("input", function () { draw(+slider.value, false); });
    slider.addEventListener("change", function () { draw(+slider.value, true); });
    $("later").addEventListener("click", function () { go(+slider.value + 1, true); });
    $("earlier").addEventListener("click", function () { go(+slider.value - 1, true); });
    var w = 0;
    window.addEventListener("resize", function () { if (scene.clientWidth !== w) { w = scene.clientWidth; ground(); draw(+slider.value, false); } });
    w = scene.clientWidth; ground(); draw(+slider.value, false);
  }

  /* ---- 2. A hundred attempts per rule set ---- */
  var KINDS = [["passed", "Passed"], ["trailing_drawdown", "Trailing floor"], ["max_drawdown", "Maximum drawdown"],
    ["daily_loss_limit", "Daily loss limit"], ["target_not_reached", "Ran out of days"]];
  if (S && $("cores")) {
    $("core-keys").innerHTML = KINDS.map(function (k) { return '<span><i class="i-' + k[0] + '"></i>' + k[1] + "</span>"; }).join("");
    $("cores").innerHTML = S.rows.map(function (r) {
      var sh = KINDS.map(function (k) { var v = (r.o[k[0]] || 0) * 100; return { k: k, n: Math.floor(v), rest: v % 1 }; });
      var left = 100 - sh.reduce(function (n, q) { return n + q.n; }, 0);
      sh.slice().sort(function (p, q) { return q.rest - p.rest; }).slice(0, left).forEach(function (q) { q.n++; });
      var told = sh.filter(function (q) { return q.n; });
      return '<div class="core"><div class="pct">' + r.p + '%</div><div class="tube" role="img" aria-label="' +
        told.map(function (q) { return q.k[1] + " " + q.n + " of 100"; }).join(", ") + '">' +
        told.map(function (q) { return new Array(q.n + 1).join('<i class="i-' + q.k[0] + '"></i>'); }).join("") +
        '</div><div class="rng">Range ' + r.range + '</div><div class="nm">' + r.name + "</div></div>";
    }).join("");
    var d = new Date(S.checked + "T00:00:00Z");
    $("checked").textContent = "All nine rule sets were checked against the firms' own pages on " +
      d.toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }) + ".";
    var LAB = { 100: "As in the history", 50: "With half the edge", 0: "With no edge at all" };
    $("edge").innerHTML = S.edge.map(function (e) {
      return "<div><span>" + LAB[e.k] + "</span><b>" + e.p + '%</b><span class="bar"><i class="i-passed" style="width:' + e.p + '%"></i></span></div>';
    }).join("");
  }

  /* ---- 3. What one pass costs ---- */
  var fee = $("fee"), odds = $("odds");
  function bill() {
    var f = Math.min(5000, Math.max(0, +fee.value || 0)), p = +odds.value / 100, k = 1 / p, whole = Math.max(1, Math.round(k));
    $("odds-v").textContent = odds.value + "%";
    $("bill-n").textContent = money(f * k);
    var a = k >= 10 ? String(Math.round(k)) : String(Math.round(k * 10) / 10);
    $("bill-t").textContent = a + (a === "1" ? " attempt" : " attempts") + " at " + money(f) + " each, on average, up to and including the first pass.";
    var no = Math.round(Math.pow(1 - p, whole) * 100);
    $("bill-r").textContent = "After " + whole + (whole === 1 ? " attempt" : " attempts") + " there is still a " + no + "% chance of no pass at all.";
    var h = "", i, few = Math.min(whole, 24);
    for (i = 0; i < few; i++) {
      var won = i === whole - 1;
      h += '<svg viewBox="0 0 58 70"><path d="M2 2h54v62l-6-5-6 5-6-5-6 5-6-5-6 5-6-5-6 5-6-5z" fill="' + (won ? "#2E5E3E" : "#fff") + '" stroke="' + (won ? "#2E5E3E" : "#AEB9B1") + '" stroke-width="2"/><path d="M12 16h34M12 24h20" stroke="' + (won ? "#8DB69A" : "#C9D2C6") + '" stroke-width="3"/><text x="29" y="46" fill="' + (won ? "#fff" : "#16241D") + '">' + money(f) + "</text></svg>";
    }
    $("slips").innerHTML = h;
  }
  if (fee) { fee.addEventListener("input", bill); odds.addEventListener("input", bill); bill(); }

  /* ---- 4. The legal notice, once per browser, before the app opens ---- */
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
  }
})();
