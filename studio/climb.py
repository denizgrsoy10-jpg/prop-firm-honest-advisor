"""Candor studio: the account as a mountain road. The road is drawn day by day, the way the trader met it, and a
sign comes up where the account was at its highest. The trader is the invented one of site/summit.js, number for number.

    python studio/climb.py out.mp4        a vertical film with sound, 1080 x 1920
    python studio/climb.py out.png        a picture for a post, 1080 x 1350
    python studio/climb.py out.png all    a strip of moments, to look at before filming

Needs the same things as film.py."""
import functools, http.server, io, os, subprocess, sys, tempfile, threading
from film import HERE, MOVE, SITE, sound

LENGTH = 17.4


def page(h):
    js = open(os.path.join(SITE, "summit.js"), encoding="utf-8").read(); cut = lambda a, b: js[js.index(a):js.index(b)]
    trader = cut("  const rng =", "  /* Accounts that win") + cut("  function example()", "  /* ---- The picture")
    mole = open(os.path.join(HERE, "mole.svg"), encoding="utf-8").read(); tall = h > 1400
    return f'''<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="/style.css"><style>
html,body{{margin:0;width:540px;height:{h // 2}px;overflow:hidden;background:var(--night);color:var(--white)}}canvas{{position:absolute;inset:0;width:540px;height:{h // 2}px}}
.brand{{position:absolute;left:0;right:0;top:{54 if tall else 24}px;display:flex;justify-content:center;align-items:center;gap:12px;font-size:25px;line-height:1;font-weight:800}}
.brand svg{{width:46px;height:48px}}.brand span{{display:block;font-weight:500;font-size:16.5px;margin-top:2px}}
</style></head><body><canvas id="c" width="1080" height="{h}"></canvas><div class="brand"><svg viewBox="0 0 209 219" style="--fur:var(--yellow);--iron:var(--yellow);--eye:var(--night);--flame:var(--white)"><path d="M190 86A89 89 0 1 0 158 176" fill="none" stroke="var(--yellow)" stroke-width="16" stroke-linecap="round"/><use href="#mole"/></svg><div>Candor<span>RealityCheck</span></div></div>{mole}<script src="/share.js"></script><script>
(function(){{{trader}
  const H={h}, TALL={str(tall).lower()}, LENGTH={LENGTH}, S=window.SHARE, g=document.getElementById("c").getContext("2d"), q=summit(example()), v=[0].concat(q.sums), top=q.at+1, last=v.length-1;
  const lo=Math.min(...v), hi=Math.max(...v), L=96, R=984, LOW=TALL?1380:990, HIGH=TALL?1010:716, X=(i)=>L+(R-L)*i/last, Y=(x)=>LOW-(LOW-HIGH)*(x-lo)/(hi-lo);
  const at=(i)=>{{const a=Math.min(Math.floor(i),last-1),f=i-a; return v[a]+(v[a+1]-v[a])*f}}, clamp=(x,a,b)=>Math.min(b,Math.max(a,x)), ease=(t,a,b)=>{{const u=clamp((t-a)/(b-a),0,1); return u*u*(3-2*u)}}, mix=(a,b,u)=>a+(b-a)*u;
  const day=(i)=>{{const d=new Date(q.days[clamp(Math.round(i)-1,0,last-1)]*864e5); return d.getUTCDate()+" "+["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][d.getUTCMonth()]}}, long=(d)=>{{const t=new Date(d*864e5); return S.long(new Date(t.getUTCFullYear(),t.getUTCMonth(),t.getUTCDate()))}};
  const box=(x,y,w,h,r)=>{{g.beginPath(); g.roundRect(x,y,w,h,r)}}, ink=S.ink, font=(w,s)=>g.font=w+" "+s+"px "+S.face;
  const UP=[.25,5.3], DOWN=[8.1,12.3], LAST=13.7;
  const along1=(t,a,b)=>mix(clamp((t-a)/(b-a),0,1),ease(t,a,b),.55), where=(t)=>t<DOWN[0]?top*along1(t,...UP):top+(last-top)*along1(t,...DOWN);
  const WORDS=[[0,5.2,"This account had","one best day."],[5.7,8.0,"Nobody could tell","on the day."],[8.2,11.9,"So the trading","went on."],[12.2,LAST,q.later+" trades later,",S.cash(q.gave)+" is gone."],[LAST+.15,99,"Which day","was yours?"]];
  function words(a,b,alpha,y){{ if(alpha<=0)return; g.globalAlpha=alpha; g.fillStyle=ink("white"); g.textAlign="center"; const s=S.fit(g,[a,b],930,118,"800 #px "+S.face); font(800,s); g.letterSpacing="-2px"; g.fillText(a,540,y); g.fillText(b,540,y+s*1.02); g.letterSpacing="0px"; g.globalAlpha=1; }}
  function draw(t,still){{
    const i=still?last:clamp(where(t),0,last), x=X(i), y=Y(at(i)), end=still?1:ease(t,LAST-.1,LAST+.9), peak=still?1:ease(t,UP[1]-.5,UP[1]+.7), down=still?0:ease(t,DOWN[0]-.2,DOWN[0]+1.3)*(1-end);
    // the camera rides along, steps back at the top and again at the end
    const go=(a,b,c,d)=>mix(mix(mix(a,b,peak),c,down),d,end), mid=(LOW+HIGH)/2-60;
    const z=still?1:go(2.15,1.06,1.16,1), fx=still?540:go(x+40,clamp(x,500,580),640,540), fy=still?960:go(y,HIGH-60,mid,mid), sy=still?960:go(1060,1020,1120,1010);
    const sky=g.createLinearGradient(0,0,0,LOW+40); sky.addColorStop(0,ink("night")); sky.addColorStop(.6,ink("dusk")); sky.addColorStop(1,ink("dawn")); g.fillStyle=sky; g.fillRect(0,0,1080,H);
    const far=(z-1)*.22+1, hx=(540-fx)*.18; g.fillStyle=ink("dusk"); g.beginPath(); g.moveTo(0,H); for(let k=0;k<=60;k++){{const u=k/60,w=(u*1080-540-hx)/far/1080+.5; g.lineTo(u*1080,LOW-20-(70*Math.sin(w*5.2+.7)+34*Math.sin(w*12.4))*far)}} g.lineTo(1080,H); g.fill();
    g.save(); g.translate(540,sy); g.scale(z,z); g.translate(-fx,-fy);
    // the sign, behind the mountain until the account gets there
    const rise=still?1:clamp((t-UP[1])/.55,0,1); if(rise>0){{ const px=X(top), py=Y(hi), w=560, tl=252, k=1-rise, off=(k*k*k)*420-Math.sin(rise*Math.PI)*16, sx=clamp(px-w/2,30,1050-w), s0=py-tl-74+off;
      g.fillStyle=ink("leg"); for(const a of[px-78,px+60])g.fillRect(a,s0+tl-10,18,190); g.fillStyle=ink("green"); box(sx,s0,w,tl,24); g.fill(); g.strokeStyle=ink("white"); g.lineWidth=6; box(sx+11,s0+11,w-22,tl-22,15); g.stroke();
      g.fillStyle=ink("white"); g.textAlign="center"; font(700,46); g.fillText("Summit",sx+w/2,s0+74); const d=long(q.days[q.at]); font(800,S.fit(g,[d],w-76,76,"800 #px "+S.face)); g.fillText(d,sx+w/2,s0+148); font(700,46); g.fillText(S.signed(q.top),sx+w/2,s0+212); }}
    // only the days that have happened; ahead the ground is not there yet
    const pts=[]; for(let k=0;k<=Math.floor(i);k++)pts.push([X(k),Y(v[k])]); if(i%1>1e-6)pts.push([x,y]); const night=ink("night");
    g.fillStyle=night; g.beginPath(); g.moveTo(-700,y+1600); g.lineTo(-700,pts[0][1]+300); g.lineTo(pts[0][0],pts[0][1]); pts.forEach((p)=>g.lineTo(...p)); g.lineTo(x+900,y+(still?130:60)); g.lineTo(x+900,y+1600); g.fill(); const done=ease(still?99:t,DOWN[1]-.2,DOWN[1]+.9);
    // the lamp of the one who walks it
    const lamp=1-done; if(lamp>0){{const r=g.createRadialGradient(x+14,y-10,4,x+10,y-8,84); r.addColorStop(0,"rgba(255,204,0,"+.38*lamp+")"); r.addColorStop(1,"rgba(255,204,0,0)"); g.fillStyle=r; g.beginPath(); g.arc(x+10,y-8,84,0,7); g.fill();}}
    g.lineJoin=g.lineCap="round"; const along=()=>{{g.beginPath(); pts.forEach((p,k)=>g[k?"lineTo":"moveTo"](...p))}}; g.strokeStyle=ink("road"); g.lineWidth=26; along(); g.stroke(); g.strokeStyle=ink("yellow"); g.lineWidth=4.5; g.setLineDash([17,15]); along(); g.stroke(); g.setLineDash([]);
    g.fillStyle=ink("yellow"); g.beginPath(); g.arc(x,y,17,0,7); g.fill(); g.strokeStyle=night; g.lineWidth=5; g.stroke(); g.restore();
    // what the account has made, on a plate that goes along
    const PX=540+(x-fx)*z, PY=sy+(y-fy)*z, amt=S.signed(Math.round(at(i))), hide=still?0:ease(t,UP[1]-.15,UP[1]+.15)*(1-ease(t,DOWN[0]-.1,DOWN[0]+.2)); g.globalAlpha=1-hide; font(800,62); const w=Math.max(g.measureText("+$2,272").width,g.measureText(amt).width)+64, bx=clamp(PX-w/2,36,1044-w), up=!still&&t<UP[1]+1, by=up?PY-212:PY+80; g.fillStyle=ink("yellow"); g.fillRect(PX-3,Math.min(PY,by+100),6,up?PY-by-100:84); box(bx,by,w,132,16); g.fill(); g.fillStyle=ink("ink"); g.textAlign="center"; g.fillText(amt,bx+w/2,by+68); font(700,36); g.fillText(still||i>=last?"at the end":day(i),bx+w/2,by+112); g.globalAlpha=1;
    // words
    const cy0=TALL?330:238; if(still)words("Which day was the top","of your account?",1,cy0); else for(const c of WORDS)words(c[2],c[3],Math.min(c[0]?ease(t,c[0],c[0]+.25):1,1-ease(t,c[1]-.2,c[1])),cy0);
    g.textAlign="center"; if(!still){{g.globalAlpha=(1-end)*.95; g.fillStyle=ink("white"); font(600,34); g.fillText("Invented example.",540,510); g.globalAlpha=1;}}
    if(end>0){{ const a=still?1:ease(t,LAST+.5,LAST+.9), by=TALL?1478:1182; g.globalAlpha=a; g.fillStyle=ink("yellow"); box(90,by,900,104,20); g.fill(); g.fillStyle=ink("ink"); font(800,50); g.fillText("candorrealitycheck.com/summit",540,by+71); g.fillStyle=ink("white"); font(600,34); g.fillText(still?"Free. The trader in the picture is invented.":"Free. Your file stays in your browser.",540,by+(TALL?164:147)); g.globalAlpha=1; }}
  }}
  window.draw=draw; window.Q={{top:q.top,now:q.now,gave:q.gave,later:q.later}};
}})();
</script></body></html>'''


