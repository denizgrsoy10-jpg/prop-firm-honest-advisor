"""Candor studio: films and pictures in the look of the site, a night road with road signs.

    python studio/film.py studio/scripts/one-day-later.json out.mp4     a vertical film with sound, 1080 x 1920
    python studio/film.py studio/scripts/one-day-later.json out.png     its first sign as a picture, 1080 x 1350
    python studio/film.py studio/scripts/one-day-later.json out.png all a strip with every sign, to look at before filming

A script is a list of signs. Each sign: {"colour", "lines": [[text, size]], "stay": seconds}. Size is f (fills the
plate), m or s. The last sign is {"exit": address, "sub": one short line, "stay": seconds}.
Colours mean what they mean on a road: green shows the way, yellow is watch out, white is a rule or a fact,
red is wrong, blue is home, orange is temporary.
Needs: pip install playwright pillow numpy scipy, a Chromium for Playwright, and ffmpeg."""
import functools, html, http.server, json, os, subprocess, sys, tempfile, threading, wave

HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(HERE, "..", "site")
MOVE = .62                                                     # seconds of driving between two signs
ARROW = '<svg class="arrow" viewBox="0 0 176 190"><path d="M34 190 137 87 172 122V6H56L91 41 0 132z" fill="currentColor"/></svg>'


def sign(s):
    e = html.escape
    if "exit" in s:
        return (f'<div class="far"><div class="sign green x"><div class="row"><b class="big">Last exit<br>before<br>you pay</b>{ARROW}</div>'
                f'<p class="btn">{e(s["exit"])}</p><p class="sub">{e(s["sub"])}</p></div></div>')
    return (f'<div class="far"><div class="sign {s["colour"]}">' + "".join(f'<div class="l {c}"><span>{e(t)}</span></div>' for t, c in s["lines"]) + "</div></div>")


