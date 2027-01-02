/* node test_site.js : the page's own arithmetic must give the engine's answers. */
const fs = require("fs"), path = require("path"), vm = require("vm");
const dir = path.join(__dirname, "site");
const stub = () => ({ style: {}, dataset: {}, addEventListener() {}, setAttribute() {}, appendChild() {} });
const w = { matchMedia: () => ({ matches: true }), addEventListener() {} };
const ctx = { window: w, document: { getElementById: () => null, querySelector: () => null, querySelectorAll: () => [] }, performance: { now: () => 0 }, console };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(dir, "sample.js"), "utf8"), ctx);
vm.runInContext(fs.readFileSync(path.join(dir, "home.js"), "utf8"), ctx);
const S = w.SAMPLE; let bad = 0, out = [];
for (let d = 1; d <= S.scene.length; d++) {
  const a = w.CANDOR_ATTEMPT(d);
  out.push(d + a.end + (a.pts.length - 1) + ":" + a.up);
  if (a.end !== S.scene[d - 1]) { bad++; console.log("day", d, "page", a.end, "engine", S.scene[d - 1]); }
}
if (process.argv[2]) console.log(out.join("  "));
// The sentences that are typed into the page must say what the numbers say.
const html = fs.readFileSync(path.join(dir, "index.html"), "utf8"), usd = (x) => "$" + Math.round(Math.abs(x)).toLocaleString("en-US");
const ten = w.CANDOR_ATTEMPT(S.story), nine = w.CANDOR_ATTEMPT(S.story - 1), n = (k) => S.scene.split(k).length - 1;
const up = S.days.reduce((a, b) => a + b, 0), size = (a) => a.pts.length - 1;
for (const t of [usd(up) + " up after " + S.trades + " trades over " + S.days.length + " trading days", "Started on day " + (S.story - 1) + "</p><h2>Passed</h2><p>in " + size(nine) + " trading days", "Started on day " + S.story + "</p><h2>Over</h2><p>in " + size(ten) + " trading days, while " + usd(ten.up) + " up",
  "<dd>" + usd(S.rules.target) + "</dd>", "<dd>" + usd(S.rules.room) + "</dd>", "<dd>" + S.rules.days + "</dd>", ctx.window.CANDOR.sentence(S.story, ten),
  n("P") + " of " + S.scene.length + " starts pass. " + n("T") + " hit the floor." + (n("O") ? " " + n("O") + " run out of time" : ""), 'id="start" type="range" min="1" max="' + S.scene.length + '" value="' + S.story, "still passes " + S.edge[2].p + " times in 100"])
  if (!html.includes(t)) { bad++; console.log("the page no longer says:", t); }
