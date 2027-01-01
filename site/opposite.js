/* The trader who took the other side of every trade you made. Everything is worked out in the browser. */
(function () {
  "use strict";
  /* Half of the coin tossers who tie with you count as worse. Exact binomial, added up in logs. */
  function below(n, k, p) {
    let lp = n * Math.log(1 - p), sum = 0; const odds = Math.log(p / (1 - p));
    for (let i = 0; i < k; i++) { sum += Math.exp(lp); lp += Math.log((n - i) / (i + 1)) + odds; }
    return Math.min(1, sum + Math.exp(lp) / 2);
  }
  /* Your result is the move you caught less one trade's cost. Your opposite catches minus that move and pays the same
     cost, so the two of you always add up to minus twice the costs. A coin catches nothing on average. */
  function twin(o) {
    const each = o.wins * o.win - (1 - o.wins) * o.loss, you = o.n * each, costs = o.n * o.cost, W = o.win + o.cost, L = o.loss - o.cost;
    return { you: you, costs: costs, other: -you - 2 * costs, move: each + o.cost, turn: -each / 2, worse: L > 0 ? below(o.n, Math.round(o.n * o.wins), L / (W + L)) : NaN };
  }
  window.OPPOSITE = { twin: twin };
  const S = window.SHARE, form = document.getElementById("opposite");
  if (!form) return;
  const $ = S.$, cash = S.cash, signed = S.signed;
  const input = () => ({ n: Math.min(20000, Math.round(S.num("n"))), wins: S.num("wins") <= 1 ? S.num("wins") : Math.min(100, S.num("wins")) / 100, win: S.num("win"), loss: S.num("loss"), cost: S.num("cost") });

  /* A playing card: you the right way up, your opposite upside down. */
  function face(g, x, y, k, turn, you, other) {
    const w = 590, h = 826, a = w / 2, b = h / 2, l = 46, t = 92, INK = S.ink("ink"), BOLD = "800 #px " + S.face;
    g.save(); g.translate(x, y); g.scale(k, k); g.rotate(turn);
    const box = (X, Y, W, H, r) => { g.beginPath(); g.moveTo(X + r, Y); g.arcTo(X + W, Y, X + W, Y + H, r); g.arcTo(X + W, Y + H, X, Y + H, r); g.arcTo(X, Y + H, X, Y, r); g.arcTo(X, Y, X + W, Y, r); g.closePath(); };
    g.fillStyle = "rgba(0,0,0,.35)"; box(-a + 12, -b + 16, w, h, 34); g.fill();
    g.fillStyle = S.ink("white"); box(-a, -b, w, h, 34); g.fill();
    const half = (back, skin, name, sum) => {
      g.save(); g.beginPath(); g.moveTo(-a + l, -b + t); g.lineTo(a - l, -b + t); g.lineTo(a - l, -44); g.lineTo(-a + l, 44); g.closePath(); g.clip();
      g.fillStyle = back; g.fillRect(-a, -b, w, h); g.translate(-236, -369); g.scale(2.05, 2.05); S.mole(g, skin); g.restore();
      g.fillStyle = INK; g.font = "800 " + Math.min(50, S.fit(g, [name + "  " + sum], w - 2 * l - 20, 50, BOLD)) + "px " + S.face;
      g.fillText(name, -a + l, -b + 66); g.textAlign = "right"; g.fillText(sum, a - l, -b + 66); g.textAlign = "left";
    };
    half(S.ink("green"), { fur: S.ink("white"), eye: S.ink("green"), iron: S.ink("white"), flame: S.ink("yellow") }, "You", you);
    g.rotate(Math.PI); half(S.ink("yellow"), { fur: INK, eye: S.ink("yellow"), iron: INK, flame: S.ink("white") }, "Opposite", other); g.rotate(-Math.PI);
    g.strokeStyle = INK; g.lineWidth = 3; g.strokeRect(-a + l, -b + t, w - 2 * l, h - 2 * t); g.beginPath(); g.moveTo(-a + l, 44); g.lineTo(a - l, -44); g.stroke();
    g.restore();
  }
  function card(canvas, W, H, scale, v, turn) {
    const g = S.sheet(canvas, W, H, scale), h = H / W * 1000; g.fillStyle = S.ink("dusk"); g.fillRect(0, 0, 1000, h);
    face(g, 500, h / 2, Math.min(1, (h - 70) / 826), turn - .05, signed(v.you), signed(v.other));
  }
  /* The picture people share says what happened to every $100, never the real amounts. */
  function share(canvas, v) {
    const g = S.sheet(canvas, 1080, 1080, 1), k = Math.abs(v.you) > .005 ? 100 / Math.abs(v.you) : 0, you = v.you * k, other = v.other * k, lost = v.you < 0;
    g.fillStyle = S.ink("dusk"); g.fillRect(0, 0, 1000, 1000); face(g, 318, 452, .93, -.07, signed(you), signed(other));
    g.fillStyle = S.ink("white"); const lines = ["For every", "$100 I " + (lost ? "lost," : "made,")], more = ["my opposite", (other < 0 ? "lost " : "made ") + cash(other) + (lost === other < 0 ? " too." : ".")];
    const size = S.fit(g, lines.concat(more), 324, 66, "800 #px " + S.face); g.font = "800 " + size + "px " + S.face;
    let y = 300; for (const t of lines.concat(more)) { g.fillText(t, 632, y); y += size * 1.16; }
    g.font = "500 34px " + S.face; g.fillStyle = S.ink("pale"); S.wrap(g, "Same trades, other side. " + (v.costs ? "The costs hit both of us." : "No costs counted."), 632, y + 26, 324, 44);
    S.band(g, 1000, "Who is yours?", "candorrealitycheck.com/opposite");
  }
  window.OPPOSITE.card = card; window.OPPOSITE.share = share;

  let shown = null, turned = 0, frame = 0;
  function paint(at) {
    if (!shown) return;
    const box = $("card"), W = Math.max(280, box.parentNode.clientWidth); box.style.height = Math.round(W * .93) + "px";
    card(box, W, Math.round(W * .93), Math.min(3, window.devicePixelRatio || 1), shown.v, typeof at === "number" ? at : turned * Math.PI);
    box.setAttribute("aria-label", "A playing card. One half is you, " + signed(shown.v.you) + ". The other half, upside down, is your opposite, " + signed(shown.v.other) + ".");
  }
  function turn() {
    const from = turned * Math.PI, t0 = performance.now(); turned += 1; cancelAnimationFrame(frame);
    $("turn").textContent = turned % 2 ? "Turn it back to you" : "Turn the card";
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) { paint(); return; }
    (function step(now) { const q = Math.min(1, Math.max(0, now - t0) / 650), e = 1 - Math.pow(1 - q, 3); paint(from + Math.PI * e); if (q < 1) frame = requestAnimationFrame(step); })(t0);
  }
  function draw() {
    const o = input(), miss = !o.n ? "Put in how many trades the report has." : !o.win && !o.loss ? "Put in your average winning and losing trade." : o.cost >= o.loss ? "One trade can't cost more than your average loss. Check the last two numbers." : "";
    $("miss").textContent = miss; $("miss").hidden = !miss; document.querySelectorAll(".found").forEach((n) => { n.hidden = !!miss; }); if (miss) return;
    const v = twin(o), lost = v.you < 0, rich = v.other > .005; shown = { o: o, v: v };
    $("big").textContent = signed(v.other);
    $("big-t").textContent = rich ? "is what the exact opposite of you made, while you lost " + cash(v.you) + "." : lost ? "is where the exact opposite of you ended. You lost " + cash(v.you) + ", so you both lost." : "is where the exact opposite of you ended. You made " + cash(v.you) + ".";
    $("sum").textContent = v.costs ? "Add the two of you up and you always get the costs: " + cash(v.costs) + " from you, " + cash(v.costs) + " from your opposite. Turning trades around can't win that back." : "With no costs the two of you would add up to nothing. Put in what a trade really costs you.";
    const worse = Math.round(v.worse * 100), sq = $("coins"); sq.innerHTML = ""; for (let i = 0; i < 100; i++) { const d = sq.appendChild(document.createElement("i")); if (i < worse) d.className = "under"; }
    sq.setAttribute("aria-label", worse + " of 100 coin tossers did worse than you.");
    $("coin-t").textContent = "A hundred people toss a coin before every trade: heads buy, tails sell. Same size, same costs, " + o.n.toLocaleString("en-US") + " trades. " + (worse === 0 ? "None of them ends up worse than you." : worse === 100 ? "All of them end up worse than you." : worse + " of them end up worse than you. Those are the open circles.");
    $("coin-v").textContent = worse >= 95 ? "Beating that many coins is hard to do by luck alone." : worse <= 5 ? "Losing to nearly all of them is hard to do by luck. Either you pick the wrong side more often than a coin does, or a trade costs you more than you typed." : "That is well inside what luck does. " + (o.n < 400 ? "This many trades can't tell you from a coin." : "You and a coin are hard to tell apart.");
    const rows = [["Before costs, one of your trades " + (v.move < 0 ? "loses" : "makes"), cash(v.move)], ["The costs take", cash(o.cost)]];
    if (lost) rows.push(rich ? ["Your opposite stops making money once a trade costs", cash(v.turn)] : ["Your opposite starts making money once a trade costs less than", cash(v.turn)]); else rows.push(["Cost at which your opposite would make money", "none"]);
    const body = $("facts"); body.innerHTML = ""; for (const r of rows) { const tr = body.appendChild(document.createElement("tr")), th = tr.appendChild(document.createElement("th")); th.scope = "row"; th.textContent = r[0]; tr.appendChild(document.createElement("td")).textContent = r[1]; }
    paint();
  }
  const KEYS = { n: "n", p: "wins", a: "win", l: "loss", c: "cost" };
  function open() {
    const q = new URLSearchParams(location.hash.slice(1)); if (!(+q.get("l") > 0)) return;
    for (const k in KEYS) if (q.get(k) && isFinite(+q.get(k))) $(KEYS[k]).value = +q.get(k);
    $("example").textContent = "Somebody shared this trader, with the average loss set to $100. Put in your own numbers to meet your opposite.";
  }
  const link = () => { const o = shown.o, f = (x) => +(x / o.loss * 100).toPrecision(5); return location.origin + location.pathname + "#n=" + o.n + "&p=" + +(o.wins * 100).toFixed(1) + "&a=" + f(o.win) + "&l=100&c=" + f(o.cost); };
  $("turn").addEventListener("click", turn); $("card").addEventListener("click", turn);
  $("save").addEventListener("click", () => S.save("my-opposite.png", (c) => share(c, shown.v), "Saved. It shows your result as $100, not the real amount."));
  $("copy").addEventListener("click", () => S.copy(link(), "Copied. The link carries proportions, not your dollars."));
  addEventListener("hashchange", () => { open(); draw(); });
  open(); draw(); S.live(form, draw, paint);
})();