def page(script, h):
    js = open(os.path.join(SITE, "road.js"), encoding="utf-8").read()
    road = js[js.index("  const root ="):js.index("  /* ---- The drive ---- */")]
    mole = open(os.path.join(HERE, "mole.svg"), encoding="utf-8").read()
    return f'''<!doctype html><html class="live"><head><meta charset="utf-8"><link rel="stylesheet" href="/style.css"><style>
html,body{{margin:0;width:540px;height:{h}px;overflow:hidden;background:var(--night);color:var(--white)}}
canvas{{position:absolute;inset:0;width:540px;height:{h}px}}
.far{{position:absolute;left:0;top:0;width:540px;height:{h}px;transform-origin:270px var(--hy);will-change:transform}}
.sign{{position:absolute;left:30px;width:480px;bottom:calc({h}px - var(--hy) + 62px);padding:34px 32px 26px;--e:7px;text-align:center}}
.l{{white-space:nowrap;line-height:1.02;font-weight:800;letter-spacing:-.018em}}.l span{{display:inline-block}}
.l.m{{font-size:40px;font-weight:700;letter-spacing:-.005em;margin:2px 0 8px}}.l.s{{font-size:29px;font-weight:600;letter-spacing:0;margin:6px 0}}.l+.l.m{{margin-top:0}}
.x{{text-align:left;padding:34px 32px 30px}}.row{{display:flex;justify-content:space-between;align-items:center}}.big{{font-size:81px;line-height:.97;font-weight:800;letter-spacing:-.024em;white-space:nowrap}}
.arrow{{width:104px;flex:none;align-self:flex-end;margin:0 0 12px -60px}}
.x .btn{{display:block;margin:24px 0 0;text-align:center;font-size:27px;line-height:1;padding:20px 8px 15px;background:var(--yellow);color:var(--ink);border-radius:12px;font-weight:800;white-space:nowrap}}
.x .sub{{font-size:23.5px;font-weight:600;margin:16px 0 0;text-align:center;white-space:nowrap}}
.brand{{position:absolute;left:0;right:0;top:{54 if h > 800 else 34}px;display:flex;justify-content:center;align-items:center;gap:12px;font-size:25px;line-height:1;font-weight:800;z-index:1}}
.brand svg{{width:46px;height:48px}}.brand span{{display:block;font-weight:500;font-size:16.5px;margin-top:2px}}
</style></head><body><canvas id="c"></canvas>{"".join(sign(s) for s in script)}<div class="brand"><svg viewBox="0 0 209 219" style="--fur:var(--yellow);--iron:var(--yellow);--eye:var(--night);--flame:var(--white)"><path d="M190 86A89 89 0 1 0 158 176" fill="none" stroke="var(--yellow)" stroke-width="16" stroke-linecap="round"/><use href="#mole"/></svg><div>Candor<span>RealityCheck</span></div></div>{mole}<script>
(function(){{{road}
  const HOLD={json.dumps([s["stay"] for s in script])}, HY={628 if h > 800 else 482}, AT=24, GAP=78, MOVE={MOVE}; root.style.setProperty("--hy",HY+"px");
  const road=Road(document.getElementById("c"),NIGHT), L=[...document.querySelectorAll(".far")], pts=[]; let t=0, PL=[];
  HOLD.forEach((h,i)=>{{const z=30+i*GAP; pts.push([t,z-AT*(i?1.045:1.03)]); t+=h; pts.push([t,z-AT*(i===HOLD.length-1?.985:.965)]); t+=MOVE;}});
  const go=path(pts); window.LEN=t-MOVE; window.MOVES=pts.filter((p,i)=>i%2).slice(0,-1).map(p=>p[0]);
  window.fit=()=>{{document.querySelectorAll(".l.f").forEach(l=>{{const s=l.firstChild;s.style.fontSize="100px";s.style.fontSize=Math.min(128,41600/s.offsetWidth)+"px";l.style.margin="6px 0 2px"}});
    PL=L.map((l,i)=>{{const r=l.querySelector(".sign").getBoundingClientRect();return{{z:30+i*GAP,at:AT,hy:HY,x:[r.left+50,r.right-50],top:r.bottom-12,wide:11}}}});
    return [...document.querySelectorAll(".sign")].map((s,i)=>{{const r=s.getBoundingClientRect();return r.top<{100 if h > 800 else 78}||s.scrollWidth>s.clientWidth+1?i:-1}}).filter(i=>i>=0)}};
  window.draw=(t)=>{{const z=go(t); road(z,HY,{{legs:PL}}); L.forEach((l,i)=>{{const q=PL[i].z-z,on=q>2.4&&q<175; l.style.visibility=on?"visible":"hidden"; if(!on)return;
    l.style.zIndex=100-i; l.style.transform="scale("+(AT/q).toFixed(5)+")"; l.style.opacity=clamp((175-q)/55,0,1)*clamp((q-2.4)/5,0,1);}})}};
}})();
</script></body></html>'''


