/* The two free calculators. Everything is worked out in the browser; nothing is sent or stored. */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id), val = (id) => Math.max(0, parseFloat($(id).value) || 0);
  const money = (x) => "$" + Math.round(Math.abs(x)).toLocaleString("en-US");
  const NUM = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten"];
  const NTH = ["", "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth", "eleventh"];

  /* How much room is left: the floor, the balance and what lies between them. */
  function room(size, max, best, now, loss, kind) {
    best = Math.max(best, now, kind === "fixed" ? 0 : size);
    let floor = kind === "fixed" ? size - max : best - max;
    if (kind === "lock") floor = Math.min(floor, size);
    const left = now - floor;
    return { best: best, floor: floor, left: left, fits: loss > 0 && left > 0 ? Math.ceil(left / loss - 1e-9) - 1 : 0 };
  }
  /* The best-day rule: the share one day may have, and the extra profit that brings it back under. */
  function payout(day, total, limit) {
    const need = limit > 0 ? day / limit : 0;
    return { share: total > 0 ? day / total : 0, need: need, more: Math.max(0, need - total), ok: total > 0 && day <= total && need <= total + 1e-9 };
  }
  window.TOOLS = { room: room, payout: payout };

  if ($("room")) {
    const pic = $("room-pic");
    const draw = () => {
      const size = val("size"), max = val("max"), loss = val("loss"), kind = document.querySelector("[name=kind]:checked").value;
      const now = val("now"), r = room(size, max, val("best"), now, loss, kind), out = r.left <= 0;
      document.querySelector(".answer").classList.toggle("bad", out);
      $("room-n").textContent = out ? "None" : money(r.left);
      $("room-t").textContent = out ? "The balance is at or under the floor of " + money(r.floor) + "." : "left before the floor at " + money(r.floor) + ".";
      $("room-l").textContent = out ? "If this is the closing balance your firm uses, the account is over." : !loss ? "Add a normal losing trade to see how many still fit."
        : r.fits === 0 ? "One normal losing trade reaches the floor."
        : (NUM[r.fits] || r.fits.toLocaleString("en-US")) + " normal losing " + (r.fits === 1 ? "trade still fits" : "trades still fit") + ". The " + (NTH[r.fits + 1] || "next") + " one reaches the floor.";
      const up = now - size;
      $("room-s").textContent = out || up <= 0 ? "" : kind === "trail" ? "The account is " + money(up) + " up, but this floor follows it. Your room can never be more than " + money(max) + "."
        : kind === "lock" ? (r.floor >= size ? "The floor has stopped at the starting balance, so from here new profit adds room." : "Until the floor stops at " + money(size) + ", new profit adds no room.") : "This floor stays where it is, so every dollar of profit adds room.";
      // the picture: best close on top, floor below, the losses that still fit as blocks
      const W = Math.max(300, pic.clientWidth || 640), H = W < 480 ? 300 : 340, top = 46, base = H - 44, span = Math.max(r.best - r.floor, 1);
      const Y = (v) => Math.min(H - 14, Math.max(top, top + (r.best - v) / span * (base - top)));
      const y = Y(now), m = W < 480 ? 62 : 78, x = W * .3, n = Math.min(r.fits, 60), step = loss / span * (base - top);
      let g = '<rect width="' + W + '" height="' + H + '" fill="#122A20"/><rect width="' + W + '" height="' + top + '" fill="#DDE8E0"/>';
      for (let i = 0; i < 6; i += 2) g += '<rect y="' + (top + i * (base - top) / 6) + '" width="' + W + '" height="' + (base - top) / 6 + '" fill="#163126"/>';
      g += '<rect y="' + base + '" width="' + W + '" height="' + (H - base) + '" fill="#0E2119"/>';
      if (y > top + 2) g += '<rect x="' + (x - m * .31) + '" y="' + top + '" width="' + m * .62 + '" height="' + (y - top) + '" fill="#050F0A"/><circle cx="' + x + '" cy="' + y + '" r="' + m * .31 + '" fill="#050F0A"/>';
      if (!out && loss) {
        const bx = W * .56, bw = W * .4;
        for (let i = 0; i <= n; i++) {
          const a = y + i * step, b = Math.min(base, a + step); if (a >= base - .5) break;
          g += '<rect class="block" x="' + bx + '" y="' + (a + 1) + '" width="' + bw + '" height="' + Math.max(1, b - a - 2) + '" fill="' + (i === r.fits ? "#B5412C" : "#D9962B") + '"/>';
          if (b - a > 21) g += '<text x="' + (bx + bw / 2) + '" y="' + ((a + b) / 2 + 5) + '" text-anchor="middle" fill="' + (i === r.fits ? "#fff" : "#16241D") + '">\u2212' + money(loss) + "</text>";
        }
      }
      g += '<path d="M0 ' + base + "H" + W + '" stroke="#F4B62C" stroke-width="3" stroke-dasharray="14 8"/>';
      g += '<text x="14" y="28" fill="#16241D">' + "Best close " + money(r.best) + '</text><text x="14" y="' + (H - 16) + '" fill="#EAF1EC">Floor ' + money(r.floor) + "</text>";
      g += '<text x="' + (W - 14) + '" y="28" text-anchor="end" fill="#16241D">You ' + money(now) + "</text>";
      g += '<svg x="' + (x - m * .45) + '" y="' + (y - m * .55) + '" width="' + m + '" height="' + m * .9 + '" viewBox="30 38 168 150" style="--fur:' + (y < top + m * .4 ? "#16241D" : "#EAF1EC") + ";--eye:" + (y < top + m * .4 ? "#EAF1EC" : "#16241D") + ";--iron:" + (y < top + m * .4 ? "#16241D" : "#EAF1EC") + '"><use href="#mole"/></svg>';
      pic.setAttribute("viewBox", "0 0 " + W + " " + H); pic.innerHTML = g;
      pic.setAttribute("aria-label", "Best close " + money(r.best) + ", balance " + money(now) + ", floor " + money(r.floor));
    };
    $("room").addEventListener("input", draw); $("room").addEventListener("submit", (e) => e.preventDefault());
    window.addEventListener("resize", draw); draw(); if (document.fonts) document.fonts.ready.then(draw);
  }

  if ($("pay")) {
    const pic = $("pay-pic"), cells = []; for (let i = 0; i < 100; i++) cells.push(pic.appendChild(document.createElement("i")));
    const pct = (x) => (Math.round(x * 1000) / 10).toLocaleString("en-US") + "%";
    const draw = () => {
      const day = val("day"), total = val("total"), limit = Math.min(100, val("limit")) / 100, p = payout(day, total, limit), sane = limit > 0;
      document.querySelector(".answer").classList.toggle("bad", !p.ok);
      $("pay-n").textContent = !sane ? "Check the numbers" : p.ok ? "Yes, on this rule" : "Not yet";
      $("pay-t").textContent = total <= 0 ? "There is no profit to pay out yet." : limit <= 0 ? "Put in the limit from your agreement." : day > total ? "Your best day made " + money(day) + ", more than the whole profit. Losing days took the rest back, so the share is " + pct(p.share) + "."
        : "Your best day is " + pct(p.share) + " of your profit. The limit is " + pct(limit) + ".";
      $("pay-l").textContent = total <= 0 || limit <= 0 ? "" : p.ok ? "A new best day may reach " + money(limit / (1 - limit) * total) + " today and still keep you inside the rule."
        : money(Math.ceil(p.more)) + " more profit fixes it, as long as no new day beats " + money(day) + ".";
      if (p.ok && limit >= 1) $("pay-l").textContent = "";
      const whole = Math.max(total, p.need) || 1, a = Math.round(Math.min(day, whole) / whole * 100), b = Math.round(Math.min(total, whole) / whole * 100);
      cells.forEach((c, i) => { c.className = i < a ? "day" : i < b ? "" : "need"; });
      pic.setAttribute("aria-label", "Best day " + a + " squares of a hundred, all profit so far " + b);
    };
    $("pay").addEventListener("input", draw); $("pay").addEventListener("submit", (e) => e.preventDefault()); draw();
  }
})();