// The nine signs, and the sign that is open when the page loads, are typed into the page too.
const signs = [...html.matchAll(/class="limit"[^>]*><span>([^<]+)<\/span><b>(\d+)<\/b>/g)].map((m) => m[1] + " " + m[2]), kinds = S.rows.map((r) => r.name.split(",")[0] + " " + r.p);
if (signs.join() !== kinds.join()) { bad++; console.log("the nine signs say", signs.join(", "), "and the engine", kinds.join(", ")); }
for (const t of [S.rows[0].name, S.rows[0].p + " of 100 pass.", "somewhere between " + S.rows[0].range.replace("%", "").replace("–", " and ")]) if (!html.includes(t)) { bad++; console.log("the open sign no longer says:", t); }
for (const r of S.rows) for (const o of [r.o, r.fade[0].o, r.fade[1].o]) if (ctx.window.CANDOR.shares(o).reduce((a, q) => a + q.n, 0) !== 100) { bad++; console.log("a hundred tries do not add up for", r.name); }
if (S.rows.some((r) => !(r.p >= r.fade[0].p && r.fade[0].p >= r.fade[1].p)) || S.edge.some((e, i) => i && e.p !== S.rows[0].fade[i - 1].p)) { bad++; console.log("taking the edge away must not help, and the best rule set must match the report"); }
if (nine.end !== "P" || ten.end !== "T" || ten.up <= 0) { bad++; console.log("the story no longer holds: the chosen day must end at the floor in profit, the day before must pass"); }
// The free calculators, against answers worked out by hand.
vm.runInContext(fs.readFileSync(path.join(dir, "tools.js"), "utf8"), ctx);
const T = w.TOOLS, say = (name, got, want) => { if (JSON.stringify(got) !== JSON.stringify(want)) { bad++; console.log(name, got, "should be", want); } };
let r = T.room(100000, 3000, 102400, 101100, 400, "trail"); say("following floor", [r.floor, r.left, r.fits], [99400, 1700, 4]);
r = T.room(100000, 3000, 104500, 104000, 1000, "lock"); say("floor that stops", [r.floor, r.left, r.fits], [100000, 4000, 3]);
r = T.room(100000, 10000, 0, 96000, 500, "fixed"); say("fixed floor", [r.floor, r.left, r.fits], [90000, 6000, 11]);
r = T.room(100000, 3000, 0, 98000, 400, "trail"); say("start counts as the best close", [r.floor, r.left], [97000, 1000]);
r = T.room(100000, 3000, 103000, 99900, 400, "trail"); say("already under", [r.left, r.fits], [-100, 0]);
let c = T.payout(2400, 4000, .5); say("best day too big", [c.ok, c.more], [false, 800]);
c = T.payout(2000, 4000, .5); say("exactly at the limit", c.ok, true);
c = T.payout(5000, 3000, .4); say("losing days took some back", [c.ok, c.more], [false, 9500]);
c = T.payout(100, 0, .5); say("no profit", c.ok, false);
// The expiry date: an account that only loses, the closed form of a random walk, and what moves the day.
vm.runInContext(fs.readFileSync(path.join(dir, "expiry.js"), "utf8"), ctx);
const E = w.EXPIRY, acc = { money: 2000, week: 15, wins: .46, win: 42, loss: 45, seen: 0, shrink: false }, run = (x) => E.replay(Object.assign({}, acc, x));
say("only losses: 40 trades empty it", Math.round(run({ wins: 0 }).half / 7 * 15), 40);
const phi = (x) => { const t = 1 / (1 + .3275911 * Math.abs(x) / Math.SQRT2), y = 1 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - .284496736) * t + .254829592) * t * Math.exp(-x * x / 2); return x < 0 ? (1 - y) / 2 : (1 + y) / 2; };
for (const [p, win, loss, money] of [[.46, 42, 45, 2000], [.5, 40, 40, 2000], [.52, 40, 40, 1000], [.4, 60, 45, 3000], [.9, 10, 95, 3000]]) {
  const q = run({ wins: p, win: win, loss: loss, money: money }), mu = p * win - (1 - p) * loss, sd = Math.sqrt(p * (1 - p)) * (win + loss), b = .9 * money;
  for (const m of [12, 36, 60]) { const t = m * 260 / 60 * 15, want = phi((-b - mu * t) / (sd * Math.sqrt(t))) + Math.exp(-2 * mu * b / (sd * sd)) * phi((-b + mu * t) / (sd * Math.sqrt(t)));
    if (Math.abs(1 - q.curve[m] - want) > .035) { bad++; console.log("expiry", p, win, loss, "after", m, "months:", 1 - q.curve[m], "the formula says", want); } }
}
const base = run({}).half;
if (!(run({ win: 21, loss: 22.5 }).half > base * 1.6 && run({ wins: .48 }).half > base && run({ money: 4000 }).half > base && run({ shrink: true }).half > base)) { bad++; console.log("the expiry date moves the wrong way"); }
if (run({ wins: .6, seen: 900 }).half !== Infinity) { bad++; console.log("a clear edge should get no date"); }
if (E.dots("EXP 07 JUN 2027").at.some(([x, y]) => x < 0 || y < 0 || y > 6)) { bad++; console.log("the printed code leaves its line"); }
// The summit: the day and the cost worked out by hand, and a coin that agrees with the reflection principle.
vm.runInContext(fs.readFileSync(path.join(dir, "history.js"), "utf8"), Object.assign(ctx, { TextDecoder, DecompressionStream, Response, Blob }));
vm.runInContext(fs.readFileSync(path.join(dir, "summit.js"), "utf8"), ctx);
const climb = [[1, 100], [1, 50], [2, -30], [5, 80], [6, -90], [6, 20], [9, -40]].map(([day, x]) => ({ day: day, x: x, cost: -1 })), top = w.SUMMIT.summit(climb);
say("the summit", [top.days[top.at], top.top, top.now, top.gave, top.later, top.span, top.left], [5, 200, 90, 110, 3, 4, -3]);
say("never above the start", w.SUMMIT.summit([{ day: 1, x: -5, cost: 0 }, { day: 2, x: 4, cost: 0 }]).at, -1);
say("still at the top", w.SUMMIT.summit([{ day: 1, x: -5, cost: 0 }, { day: 2, x: 9, cost: 0 }]).gave, 0);
const flips = Array.from({ length: 400 }, (q, i) => ({ day: i, x: i % 3 ? 10 : -10, cost: 0 }));
for (const gave of [100, 200, 350]) { const want = 100 * 2 * (1 - phi(gave / 10 / 20)), got = w.SUMMIT.coin(flips, gave, 8000); if (Math.abs(got - want) > 4) { bad++; console.log("the coin", got, "the formula", want); } }
// The reader: the shapes MT4, MT5 and spreadsheets write, against the days they hold.
const bytes = (t) => new TextEncoder().encode(t).buffer, mt5 = "<html><table><tr><td>Positions</td></tr><tr><th>Time</th><th>Position</th><th>Symbol</th><th>Type</th><th class=\"hidden\" colspan=\"8\"></th><th>Volume</th><th>Price</th><th>S / L</th><th>T / P</th><th>Time</th><th>Price</th><th>Commission</th><th>Swap</th><th colspan=\"2\">Profit</th></tr>" +
  [["2026.01.05 10:00:00", "2026.01.06 11:00:00", "-3.50", "0.00", "1 020.00"], ["2026.01.07 10:00:00", "2026.01.07 12:00:00", "-3.50", "-1.00", "-250.00"]].map((t) => "<tr><td>" + t[0] + "</td><td>1</td><td>EURUSD</td><td>buy</td><td class=\"hidden\" colspan=\"8\">c</td><td>1</td><td>1.1</td><td></td><td></td><td>" + t[1] + "</td><td>1.2</td><td>" + t[2] + "</td><td>" + t[3] + "</td><td colspan=\"2\">" + t[4] + "</td></tr>").join("") + "</table></html>";