def sound(path, length, moves, rate=48000):
    """Road noise, a quiet pulse, a whoosh at every sign. All of it is made here, so there are no rights to clear."""
    import numpy as np
    from scipy.signal import butter, sosfilt
    rng = np.random.default_rng(7); m = np.zeros((2, int(length * rate))); n = m.shape[1]; t = np.arange(n) / rate
    bp = lambda x, a, b: sosfilt(butter(2, [a, b], "band", fs=rate, output="sos"), x)
    def put(x, at, gain=1, pan=0):
        i = int(at * rate); k = min(len(x), n - i)
        if k > 0 and i >= 0: m[0, i:i + k] += x[:k] * gain * np.sqrt(1 - pan); m[1, i:i + k] += x[:k] * gain * np.sqrt(1 + pan)
    def note(f, d, dec, harm=(1, .35, .15), att=.006):
        q = np.arange(int(d * rate)) / rate; return sum(a * np.sin(2 * np.pi * f * (k + 1) * q) for k, a in enumerate(harm)) * np.minimum(1, q / att) * np.exp(-q / dec)
    q = np.arange(int(.3 * rate)) / rate; kick = np.sin(2 * np.pi * (46 * q + 9 * (1 - np.exp(-q * 34)))) * np.exp(-q / .09)
    q = np.arange(int(.95 * rate)) / rate; x = rng.normal(size=len(q)); whoosh = bp(x, 250, 1400) * np.exp(-((q - .42) / .17) ** 2) + .5 * bp(x, 1400, 5000) * np.exp(-((q - .47) / .11) ** 2)
    for c in (0, 1): m[c] += .2 * sosfilt(butter(2, 240, "low", fs=rate, output="sos"), rng.normal(size=n)) + .012 * np.sin(2 * np.pi * 55 * t + c * .4)
    beat, bass, chords = 60 / 112, [55, 55, 43.65, 49], [(220, 261.63, 329.63), (220, 261.63, 329.63), (174.61, 220, 261.63), (196, 246.94, 293.66)]
    at, k = 0., 0
    while at < length - .9:
        bar = (k // 8) % 4
        if k % 4 == 0: put(kick, at, .42)
        put(note(bass[bar] * 2, .28, .11, (1, .5, .25, .1)), at, .17)
        if k % 2: put(bp(rng.normal(size=int(.05 * rate)), 7000, 14000) * np.exp(-np.arange(int(.05 * rate)) / rate / .012), at, .1, .25)
        if k % 8 in (0, 3, 6): put(note(chords[bar][(k // 3) % 3] * 2, .5, .16, (1, .2, .05)), at, .06, -.3 if k % 2 else .3)
        k += 1; at += beat / 2
    for i, a in enumerate(moves): put(whoosh, a - .1, .62, -.25 if i % 2 else .25); put(note(110, .5, .14, (1, .4, .2)), a + MOVE, .22)
    if moves:
        for f in (220, 277.18, 329.63, 440): put(note(f, 2.6, .9, (1, .25, .08), .02), moves[-1] + MOVE, .085)   # the chord turns major at the last sign
    m *= np.minimum(1, t / .12) * np.clip(length - t, 0, 1); m = np.tanh(m * 1.25); m /= np.abs(m).max() / .84
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(rate); w.writeframes((m.T * 32767).astype("<i2").tobytes())


def main(script, out, every=False):
    from playwright.sync_api import sync_playwright
    script = json.load(open(script, encoding="utf-8")); film = out.endswith(".mp4"); h = 960 if film or every else 675; body = page(script, h).encode()
    class Serve(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path != "/film": return super().do_GET()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Serve, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 540, "height": h}, device_scale_factor=2)
        pg.goto(f"http://127.0.0.1:{srv.server_port}/film"); pg.evaluate("document.fonts.load('800 40px Overpass')"); pg.wait_for_timeout(400)
        bad = [i + 1 for i in pg.evaluate("fit()") if film or every or not i]
        if bad: sys.exit(f"These signs do not fit, use fewer lines or shorter words: {bad}")
        length, moves = pg.evaluate("LEN"), pg.evaluate("MOVES"); draw = lambda t: pg.evaluate("t=>draw(t)", t)
        if every:
            from PIL import Image
            import io
            shots = []
            for t in [m - .3 for m in moves] + [length - .1]: draw(t); shots.append(Image.open(io.BytesIO(pg.screenshot())).convert("RGB").resize((270, 480)))
            strip = Image.new("RGB", (275 * len(shots), 480), "#888"); [strip.paste(s, (275 * i, 0)) for i, s in enumerate(shots)]; strip.save(out)
        elif not film: draw(min(1.5, script[0]["stay"] / 2)); pg.screenshot(path=out)
        else:
            tmp = tempfile.mkdtemp(); raw, wav = os.path.join(tmp, "raw.mp4"), os.path.join(tmp, "s.wav")
            ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", "30", "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", raw], stdin=subprocess.PIPE)
            for k in range(round(length * 30)): draw(k / 30); ff.stdin.write(pg.screenshot(type="jpeg", quality=92))
            ff.stdin.close()
            if ff.wait(): sys.exit("ffmpeg stopped")
            sound(wav, length, moves)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-15:TP=-1.5:LRA=9", "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out], check=True)
        b.close()
    srv.shutdown(); print(out, os.path.getsize(out), "bytes", f"{length:.1f} s" if film else "")


if __name__ == "__main__": main(sys.argv[1], sys.argv[2], len(sys.argv) > 3)
