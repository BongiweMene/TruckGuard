"""Generate the original illustrations used in the UI (flat-style artwork drawn with Pillow).

Run from the project root:  python scripts/make_images.py
Everything is drawn from scratch by this script; no third-party artwork or photographs are used.
(assets/images/hero.jpg is the project's existing artwork and is only resized, not generated here.)
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "images"
OUT.mkdir(parents=True, exist_ok=True)

S = 2                      # supersampling factor
W, H = 1200 * S, 675 * S

NAVY, NAVY2, SLATE = (11, 23, 48), (20, 35, 63), (43, 58, 85)
ORANGE, AMBER, WHITE, STEEL = (242, 107, 29), (255, 176, 59), (244, 247, 252), (146, 160, 184)


def font(size: int, bold: bool = True):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ):
        try:
            return ImageFont.truetype(path, size * S)
        except OSError:
            continue
    return ImageFont.load_default(size * S)


def gradient(size, top, bottom, horizontal=False):
    w, h = size
    n = w if horizontal else h
    t = np.linspace(0, 1, n)[:, None]
    arr = (np.array(top)[None, :] * (1 - t) + np.array(bottom)[None, :] * t).astype(np.uint8)
    img = np.repeat(arr[None, :, :], h, axis=0) if horizontal is False else None
    if horizontal:
        img = np.repeat(arr[None, :, :], h, axis=0)
    else:
        img = np.repeat(arr[:, None, :], w, axis=1)
    return Image.fromarray(img, "RGB")


def sky(top=NAVY, mid=(52, 56, 112), horizon=(236, 120, 70), horizon_y=0.62):
    img = Image.new("RGB", (W, H), top)
    hy = int(H * horizon_y)
    upper = gradient((W, hy), top, mid)
    img.paste(upper, (0, 0))
    lower = gradient((W, H - hy), mid, horizon)
    img.paste(lower, (0, hy))
    return img


def hills(img, base_y, color, amp, seed, freq=0.004):
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    ph = rng.random(3) * 6
    pts = [(0, H)]
    for x in range(0, W + 8, 8):
        y = base_y - amp * (0.5 * math.sin(x * freq + ph[0]) + 0.3 * math.sin(x * freq * 2.3 + ph[1]) + 0.2 * math.sin(x * freq * 5 + ph[2]))
        pts.append((x, y))
    pts.append((W, H))
    d.polygon(pts, fill=color)


def wheel(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(18, 22, 30))
    d.ellipse([cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55], fill=(150, 160, 178))
    d.ellipse([cx - r * 0.22, cy - r * 0.22, cx + r * 0.22, cy + r * 0.22], fill=(60, 70, 88))


def diamond(d, cx, cy, r, fill, outline=(0, 0, 0), width=6):
    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=fill, outline=outline, width=width * S // 2)


def tanker_truck(d, x, y, scale=1.0, tank=(200, 210, 226), stripe=ORANGE):
    """Side-view tanker; (x, y) is the ground line under the rear axle group."""
    u = scale * S
    ground = y
    # trailer tank
    tx0, tx1, ty0, ty1 = x - 520 * u, x + 60 * u, ground - 270 * u, ground - 90 * u
    d.rounded_rectangle([tx0, ty0, tx1, ty1], radius=90 * u, fill=tank)
    d.rounded_rectangle([tx0, ty0 + 20 * u, tx1, ty0 + 70 * u], radius=30 * u, fill=(228, 234, 244))
    d.rectangle([tx0 + 20 * u, ty0 + 112 * u, tx1 - 20 * u, ty0 + 138 * u], fill=stripe)
    # chassis
    d.rectangle([tx0 + 30 * u, ty1 - 6 * u, x + 290 * u, ty1 + 26 * u], fill=(30, 36, 48))
    # cab
    cx0 = x + 90 * u
    d.polygon([(cx0, ground - 90 * u), (cx0, ground - 300 * u), (cx0 + 70 * u, ground - 340 * u), (cx0 + 190 * u, ground - 340 * u),
               (cx0 + 270 * u, ground - 230 * u), (cx0 + 285 * u, ground - 90 * u)], fill=(24, 38, 70))
    d.polygon([(cx0 + 100 * u, ground - 320 * u), (cx0 + 180 * u, ground - 320 * u), (cx0 + 245 * u, ground - 235 * u), (cx0 + 100 * u, ground - 235 * u)],
              fill=(120, 170, 220))
    d.rectangle([cx0 + 255 * u, ground - 150 * u, cx0 + 285 * u, ground - 120 * u], fill=AMBER)  # headlamp
    d.rectangle([cx0 + 250 * u, ground - 95 * u, cx0 + 295 * u, ground - 80 * u], fill=(190, 198, 212))  # bumper
    d.rectangle([cx0 + 20 * u, ground - 250 * u, cx0 + 40 * u, ground - 235 * u], fill=ORANGE)
    # wheels
    for wx in (x - 440 * u, x - 340 * u, x - 240 * u, x + 150 * u, x + 245 * u):
        wheel(d, wx, ground - 55 * u, 55 * u)
    return (tx0, ty0, tx1, ty1)


def save(img, name, size=(1200, 675)):
    img = img.resize(size, Image.LANCZOS)
    img.save(OUT / name, "JPEG", quality=90, optimize=True)
    print("wrote", name)


# ---------------------------------------------------------------- tanker
def make_tanker():
    img = sky()
    hills(img, int(H * 0.66), (30, 40, 78), 90 * S, 1)
    hills(img, int(H * 0.72), (18, 28, 56), 60 * S, 2, 0.006)
    d = ImageDraw.Draw(img)
    d.rectangle([0, int(H * 0.78), W, H], fill=(28, 33, 44))
    d.rectangle([0, int(H * 0.78), W, int(H * 0.78) + 10 * S], fill=(70, 78, 96))
    for x in range(0, W, 220 * S):
        d.rectangle([x + 40 * S, int(H * 0.9), x + 150 * S, int(H * 0.9) + 10 * S], fill=(220, 224, 232))
    tx0, ty0, tx1, ty1 = tanker_truck(d, 700 * S, int(H * 0.86), 0.98)
    diamond(d, (tx0 + tx1) / 2, (ty0 + ty1) / 2 + 20 * S, 52 * S, ORANGE, outline=WHITE, width=5)
    d.text(((tx0 + tx1) / 2, (ty0 + ty1) / 2 + 20 * S), "!", font=font(56), fill=WHITE, anchor="mm")
    img = img.filter(ImageFilter.GaussianBlur(0.4))
    save(img, "tanker.jpg")


# ---------------------------------------------------------------- hazard
def make_hazard():
    img = gradient((W, H), NAVY, (30, 45, 78))
    d = ImageDraw.Draw(img)
    # background grid
    for gx in range(0, W, 90 * S):
        d.line([(gx, 0), (gx, H)], fill=(255, 255, 255, 14), width=1)
    for gy in range(0, H, 90 * S):
        d.line([(0, gy), (W, gy)], fill=(255, 255, 255, 14), width=1)
    # drums
    for i, cx in enumerate((250, 400, 920, 1040)):
        cx *= S
        base = int(H * 0.88)
        top = base - (250 - (i % 2) * 40) * S
        d.rounded_rectangle([cx - 70 * S, top, cx + 70 * S, base], radius=18 * S, fill=(52, 66, 100))
        for k in (0.25, 0.55, 0.8):
            yy = top + (base - top) * k
            d.line([(cx - 70 * S, yy), (cx + 70 * S, yy)], fill=(30, 40, 66), width=5 * S)
        d.rounded_rectangle([cx - 70 * S, top, cx + 70 * S, top + 24 * S], radius=12 * S, fill=(92, 108, 146))
    # corrosive placard (illustrative): top white, bottom black
    cx, cy, r = 600 * S, 335 * S, 235 * S
    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=WHITE)
    d.polygon([(cx - r, cy), (cx + r, cy), (cx, cy + r)], fill=(20, 22, 28))
    d.polygon([(cx, cy - r + 14 * S), (cx + r - 14 * S, cy), (cx, cy + r - 14 * S), (cx - r + 14 * S, cy)], outline=(20, 22, 28), width=8 * S)
    # droplets (top half) + hand/surface hint (bottom)
    for dx in (-48, 38):
        px, py = cx + dx * S, cy - 105 * S
        d.polygon([(px, py - 26 * S), (px + 20 * S, py + 10 * S), (px - 20 * S, py + 10 * S)], fill=(20, 22, 28))
        d.ellipse([px - 20 * S, py - 4 * S, px + 20 * S, py + 36 * S], fill=(20, 22, 28))
    d.text((cx, cy + 120 * S), "8", font=font(70), fill=WHITE, anchor="mm")
    # small flammable placard
    fx, fy, fr = 1010 * S, 220 * S, 105 * S
    d.polygon([(fx, fy - fr), (fx + fr, fy), (fx, fy + fr), (fx - fr, fy)], fill=(214, 40, 40))
    fl = [(fx, fy - 52 * S), (fx + 34 * S, fy + 6 * S), (fx + 14 * S, fy + 52 * S), (fx - 28 * S, fy + 52 * S), (fx - 38 * S, fy + 6 * S), (fx - 8 * S, fy - 14 * S)]
    d.polygon(fl, fill=WHITE)
    d.text((fx, fy + 84 * S), "3", font=font(34), fill=WHITE, anchor="mm")
    # caption tag
    d.rounded_rectangle([60 * S, 56 * S, 560 * S, 118 * S], radius=14 * S, fill=ORANGE)
    d.text((88 * S, 87 * S), "Illustrative hazard symbols", font=font(30), fill=NAVY, anchor="lm")
    save(img, "hazard.jpg")


# ---------------------------------------------------------------- highway
def make_highway():
    img = sky(horizon_y=0.5)
    hills(img, int(H * 0.52), (34, 44, 86), 80 * S, 5)
    hills(img, int(H * 0.56), (20, 30, 60), 50 * S, 6, 0.007)
    d = ImageDraw.Draw(img)
    vx, vy = W * 0.5, H * 0.545
    d.rectangle([0, vy, W, H], fill=(24, 28, 38))
    # road
    d.polygon([(vx - 22 * S, vy), (vx + 22 * S, vy), (W * 0.97, H), (W * 0.03, H)], fill=(40, 46, 60))
    # shoulders
    d.polygon([(vx - 22 * S, vy), (vx - 28 * S, vy), (W * 0.0, H), (W * 0.03, H)], fill=(220, 224, 232))
    d.polygon([(vx + 22 * S, vy), (vx + 28 * S, vy), (W * 1.0, H), (W * 0.97, H)], fill=(220, 224, 232))
    # lane dashes
    for k in range(12):
        t0, t1 = (k / 12) ** 2.2, ((k + 0.5) / 12) ** 2.2
        for lane in (-1 / 3, 1 / 3):
            def pt(t):
                y = vy + (H - vy) * t
                half = 22 * S + (W * 0.47 - 22 * S) * t
                return vx + lane * half, y, 1 + 9 * t
            x0, y0, w0 = pt(t0)
            x1, y1, w1 = pt(t1)
            d.polygon([(x0 - w0 * S, y0), (x0 + w0 * S, y0), (x1 + w1 * S, y1), (x1 - w1 * S, y1)], fill=(236, 240, 248))
    # guard rails
    for side in (-1, 1):
        for k in range(16):
            t = (k / 16) ** 2.2
            y = vy + (H - vy) * t
            half = 22 * S + (W * 0.47 - 22 * S) * t + 40 * S * t
            x = vx + side * half
            d.rectangle([x - 2 * S * (1 + 3 * t), y - 12 * S * (1 + 4 * t), x + 2 * S * (1 + 3 * t), y], fill=(150, 160, 178))
    # gantry sign
    gy = int(H * 0.25)
    d.rectangle([W * 0.18, gy, W * 0.82, gy + 14 * S], fill=(70, 80, 100))
    d.rectangle([W * 0.18, gy, W * 0.18 + 14 * S, int(H * 0.62)], fill=(70, 80, 100))
    d.rectangle([W * 0.82 - 14 * S, gy, W * 0.82, int(H * 0.62)], fill=(70, 80, 100))
    d.rounded_rectangle([W * 0.34, gy + 14 * S, W * 0.66, gy + 150 * S], radius=10 * S, fill=(22, 110, 70), outline=WHITE, width=5 * S)
    d.text((W * 0.40, gy + 82 * S), "N2", font=font(78), fill=WHITE, anchor="mm")
    d.text((W * 0.545, gy + 62 * S), "Gqeberha", font=font(34), fill=WHITE, anchor="mm")
    d.text((W * 0.545, gy + 108 * S), "Cape Town", font=font(34), fill=WHITE, anchor="mm")
    save(img, "highway.jpg")


# ---------------------------------------------------------------- depot
def make_depot():
    img = sky(top=(8, 16, 36), mid=(36, 44, 92), horizon=(222, 110, 80), horizon_y=0.7)
    d = ImageDraw.Draw(img)
    gy = int(H * 0.78)
    d.rectangle([0, gy, W, H], fill=(30, 35, 46))
    # warehouse
    d.rectangle([90 * S, 250 * S, 1110 * S, gy], fill=(60, 74, 104))
    d.polygon([(70 * S, 252 * S), (600 * S, 190 * S), (1130 * S, 252 * S)], fill=(44, 56, 84))
    d.rectangle([90 * S, 262 * S, 1110 * S, 300 * S], fill=ORANGE)
    for i in range(5):
        x0 = (150 + i * 190) * S
        d.rectangle([x0, 350 * S, x0 + 140 * S, gy], fill=(86, 102, 138))
        for k in range(1, 7):
            yy = 350 * S + k * (gy - 350 * S) / 7
            d.line([(x0, yy), (x0 + 140 * S, yy)], fill=(62, 76, 108), width=3 * S)
    d.rounded_rectangle([510 * S, 215 * S, 690 * S, 252 * S], radius=8 * S, fill=NAVY)
    d.text((600 * S, 234 * S), "DEPOT", font=font(26), fill=WHITE, anchor="mm")
    # floodlights
    for lx in (60, 1140):
        d.rectangle([lx * S - 5 * S, 190 * S, lx * S + 5 * S, gy], fill=(120, 130, 150))
        d.rectangle([lx * S - 30 * S, 170 * S, lx * S + 30 * S, 192 * S], fill=(255, 238, 190))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for lx in (60, 1140):
        gd.polygon([(lx * S - 30 * S, 192 * S), (lx * S + 30 * S, 192 * S), (lx * S + 330 * S * (1 if lx < 600 else -1), gy), (lx * S - 30 * S * 0 + 120 * S * (1 if lx < 600 else -1), gy)],
                   fill=(255, 238, 190, 40))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    d = ImageDraw.Draw(img)
    # parked trucks (rear view)
    for i, tx in enumerate((230, 520, 810)):
        x0 = tx * S
        d.rectangle([x0, gy - 190 * S, x0 + 190 * S, gy - 30 * S], fill=(188, 198, 216) if i != 1 else (222, 228, 238))
        d.rectangle([x0, gy - 190 * S, x0 + 190 * S, gy - 168 * S], fill=ORANGE if i == 1 else (120, 134, 164))
        d.line([(x0 + 95 * S, gy - 168 * S), (x0 + 95 * S, gy - 30 * S)], fill=(120, 134, 164), width=3 * S)
        for wx in (x0 + 22 * S, x0 + 150 * S):
            d.rectangle([wx, gy - 30 * S, wx + 18 * S, gy], fill=(14, 16, 22))
        d.rectangle([x0 + 8 * S, gy - 60 * S, x0 + 28 * S, gy - 46 * S], fill=(220, 50, 50))
        d.rectangle([x0 + 162 * S, gy - 60 * S, x0 + 182 * S, gy - 46 * S], fill=(220, 50, 50))
    # painted bay lines
    for x in range(100, 1100, 150):
        d.line([(x * S, gy + 20 * S), (x * S + 60 * S, H)], fill=(230, 234, 242), width=4 * S)
    save(img, "depot.jpg")


# ---------------------------------------------------------------- inspection
def make_inspection():
    img = gradient((W, H), (14, 26, 54), (34, 50, 88))
    d = ImageDraw.Draw(img)
    d.rectangle([0, int(H * 0.8), W, H], fill=(24, 30, 44))
    tanker_truck(d, int(W * 0.40), int(H * 0.8), 0.62, tank=(190, 202, 222))
    # clipboard
    cx0, cy0, cx1, cy1 = 780 * S, 120 * S, 1120 * S, 600 * S
    d.rounded_rectangle([cx0, cy0, cx1, cy1], radius=26 * S, fill=(236, 240, 247))
    d.rounded_rectangle([cx0 + 100 * S, cy0 - 26 * S, cx1 - 100 * S, cy0 + 36 * S], radius=14 * S, fill=ORANGE)
    labels = ["Tyres", "Brakes", "Lights", "Containment", "Documents"]
    for i, text in enumerate(labels):
        yy = cy0 + (96 + i * 84) * S
        ok = i != 4
        d.rounded_rectangle([cx0 + 34 * S, yy - 22 * S, cx0 + 78 * S, yy + 22 * S], radius=8 * S, fill=(31, 138, 76) if ok else AMBER)
        if ok:
            d.line([(cx0 + 44 * S, yy), (cx0 + 54 * S, yy + 11 * S), (cx0 + 70 * S, yy - 10 * S)], fill=WHITE, width=6 * S)
        else:
            d.text((cx0 + 56 * S, yy), "!", font=font(34), fill=WHITE, anchor="mm")
        d.text((cx0 + 100 * S, yy), text, font=font(34, False), fill=(30, 40, 66), anchor="lm")
        d.line([(cx0 + 100 * S, yy + 34 * S), (cx1 - 34 * S, yy + 34 * S)], fill=(206, 214, 228), width=3 * S)
    # shield badge
    bx, by = 330 * S, 190 * S
    d.polygon([(bx, by - 70 * S), (bx + 62 * S, by - 46 * S), (bx + 62 * S, by + 14 * S), (bx, by + 70 * S), (bx - 62 * S, by + 14 * S), (bx - 62 * S, by - 46 * S)], fill=ORANGE, outline=WHITE, width=5 * S)
    d.line([(bx - 24 * S, by), (bx - 6 * S, by + 20 * S), (bx + 28 * S, by - 20 * S)], fill=WHITE, width=9 * S)
    save(img, "inspection.jpg")


# ---------------------------------------------------------------- logo
def make_logo(size=512):
    s = size
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = s / 2
    shield = [(cx, s * 0.04), (s * 0.9, s * 0.2), (s * 0.9, s * 0.52), (cx, s * 0.96), (s * 0.1, s * 0.52), (s * 0.1, s * 0.2)]
    d.polygon(shield, fill=NAVY)
    inner = [(cx, s * 0.1), (s * 0.84, s * 0.235), (s * 0.84, s * 0.5), (cx, s * 0.89), (s * 0.16, s * 0.5), (s * 0.16, s * 0.235)]
    d.polygon(inner, outline=ORANGE, width=int(s * 0.02))
    # truck inside
    d.rounded_rectangle([s * 0.26, s * 0.33, s * 0.56, s * 0.55], radius=s * 0.02, fill=WHITE)
    d.polygon([(s * 0.58, s * 0.40), (s * 0.68, s * 0.40), (s * 0.75, s * 0.48), (s * 0.75, s * 0.55), (s * 0.58, s * 0.55)], fill=ORANGE)
    d.rectangle([s * 0.62, s * 0.42, s * 0.69, s * 0.48], fill=(120, 170, 220))
    for wx in (0.35, 0.50, 0.68):
        d.ellipse([s * (wx - 0.045), s * 0.53, s * (wx + 0.045), s * 0.62], fill=(10, 14, 24), outline=WHITE, width=int(s * 0.012))
    for k in range(5):
        x0 = s * (0.24 + k * 0.105)
        d.rounded_rectangle([x0, s * 0.70, x0 + s * 0.065, s * 0.725], radius=s * 0.01, fill=ORANGE)
    img.save(OUT.parent / "icons" / "logo.png")
    img.resize((64, 64), Image.LANCZOS).save(OUT.parent / "icons" / "favicon.png")
    print("wrote logo.png, favicon.png")


if __name__ == "__main__":
    (OUT.parent / "icons").mkdir(parents=True, exist_ok=True)
    make_tanker()
    make_hazard()
    make_highway()
    make_depot()
    make_inspection()
    make_logo()
