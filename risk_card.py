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
MIST, LOAM, SOFT = (221, 232, 224), (43, 30, 22), (95, 83, 72)
TOPSOIL, SUBSOIL, ROCK = (91, 65, 49), (72, 50, 31), (44, 38, 34)
MOSS, LAMP, FLOOR = (46, 94, 62), (244, 182, 44), (201, 139, 46)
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

    ground, floor = 690, 900
    d.rectangle([0, ground, W, H], fill=TOPSOIL)
    d.rectangle([0, ground + 105, W, H], fill=SUBSOIL)
    for _ in range(70):
        x, y, q = r.uniform(0, W), r.uniform(ground + 14, floor - 10), r.uniform(2, 6)
        d.ellipse([x, y, x + q * 2.6, y + q * 1.6], fill=(122, 91, 69) if r.random() > .5 else (53, 37, 26))
    d.rectangle([0, floor, W, H], fill=ROCK)
    for x in range(0, W, 9):
        d.line([x, ground + 2, x + r.uniform(-4, 4), ground - r.uniform(6, 17)], fill=MOSS, width=3)
    for x in range(0, W, 34):
        d.line([x, floor, x + 20, floor], fill=FLOOR, width=5)

    logo = os.path.join(HERE, "assets", "candor-logo-primary-light.png")
    if os.path.exists(logo):
        im = Image.open(logo).convert("RGBA")
        im = im.resize((300, round(300 * im.height / im.width)), Image.LANCZOS)
        img.paste(im, (M - 8, 56), im)

    d.text((M, 224), "The rule that ends my challenges:", font=_font("NationalPark-Regular.ttf", 44), fill=LOAM)
    size = 128
    while size > 60:
        f = _font("Besley-ExtraBold.ttf", size)
        lines = _wrap(d, killer_rule, f, W - 2 * M)
        if len(lines) <= 2 and max(d.textlength(x, font=f) for x in lines) <= W - 2 * M:
            break
        size -= 6
    y = 292
    for line in lines:
        d.text((M, y), line, font=f, fill=LOAM)
        y += int(size * 1.08)
    if n_trades:
        d.text((M, ground - 74), f"From my own {n_trades} trades, replayed thousands of times",
               font=_font("NationalPark-Regular.ttf", 34), fill=SOFT)

    icon = os.path.join(HERE, "assets", "candor-icon-dark.png")
    if os.path.exists(icon):
        im = Image.open(icon).convert("RGBA").resize((176, 184), Image.LANCZOS)
        img.paste(im, (W - M - 176, ground + 14), im)

    d.text((M, floor + 34), "What is yours?", font=_font("Besley-ExtraBold.ttf", 52), fill=(246, 239, 230))
    d.text((M, floor + 104), url, font=_font("NationalPark-Bold.ttf", 34), fill=LAMP)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
