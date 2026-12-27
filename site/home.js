/* Candor RealityCheck, home page. Numbers come from sample.js, written by the engine. */
(function () {
  "use strict";
  var S = window.SAMPLE, $ = function (id) { return document.getElementById(id); };
  var still = window.matchMedia("(prefers-reduced-motion: reduce)");
  var money = function (x) { return "$" + Math.round(Math.abs(x)).toLocaleString("en-US"); };
  var NUM = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
  var word = function (n) { return n <= 10 ? NUM[n] : String(n); };

  /* ---- 1. The dig: one futures evaluation, bought on a day you choose ---- */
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
  function rnd(seed) { return function () { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }; }

  function draw(day, animate) {
    var a = attempt(day), W = Math.max(320, scene.clientWidth), H = scene.clientHeight;
    var wide = W > 760, sky = wide ? 104 : 88, floor = H - (wide ? 96 : 74);
    var pad = wide ? Math.max(40, (W - 1120) / 2 + 20) : 26, right = wide ? pad + 60 : 44;
    var x = function (d) { return pad + d * (W - pad - right) / WINDOW; };
    var y = function (v) { return sky + 16 + Math.min(v, ROOM * 1.12) * (floor - sky - 16) / ROOM; };
    var r = rnd(7), s = "", i, p = a.pts, big = wide ? 24 : 18;

    s += '<svg viewBox="0 0 ' + W + " " + H + '" preserveAspectRatio="none"><defs>' +
      '<radialGradient id="glow"><stop offset="0" stop-color="#FFD36B" stop-opacity=".75"/><stop offset=".45" stop-color="#F4B62C" stop-opacity=".22"/><stop offset="1" stop-color="#F4B62C" stop-opacity="0"/></radialGradient></defs>';
    s += '<rect width="' + W + '" height="' + (sky + 6) + '" fill="#DDE8E0"/>';
    // ground
    var line = "M0 " + sky;
    for (i = 0; i <= 24; i++) line += "L" + (i * W / 24).toFixed(0) + " " + (sky + Math.sin(i * 1.7) * 2.2).toFixed(1);
    s += '<path d="' + line + "V" + H + 'H0Z" fill="#5B4131"/>';
    var mid = sky + (floor - sky) * .52, wave = "M0 " + mid;
    for (i = 0; i <= 30; i++) wave += "L" + (i * W / 30).toFixed(0) + " " + (mid + Math.sin(i * 1.1) * 7 + Math.sin(i * .37) * 6).toFixed(1);
    s += '<path d="' + wave + "V" + H + 'H0Z" fill="#48321F"/>';
    for (i = 0; i < W / 16; i++) {
      var px = r() * W, py = sky + 14 + r() * (floor - sky - 26), q = 1.4 + r() * 3.6;
      s += '<ellipse cx="' + px.toFixed(0) + '" cy="' + py.toFixed(0) + '" rx="' + (q * 1.5).toFixed(1) + '" ry="' + q.toFixed(1) + '" fill="' + (r() > .5 ? "#7A5B45" : "#35251A") + '" opacity=".7"/>';
    }
    // the floor: rock
    s += '<rect x="0" y="' + floor + '" width="' + W + '" height="' + (H - floor) + '" fill="#2C2622"/>';
    for (i = 0; i < W / 34; i++) {
      var bx = i * 34 + r() * 14, by = floor + 14 + r() * (H - floor - 30), bw = 10 + r() * 20;
      s += '<path d="M' + bx.toFixed(0) + " " + by.toFixed(0) + "l" + (bw * .4).toFixed(0) + " -5l" + (bw * .6).toFixed(0) + " 4l-3 7l" + (-bw * .7).toFixed(0) + ' 2z" fill="#3D352F"/>';
    }
    s += '<path d="M0 ' + floor + "H" + W + '" stroke="#C98B2E" stroke-width="3" stroke-dasharray="14 8"/>';
    // grass
    var grass = "";
    for (i = 0; i < W / 9; i++) { var gx = i * 9 + r() * 6; grass += "M" + gx.toFixed(0) + " " + (sky + 2) + "l" + (r() * 5 - 2.5).toFixed(1) + " " + (-5 - r() * 7).toFixed(1); }
    s += '<path d="' + grass + '" stroke="#2E5E3E" stroke-width="2.4" stroke-linecap="round" fill="none"/>';
    // every new best close is a mound
    for (i = 1; i < p.length; i++) if (p[i].depth === 0) s += '<path class="mound" data-i="' + i + '" d="M' + (x(p[i].d) - big * 1.15).toFixed(0) + " " + (sky + 2) + "q" + big * 1.15 + " " + (-big * 1.35) + " " + big * 2.3 + ' 0z" fill="#48321F"/>';
    // tunnel
    var t = p.map(function (k, j) { return (j ? "L" : "M") + x(k.d).toFixed(1) + " " + y(k.depth).toFixed(1); }).join("");
    s += '<path d="' + t + '" class="tun" fill="none" stroke="#1C120B" stroke-width="' + big + '" stroke-linejoin="round" stroke-linecap="round"/>';
    s += '<path d="' + t + '" class="tun" fill="none" stroke="#3A2716" stroke-width="' + big * .28 + '" stroke-linejoin="round" stroke-linecap="round"/>';
    s += '<g id="digger"></g>';
    // labels
    s += '<text class="on-rock" x="' + (wide ? pad : 16) + '" y="' + (floor + (wide ? 34 : 28)) + '">The floor: $2,000 below the best close</text>';
    s += '<text x="' + (wide ? pad : 16) + '" y="18" style="fill:#2B1E16">' + (wide ? "The surface: the best close so far. Each mound is a new one." : "Surface: the best close so far") + "</text>";
    s += "</svg>";
    scene.innerHTML = s;
    scene.setAttribute("aria-label", "Cross-section of the ground. " + sentence(day, a));

    var tuns = scene.querySelectorAll(".tun"), len = tuns[0].getTotalLength(), dig = $("digger"),
      mounds = scene.querySelectorAll(".mound"), m = wide ? 92 : 66;
    function at(f) {
      var q = tuns[0].getPointAtLength(len * f), done = f >= 1, last = p[p.length - 1];
      for (var j = 0; j < tuns.length; j++) { tuns[j].style.strokeDasharray = len; tuns[j].style.strokeDashoffset = len * (1 - f); }
      for (j = 0; j < mounds.length; j++) mounds[j].style.opacity = x(+mounds[j].dataset.i) <= q.x + 1 ? 1 : 0;
      var out = done && a.end === "P", top = out ? sky - m * .8 : Math.min(q.y - m * .56, floor + big * .4 - m * .8);
      var lx = q.x + m * .30, ly = top + m * .62;
      dig.innerHTML = '<circle cx="' + lx + '" cy="' + ly + '" r="' + (m * 1.75) + '" fill="url(#glow)"/>' +
        '<svg x="' + (q.x - m * .55) + '" y="' + top + '" width="' + m + '" height="' + m * .9 + '" viewBox="30 38 168 150" style="--eye:#1C120B"><use href="#mole"/></svg>';
      if (done) {
        var txt = (last.up >= 0 ? "+" : "\u2212") + money(last.up), tx = Math.min(q.x + m * .62, W - 62), ty = out ? sky - 34 : Math.max(sky + 34, top + 6);
        dig.innerHTML += '<text x="' + tx + '" y="' + ty + '" style="font-weight:700;font-size:17px;fill:' + (out ? "#2B1E16" : "#FFD98A") + '">' + txt + "</text>";
      }
    }
    cancelAnimationFrame(raf);
    if (!animate || still.matches) { at(1); }
    else {
      var t0 = performance.now(), dur = 350 + 55 * p.length;
      (function step(now) { var f = Math.min(1, (now - t0) / dur); at(1 - Math.pow(1 - f, 2)); if (f < 1) raf = requestAnimationFrame(step); })(t0);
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
    window.addEventListener("resize", function () { if (scene.clientWidth !== w) { w = scene.clientWidth; draw(+slider.value, false); } });
    w = scene.clientWidth; draw(+slider.value, false);
  }

  /* ---- 2. Core samples ---- */
  var KINDS = [["passed", "Passed"], ["trailing_drawdown", "Trailing floor"], ["max_drawdown", "Maximum drawdown"],
    ["daily_loss_limit", "Daily loss limit"], ["target_not_reached", "Ran out of days"]];
  if (S && $("cores")) {
    $("core-keys").innerHTML = KINDS.map(function (k) { return '<span><i class="i-' + k[0] + '"></i>' + k[1] + "</span>"; }).join("");
    $("cores").innerHTML = S.rows.map(function (r) {
      var told = KINDS.filter(function (k) { return (r.o[k[0]] || 0) >= .005; });
      return '<div class="core"><div class="pct">' + r.p + '%</div><div class="tube" role="img" aria-label="' +
        told.map(function (k) { return k[1] + " " + Math.round(r.o[k[0]] * 100) + "%"; }).join(", ") + '">' +
        told.map(function (k) { return '<i class="i-' + k[0] + '" style="--s:' + (r.o[k[0]] * 100).toFixed(1) + '"></i>'; }).join("") +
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
    var h = "", i;
    for (i = 0; i < Math.min(whole, 30); i++) h += '<svg viewBox="0 0 52 30"><path d="M1 29Q26 -16 51 29Z" fill="' + (i === whole - 1 ? "#4F8A5B" : "#6B4630") + '"/></svg>';
    $("hills").innerHTML = h;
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
