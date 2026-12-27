/* node test_site.js : the page's own arithmetic must give the engine's answers. */
const fs = require("fs"), path = require("path"), vm = require("vm");
const dir = path.join(__dirname, "site");
const stub = () => ({ style: {}, dataset: {}, addEventListener() {}, setAttribute() {}, appendChild() {} });
const w = { matchMedia: () => ({ matches: true }), addEventListener() {} };
const ctx = { window: w, document: { getElementById: () => null, querySelectorAll: () => [] }, performance: { now: () => 0 }, console };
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
console.log(bad ? bad + " days differ" : "all " + S.scene.length + " purchase days agree with the engine");
process.exit(bad ? 1 : 0);
