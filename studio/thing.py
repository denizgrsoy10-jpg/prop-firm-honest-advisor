"""Candor studio: a film about one thing, drawn by the site's own code and with the site's own example.

    python studio/thing.py card out.mp4         the playing card of /opposite, turned over
    python studio/thing.py carton out.mp4       the milk carton of /expiry, with its date being printed
    python studio/thing.py card out.png all     a strip of moments, to look at before filming

Needs the same things as film.py."""
import functools, http.server, io, json, os, re, subprocess, sys, tempfile, threading
from film import HERE, SITE, sound

read = lambda n: open(os.path.join(SITE, n), encoding="utf-8").read()
cut = lambda s, a, b: s[s.index(a):s.index(b, s.index(a))]


def values(page):
    """The example the page opens with, so that a film never shows other numbers than the site."""
    return {i: float(v) for i, v in re.findall(r'<input id="([a-z-]+)"[^>]*value="([\d.]+)"', read(page))}


def card():
    v, js = values("opposite.html"), read("opposite.js")
    return 15.6, [3.3, 7.2, 10.6], f'''{cut(js, "  function below", "  window.OPPOSITE =")}
  const signed=S.signed, cash=S.cash; {cut(js, "  function face(", "  function card(")}
  const o={{n:{v["n"]},wins:{v["wins"] / 100},win:{v["win"]},loss:{v["loss"]},cost:{v["cost"]}}}, v=twin(o); window.Q=v;
  const WORDS=[[0,2.8,"This trader","lost "+cash(v.you)+"."],[3.0,5.9,"Would the exact","opposite have won?"],[6.3,8.7,"The opposite","lost "+cash(v.other)+" too."],[8.9,11.2,"The costs","hit them both."],[11.4,99,"Who is","your opposite?"]], END=11.3, FROM=-1;
  function scene(t){{
    // close on one half, back for the turn, close on the other half, back again
    const near=1-ease(t,2.9,4.1)+ease(t,5.3,6.3)-ease(t,8.6,9.6), end=ease(t,END-.1,END+.9), turn=Math.PI*ease(t,4.3,5.3), k=mix(.9,1.42,near), deal=1-ease(t,-.2,.5), mid=mix(985,1236,near)-15*end;
    g.save(); g.beginPath(); g.rect(0,0,1080,1430); g.clip(); face(g,540,mid+900*deal,k,turn-.05*(1-near*.6)+.012*Math.sin(t*1.7),signed(v.you),signed(v.other)); g.restore(); g.fillStyle=S.ink("white"); g.fillRect(0,1423,1080,7);
    const c=ease(t,8.95,9.3)*(1-end); if(c>0){{ g.globalAlpha=c; plate("Costs "+signed(-v.costs),mix(960,800,c),mid-70); plate("Costs "+signed(-v.costs),mix(120,280,c),mid+90); g.globalAlpha=1; }}
  }}'''


