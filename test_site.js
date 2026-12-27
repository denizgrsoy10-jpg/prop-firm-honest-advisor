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
const ten = w.CANDOR_ATTEMPT(10), nine = w.CANDOR_ATTEMPT(9), avg = S.days.reduce((a, b) => a + b, 0) / S.days.length, n = (k) => S.scene.split(k).length - 1;
for (const t of ["Over after " + (ten.pts.length - 1) + " trading days", "still " + usd(ten.up) + " up", "Up " + usd(nine.up), S.trades + " trades over " + S.days.length + " trading days",
  "the same " + usd(avg), n("P") + " of " + S.scene.length + " starts pass. " + n("T") + " hit the floor. " + n("O") + " run out of time", "still passes " + S.edge[2].p + " times in 100", 'id="edge-n">' + S.edge[0].p + "%"])
  if (!html.includes(t)) { bad++; console.log("the page no longer says:", t); }
if (nine.end !== "P" || nine.pts.length !== 11 || ten.end !== "T") { bad++; console.log("the story of day 10 and day 9 has changed"); }
console.log(bad ? bad + " things differ" : "all " + S.scene.length + " purchase days and the text on the page agree with the engine");
process.exit(bad ? 1 : 0);
