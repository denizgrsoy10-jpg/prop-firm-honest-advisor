/* Reads a trade history inside the browser: MT4 and MT5 reports (HTML, XLSX) and CSV files. Nothing is sent anywhere.
   The same rules as load_trades.py in the app, so that both give the same days from the same file. */
(function () {
  "use strict";
  const PROFIT = ["net profit", "net p&l", "net p/l", "net pnl", "netprofit", "net_profit", "profit", "p/l", "p&l", "pnl", "pl", "realized pnl", "realized p&l", "realised pnl", "profit/loss", "profit & loss", "gain", "result", "net"];
  const CLOSE = ["close time", "close_time", "closetime", "close date", "closing time", "exit time", "exit date", "closed", "closed at", "date closed", "time", "date", "datetime", "trade date", "day", "open time", "entry time"];
  const COSTS = ["commission", "commissions", "swap", "fee", "fees", "taxes"], TYPE = ["type", "side", "direction", "action"];
  const OTHER = new Set(["balance", "credit", "deposit", "withdrawal", "correction", "bonus", "charge", "commission", "interest", "dividend", "buy limit", "sell limit", "buy stop", "sell stop", "buy stop limit", "sell stop limit"]);
  const MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split(" ");
  const fail = (t) => { const e = new Error(t); e.plain = true; throw e; };
  const UNREADABLE = "This file could not be read. Save the history report from MT4 or MT5 as HTML or XLSX, or use a CSV with one row per trade.";

  /* ---- File to rows ---- */
  const decode = (b) => {
    if ((b[0] === 255 && b[1] === 254) || b[1] === 0) return new TextDecoder("utf-16le").decode(b);
    if (b[0] === 254 && b[1] === 255) return new TextDecoder("utf-16be").decode(b);
    try { return new TextDecoder("utf-8", { fatal: true }).decode(b); } catch (e) { return new TextDecoder("windows-1252").decode(b); }
  };
  const NAMED = { amp: "&", lt: "<", gt: ">", quot: "\"", apos: "'", nbsp: " ", minus: "-" };
  const plain = (t) => t.replace(/&(#x?[0-9a-f]+|\w+);/gi, (m, n) => n[0] === "#" ? String.fromCodePoint(n[1] === "x" || n[1] === "X" ? parseInt(n.slice(2), 16) : +n.slice(1)) : n in NAMED ? NAMED[n] : m);
  function fromHtml(text) {
    const rows = [], tag = /<(\/?)(tr|td|th|table|script|style)\b([^>]*)>|<!--[\s\S]*?-->/gi; let row = null, cell = null, span = 1, hidden = false, from = 0, m;
    const shut = () => { if (cell !== null) { if (!hidden) { for (let i = 1; i < span; i++) row.push(""); row.push(plain(cell.replace(/<[^>]*>/g, "")).trim()); } cell = null; } };
    const end = () => { shut(); if (row && row.length) rows.push(row); row = null; };
    while ((m = tag.exec(text))) {
      if (cell !== null) cell += text.slice(from, m.index);
      from = tag.lastIndex; if (!m[2]) continue;
      const name = m[2].toLowerCase();
      if (m[1]) { if (name === "td" || name === "th") shut(); else if (name === "tr" || name === "table") end(); continue; }
      if (name === "tr") { end(); row = []; }
      else if ((name === "td" || name === "th") && row) {
        // MT5 writes a hidden cell into every trade row. Counting it would move the money columns.
        shut(); cell = ""; hidden = /\bclass\s*=\s*["']?[^"'>]*\bhidden\b|(^|\s)hidden(\s|=|$)|display\s*:\s*none/i.test(m[3]);
        const c = /\bcolspan\s*=\s*["']?(\d+)/i.exec(m[3]); span = c ? Math.max(1, Math.min(40, +c[1])) : 1;
      }
    }
    end(); return rows;
  }
  function fromCsv(text) {
    const lines = text.split(/\r\n|\r|\n/).filter((l) => l.trim()).slice(0, 60); if (!lines.length) fail("This file is empty.");
    let sep = ",", top = -1;
    for (const s of ",;\t|") { const n = lines.map((l) => l.split(s).length - 1).sort((a, b) => a - b), v = n[n.length >> 1] + .01 * n[n.length - 1]; if (v > top) { top = v; sep = s; } }
    const rows = []; let row = [], cell = "", quoted = false;
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (quoted) { if (ch !== "\"") cell += ch; else if (text[i + 1] === "\"") { cell += ch; i++; } else quoted = false; }
      else if (ch === "\"" && !cell) quoted = true;
      else if (ch === sep) { row.push(cell); cell = ""; }
      else if (ch === "\n" || ch === "\r") { if (ch === "\r" && text[i + 1] === "\n") i++; row.push(cell); rows.push(row); row = []; cell = ""; }
      else cell += ch;
    }
    if (cell || row.length) { row.push(cell); rows.push(row); }
    return rows;
  }
  async function unzip(b, want) {
    const v = new DataView(b.buffer, b.byteOffset, b.byteLength); let e = b.length - 22; while (e >= 0 && v.getUint32(e, true) !== 0x06054b50) e--;
    if (e < 0) fail(UNREADABLE);
    const out = {}; let at = v.getUint32(e + 16, true);
    for (let n = v.getUint16(e + 10, true); n--;) {
      const how = v.getUint16(at + 10, true), size = v.getUint32(at + 20, true), len = v.getUint16(at + 28, true), name = new TextDecoder().decode(b.subarray(at + 46, at + 46 + len)), head = v.getUint32(at + 42, true);
      if (want(name)) {
        const s = head + 30 + v.getUint16(head + 26, true) + v.getUint16(head + 28, true), part = b.subarray(s, s + size);
        if (how && typeof DecompressionStream === "undefined") fail("This browser is too old to open an XLSX file. Save the report as HTML and try again.");
        out[name] = how ? await new Response(new Blob([part]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).text() : new TextDecoder().decode(part);
      }
      at += 46 + len + v.getUint16(at + 30, true) + v.getUint16(at + 32, true);
    }
    return out;
  }
  async function fromXlsx(b) {
    const f = await unzip(b, (n) => /^xl\/(worksheets\/sheet\d+\.xml|sharedStrings\.xml)$/.test(n));
    const sheet = Object.keys(f).filter((n) => /sheet\d/.test(n)).sort((a, c) => +a.match(/\d+/) - +c.match(/\d+/))[0]; if (!sheet) fail(UNREADABLE);
    const words = (x) => plain([...x.replace(/<rPh\b[\s\S]*?<\/rPh>/g, "").matchAll(/<t\b[^>]*?(?:\/>|>([\s\S]*?)<\/t>)/g)].map((m) => m[1] || "").join(""));
    const shared = [...(f["xl/sharedStrings.xml"] || "").matchAll(/<si\b[^>]*?(?:\/>|>([\s\S]*?)<\/si>)/g)].map((m) => words(m[1] || "")), rows = [];
    for (const r of f[sheet].matchAll(/<row\b[^>]*?(?:\/>|>([\s\S]*?)<\/row>)/g)) {
      const row = [];
      for (const c of (r[1] || "").matchAll(/<c\b([^>]*?)(?:\/>|>([\s\S]*?)<\/c>)/g)) {
        const ref = /\br="([A-Z]+)/.exec(c[1]), kind = /\bt="(\w+)"/.exec(c[1]), val = /<v\b[^>]*>([\s\S]*?)<\/v>/.exec(c[2] || ""); let col = row.length;
        if (ref) { col = 0; for (const ch of ref[1]) col = col * 26 + ch.charCodeAt(0) - 64; col--; }
        while (row.length < col) row.push("");
        row.push(kind && kind[1] === "s" ? shared[val ? +val[1] : 0] || "" : kind && kind[1] === "inlineStr" ? words(c[2] || "") : val ? plain(val[1]) : "");
      }
      rows.push(row);
    }
    return rows;
  }
  async function toRows(b) {
    if (b[0] === 80 && b[1] === 75) return fromXlsx(b);
    const text = decode(b), head = text.slice(0, 4000).toLowerCase();
    return /<html|<table|<!doctype/.test(head) ? fromHtml(text) : fromCsv(text.replace(/^\uFEFF/, ""));
  }

  /* ---- Cells ---- */
  const norm = (c) => String(c).replace(/[\s\u00a0]+/g, " ").trim().replace(/^:+|:+$/g, "").toLowerCase();
  const find = (head, names) => {
    for (const n of names) { const i = head.lastIndexOf(n); if (i >= 0) return i; }     // MT reports repeat "Time": the last one is the close
    if (names === PROFIT) for (const n of ["profit", "p&l", "pnl", "p/l"]) { const i = head.findIndex((h) => h.includes(n) && !h.includes("take") && !h.includes("factor")); if (i >= 0) return i; }
    return -1;
  };
  const number = (c, comma) => {
    let s = String(c).replace(/[\s\u00a0'’$€£]/g, "").replace(/−/g, "-"); if (/^\(.*\)$/.test(s)) s = "-" + s.slice(1, -1);
    s = comma ? s.replace(/\./g, "").replace(/,/g, ".") : s.replace(/,/g, "");
    return /^[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?$/i.test(s) ? parseFloat(s) : null;
  };
  const date = (y, m, d) => { const t = Date.UTC(y, m - 1, d), q = new Date(t); return q.getUTCMonth() === m - 1 && q.getUTCDate() === d ? t / 864e5 : null; };
  const day = (c, dayFirst) => {
    const s = String(c).trim().replace("T", " "); let m = /^(\d{4})[./-](\d{1,2})[./-](\d{1,2})/.exec(s);
    if (m) return date(+m[1], +m[2], +m[3]);
    if ((m = /^(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})/.exec(s))) { const y = +m[3] + (+m[3] < 100 ? 2000 : 0); return dayFirst ? date(y, +m[2], +m[1]) : date(y, +m[1], +m[2]); }
    if ((m = /^([a-z]{3})[a-z]* (\d{1,2}), (\d{4})/i.exec(s)) && MONTHS.includes(m[1].toLowerCase())) return date(+m[3], MONTHS.indexOf(m[1].toLowerCase()) + 1, +m[2]);
    if ((m = /^(\d{1,2}) ([a-z]{3}) (\d{4})/i.exec(s)) && MONTHS.includes(m[2].toLowerCase())) return date(+m[3], MONTHS.indexOf(m[2].toLowerCase()) + 1, +m[1]);
    if (/^[345]\d{4}(\.\d+)?$/.test(s)) return Math.floor(+s) - 25569;                       // a date cell of a spreadsheet
    return null;
  };

  /* ---- Rows to trades ---- */
  /* MT5 writes its report in the platform's language, but the Positions table always has the same shape. */
  function positions(h) {
    const sl = h.indexOf("s / l"), tp = h.indexOf("t / p"); if (sl < 0 || tp < 0 || find(h, PROFIT) >= 0) return h;
    const after = h.map((c, i) => i).filter((i) => i > tp && h[i]); if (tp !== sl + 1 || sl < 3 || after.length !== 5) return h;
    const out = h.slice(); out[sl - 3] = "type"; if (sl === 6) out[0] = "time";
    after.forEach((i, k) => { out[i] = ["time", "price", "commission", "swap", "profit"][k]; }); return out;
  }
  function tables(rows) {
    const all = []; let now = null;
    for (const raw of rows) {
      const h = positions(raw.map(norm)), full = h.filter(Boolean);
      if (find(h, PROFIT) >= 0 && !full.some((c) => /^[-(]?\d[\d\s.,]*\)?$/.test(c))) { if (now) all.push(now); now = { head: h, body: [] }; }
      else if (now) { if (full.length <= 1 && now.head.length > 2) { if (now.body.length) { all.push(now); now = null; } } else now.body.push(raw); }
    }
    if (now) all.push(now); return all;
  }
  function table(t) {
    const h = t.head, pc = find(h, PROFIT), dc = find(h, CLOSE), tc = find(h, TYPE), cell = (r, i) => i >= 0 && i < r.length ? String(r[i]).trim() : "";
    const cost = h[pc].startsWith("net") ? [] : h.map((c, i) => i).filter((i) => COSTS.includes(h[i]));
    const tail = (re) => t.body.filter((r) => re.test(cell(r, pc))).length, comma = tail(/,\d{1,2}$/) > tail(/\.\d{1,2}$/);
    const dayFirst = t.body.some((r) => { const m = /^(\d{1,2})[./-]\d{1,2}[./-]\d{2,4}/.exec(cell(r, dc)); return m && +m[1] > 12; });
    // A cost column with only positive numbers lists what was paid.
    const sign = {}; for (const i of cost) { const v = t.body.map((r) => number(cell(r, i), comma) || 0); sign[i] = h[i] !== "swap" && v.some((x) => x > 0) && !v.some((x) => x < 0) ? -1 : 1; }
    const way = h.includes("direction") && h.includes("deal") ? h.indexOf("direction") : -1, out = []; let opening = 0;
    for (const r of t.body) {
      const x = number(cell(r, pc), comma); if (x === null || (tc >= 0 && OTHER.has(norm(cell(r, tc))))) continue;
      let c = cost.reduce((a, i) => a + sign[i] * (number(cell(r, i), comma) || 0), 0);
      if (way >= 0 && norm(cell(r, way)) === "in") { opening += c; continue; }               // paid at the opening: it belongs to the close
      c += opening; opening = 0; out.push({ day: dc >= 0 ? day(cell(r, dc), dayFirst) : null, x: x + c, cost: c });
    }
    return { trades: out, dated: dc >= 0, deals: h.includes("deal") };
  }
  function total(rows, trades) {
    for (const raw of rows) {
      const c = raw.map(String).filter((s) => s.trim());
      for (let i = 0; i + 1 < c.length; i++) {
        if (!["total net profit", "beneficio neto"].includes(norm(c[i]))) continue;
        const said = number(c[i + 1], false); if (said === null) return;
        const sum = (f) => trades.reduce((a, t) => a + f(t), 0);
        if (Math.abs(sum((t) => t.x) - said) > 1 + sum((t) => Math.abs(t.cost)) + .005 * sum((t) => Math.abs(t.x))) fail("This report states a total that does not match its trades, so no day is given here. Try the XLSX version of the report.");
        return;
      }
    }
  }
  /* Closed trades in the order of their closing day: [{day, x, cost}], day counted from 1970, x after commission and swap. */
  async function read(buffer) {
    const b = new Uint8Array(buffer); if (b.length > 25e6) fail("This file is larger than 25 MB. Save a shorter period.");
    let rows; try { rows = await toRows(b); } catch (e) { if (e.plain) throw e; fail(UNREADABLE); }
    const all = tables(rows).map(table); if (!all.length) fail("There is no profit column in this file. It needs one row per trade, with a column called Profit.");
    // An MT5 report holds the same trades twice (Positions and Deals): use Positions.
    const t = all.filter((q) => q.trades.length).sort((p, q) => p.deals - q.deals || q.trades.length - p.trades.length)[0]; if (!t) fail("There are no closed trades in this file.");
    const dated = t.trades.filter((q) => q.day !== null);
    if (!t.dated || dated.length < Math.max(2, .5 * t.trades.length)) fail("This file has no dates that can be read, and this page needs the day each trade was closed.");
    total(rows, dated);
    return dated.map((q, i) => [q, i]).sort((p, q) => p[0].day - q[0].day || p[1] - q[1]).map((q) => q[0]);
  }
  window.HISTORY = { read: read };
})();