def carton():
    v, js = values("expiry.html"), read("expiry.js")
    own = js[js.index('  "use strict";') + 15:js.index("  /* How many of a hundred replays")]
    own = own.replace("  if (!form) return;\n", "").replace('fill(v.kind === "date" ? ink("yellow") : ink("sky"), [[0, 0], [1000, 0], [1000, h], [0, h]]);', "")
    own = re.sub(r'\n    fill\("rgba\(17,24,44,\.16\)".*', "", own, count=1).replace("const print = (text, x, y, pitch, room) => {", "const print = (text, x, y, pitch, room) => { if (window.BLANK) return;")
    assert "window.BLANK" in own and '"sky"' not in own
    return 15.8, [2.2, 6.3, 10.9], f'''const MADE=(function(){{{own} return {{carton,read,short,day}};}})();
  const o={{money:{v["money"]},week:{v["week"]},wins:{v["wins"] / 100},win:{v["win"]},loss:{v["loss"]},seen:{v["seen"]},shrink:false,prop:false,room:0}}, v=MADE.read(o); window.Q={{kind:v.kind,half:v.r.half,date:MADE.short(MADE.day(v.r.half)),gone:v.r.gone,runs:v.r.runs}};
  const blank=document.createElement("canvas"), coded=document.createElement("canvas"); window.BLANK=true; MADE.carton(blank,1000,1300,2,o,v,false); window.BLANK=false; MADE.carton(coded,1000,1300,2,o,v,false);
  const WORDS=[[0,2.5,"Milk has an","expiry date."],[2.8,6.5,"So does this","trading account."],[6.8,9.4,"By then, half of 5,000","replays are out of money."],[9.6,11.3,"Worked out from","six numbers."],[11.6,99,"When does","yours run out?"]], END=11.5, FROM=2.8, GROUND=1430;
  function scene(t){{
    const near=ease(t,2.6,3.5)-ease(t,6.6,7.6), end=ease(t,END-.1,END+.9), z=mix(.97,1.47,near)*mix(1,.93,end), fx=mix(505,500,near), fy=mix(470,150,near), sy=mix(1000,1010,near)+10*end, done=clamp((t-3.5)/2.1,0,1);
    g.save(); g.beginPath(); g.rect(0,0,1080,GROUND); g.clip(); g.translate(540,sy); g.scale(z,z); g.translate(-fx,-fy); g.drawImage(blank,0,0,1000,1300);
    const x0=160, x1=850, x=mix(x0,x1,done); if(done>0){{ g.save(); g.beginPath(); g.rect(x0-20,62,x-x0+20,150); g.clip(); g.drawImage(coded,0,0,1000,1300); g.restore(); }}
    if(t>2.9&&t<6.2){{ const a=ease(t,2.9,3.3)*(1-ease(t,5.8,6.2)); g.globalAlpha=a; g.fillStyle=S.ink("ink"); g.beginPath(); g.roundRect(x-34,-44,68,96,10); g.fill(); g.fillStyle=S.ink("yellow"); g.fillRect(x-20,-26,40,12); g.fillStyle=S.ink("leg"); g.fillRect(x-7,52,14,12); g.globalAlpha=1; }}
    g.restore(); g.fillStyle=S.ink("night"); g.fillRect(0,GROUND,1080,H-GROUND); g.fillStyle=S.ink("white"); g.fillRect(0,GROUND-7,1080,7);
  }}'''


SCENES = {"card": (card, "candorrealitycheck.com/opposite", "Free. Five numbers, nothing is sent.", 5), "carton": (carton, "candorrealitycheck.com/expiry", "Free. Nothing is uploaded.", 6)}


