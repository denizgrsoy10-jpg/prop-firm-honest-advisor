"""
risk_card.py: a 1080x1080 picture a trader can share. Drawn with PIL, no browser.

    from risk_card import build_risk_card
    png = build_risk_card(killer_rule="Maximum drawdown", n_trades=292)
"""
from __future__ import annotations
import io
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
NIGHT, DUSK, HILL, ROAD = (19, 28, 56), (35, 51, 92), (16, 23, 46), (35, 42, 57)
WHITE, INK, SOFT, YELLOW, LEG = (248, 250, 253), (17, 24, 44), (75, 86, 105), (255, 204, 0), (102, 115, 143)
W = H = 1080
K = 2                                            # drawn twice as large, then shrunk: smooth edges


def _font(name: str, size: int):
    try:
        return ImageFont.truetype(os.path.join(HERE, "fonts", name), size * K)
    except Exception:
        return ImageFont.load_default(size * K)


def _wrap(d, text, font, width):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if d.textlength(t, font=font) <= width * K or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = word
    return lines + [cur]


def _road(d, horizon):
    """The road at night, as on the website."""
    for y in range(horizon):
        t = y / horizon
        d.line([0, y * K, W * K, y * K], fill=tuple(round(a + (b - a) * t) for a, b in zip(NIGHT, DUSK)), width=K)
    hills = [(x * K, (horizon - 20 - 15 * math.sin(x / 190 + 1.2) - 9 * math.sin(x / 74)) * K) for x in range(0, W + 1, 12)]
    d.polygon(hills + [(W * K, horizon * K), (0, horizon * K)], fill=HILL)
    d.rectangle([0, horizon * K, W * K, H * K], fill=NIGHT)
    f = 760
    at = lambda x, q: ((W / 2 + f * x / q) * K, (horizon + f * 1.35 / q) * K)
    near = f * 1.35 / (H - horizon)
    d.polygon([at(-6, near), at(-6, 400), at(6, 400), at(6, near)], fill=ROAD)
    line = lambda x, wide, a, b, c: d.polygon([at(x - wide, a), at(x - wide, b), at(x + wide, b), at(x + wide, a)], fill=c)
    line(-5.6, .1, near, 260, YELLOW)
    line(5.6, .1, near, 260, WHITE)
    for k in range(0, 200, 12):
        for x in (-3, 0, 3):
            line(x, .09, max(near, k + near), k + near + 3.6, WHITE)
    for k in range(0, 200, 20):
        q = k + 9
        for x, c in ((-7.5, YELLOW), (7.5, WHITE)):
            (px, py), s = at(x, q), f / q * K
            d.rectangle([px - .06 * s, py - 1.05 * s, px + .06 * s, py], fill=LEG)
            d.rectangle([px - .07 * s, py - s, px + .07 * s, py - .68 * s], fill=c)


def build_risk_card(killer_rule: str = "Maximum drawdown", fit_label: str = "",
                    n_trades: int = 0, blocks=None, url: str = "candorrealitycheck.com") -> bytes:
    img = Image.new("RGB", (W * K, H * K), NIGHT)
    d = ImageDraw.Draw(img)
    horizon, x1, y1, x2, y2 = 890, 44, 44, W - 44, 800
    _road(d, horizon)
    for x in (170, W - 188):                     # the legs, behind the plate
        d.rectangle([x * K, (y2 - 20) * K, (x + 18) * K, (horizon + 40) * K], fill=LEG)
    d.rounded_rectangle([x1 * K, y1 * K, x2 * K, y2 * K], 44 * K, fill=WHITE)
    d.rounded_rectangle([(x1 + 13) * K, (y1 + 13) * K, (x2 - 13) * K, (y2 - 13) * K], 32 * K, outline=INK, width=7 * K)

    left, width = x1 + 62, x2 - x1 - 124
    logo = os.path.join(HERE, "assets", "candor-logo-primary-light.png")
    if os.path.exists(logo):
        im = Image.open(logo).convert("RGBA")
        im = im.resize((290 * K, round(290 * K * im.height / im.width)), Image.LANCZOS)
        img.paste(im, ((left - 4) * K, (y1 + 50) * K), im)

    d.text((left * K, 232 * K), "The rule that ends my challenges", font=_font("Overpass-Bold.ttf", 46), fill=INK)
    size = 148
    while size > 60:
        f = _font("Overpass-ExtraBold.ttf", size)
        lines = _wrap(d, killer_rule, f, width)
        if len(lines) <= 2 and max(d.textlength(x, font=f) for x in lines) <= width * K:
            break
        size -= 6
    y = 304 if len(lines) > 1 else 350
    for line in lines:
        d.text(((left - 4) * K, y * K), line, font=f, fill=INK)
        y += round(size * 1.02)
    if n_trades:
        d.text((left * K, 622 * K), f"From my own {n_trades} trades, replayed thousands of times",
               font=_font("Overpass-Regular.ttf", 32), fill=SOFT)

    # the yellow strip: the lane that leads off
    d.rounded_rectangle([(x1 + 34) * K, 682 * K, (x2 - 34) * K, (y2 - 34) * K], 16 * K, fill=YELLOW)
    d.text((left * K, 699 * K), "What is yours?", font=_font("Overpass-ExtraBold.ttf", 42), fill=INK)
    small = _font("Overpass-Bold.ttf", 32)
    d.text(((x2 - 62) * K - d.textlength(url, font=small), 707 * K), url, font=small, fill=INK)

    buf = io.BytesIO()
    img.resize((W, H), Image.LANCZOS).save(buf, format="PNG")
    return buf.getvalue()
