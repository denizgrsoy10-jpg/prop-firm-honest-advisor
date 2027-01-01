/* A promised return, followed to where it leads. Everything is worked out in the browser. */
(function () {
  "use strict";
  const PER = { day: 252, week: 52, month: 12, year: 1 };
  /* The richest person alive: Forbes, 1 March 2026. All the money on earth: every private fortune, UBS Global Wealth Report 2026.
     The best-known record: 66.1% a year before fees, 1988 to 2018. */
  const RICHEST = 839e9, ALL = 518e12, BEST = .661, GOOD = .2;

  function follow(o) {
    const g = PER[o.per] * Math.log(1 + o.rate), year = Math.exp(g) - 1;
    const when = (x) => Math.max(0, Math.log(x / o.start)) / g - o.months / 12;      // years from today; they started `months` ago
    const all = when(ALL);
    return { year: year, today: o.start * Math.exp(g * o.months / 12), million: when(1e6), richest: when(RICHEST), all: all,
      kind: year > BEST ? (all <= 0 ? "owned" : "sold") : year > GOOD ? "best" : "fair" };
  }
  window.CLAIM = { follow: follow, ALL: ALL };
  const S = window.SHARE, form = document.getElementById("claim");
  if (!form) return;
  const $ = S.$, cash = S.cash;

  const pct = (x) => (x >= 1000 ? Math.round(x).toLocaleString("en-US") : S.tidy(x, x < 1 ? 2 : x < 20 ? 1 : 0)) + "%";
  const year = (x) => x > 1e6 ? "more than a million % a year" : pct(x * 100) + " a year";
  const input = () => ({ rate: S.num("rate") / 100, per: $("per").value, months: Math.min(600, S.num("months")), start: S.num("start"), price: S.num("price") });
  const claim = (o) => pct(o.rate * 100) + " a " + o.per;

  /* The world in newspaper dots: land and sea in cells of three degrees. */
  const LAND = Array.from(atob("AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAHwP8AAAAAAAAAAAAAAAD////ABAAAAIAAAAAAAAAcP/+AAAAAAHgAAAAAAcC4B/+AAAAgH/5AAAAYAHy/g/8AAMAB////+Ax////54/gAB/j///////B////wwcBgDvf///////B///+DAMAAPf//////98AYP/+D4AAALP/////+BAAAD//j8AACGf/////8DAAAB//7+AAFP//////+CAAAA///5AAB///////+AAAAAf//4AAB///////8AAAAAf//gAAB34f////5AAAAAf/+AAAHAf/////gAAAAAf/+AAAHAH////8iAAAAAP/8AAAD8A////8MAAAAAH/4AAAH+Z////8AAAAAAD8IAAAP//9///8AAAAAAA8AAAAf//+P//8AAAAAAAYAAAAf//fx//wAAAAAAAcgAAAf//Pg8eAAAAAAAAHgAAA///vA4PCAAAAAAAAwAAA///8AYHAAAAAAAAABwAAf//+AQBAAAAAAAAAD8AAP//+AAABAAAAAAAAD/gAAP/8AAEIAAAAAAAAD/gAAH/4AAEYAAAAAAAAH/4AAH/wAAGYIAAAAAAAH//AAD/gAACAHAAAAAAAH//AAD/gAAAADgAAAAAAD//AAD/gAAAAAAAAAAAAB/+AAD/wAAAAZAAAAAAAA/+AAD/mAAAB9gAAAAAAAf+AAD/EAAAD/gAAAAAAAf8AAB/MAAAP/wAAAAAAA/wAAB+AAAAP/4AAAAAAA/wAAB+AAAAP/4AAAAAAA/gAAA8AAAAP/4AAAAAAA/AAAAAAAAAEDwAAAAAAA+AAAAAAAAAABwCAAAAAB4AAAAAAAAAAAACAAAAAAwAAAAAAAAAAAAAAAAAABwAAAAAAAAAAAAAAAAAABgAAAAAAAAAAAAAAAAAABgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADwD///AAAAAAAA4AAADD/+/////AAAAAP38AAf/////////wAB////gAP//////////AAD///8AYf//////////AAP////5////////////g////////////////////////////////////////"), (c) => c.charCodeAt(0));
  const land = (lat, lon) => { const i = Math.min(59, Math.max(0, Math.floor((90 - lat) / 3))), j = ((Math.floor((lon + 180) / 3) % 120) + 120) % 120, k = i * 120 + j; return LAND[k >> 3] >> (7 - (k & 7)) & 1; };
  function globe(g, cx, cy, R) {
    const s = R / 24, tilt = .3, east = -34; g.fillStyle = "#16241D"; g.beginPath();
    for (let i = -36; i <= 36; i++) for (let j = -36; j <= 36; j++) {
      const x = (i + j) * s * .7071, y = (i - j) * s * .7071, X = x / R, Y = -y / R, q = X * X + Y * Y; if (q > .97) continue;
      const z = Math.sqrt(1 - q), up = Y * Math.cos(tilt) + z * Math.sin(tilt), front = z * Math.cos(tilt) - Y * Math.sin(tilt);
      const light = Math.max(0, -.5 * X + .45 * Y + .74 * z), dark = land(Math.asin(up) * 57.2958, east + Math.atan2(X, front) * 57.2958) ? 1.02 - .42 * light : .4 - .33 * light, r = s * .72 * Math.sqrt(dark);
      g.moveTo(cx + x + r, cy + y); g.arc(cx + x, cy + y, r, 0, 7);
    }
    g.fill(); g.strokeStyle = "#16241D"; g.lineWidth = 3; g.beginPath(); g.arc(cx, cy, R, 0, 7); g.stroke();
  }
  function tag(g, x, y, text) {
    g.save(); g.font = "800 " + (text.length > 7 ? 39 : text.length > 4 ? 58 : 84) + "px Besley,Georgia,serif";
    const w = g.measureText(text).width + 104, h = 124; g.translate(x, y); g.rotate(-.16); g.translate(-w / 2, -h / 2);
    g.fillStyle = "rgba(14,33,25,.28)"; g.beginPath(); g.moveTo(-2, h / 2 + 10); g.lineTo(44, 12); g.lineTo(w + 8, 12); g.lineTo(w + 8, h + 12); g.lineTo(44, h + 12); g.fill();
    g.fillStyle = "#F4B62C"; g.beginPath(); g.moveTo(0, h / 2); g.lineTo(42, 0); g.lineTo(w, 0); g.lineTo(w, h); g.lineTo(42, h); g.closePath(); g.fill();
    g.fillStyle = "#F6F8F3"; g.beginPath(); g.arc(38, h / 2, 11, 0, 7); g.fill();
    g.fillStyle = "#16241D"; g.fillText(text, 68, h / 2 + (text.length > 7 ? 14 : text.length > 4 ? 21 : 30)); g.restore();
  }
  const news = (o, v) => {
    const c = claim(o), until = "The world stays unsold until " + S.ahead(v.all).getFullYear().toLocaleString("en-US", { useGrouping: false }) + ".", ask = o.price ? "Why it still costs " + cash(o.price) + ": page 7" : "Why it is free: page 7";
    return { sold: { tag: "SOLD", head: ["Trader buys", "the world"], deck: "Made " + c + " from " + cash(o.start) + "." + (v.richest > 0 ? " Passed the richest person alive in " + S.ahead(v.richest).getFullYear() + "." : "") + " Paid cash.", next: ask, day: S.ahead(v.all) },
      owned: { tag: "SOLD", head: ["World was sold", "in " + S.ahead(v.all).getFullYear()], deck: "At " + c + " they have owned all the money on earth since " + S.long(S.ahead(v.all)) + ". Nobody noticed.", next: ask, day: new Date() },
      best: { tag: "NOT YET", head: ["Trader makes " + pct(o.rate * 100) + ",", "raises eyebrows"], deck: "That is " + year(v.year) + ". Almost nobody keeps it up for long. " + until, next: "What to ask them for: page 7", day: new Date() },
      fair: { tag: "NOT FOR SALE", head: ["Trader makes", pct(o.rate * 100) + ", stays calm"], deck: "That is " + year(v.year) + ". It has been done. " + until, next: "What to ask them for: page 7", day: new Date() } }[v.kind];
  };
  function paper(canvas, W, H, scale, o, v, link) {
    const g = S.sheet(canvas, W, H, scale), h = H / W * 1000, n = news(o, v), l = 92, r = 908, w = r - l, ink = "#16241D";
    const rule = (y, t) => { g.fillStyle = ink; g.fillRect(l, y, w, t); };
    g.fillStyle = "#2E5E3E"; g.fillRect(0, 0, 1000, h);
    g.save(); g.translate(500, 480); g.rotate(-.02); g.translate(-500, -480);
    g.fillStyle = "rgba(5,15,10,.3)"; g.fillRect(64, 62, 904, h + 80);
    g.fillStyle = "#E3E9E1"; g.fillRect(54, 46, 904, h + 80); g.fillStyle = "#F6F8F3"; g.fillRect(46, 40, 904, h + 80);
    g.fillStyle = ink; let size = S.fit(g, ["The Reality Check"], w, 120, "800 #px Besley,Georgia,serif");
    g.font = "800 " + size + "px Besley,Georgia,serif"; g.fillText("The Reality Check", l, 130); rule(150, 7); rule(161, 2);
    g.fillStyle = ink; g.font = "600 31px \"National Park\",sans-serif"; g.fillText(S.full(n.day), l, 200); g.textAlign = "right"; g.fillText(o.price ? "Price: " + cash(o.price) : "Free", r, 200); g.textAlign = "left"; rule(217, 2);
    g.fillStyle = ink; size = S.fit(g, n.head, w, 142, "800 #px Besley,Georgia,serif"); g.font = "800 " + size + "px Besley,Georgia,serif";
    g.fillText(n.head[0], l, 226 + size); g.fillText(n.head[1], l, 226 + size * 2.02);
    const top = 226 + size * 2.02 + 50, R = Math.min(222, (h - top - (link ? 150 : 76)) / 2);
    globe(g, l + 222, top + R, R); tag(g, l + 222, top + R, n.tag);
    g.fillStyle = ink; g.font = "500 35px \"National Park\",sans-serif"; let y = S.wrap(g, n.deck, l + 480, top + 30, w - 480, 44);
    g.fillRect(l + 480, y - 18, w - 480, 2); g.font = "700 35px \"National Park\",sans-serif"; S.wrap(g, n.next, l + 480, y + 32, w - 480, 44);
    g.fillStyle = "#4F6057"; g.font = "500 24px \"National Park\",sans-serif"; g.fillText("Worked out from a typed-in claim. No real person is meant.", l, h - (link ? 108 : 26)); g.restore();
    if (link) S.band(g, h, "What were you promised?", "candorrealitycheck.com/claim");
  }
  window.CLAIM.paper = paper;

  let shown = null;
  function paint() {
    if (!shown) return;
    const box = $("paper"), W = Math.max(280, box.parentNode.clientWidth), n = news(shown.o, shown.v);
    box.style.height = Math.round(W * .96) + "px"; paper(box, W, Math.round(W * .96), Math.min(3, window.devicePixelRatio || 1), shown.o, shown.v, false);
    box.setAttribute("aria-label", "An invented newspaper front page. Headline: " + n.head.join(" ") + ". " + n.deck + " " + n.next + ".");
  }
  function draw() {
    const o = input(), miss = !o.rate ? "Put in the return they promise." : !o.start ? "Put in the money they started with. Any amount will do." : "";
    $("miss").textContent = miss; $("miss").hidden = !miss; document.querySelectorAll(".found").forEach((n) => { n.hidden = !!miss; }); if (miss) return;
    const v = follow(o), day = (x) => S.long(S.ahead(x)), c = claim(o), past = (x) => x <= 0 ? "already, since " + day(x) : day(x); shown = { o: o, v: v };
    $("when").textContent = day(v.all);
    $("when-t").textContent = v.kind === "owned" ? "That is when they came to own all the money on earth, by their own numbers. Somebody would have noticed."
      : v.kind === "sold" ? "That day they own all the money on earth, if the promise is true and stays true." : "That is how long the world has left at this pace. " + (v.kind === "best" ? "Not impossible, but very rare." : "Nothing impossible about it.");
    $("year").textContent = c.charAt(0).toUpperCase() + c.slice(1) + (o.per === "year" ? "." : " is " + year(v.year) + ".") + " " + (v.year > BEST ? "That is " + (v.year / BEST < 1.5 ? "more than" : v.year / BEST < 1000 ? Math.round(v.year / BEST) + " times" : "thousands of times") + " the best-known record in the business: about 66% a year before fees, kept up for 30 years by a fund that is closed to outsiders."
      : v.year > GOOD ? "The best-known record in the business is about 66% a year before fees. Kept up for years, this would be among the best anywhere. Kept up for one good year, it is ordinary luck." : "Good funds have done that for years at a time, so it can be true. Ask for the history anyway.");
    $("today").textContent = v.today >= ALL ? "All the money on earth" : cash(v.today); $("today-t").textContent = o.months ? "is what " + cash(o.start) + " becomes after " + S.tidy(o.months) + (o.months === 1 ? " month" : " months") + " at " + c + ". If the promise is true, there is an account with that much in it. Ask to see it live, with every trade in it, not as a screenshot. Did they take the profits out as they went? Then ask for the payouts: " + cash(o.start * o.rate * PER[o.per] / 12 * o.months) + " so far."
      : "is where they start today. With no past to show, a promise is all there is.";
    const rows = [["A million dollars", v.million], ["More than the richest person alive", v.richest], ["All the money on earth", v.all]], body = $("way"); body.innerHTML = "";
    for (const r of rows) { const tr = body.appendChild(document.createElement("tr")), th = tr.appendChild(document.createElement("th")); th.scope = "row"; th.textContent = r[0]; tr.appendChild(document.createElement("td")).textContent = past(r[1]); }
    document.querySelectorAll(".again").forEach((n) => { n.textContent = c; });
    paint();
  }
  function open() {
    const q = new URLSearchParams(location.hash.slice(1)); if (!(+q.get("r") > 0)) return;
    for (const [k, id] of [["r", "rate"], ["m", "months"], ["s", "start"], ["p", "price"]]) if (q.get(k) && isFinite(+q.get(k))) $(id).value = +q.get(k);
    if (PER[q.get("t")]) $("per").value = q.get("t"); $("example").textContent = "Somebody shared this claim. Type in the one you were sent.";
  }
  const link = () => { const o = shown.o; return location.origin + location.pathname + "#r=" + +(o.rate * 100).toFixed(4) + "&t=" + o.per + "&m=" + o.months + "&s=" + o.start + "&p=" + o.price; };
  $("save").addEventListener("click", () => S.save("front-page.png", (c) => paper(c, 1080, 1080, 1, shown.o, shown.v, true), "Saved. Nobody is named on it."));
  $("copy").addEventListener("click", () => S.copy(link(), "Copied. Whoever opens it sees this front page."));
  addEventListener("hashchange", () => { open(); draw(); });
  open(); draw(); S.live(form, draw, paint);
})();
