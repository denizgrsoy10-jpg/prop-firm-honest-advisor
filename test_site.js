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
console.log(bad ? bad + " things differ" : "all " + S.scene.length + " purchase days, the text on the page and the calculators are right");
process.exit(bad ? 1 : 0);
