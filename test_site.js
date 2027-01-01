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
const ten = w.CANDOR_ATTEMPT(S.story), nine = w.CANDOR_ATTEMPT(S.story - 1), avg = S.days.reduce((a, b) => a + b, 0) / S.days.length, n = (k) => S.scene.split(k).length - 1;
for (const t of ["Over after " + (ten.pts.length - 1) + " trading days", "still " + usd(ten.up) + " up", "Up " + usd(nine.up), S.trades + " trades over " + S.days.length + " trading days",
  "the same " + usd(avg), n("P") + " of " + S.scene.length + " starts pass. " + n("T") + " hit the floor." + (n("O") ? " " + n("O") + " run out of time" : ""), "Buy an evaluation on day " + S.story, "A " + usd(S.rules.size) + " account. The goal is " + usd(S.rules.target) + " in " + S.rules.days + " trading days", usd(S.rules.room) + " below it", 'id="start" type="range" min="1" max="' + S.scene.length + '" value="' + S.story, "still passes " + S.edge[2].p + " times in 100", 'id="edge-n">' + S.edge[0].p + "%"])
  if (!html.includes(t)) { bad++; console.log("the page no longer says:", t); }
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
console.log(bad ? bad + " things differ" : "all " + S.scene.length + " purchase days, the text on the page and the calculators are right");
process.exit(bad ? 1 : 0);
