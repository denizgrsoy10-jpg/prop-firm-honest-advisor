/* What the picture tools have in common: numbers, money, dates, and handing the picture over. */
(function () {
  "use strict";
  const MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  const DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  const $ = (id) => document.getElementById(id);
  const say = (t) => { $("said").textContent = t; };
  const css = {};
  const S = window.SHARE = {
    $: $, say: say,
    /* a colour from the style sheet, by its name there */
    ink: (n) => css[n] || (css[n] = getComputedStyle(document.documentElement).getPropertyValue("--" + n).trim()),
    face: "Overpass,\"Helvetica Neue\",sans-serif",
    num: (id) => Math.max(0, parseFloat($(id).value) || 0),
    tidy: (x, n) => String(+x.toFixed(n === undefined ? 1 : n)),
    cash: (x) => {
      const a = Math.abs(x), big = [[1e12, " trillion"], [1e9, " billion"], [1e6, " million"]].find((b) => a >= b[0] * .9995);
      return "$" + (big ? (a / big[0] >= 1000 ? Math.round(a / big[0]).toLocaleString("en-US") : String(+(a / big[0]).toPrecision(3))) + big[1] : a < 10 ? a.toFixed(2).replace(/\.00$/, "") : Math.round(a).toLocaleString("en-US"));
    },
    signed: (x) => Math.abs(x) < .005 ? "$0" : (x < 0 ? "\u2212" : "+") + S.cash(x),
    ahead: (years) => { const d = new Date(); d.setTime(d.getTime() + years * 365.25 * 864e5); return d; },
    long: (d) => d.getDate() + " " + MON[d.getMonth()] + " " + d.getFullYear(),
    full: (d) => DAYS[d.getDay()] + ", " + S.long(d),
    /* words inside a width; gives back the line after the last one */
    wrap: (g, text, x, y, width, lead) => {
      let line = ""; for (const w of text.split(" ")) { if (line && g.measureText(line + w).width > width) { g.fillText(line.trim(), x, y); y += lead; line = ""; } line += w + " "; }
      g.fillText(line.trim(), x, y); return y + lead;
    },
    /* the largest size up to `most` at which every line fits */
    fit: (g, lines, width, most, face) => { g.font = face.replace("#", 100); return Math.min(most, 100 * width / Math.max.apply(null, lines.map((l) => g.measureText(l).width))); },
    mole: (g, skin) => {
      S.art = S.art || Array.from(document.querySelectorAll("#mole path, #mole ellipse"), (n) => {
        const p = new Path2D(n.getAttribute("d") || "");
        if (n.tagName === "ellipse") p.ellipse(+n.getAttribute("cx"), +n.getAttribute("cy"), +n.getAttribute("rx"), +n.getAttribute("ry"), 0, 0, 7);
        return { p: p, c: n.getAttribute("fill").match(/--(\w+)/)[1], rule: n.getAttribute("fill-rule") || "nonzero" };
      });
      for (const s of S.art) { g.fillStyle = skin[s.c]; g.fill(s.p, s.rule); }
    },
    save: (name, draw, note) => {
      const c = document.createElement("canvas"); draw(c);
      c.toBlob((blob) => {
        const file = window.File && new File([blob], name, { type: "image/png" });
        if (file && navigator.canShare && navigator.canShare({ files: [file] }) && matchMedia("(pointer: coarse)").matches) { navigator.share({ files: [file] }).catch(() => {}); return; }
        const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); say(note);
      }, "image/png");
    },
    copy: (text, note) => { if (navigator.clipboard) navigator.clipboard.writeText(text).then(() => say(note), () => say(text)); else say(text); },
    /* draw again when something is typed, when the window changes and when the fonts are in */
    live: (form, draw, paint) => {
      let wait = 0, wide = innerWidth;
      form.addEventListener("input", () => { $("example").hidden = true; clearTimeout(wait); wait = setTimeout(draw, 120); say(""); });
      form.addEventListener("submit", (e) => e.preventDefault());
      addEventListener("resize", () => { if (innerWidth !== wide) { wide = innerWidth; paint(); } });
      if (document.fonts) Promise.all([document.fonts.load("800 69px Overpass"), document.fonts.load("600 33px Overpass")]).then(paint);
    },
    sheet: (canvas, W, H, scale) => { canvas.width = Math.round(W * scale); canvas.height = Math.round(H * scale); const g = canvas.getContext("2d"), u = W / 1000; g.setTransform(scale * u, 0, 0, scale * u, 0, 0); return g; },
    band: (g, h, left, right) => {
      g.fillStyle = S.ink("ink"); g.fillRect(0, h - 84, 1000, 84); g.font = "600 34px " + S.face; g.fillStyle = S.ink("white"); g.fillText(left, 40, h - 31);
      g.textAlign = "right"; g.fillStyle = S.ink("yellow"); g.fillText(right, 960, h - 31); g.textAlign = "left";
    }
  };
})();