const files = { "an MT5 report": [mt5, [["2026-01-06", 1016.5], ["2026-01-07", -254.5]]], "a CSV with decimal commas": ["Datum;Close Time;Profit\n;31.01.2026;1.234,50\n;02.02.2026;-34,50\n", [["2026-01-31", 1234.5], ["2026-02-02", -34.5]]], "deposits are not trades": ["Close Time,Type,Profit,Commission\n2026-01-02,balance,5000,0\n2026-01-03,buy,50,4\n2026-01-04,sell,-20,4\n", [["2026-01-03", 46], ["2026-01-04", -24]]] };
const reading = Promise.all(Object.entries(files).map(async ([name, [text, want]]) => say(name, (await w.HISTORY.read(bytes(text))).map((t) => [new Date(t.day * 864e5).toISOString().slice(0, 10), Math.round(t.x * 100) / 100]), want)).concat(["a,b\n1,2\n", "Profit\n5\n6\n"].map((t) => w.HISTORY.read(bytes(t)).then(() => { bad++; console.log("this file should be refused:", t); }, (e) => { if (!e.plain) { bad++; console.log(e); } }))));
// Your opposite: the sums must close, and the coin must agree with a plain simulation.
vm.runInContext(fs.readFileSync(path.join(dir, "opposite.js"), "utf8"), ctx);
const me = { n: 120, wins: .46, win: 42, loss: 45, cost: 3 }, tw = w.OPPOSITE.twin(me), cents = (x) => Math.round(x * 100) / 100;
say("you and your opposite", [cents(tw.you), cents(tw.other), cents(tw.you + tw.other), cents(tw.turn)], [-597.6, -122.4, -720, 2.49]);
say("at the turning cost the opposite breaks even", Math.abs(cents(w.OPPOSITE.twin(Object.assign({}, me, { cost: 2.49 })).other)), 0);
say("a cost above the average loss gives no coin", isNaN(w.OPPOSITE.twin(Object.assign({}, me, { cost: 50 })).worse), true);
let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
for (const o of [me, { n: 300, wins: .5, win: 50, loss: 52, cost: 2 }, { n: 40, wins: .6, win: 30, loss: 44, cost: 1 }, { n: 2000, wins: .49, win: 20, loss: 20, cost: 1 }]) {
  const t = w.OPPOSITE.twin(o), even = (o.loss - o.cost) / (o.win + o.loss), got = Math.round(o.n * o.wins), runs = 20000; let under = 0;
  for (let i = 0; i < runs; i++) { let k = 0; for (let j = 0; j < o.n; j++) k += rnd() < even; under += k < got ? 1 : k === got ? .5 : 0; }
  if (Math.abs(under / runs - t.worse) > .015) { bad++; console.log("coin tossers under", JSON.stringify(o), t.worse, "the simulation says", under / runs); }
}
// A promise followed to the end: month by month by hand, and every kind of answer.
vm.runInContext(fs.readFileSync(path.join(dir, "claim.js"), "utf8"), ctx);
const F = w.CLAIM.follow, pr = { rate: .2, per: "month", months: 24, start: 1000 }, fo = F(pr);
let m = 0, sum = 1000; while (sum < w.CLAIM.ALL) { sum *= 1.2; m++; }
say("20% a month", [Math.round(fo.year * 1000) / 10, Math.round(fo.today), Math.ceil(fo.all * 12 + 24), fo.kind], [791.6, 79497, m, "sold"]);
say("what kind of promise", [[.01, "month"], [.03, "month"], [.01, "day"], [.2, "year"], [.25, "year"]].map((x) => F(Object.assign({}, pr, { rate: x[0], per: x[1] })).kind), ["fair", "best", "sold", "fair", "best"]);
say("sold long ago", F(Object.assign({}, pr, { rate: .5, months: 200 })).kind, "owned");
// The page for home: in every language it must carry every amount, whatever was answered, and say nothing it was not told.
ctx.Intl = Intl; ctx.Date = Date; vm.runInContext(fs.readFileSync(path.join(dir, "tell.js"), "utf8"), ctx);
const Q = w.TELL, keys = JSON.stringify(Object.keys(Q.T.en).filter((k) => k !== "locale"));
for (const lang in Q.T) {
  const q = Q.T[lang], loc = q.locale || lang, amount = (x) => new Intl.NumberFormat(loc, { style: "currency", currency: "EUR", maximumFractionDigits: 0 }).format(x);
  if (JSON.stringify(Object.keys(q).filter((k) => k !== "locale")) !== keys || q.card.length !== 6 || q.ask.length !== 8) { bad++; console.log("the page for home misses a sentence in", lang); }
  for (const know of ["no", "some", "yes"]) for (const next of ["stop", "limit", "both"]) for (const left of [0, 2150, 9950, 14300]) for (const debt of [0, 3050]) for (const out of [0, 620]) {
    if (next === "limit" && !left) continue;
    const o = { lang: lang, cur: "EUR", name: "Anna", me: "Tom", put: 9950, out: out, left: left, months: 5, debt: debt, know: know, next: next, limit: 1450, why: ["1", "3"], date: new Date(2027, 5, 7, 12), now: new Date(2027, 0, 1, 12) }, text = Q.write(o).join("\n");
    const must = [amount(9950), "Anna", "Tom", new Intl.DateTimeFormat(loc, { month: "long", year: "numeric" }).format(new Date(2026, 7, 1))];
    if (left) must.push(amount(left)); if (out) must.push(amount(out)); if ((left || out) && left !== 9950 - out) must.push(amount(Math.abs(left - 9950 + out))); if (debt) must.push(amount(debt)); if (next === "limit") must.push(amount(1450)); if (left && next !== "stop") must.push("2027"); if (know !== "yes") must.push(q.why1);
    for (const x of must) if (!text.includes(x)) { bad++; console.log("the page for home in", lang, know, next, left, debt, "leaves out", x); }
    if (/[{}]|undefined|NaN/.test(text) || (know === "yes" && text.includes(q.why1)) || (!debt && text.includes(amount(3050))) || (!out && text.includes(amount(620))) || (next === "stop" && text.includes(amount(1450)))) { bad++; console.log("the page for home in", lang, "says something it was not told:", text); }
  }
}
// Every page linked from a page or the site map must be there.
const linked = fs.readdirSync(dir).filter((f) => /\.(html|xml)$/.test(f)).map((f) => fs.readFileSync(path.join(dir, f), "utf8")).join("\n").match(/(?:href="|candorrealitycheck\.com\/)[a-z0-9-]+\.(?:html|pdf|png|webp|css|js)/g);
for (const f of new Set(linked.map((x) => x.replace(/^.*["/]/, "")))) if (!fs.existsSync(path.join(dir, f))) { bad++; console.log("a link leads nowhere:", f); }
reading.then(() => {
  console.log(bad ? bad + " things differ" : "all " + S.scene.length + " purchase days, the text on the page and the calculators are right");
  process.exit(bad ? 1 : 0);
});