def main(out, every=False):
    from playwright.sync_api import sync_playwright
    from PIL import Image
    film = out.endswith(".mp4"); h = 1920 if film or every else 1350; body = page(h).encode()
    class Serve(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path != "/film": return super().do_GET()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Serve, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 540, "height": h // 2}, device_scale_factor=2); pg.on("pageerror", lambda e: print("error:", e))
        pg.goto(f"http://127.0.0.1:{srv.server_port}/film"); pg.evaluate("Promise.all([500,600,700,800].map(w=>document.fonts.load(w+' 40px Overpass')))"); pg.wait_for_timeout(400); print(pg.evaluate("Q"))
        draw = lambda t: pg.evaluate("t=>draw(t)", t)
        if every:
            shots = []
            for t in (.1, 1.6, 3.6, 5.5, 7, 8.9, 10.5, 12.9, 14, 16.5): draw(t); shots.append(Image.open(io.BytesIO(pg.screenshot())).convert("RGB").resize((405, 720)))
            m = Image.new("RGB", (410 * 5, 725 * 2), "#888"); [m.paste(s, (410 * (i % 5), 725 * (i // 5))) for i, s in enumerate(shots)]; m.save(out)
        elif not film: pg.evaluate("draw(99,true)"); pg.screenshot(path=out)
        else:
            tmp = tempfile.mkdtemp(); raw, wav = os.path.join(tmp, "raw.mp4"), os.path.join(tmp, "s.wav")
            ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", "30", "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", raw], stdin=subprocess.PIPE)
            for k in range(round(LENGTH * 30)): draw(k / 30); ff.stdin.write(pg.screenshot(type="jpeg", quality=92))
            ff.stdin.close()
            if ff.wait(): sys.exit("ffmpeg stopped")
            sound(wav, LENGTH, [5.3 - MOVE + .2, 8.1 - .1, 13.8 - MOVE + .2])
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-15:TP=-1.5:LRA=9", "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out], check=True)
        b.close()
    srv.shutdown(); print(out, os.path.getsize(out), "bytes")


if __name__ == "__main__": main(sys.argv[1], len(sys.argv) > 2)
