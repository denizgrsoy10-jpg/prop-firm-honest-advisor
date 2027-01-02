/* Candor RealityCheck: the day an account was at its highest, and what staying after it has cost.
   The file is read by history.js inside the browser. The picture is drawn from the trader's own days. */
(function () {
  "use strict";
  const COINS = 2000;
  const rng = (s) => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

  /* trades: [{day, x, cost}] in closing order. The top is taken at the end of a day; before the first trade the result is 0. */
  function summit(trades) {
    const days = [], sums = [], counts = []; let sum = 0;
    for (const t of trades) {
      if (!days.length || days[days.length - 1] !== t.day) { days.push(t.day); sums.push(sum); counts.push(0); }
      sum += t.x; sums[sums.length - 1] = sum; counts[counts.length - 1]++;
    }
    let at = -1, top = 0; sums.forEach((v, i) => { if (v > top + 1e-9) { top = v; at = i; } });
    const later = trades.filter((t) => at < 0 || t.day > days[at]);
    return { days: days, sums: sums, at: at, top: top, now: sum, gave: top - sum, later: later.length, left: later.reduce((a, t) => a + t.cost, 0), span: days[days.length - 1] - (at < 0 ? days[0] : days[at]), n: trades.length, counts: counts };
  }
  /* Accounts that win or lose every trade by the flip of a coin: the same trade sizes, the same days, the same costs.
     Gives back how many of 100 stand at least as far below their own top as this one does. */
  function coin(trades, gave, runs) {
    const r = rng(11), gross = trades.map((t) => Math.abs(t.x - t.cost)), cost = trades.map((t) => t.cost), n = trades.length, last = trades.map((t, i) => i + 1 === n || trades[i + 1].day !== t.day);
    runs = runs || Math.max(300, Math.min(COINS, Math.round(6e6 / n))); let hit = 0;
    for (let k = 0; k < runs; k++) {
      let s = 0, top = 0; for (let i = 0; i < n; i++) { s += (r() < .5 ? -gross[i] : gross[i]) + cost[i]; if (last[i] && s > top) top = s; }
      if (top - s >= gave - 1e-9) hit++;
    }
    return Math.round(100 * hit / runs);
  }
  window.SUMMIT = { summit: summit, coin: coin };
  if (!window.SHARE || !document.getElementById("summit")) return;

  const S = window.SHARE, $ = S.$, TALL = 1120, PAGE = 1000;         // the picture to save has a line of words, the one on the page has the amounts
  const from = (d) => { const t = new Date(d * 864e5); return new Date(t.getUTCFullYear(), t.getUTCMonth(), t.getUTCDate()); };
  const many = (n, one, more) => n.toLocaleString("en-US") + " " + (n === 1 ? one : more || one + "s");
  let now = null;

  /* An invented trader: eleven good weeks, then a slow way down. */
  function example() {
    const r = rng(29), out = [], start = Date.UTC(2026, 0, 5) / 864e5;
    for (let d = 0; d < 172; d++) { if ((d + 1) % 7 === 6 || (d + 1) % 7 === 0) continue; for (let k = 1 + Math.floor(r() * 2.4); k--;) out.push({ day: start + d, x: Math.round((r() < (d < 69 ? .56 : .44) ? 1 : -1) * (45 + r() * 150)) - 4, cost: -4 }); }
    return out;
  }

  /* ---- The picture: the account as a mountain road, with a sign where it was highest ---- */
  const round = (g, x, y, w, h, r) => { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); };
  function plate(g, x, y, w, h, colour, line) {
    g.fillStyle = S.ink(colour); round(g, x, y, w, h, 24); g.fill(); g.strokeStyle = S.ink(line); g.lineWidth = 6; round(g, x + 11, y + 11, w - 22, h - 22, 15); g.stroke();
  }
  function draw(g, q, money) {
    const W = 1000, H = money ? PAGE : TALL, base = H - 84, sky = g.createLinearGradient(0, 0, 0, 800); sky.addColorStop(0, S.ink("night")); sky.addColorStop(.58, S.ink("dusk")); sky.addColorStop(1, S.ink("dawn"));
    g.fillStyle = sky; g.fillRect(0, 0, W, H);
    // the hills behind, always the same
    g.fillStyle = S.ink("dusk"); g.beginPath(); g.moveTo(0, base); for (let i = 0; i <= 50; i++) { const t = i / 50; g.lineTo(t * W, 742 - 62 * Math.sin(t * 5.2 + .7) - 30 * Math.sin(t * 12.4)); } g.lineTo(W, base); g.fill();
    // the ridge is the running result, from the first day to the last; the start is always on it
    const v = [0].concat(q.sums), lo = Math.min.apply(null, v), hi = Math.max.apply(null, v), flat = hi - lo < 1e-9, L = 64, R = 936, low = 806, high = money ? 462 : 424;
    const X = (i) => L + (R - L) * i / (v.length - 1), Y = (x) => flat ? low : low - (low - high) * (x - lo) / (hi - lo);
    const step = Math.max(1, Math.floor(v.length / 260)), pts = []; v.forEach((x, i) => { if (i % step === 0 || i === v.length - 1 || i === q.at + 1) pts.push([X(i), Y(x)]); });
    const along = () => { g.beginPath(); pts.forEach((p, i) => g[i ? "lineTo" : "moveTo"](p[0], p[1])); };
    const ridge = (x) => { for (let i = 1; i < pts.length; i++) if (pts[i][0] >= x) { const a = pts[i - 1], b = pts[i], t = (x - a[0]) / (b[0] - a[0] || 1); return a[1] + (b[1] - a[1]) * t; } return pts[pts.length - 1][1]; };
    const px = X(q.at + 1), py = Y(q.top);
    // legs first, so that the mountain stands in front of their feet
    const w = 560, x = Math.min(Math.max(px - w / 2, 36), W - 36 - w), top = money ? 104 : 128, tall = money ? 276 : 232; g.fillStyle = S.ink("leg");
    for (const a of [x + 96, x + w - 96 - 18]) g.fillRect(a, top + 200, 18, Math.max(0, ridge(Math.min(Math.max(a + 9, L), R)) - top - 190));
    g.fillStyle = S.ink("night"); g.beginPath(); g.moveTo(0, base); g.lineTo(0, pts[0][1] + 46); g.lineTo(pts[0][0], pts[0][1]); pts.forEach((p) => g.lineTo(p[0], p[1])); g.lineTo(W, pts[pts.length - 1][1] + 40); g.lineTo(W, base); g.fill();
    // the road on it
    g.lineJoin = "round"; g.lineCap = "round"; g.strokeStyle = S.ink("road"); g.lineWidth = 24; along(); g.stroke();
    g.strokeStyle = S.ink("yellow"); g.lineWidth = 4; g.setLineDash([17, 15]); along(); g.stroke(); g.setLineDash([]);
    // the sign at the top
    plate(g, x, top, w, tall, "green", "white"); g.fillStyle = S.ink("white"); g.textAlign = "center";
    g.font = "700 50px " + S.face; g.fillText("Summit", x + w / 2, top + 84);
    const when = q.at < 0 ? "Before the first trade" : S.long(from(q.days[q.at])), size = S.fit(g, [when], w - 84, 84, "800 #px " + S.face); g.font = "800 " + size + "px " + S.face; g.fillText(when, x + w / 2, top + 134 + size * .46);
    if (money) { g.font = "700 46px " + S.face; g.fillText(q.at < 0 ? "$0" : amount(q.top), x + w / 2, top + 240); }
    // where the file ends
    const end = pts[pts.length - 1];
    g.fillStyle = S.ink("yellow"); g.beginPath(); g.arc(end[0], end[1], 17, 0, 7); g.fill(); g.strokeStyle = S.ink("night"); g.lineWidth = 5; g.stroke();
    if (money && q.gave > .005) {
      const t = (now.typed ? "Today " : "At the end ") + amount(q.now); g.font = "800 38px " + S.face; const tw = g.measureText(t).width + 52, ty = 838; g.fillStyle = S.ink("yellow"); g.fillRect(end[0] - 2, end[1], 4, ty - end[1] + 4);
      round(g, W - 24 - tw, ty, tw, 58, 12); g.fill(); g.fillStyle = S.ink("ink"); g.fillText(t, W - 24 - tw / 2, ty + 43);
    }
    g.textAlign = "left";
    if (!money) { g.fillStyle = S.ink("white"); const a = q.at < 0 ? "My account was never above its start." : q.gave > .005 ? "My trading account peaked on this day." : "My trading account is at its top.", s = S.fit(g, [a], 920, 50, "800 #px " + S.face); g.font = "800 " + s + "px " + S.face; g.fillText(a, 40, 934); g.font = "600 42px " + S.face; g.fillStyle = S.ink("yellow"); g.fillText("When was yours?", 40, 994); }
    S.band(g, H, now.typed ? "From typed numbers" : "Read from a trade history", "candorrealitycheck.com/summit");
  }
  function paint() {
    if (!now) return; const c = $("mountain"), box = c.parentNode.clientWidth || 600, g = S.sheet(c, box, box * PAGE / 1000, Math.min(2, window.devicePixelRatio || 1)); c.style.height = box * PAGE / 1000 + "px"; draw(g, now.q, true);
  }

  const amount = (x) => now.typed ? S.cash(x) : S.signed(x);

  /* ---- Words ---- */
  function show(trades) {
    const q = summit(trades), c = trades.length && q.gave > .005 && !now.typed ? coin(trades, q.gave) : null; now.q = q; now.c = c;
    const top = q.at >= 0, at = top ? S.long(from(q.days[q.at])) : "";
    $("when").textContent = top ? at : "The day before you started";
    $("when-t").textContent = !top ? "After costs, this trading was never above its start. At the end of the file it stood at " + S.signed(q.now) + "."
      : q.gave <= .005 ? "The file ends at its highest point, " + S.signed(q.top) + ". The top is not behind you."
      : "That evening your trading stood at " + S.signed(q.top) + ". " + "You closed " + many(q.later, "more trade") + " after it, and " + (q.later === 1 ? "it" : "together they") + " cost you " + S.cash(q.gave) + ".";
    $("why").hidden = now.typed || q.gave <= .005;
    if (!$("why").hidden) {
      $("coins").innerHTML = ""; for (let i = 0; i < 100; i++) { const d = document.createElement("i"); if (i >= c) d.className = "under"; $("coins").appendChild(d); }
      $("luck").textContent = c >= 50 ? "So most of this is what accounts do. A top is only visible afterwards, and nearly every account ends below its own."
        : c >= 10 ? "So chance alone can do this, but it does not do it most of the time."
        : "So chance alone rarely does this. Something after that day was different: the market, or the way the trades were taken.";
      $("coin-t").textContent = "Take 100 accounts with your trade sizes, your days and your costs, and let a coin decide every trade. " + (c < 1 ? "None of them stands as far below its own top as you do." : c === 1 ? "One of them stands as far below its own top as you do." : c + " of them stand as far below their own top as you do, or further.");
      const rows = [["Days since the top", q.span.toLocaleString("en-US"), "up to the last trade in the file"], ["Trades since the top", q.later.toLocaleString("en-US"), "of " + q.n.toLocaleString("en-US") + " in the file"]];
      if (Math.abs(q.left) >= .5) rows.push(["Commission and swap since the top", S.cash(q.left), q.left < 0 ? "already counted above" : "received, already counted above"]);
      const t = $("since"); t.textContent = ""; for (const r of rows) { const tr = t.insertRow(), h = document.createElement("th"), d = tr.insertCell(), s = document.createElement("span"); h.scope = "row"; h.textContent = r[0]; tr.insertBefore(h, d); d.textContent = r[1]; s.textContent = r[2]; d.appendChild(s); }
    }
    $("mountain").setAttribute("aria-label", "A mountain road drawn from this trade history. A green sign at its highest point reads Summit, " + (top ? at : "before the first trade") + ".");
    paint();
  }
  const miss = (t) => { $("miss").textContent = t; $("miss").hidden = !t; $("found").hidden = !!t; $("why").hidden = !!t || $("why").hidden; };
  async function file(f) {
    if (!f) return; S.say(""); $("name").textContent = "Reading " + f.name; $("example").hidden = true;
    try {
      const t = await window.HISTORY.read(await f.arrayBuffer());
      if (t.length < 10) throw Object.assign(new Error("This file holds " + many(t.length, "closed trade") + ". Below ten, a highest day says nothing yet."), { plain: true });
      now = { typed: false }; miss(""); show(t); $("name").textContent = f.name + ": " + many(t.length, "closed trade") + ", read in this browser.";
    } catch (e) { $("name").textContent = f.name; miss(e.plain ? e.message : "This file could not be read."); }
    if (innerWidth <= 760) document.querySelector(".answer").scrollIntoView();                    // on a phone the answer is below the button
  }
  /* Without a file: the highest amount, its day and today's amount are enough for the date and the picture. */
  function typed() {
    const d = $("day").value, top = S.num("top"), today = S.num("today"); if (!d || !top || $("today").value === "") return;
    const at = Math.round(new Date(d + "T00:00:00Z").getTime() / 864e5), end = Math.floor((Date.now() - new Date().getTimezoneOffset() * 6e4) / 864e5); $("example").hidden = true; $("name").textContent = "";
    if (today > top) { miss("Today’s amount is above the highest one, so today is the top. Put in the larger number as the highest."); return; }
    if (at > end) { miss("That day is still to come."); return; }
    const r = rng(5), steps = 46, up = Math.round(steps * .6), sums = [], days = []; for (let i = 0; i < steps; i++) { const k = i <= up ? (i + 1) / (up + 1) : 1 - (i - up) / (steps - 1 - up), lo = i <= up ? 0 : today / top; sums.push(i === up ? top : i === steps - 1 ? today : top * Math.min(.97, lo + (1 - lo) * k * .96 + (r() - .5) * .09)); days.push(at - up + i); }
    days[steps - 1] = end; now = { typed: true }; miss("");
    const q = { days: days, sums: sums, at: up, top: top, now: today, gave: top - today, later: 1, left: 0, span: end - at, n: 0 }; now.q = q; words(q); paint();
  }
  function words(q) {
    const at = S.long(from(q.days[q.at])); $("why").hidden = true; $("when").textContent = at;
    $("when-t").textContent = q.gave <= .005 ? "That is where the account stands today." : "The account held " + S.cash(q.top) + " then and holds " + S.cash(q.now) + " today. That is " + S.cash(q.gave) + " less, " + many(q.span, "day") + " later. Only the file can say how much of it was trading.";
    $("mountain").setAttribute("aria-label", "A mountain road with a green sign at its highest point: Summit, " + at + ".");
  }

  const drop = $("drop"), pick = $("file");
  pick.addEventListener("change", () => file(pick.files[0]));
  for (const e of ["dragenter", "dragover"]) drop.addEventListener(e, (v) => { v.preventDefault(); drop.classList.add("over"); });
  for (const e of ["dragleave", "drop"]) drop.addEventListener(e, (v) => { v.preventDefault(); drop.classList.remove("over"); });
  drop.addEventListener("drop", (v) => file(v.dataTransfer.files[0]));
  let wait = 0; $("by-hand").addEventListener("input", () => { clearTimeout(wait); wait = setTimeout(typed, 200); });
  $("summit").addEventListener("submit", (e) => e.preventDefault());
  $("save").addEventListener("click", () => S.save("candor-summit.png", (c) => { c.width = 1080; c.height = Math.round(1080 * TALL / 1000); const g = c.getContext("2d"); g.setTransform(1.08, 0, 0, 1.08, 0, 0); draw(g, now.q, false); }, "Saved. The picture shows the day and no amounts."));
  $("copy").addEventListener("click", () => { const q = now.q; S.copy((q.at < 0 ? "My trading account was never above its start." : "My trading account peaked on " + S.long(from(q.days[q.at])) + ".") + " When was yours? https://candorrealitycheck.com/summit", "Copied. There are no amounts in it."); });
  let wide = innerWidth; addEventListener("resize", () => { if (innerWidth !== wide) { wide = innerWidth; paint(); } });
  now = { typed: false }; show(example());
  if (document.fonts) Promise.all([document.fonts.load("800 69px Overpass"), document.fonts.load("600 33px Overpass"), document.fonts.load("700 50px Overpass")]).then(paint);
})();