def page(name):
    make, url, sub, _ = SCENES[name]; length, moves, js = make(); mole = open(os.path.join(HERE, "mole.svg"), encoding="utf-8").read()
    return length, moves, f'''<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="/style.css"><style>
html,body{{margin:0;width:540px;height:960px;overflow:hidden;background:var(--night);color:var(--white)}}canvas{{position:absolute;inset:0;width:540px;height:960px}}
.brand{{position:absolute;left:0;right:0;top:54px;display:flex;justify-content:center;align-items:center;gap:12px;font-size:25px;line-height:1;font-weight:800}}
.brand svg{{width:46px;height:48px}}.brand span{{display:block;font-weight:500;font-size:16.5px;margin-top:2px}}
</style></head><body>{mole}<canvas id="c" width="1080" height="1920"></canvas><div class="brand"><svg viewBox="0 0 209 219" style="--fur:var(--yellow);--iron:var(--yellow);--eye:var(--night);--flame:var(--white)"><path d="M190 86A89 89 0 1 0 158 176" fill="none" stroke="var(--yellow)" stroke-width="16" stroke-linecap="round"/><use href="#mole"/></svg><div>Candor<span>RealityCheck</span></div></div><script src="/share.js"></script><script>
window.start=function(){{
  const H=1920, S=window.SHARE, g=document.getElementById("c").getContext("2d"), clamp=(x,a,b)=>Math.min(b,Math.max(a,x)), ease=(t,a,b)=>{{const u=clamp((t-a)/(b-a),0,1); return u*u*(3-2*u)}}, mix=(a,b,u)=>a+(b-a)*u, font=(w,s)=>g.font=w+" "+s+"px "+S.face;
  const plate=(text,x,y)=>{{font(800,58); const w=g.measureText(text).width+64; g.fillStyle=S.ink("red"); g.beginPath(); g.roundRect(x-w/2,y-46,w,92,14); g.fill(); g.fillStyle=S.ink("white"); g.textAlign="center"; g.fillText(text,x,y+21); g.textAlign="left"}};
  {js}
  function words(a,b,alpha){{ if(alpha<=0)return; g.globalAlpha=alpha; g.fillStyle=S.ink("white"); g.textAlign="center"; const s=S.fit(g,[a,b],930,118,"800 #px "+S.face); font(800,s); g.letterSpacing="-2px"; g.fillText(a,540,330); g.fillText(b,540,330+s*1.04); g.letterSpacing="0px"; g.textAlign="left"; g.globalAlpha=1; }}
  window.draw=(t)=>{{
    const sky=g.createLinearGradient(0,0,0,1430); sky.addColorStop(0,S.ink("night")); sky.addColorStop(.6,S.ink("dusk")); sky.addColorStop(1,S.ink("dawn")); g.fillStyle=sky; g.fillRect(0,0,1080,H); if({str(name == "card").lower()}){{g.fillStyle=S.ink("night"); g.fillRect(0,1430,1080,H-1430)}}
    scene(t); const end=ease(t,END-.1,END+.9);
    for(const c of WORDS)words(c[2],c[3],Math.min(c[0]?ease(t,c[0],c[0]+.25):1,1-ease(t,c[1]-.2,c[1])));
    g.textAlign="center"; g.globalAlpha=(1-end)*ease(t,FROM,FROM+.3); g.fillStyle=S.ink("white"); font(600,34); g.fillText("Invented example.",540,522); g.globalAlpha=1;
    const a=ease(t,END+.5,END+.9); if(a>0){{g.globalAlpha=a; g.fillStyle=S.ink("yellow"); g.beginPath(); g.roundRect(90,1478,900,104,20); g.fill(); g.fillStyle=S.ink("ink"); font(800,50); g.fillText("{url}",540,1549); g.fillStyle=S.ink("white"); font(600,34); g.fillText("{sub}",540,1642); g.globalAlpha=1;}}
    g.textAlign="left";
  }};
}};
</script></body></html>'''


def main(name, out, every=False):
    from playwright.sync_api import sync_playwright
    from PIL import Image
    length, moves, body = page(name); body = body.encode()
    class Serve(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path != "/film": return super().do_GET()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Serve, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 540, "height": 960}, device_scale_factor=2); pg.on("pageerror", lambda e: print("error:", e))
        pg.goto(f"http://127.0.0.1:{srv.server_port}/film"); pg.evaluate("Promise.all([500,600,700,800].map(w=>document.fonts.load(w+' 40px Overpass')))"); pg.evaluate("start()"); print(json.dumps(pg.evaluate("Q")))
        draw = lambda t: pg.evaluate("t=>draw(t)", t)
        if every:
            shots = []
            for k in range(10): draw(length * (k + .5) / 10); shots.append(Image.open(io.BytesIO(pg.screenshot())).convert("RGB").resize((405, 720)))
            m = Image.new("RGB", (410 * 5, 725 * 2), "#888"); [m.paste(s, (410 * (i % 5), 725 * (i // 5))) for i, s in enumerate(shots)]; m.save(out)
        else:
            tmp = tempfile.mkdtemp(); raw, wav = os.path.join(tmp, "raw.mp4"), os.path.join(tmp, "s.wav")
            ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", "30", "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", raw], stdin=subprocess.PIPE)
            for k in range(round(length * 30)): draw(k / 30); ff.stdin.write(pg.screenshot(type="jpeg", quality=92))
            ff.stdin.close()
            if ff.wait(): sys.exit("ffmpeg stopped")
            sound(wav, length, moves)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-15:TP=-1.5:LRA=9", "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out], check=True)
        b.close()
    srv.shutdown(); print(out, os.path.getsize(out), "bytes")


if __name__ == "__main__": main(sys.argv[1], sys.argv[2], len(sys.argv) > 3)
