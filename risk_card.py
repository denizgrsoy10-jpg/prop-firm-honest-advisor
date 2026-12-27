"""
risk_card.py: a 1080x1080 picture a trader can share. Drawn with PIL, no browser.

    from risk_card import build_risk_card
    png = build_risk_card(killer_rule="Maximum drawdown", n_trades=292)
"""
from __future__ import annotations
import io
import os
import random

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MIST, INK, SOFT = (221, 232, 224), (22, 36, 29), (79, 96, 87)
DEEP, ROWS = (14, 33, 25), ((22, 49, 38), (18, 42, 32))
LAMP, PALE = (244, 182, 44), (234, 241, 236)
W = H = 1080
M = 72


def _font(name: str, size: int):
    try:
        return ImageFont.truetype(os.path.join(HERE, "fonts", name), size)
    except Exception:
        return ImageFont.load_default(size)


def _wrap(d, text, font, width):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if d.textlength(t, font=font) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = word
    return lines + [cur]


def build_risk_card(killer_rule: str = "Maximum drawdown", fit_label: str = "",
                    n_trades: int = 0, blocks=None, url: str = "candorrealitycheck.com") -> bytes:
    img = Image.new("RGB", (W, H), MIST)
    d = ImageDraw.Draw(img)
    r = random.Random(7)

    # the ground is data: rows of small cells, brighter where the lantern shines
    top, floor, cell = 690, 900, 21
    lx, ly = W - M - 40, top + 118
    d.rectangle([0, floor, W, H], fill=DEEP)
    for n, y in enumerate(range(top, floor, 30)):
        d.rectangle([0, y, W, min(y + 30, floor)], fill=ROWS[n % 2])
        x = 10
        while x < W and y + 24 < floor:
            w = r.choice((cell, cell * 2, cell * 3))
            near = max(0.0, 1 - (((x + w / 2 - lx) ** 2 + (y + 15 - ly) ** 2) ** .5) / 330)
            base = (52, 88, 72) if r.random() > .45 else (92, 78, 52)
            d.rectangle([x, y + 10, x + w, y + 20],
                        fill=tuple(round(p + (q - p) * near) for p, q in zip(base, (255, 225, 154))))
            x += w + 14
    d.line([0, top, W, top], fill=INK, width=4)
    for x in range(0, W, 34):
        d.line([x, floor, x + 20, floor], fill=LAMP, width=5)

    logo = os.path.join(HERE, "assets", "candor-logo-primary-light.png")
    if os.path.exists(logo):
        im = Image.open(logo).convert("RGBA")
        im = im.resize((300, round(300 * im.height / im.width)), Image.LANCZOS)
        img.paste(im, (M - 8, 56), im)

    d.text((M, 224), "The rule that ends my challenges:", font=_font("NationalPark-Regular.ttf", 44), fill=INK)
    size = 128
    while size > 60:
        f = _font("Besley-ExtraBold.ttf", size)
        lines = _wrap(d, killer_rule, f, W - 2 * M)
        if len(lines) <= 2 and max(d.textlength(x, font=f) for x in lines) <= W - 2 * M:
            break
        size -= 6
    y = 292
    for line in lines:
        d.text((M, y), line, font=f, fill=INK)
        y += int(size * 1.08)
    if n_trades:
        d.text((M, top - 74), f"From my own {n_trades} trades, replayed thousands of times",
               font=_font("NationalPark-Regular.ttf", 34), fill=SOFT)

    icon = os.path.join(HERE, "assets", "candor-icon-dark.png")
    if os.path.exists(icon):
        im = Image.open(icon).convert("RGBA")
        mask = im.getchannel("A").resize((176, 184), Image.LANCZOS)
        pale = Image.new("RGB", mask.size, PALE)
        ImageDraw.Draw(pale).rectangle([132, 108, 152, 131], fill=LAMP)      # the flame
        img.paste(pale, (W - M - 176, top + 14), mask)

    d.text((M, floor + 34), "What is yours?", font=_font("Besley-ExtraBold.ttf", 52), fill=PALE)
    d.text((M, floor + 104), url, font=_font("NationalPark-Bold.ttf", 34), fill=LAMP)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
