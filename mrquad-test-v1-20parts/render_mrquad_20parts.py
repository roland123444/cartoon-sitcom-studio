#!/usr/bin/env python3
"""MrQuad test v1 renderer — 20-PART version (render_mrquad_20parts.py).
ORIGINAL code written for this test; this file is v1 (render_mrquad.py)
plus a --part / --frames range. It renders ONLY one part of the 54.92 s
short, video-only (no music — the music bed is added ONCE by the join
script, never per part, or it would restart 20 times).

20 parts, 1318 frames total at 24 fps: parts 01-18 = 66 frames each,
parts 19-20 = 65 frames each. See PART_RANGES below. A shot-boundary-only
split is impossible (14 shots, 20 parts), so boundaries are arithmetic;
joins are still seamless because every frame is computed from its
ABSOLUTE frame number / time (shot lookup, camera ease, mouth chatter
on 2s, blinks) — no state carries across frames.

Usage (GitHub runner, one matrix job per part):
    python3 render_mrquad_20parts.py --script script.json \
        --part 7 --out mrquad_test_v1_part07.mp4
    python3 render_mrquad_20parts.py --script script.json \
        --frames 396-461 --out mrquad_test_v1_part07.mp4
Full render (all 1318 frames, with music, as in v1):
    python3 render_mrquad_20parts.py --script script.json --music music_bed.wav \
        --out mrquad_test_v1.mp4
Smoke test (first 24 frames of part 7, 270x480, no audio):
    python3 render_mrquad_20parts.py --script script.json --part 7 --test \
        --out test_part07.mp4
"""

import argparse
import json
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
FPS = 24
SCALE = 1.3  # base scene is 1.3x so the camera can push/pull without upscaling
BW, BH = int(W * SCALE), int(H * SCALE)
INK = (27, 22, 34)
WHITE = (253, 247, 241)

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# 20-part split: part -> (first_frame_inclusive, last_frame_exclusive).
# Total 1318 frames (54.92 s @ 24 fps). Parts 01-18 = 66 frames, 19-20 = 65.
PART_RANGES = {
    1: (0, 66),  # frames 0-65, 0.00-2.75 s
    2: (66, 132),  # frames 66-131, 2.75-5.50 s
    3: (132, 198),  # frames 132-197, 5.50-8.25 s
    4: (198, 264),  # frames 198-263, 8.25-11.00 s
    5: (264, 330),  # frames 264-329, 11.00-13.75 s
    6: (330, 396),  # frames 330-395, 13.75-16.50 s
    7: (396, 462),  # frames 396-461, 16.50-19.25 s
    8: (462, 528),  # frames 462-527, 19.25-22.00 s
    9: (528, 594),  # frames 528-593, 22.00-24.75 s
    10: (594, 660),  # frames 594-659, 24.75-27.50 s
    11: (660, 726),  # frames 660-725, 27.50-30.25 s
    12: (726, 792),  # frames 726-791, 30.25-33.00 s
    13: (792, 858),  # frames 792-857, 33.00-35.75 s
    14: (858, 924),  # frames 858-923, 35.75-38.50 s
    15: (924, 990),  # frames 924-989, 38.50-41.25 s
    16: (990, 1056),  # frames 990-1055, 41.25-44.00 s
    17: (1056, 1122),  # frames 1056-1121, 44.00-46.75 s
    18: (1122, 1188),  # frames 1122-1187, 46.75-49.50 s
    19: (1188, 1253),  # frames 1188-1252, 49.50-52.21 s
    20: (1253, 1318),  # frames 1253-1317, 52.21-54.92 s
}
TOTAL_FRAMES = 1318


def font(sz):
    try:
        return ImageFont.truetype(FONT, sz)
    except Exception:
        return ImageFont.load_default()


def smootherstep(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * t * (t * (6 * t - 15) + 10)


def lerp(a, b, t):
    return a + (b - a) * t


def grad(img, top, bottom):
    """Vertical gradient into img (RGB)."""
    d = ImageDraw.Draw(img)
    w, h = img.size
    for y in range(h):
        t = y / max(h - 1, 1)
        c = tuple(int(lerp(top[i], bottom[i], t)) for i in range(3))
        d.line([(0, y), (w, y)], fill=c)
    return img


def cloud(d, x, y, s, col):
    for dx, dy, r in [(-1.2, 0, 0.55), (0, -0.25, 0.7), (1.2, 0, 0.55), (0, 0.15, 0.6)]:
        d.ellipse([x + dx * s - r * s, y + dy * s - r * s * 0.7,
                   x + dx * s + r * s, y + dy * s + r * s * 0.7], fill=col)


def hills(d, w, h, base_y, col1, col2):
    pts = [(0, base_y)]
    for x in range(0, w + 100, 100):
        pts.append((x, base_y - 60 - 90 * abs(math.sin(x * 0.004 + 1.0))))
    pts += [(w, base_y), (w, h), (0, h)]
    d.polygon(pts, fill=col1, outline=INK, width=4)
    pts = [(0, base_y + 40)]
    for x in range(0, w + 100, 120):
        pts.append((x, base_y + 40 - 40 - 60 * abs(math.sin(x * 0.006 + 2.0))))
    pts += [(w, base_y + 40), (w, h), (0, h)]
    d.polygon(pts, fill=col2, outline=INK, width=4)


def building(d, x0, y0, x1, y1, wall, roof=None):
    d.rectangle([x0, y0, x1, y1], fill=wall, outline=INK, width=6)
    if roof:
        d.polygon([(x0 - 20, y0), ((x0 + x1) // 2, y0 - 90), (x1 + 20, y0)],
                  fill=roof, outline=INK, width=6)


def windows(d, x0, y0, cols, rows, cw, ch, gap, lit=False):
    for r in range(rows):
        for c in range(cols):
            x = x0 + c * (cw + gap)
            y = y0 + r * (ch + gap)
            fill = (255, 214, 120) if lit else (120, 160, 200)
            d.rectangle([x, y, x + cw, y + ch], fill=fill, outline=INK, width=4)
            d.line([x + cw // 2, y, x + cw // 2, y + ch], fill=INK, width=3)


def sign(d, x0, y0, x1, y1, text, bg=(250, 240, 210), fg=INK, sz=64):
    d.rectangle([x0, y0, x1, y1], fill=bg, outline=INK, width=6)
    f = font(sz)
    # wrap text to fit
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if d.textlength(t, font=f) <= (x1 - x0 - 40):
            cur = t
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    th = sum(d.textbbox((0, 0), ln, font=f)[3] for ln in lines)
    y = y0 + (y1 - y0 - th) // 2
    for ln in lines:
        tw = d.textlength(ln, font=f)
        d.text(((x0 + x1 - tw) // 2, y), ln, font=f, fill=fg)
        y += d.textbbox((0, 0), ln, font=f)[3] + 8


def brick_pile(d, x0, y_base, n_cols, n_rows, bw=90, bh=42):
    for r in range(n_rows):
        for c in range(n_cols - (r % 2)):
            x = x0 + c * bw + (r % 2) * bw // 2
            y = y_base - (r + 1) * bh
            d.rectangle([x, y, x + bw - 6, y + bh - 6],
                        fill=(178, 74, 52), outline=INK, width=3)


# ---------------------------------------------------------------- character
def draw_man(pose="idle", mouth="closed", blink=False, scale=1.0):
    """Flat 2D character card (original design): white bean head, bowler hat,
    moustache, navy suit, stick limbs, ball hands. Returns RGBA image."""
    cw, ch = int(520 * scale), int(1150 * scale)
    img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    S = scale
    # legs (stick limbs)
    d.line([(260 * S, 700 * S), (220 * S, 1020 * S)], fill=INK, width=int(20 * S))
    d.line([(260 * S, 700 * S), (310 * S, 1020 * S)], fill=INK, width=int(20 * S))
    d.ellipse([190 * S, 1010 * S, 250 * S, 1045 * S], fill=INK)
    d.ellipse([290 * S, 1010 * S, 350 * S, 1045 * S], fill=INK)
    # body: narrow bean suit
    d.rounded_rectangle([170 * S, 480 * S, 350 * S, 730 * S], radius=90 * S,
                        fill=(42, 53, 80), outline=INK, width=int(8 * S))
    d.polygon([(235 * S, 500 * S), (285 * S, 500 * S), (260 * S, 580 * S)],
              fill=(250, 248, 240))
    d.line([(260 * S, 520 * S), (260 * S, 660 * S)], fill=(178, 40, 40), width=int(16 * S))
    d.polygon([(252 * S, 520 * S), (268 * S, 520 * S), (260 * S, 545 * S)],
              fill=(178, 40, 40))
    # arms by pose
    shoulder_l, shoulder_r = (185 * S, 520 * S), (335 * S, 520 * S)
    if pose == "hold_brick":
        arm_r = [(335 * S, 520 * S), (430 * S, 380 * S), (455 * S, 250 * S)]
        arm_l = [(185 * S, 520 * S), (150 * S, 640 * S), (170 * S, 730 * S)]
        brick = (455 * S, 195 * S)
    elif pose == "point":
        arm_r = [(335 * S, 520 * S), (440 * S, 470 * S), (520 * S, 470 * S)]
        arm_l = [(185 * S, 520 * S), (150 * S, 640 * S), (170 * S, 730 * S)]
        brick = None
    elif pose == "write":
        arm_r = [(335 * S, 520 * S), (380 * S, 640 * S), (360 * S, 720 * S)]
        arm_l = [(185 * S, 520 * S), (220 * S, 660 * S), (260 * S, 720 * S)]
        brick = None
    elif pose == "laugh":
        arm_r = [(335 * S, 520 * S), (430 * S, 430 * S), (470 * S, 330 * S)]
        arm_l = [(185 * S, 520 * S), (90 * S, 430 * S), (50 * S, 330 * S)]
        brick = None
    else:  # idle / carry
        arm_r = [(335 * S, 520 * S), (370 * S, 660 * S), (360 * S, 760 * S)]
        arm_l = [(185 * S, 520 * S), (150 * S, 660 * S), (160 * S, 760 * S)]
        brick = None
    for arm in (arm_l, arm_r):
        d.line(arm, fill=INK, width=int(18 * S), joint="curve")
    for hx, hy in (arm_l[-1], arm_r[-1]):
        d.ellipse([hx - 22 * S, hy - 22 * S, hx + 22 * S, hy + 22 * S],
                  fill=WHITE, outline=INK, width=int(6 * S))
    if brick:
        bx, by = brick
        d.rectangle([bx - 48 * S, by - 24 * S, bx + 48 * S, by + 24 * S],
                    fill=(178, 74, 52), outline=INK, width=int(6 * S))
    # head: white bean, slightly taller than wide
    d.ellipse([140 * S, 90 * S, 380 * S, 420 * S], fill=WHITE, outline=INK,
              width=int(10 * S))
    # shade crescent
    d.ellipse([300 * S, 180 * S, 380 * S, 400 * S], fill=(238, 225, 216))
    d.ellipse([140 * S, 90 * S, 380 * S, 420 * S], outline=INK, width=int(10 * S))
    # eyes
    for ex in (205 * S, 305 * S):
        if blink:
            d.line([(ex - 22 * S, 250 * S), (ex + 22 * S, 250 * S)], fill=INK,
                   width=int(8 * S))
        else:
            d.ellipse([ex - 20 * S, 225 * S, ex + 20 * S, 262 * S], fill=INK)
    # brows
    d.line([(180 * S, 205 * S), (230 * S, 195 * S)], fill=INK, width=int(10 * S))
    d.line([(285 * S, 195 * S), (335 * S, 205 * S)], fill=INK, width=int(10 * S))
    # moustache
    d.ellipse([215 * S, 300 * S, 305 * S, 330 * S], fill=INK)
    # mouth
    mx, my = 260 * S, 350 * S
    if mouth == "open":
        d.ellipse([mx - 28 * S, my - 12 * S, mx + 28 * S, my + 26 * S],
                  fill=(60, 20, 30), outline=INK, width=int(5 * S))
        d.rectangle([mx - 24 * S, my - 10 * S, mx + 24 * S, my + 2 * S],
                    fill=(250, 248, 240))
    elif mouth == "smile":
        d.arc([mx - 30 * S, my - 18 * S, mx + 30 * S, my + 22 * S],
              start=10, end=170, fill=INK, width=int(8 * S))
    elif mouth == "laugh":
        d.ellipse([mx - 34 * S, my - 14 * S, mx + 34 * S, my + 34 * S],
                  fill=(60, 20, 30), outline=INK, width=int(5 * S))
        d.ellipse([mx - 20 * S, my + 8 * S, mx + 20 * S, my + 28 * S],
                  fill=(216, 74, 92))
    else:  # closed
        d.line([(mx - 26 * S, my), (mx + 26 * S, my)], fill=INK, width=int(7 * S))
    # bowler hat (the one accessory)
    d.ellipse([120 * S, 105 * S, 400 * S, 155 * S], fill=INK)
    d.pieslice([165 * S, -10 * S, 355 * S, 160 * S], start=180, end=360, fill=INK)
    d.rectangle([165 * S, 95 * S, 355 * S, 115 * S], fill=(60, 50, 60))
    return img


# ---------------------------------------------------------------- scenes
DAY = ((135, 206, 235), (240, 244, 220), (90, 140, 90), (60, 110, 60))
SUNSET = ((250, 140, 80), (120, 70, 130), (110, 80, 90), (70, 50, 80))
NIGHT = ((20, 30, 70), (70, 60, 110), (40, 50, 80), (25, 35, 60))


def base_scene(scene, t01):
    """Draw the set for one shot at 1.3x. t01 = progress through the shot."""
    img = Image.new("RGB", (BW, BH))
    d = ImageDraw.Draw(img)
    if scene in ("wagon_ferry_sunset", "timelapse_bank"):
        sky, hor, g1, g2 = SUNSET
    elif scene in ("postmaster_night", "bank_night", "telegram"):
        sky, hor, g1, g2 = NIGHT
    else:
        sky, hor, g1, g2 = DAY
    if scene == "timelapse_bank":
        # locked time-lapse: sky grades day -> sunset across the shot
        sky = tuple(int(lerp(DAY[0][i], SUNSET[0][i], t01)) for i in range(3))
        hor = tuple(int(lerp(DAY[1][i], SUNSET[1][i], t01)) for i in range(3))
    grad(img, sky, hor)
    d = ImageDraw.Draw(img)
    if scene in ("postmaster_night", "bank_night"):
        d.ellipse([BW - 320, 120, BW - 120, 320], fill=(235, 230, 200))
    elif scene == "wagon_ferry_sunset":
        d.ellipse([BW // 2 - 130, 180, BW // 2 + 130, 440], fill=(255, 190, 90))
    else:
        d.ellipse([BW - 340, 140, BW - 160, 320], fill=(255, 240, 170))
    cloud(d, BW * 0.25, 260, 130, (255, 255, 255, 255) if scene not in
          ("postmaster_night", "bank_night") else (140, 130, 180))
    cloud(d, BW * 0.7, 420, 110, (255, 255, 255, 255))
    if scene not in ("desk_math", "wrap_crate", "telegram", "postmaster_night",
                     "map_sign", "freight_sign", "bank_sign"):
        hills(d, BW, BH, BH * 0.62, g1, g2)
    # ground
    ground = (150, 110, 70) if scene in ("wagon_ferry_sunset",) else \
        (60, 70, 90) if scene in ("postmaster_night", "bank_night") else \
        (120, 95, 60) if scene in ("desk_math", "wrap_crate") else (110, 150, 90)
    d.rectangle([0, BH * 0.62, BW, BH], fill=ground, outline=INK, width=4)

    if scene == "post_office_day":
        building(d, 180, 700, BW - 180, 1500, (200, 170, 130), roof=(150, 60, 50))
        sign(d, 300, 780, BW - 300, 940, "POST OFFICE", sz=72)
        d.rectangle([BW // 2 - 110, 1150, BW // 2 + 110, 1500],
                    fill=(90, 60, 40), outline=INK, width=6)
        windows(d, 280, 1000, 2, 1, 130, 150, 120)
        windows(d, BW - 540, 1000, 2, 1, 130, 150, 120)
        brick_pile(d, 150, 1560, 5, 3)
    elif scene == "town_laugh":
        for bx in (120, BW - 420):
            building(d, bx, 850, bx + 300, 1500, (190, 160, 120), roof=(120, 70, 60))
        d.rectangle([0, 1500, BW, BH], fill=(140, 120, 90))
    elif scene == "map_sign":
        d.rectangle([BW // 2 - 40, 900, BW // 2 + 40, 1700], fill=(90, 60, 40),
                    outline=INK, width=6)
        sign(d, 120, 500, BW - 120, 900, "SALT LAKE CITY 150 MILES", sz=80)
        d.polygon([(BW // 2 + 300, 700), (BW // 2 + 480, 700), (BW // 2 + 300, 800)],
                  fill=(178, 40, 40), outline=INK)
    elif scene == "freight_sign":
        sign(d, 140, 420, BW - 140, 760, "FREIGHT 15c A BRICK", sz=84)
        # wagon
        d.rectangle([220, 1150, BW - 220, 1380], fill=(120, 80, 50), outline=INK, width=6)
        for wx in (380, BW - 380):
            d.ellipse([wx - 90, 1360, wx + 90, 1540], fill=(60, 45, 40),
                      outline=INK, width=6)
        brick_pile(d, 300, 1150, 8, 2)
    elif scene == "desk_math":
        d.rectangle([0, 0, BW, BH], fill=(90, 70, 55))
        d.rectangle([150, 1250, BW - 150, 1450], fill=(120, 80, 50), outline=INK, width=6)
        d.rectangle([300, 1100, 700, 1250], fill=(250, 240, 210), outline=INK, width=4)
        d.rectangle([750, 1120, 1050, 1250], fill=(250, 240, 210), outline=INK, width=4)
        d.ellipse([BW - 420, 700, BW - 220, 900], fill=(255, 220, 120),
                  outline=INK, width=5)
    elif scene == "wrap_crate":
        d.rectangle([0, 0, BW, BH], fill=(110, 85, 65))
        d.rectangle([120, 1200, BW - 120, 1500], fill=(150, 105, 65), outline=INK, width=6)
        d.rectangle([BW // 2 - 260, 950, BW // 2 + 260, 1200],
                    fill=(178, 74, 52), outline=INK, width=6)
        d.rectangle([BW // 2 - 200, 900, BW // 2 + 200, 950],
                    fill=(250, 240, 210), outline=INK, width=4)
        d.rectangle([250, 1250, 550, 1420], fill=(180, 140, 90), outline=INK, width=5)
    elif scene == "train_day":
        d.rectangle([0, 1450, BW, 1560], fill=(80, 70, 70), outline=INK, width=4)
        d.rectangle([150, 1000, 650, 1450], fill=(40, 45, 55), outline=INK, width=6)
        d.rectangle([650, 1100, BW - 150, 1450], fill=(150, 60, 50), outline=INK, width=6)
        d.ellipse([250, 1080, 400, 1230], fill=(255, 220, 120), outline=INK, width=5)
        for wx in (300, 550, 800, 1050):
            d.ellipse([wx - 70, 1430, wx + 70, 1570], fill=INK)
        brick_pile(d, 700, 1100, 4, 2, bw=80, bh=38)
        cloud(d, 300, 700, 120, (255, 255, 255))
    elif scene == "narrow_gauge":
        hills(d, BW, BH, BH * 0.55, (90, 80, 110), (70, 60, 90))
        d.rectangle([0, 1500, BW, 1600], fill=(80, 70, 70), outline=INK, width=4)
        d.rectangle([300, 1250, 750, 1500], fill=(50, 55, 65), outline=INK, width=6)
        d.rectangle([750, 1320, 1100, 1500], fill=(150, 60, 50), outline=INK, width=6)
        for wx in (420, 650, 900):
            d.ellipse([wx - 60, 1480, wx + 60, 1600], fill=INK)
    elif scene == "wagon_ferry_sunset":
        d.rectangle([0, 1250, BW, BH], fill=(70, 90, 140))
        d.rectangle([200, 1150, BW - 200, 1300], fill=(120, 85, 55), outline=INK, width=6)
        d.rectangle([350, 950, 650, 1150], fill=(150, 105, 65), outline=INK, width=5)
        brick_pile(d, 700, 1150, 4, 2, bw=80, bh=38)
    elif scene == "postmaster_night":
        d.rectangle([0, 0, BW, BH], fill=(40, 45, 70))
        d.ellipse([BW // 2 - 100, 300, BW // 2 + 100, 500],
                  fill=(255, 220, 120), outline=INK, width=5)
        brick_pile(d, 120, 1700, 6, 4)
        brick_pile(d, BW - 700, 1700, 5, 3)
        d.rectangle([BW // 2 - 300, 1300, BW // 2 + 300, 1450],
                    fill=(120, 85, 55), outline=INK, width=6)
    elif scene == "telegram":
        d.rectangle([0, 0, BW, BH], fill=(35, 40, 65))
        sign(d, 120, 450, BW - 120, 1150,
             "WASHINGTON NO MORE THAN 200 POUNDS A DAY", sz=88)
    elif scene == "timelapse_bank":
        # brick pile shrinks as the bank grows (locked shot, t01 drives it)
        pile_rows = max(1, int(6 * (1 - t01)))
        brick_pile(d, 200, 1650, 7, pile_rows)
        bh_h = int(lerp(0, 750, t01))
        if bh_h > 40:
            building(d, BW - 900, 1500 - bh_h, BW - 200, 1500,
                     (178, 74, 52), roof=(120, 50, 40))
            sign(d, BW - 860, 1500 - bh_h + 60, BW - 240, 1500 - bh_h + 180,
                 "BANK", sz=64)
    elif scene == "bank_night":
        building(d, 200, 650, BW - 200, 1500, (178, 74, 52), roof=(120, 50, 40))
        sign(d, 320, 720, BW - 320, 880, "BANK OF VERNAL", sz=72)
        windows(d, 320, 1000, 3, 2, 130, 150, 110, lit=True)
        d.rectangle([BW // 2 - 110, 1150, BW // 2 + 110, 1500],
                    fill=(90, 60, 40), outline=INK, width=6)
    elif scene == "bank_sign":
        building(d, 150, 500, BW - 150, 1400, (178, 74, 52), roof=(120, 50, 40))
        sign(d, 220, 580, BW - 220, 900, "PARCEL POST BANK", sz=84)
        windows(d, 300, 1000, 3, 1, 130, 150, 110, lit=True)
    return img


# shot placement: (x_frac, y_frac, card_scale, pose) for the man, per shot id
PLACEMENT = {
    1: (0.50, 0.72, 0.62, "hold_brick"),
    2: (0.50, 0.72, 0.75, "laugh"),
    3: (0.30, 0.74, 0.85, "point"),
    4: (0.50, 0.60, 0.00, "idle"),   # no man: sign INSERT
    5: (0.50, 0.72, 0.75, "write"),
    6: (0.50, 0.60, 0.00, "idle"),   # no man: hands INSERT
    7: (0.50, 0.60, 0.00, "idle"),   # no man: train WS
    8: (0.50, 0.60, 0.00, "idle"),   # no man: landscape WS
    9: (0.50, 0.60, 0.00, "idle"),   # no man: wagon WS
    10: (0.50, 0.72, 0.75, "idle"),
    11: (0.50, 0.60, 0.00, "idle"),  # no man: telegram INSERT
    12: (0.50, 0.60, 0.00, "idle"),  # no man: timelapse WS
    13: (0.50, 0.72, 0.65, "idle"),
    14: (0.50, 0.74, 0.85, "idle"),
}
# camera zoom per shot: (z_start, z_end, pan_x_start, pan_x_end) in frame widths
CAMERA = {
    1: (1.00, 1.08, 0.00, 0.00), 2: (1.02, 1.02, -0.02, 0.02),
    3: (1.00, 1.07, 0.00, 0.00), 4: (1.02, 1.02, 0.00, 0.01),
    5: (1.00, 1.06, 0.00, 0.00), 6: (1.02, 1.02, 0.00, -0.02),
    7: (1.08, 1.00, 0.00, 0.00), 8: (1.02, 1.02, -0.02, 0.02),
    9: (1.00, 1.07, 0.00, 0.00), 10: (1.02, 1.02, 0.00, 0.00),
    11: (1.00, 1.10, 0.00, 0.00), 12: (1.00, 1.00, 0.00, 0.00),
    13: (1.07, 1.00, 0.00, 0.00), 14: (1.00, 1.06, 0.00, 0.00),
}


def caption_chunks(timed):
    """Group word timings into 1-2 word caption chunks."""
    chunks, i = [], 0
    while i < len(timed):
        n = 2 if i + 1 < len(timed) else 1
        grp = timed[i:i + n]
        chunks.append({"text": " ".join(g["w"] for g in grp),
                       "s": grp[0]["s"], "e": grp[-1]["e"]})
        i += n
    return chunks


def draw_caption(img, text):
    d = ImageDraw.Draw(img, "RGBA")
    f = font(92)
    tw = d.textlength(text, font=f)
    x, y = (W - tw) // 2, int(H * 0.70)
    for dx, dy in [(-4, 0), (4, 0), (0, -4), (0, 4), (-3, -3), (3, 3), (-3, 3), (3, -3)]:
        d.text((x + dx, y + dy), text, font=f, fill=(0, 0, 0))
    d.text((x, y), text, font=f, fill=(255, 255, 255))


def part_range(part=None, frames=None):
    """Return (start, end_exclusive) for --part N (1-20) or --frames A-B
    (inclusive). None/None = the whole short."""
    if part is not None:
        if part not in PART_RANGES:
            raise ValueError(f"--part must be 1-20, got {part}")
        return PART_RANGES[part]
    if frames:
        a, b = frames.split("-")
        return int(a), int(b) + 1
    return 0, TOTAL_FRAMES


def render(script_path, music_path, out_path, test=False, part=None, frames=None):
    data = json.load(open(script_path))
    fps = data["format"]["fps"]
    dur = data["duration_s"]
    shots = data["shots"]
    timed = data["word_timings"]
    chunks = caption_chunks(timed)
    start_frame, end_frame = part_range(part, frames)
    if test:
        n_frames = min(24, end_frame - start_frame)
    else:
        n_frames = end_frame - start_frame
    tw, th = (270, 480) if test else (W, H)

    # pre-draw character cards: pose x mouth(open/closed) x blink
    cards = {}
    for pose in ("idle", "hold_brick", "point", "write", "laugh"):
        for mouth in ("closed", "open", "smile", "laugh"):
            for blink in (False, True):
                cards[(pose, mouth, blink)] = draw_man(pose, mouth, blink)

    # pre-draw shot backgrounds (timelapse redrawn per frame below)
    bg = {}
    for sh in shots:
        if sh["scene"] != "timelapse_bank":
            bg[sh["id"]] = base_scene(sh["scene"], 0.5)

    # Parts are VIDEO-ONLY: the music bed is added once by the join script.
    # Adding it per part would restart the bed 20 times.
    add_music = bool(music_path and os.path.exists(music_path)
                     and not test and part is None and frames is None)
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{tw}x{th}", "-r", str(fps), "-i", "-"]
    if add_music:
        cmd += ["-i", music_path, "-filter:a", "volume=0.18", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
            "-preset", "medium", "-movflags", "+faststart"]
    if add_music:
        cmd += ["-c:a", "aac", "-b:a", "128k"]
    cmd += [out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for i in range(n_frames):
        fi = start_frame + i  # ABSOLUTE frame: keeps mouth/blink/shot phase identical to a full render
        t = fi / fps
        sh = next(s for s in shots if s["s"] <= t < s["e"] or
                  (s is shots[-1] and t >= s["s"]))
        local = (t - sh["s"]) / max(sh["e"] - sh["s"], 0.01)
        if sh["scene"] == "timelapse_bank":
            frame_bg = base_scene("timelapse_bank", local)
        else:
            frame_bg = bg[sh["id"]]
        # camera: eased move over first 40%, then slow hold drift
        z0, z1, px0, px1 = CAMERA[sh["id"]]
        e = smootherstep(local / 0.4) if local < 0.4 else 1.0
        z = lerp(z0, z1, e)
        pan = lerp(px0, px1, e)
        cw, chh = BW / z, BH / z
        cx = BW / 2 + pan * BW
        cy = BH / 2
        box = (int(cx - cw / 2), int(cy - chh / 2),
               int(cx + cw / 2), int(cy + chh / 2))
        frame = frame_bg.crop(box).resize((W, H), Image.LANCZOS)
        # character: breathing + blink + mouth chatter on 2s
        xf, yf, sc, pose = PLACEMENT[sh["id"]]
        if sc > 0:
            breath = 1.0 + 0.012 * math.sin(2 * math.pi * t / 3.1 + sh["id"])
            mouth = "open" if (fi // 2) % 2 == 0 else "closed"
            if pose == "laugh":
                mouth = "laugh"
            blink = (fi % 72) < 4
            card = cards[(pose, mouth, blink)]
            cw2, ch2 = int(card.width * sc * breath), int(card.height * sc * breath)
            card2 = card.resize((cw2, ch2), Image.LANCZOS)
            # gentle head/body drift (moving hold, never dead still)
            drift = int(6 * math.sin(2 * math.pi * t / 4.1 + sh["id"]))
            frame.paste(card2, (int(xf * W - cw2 / 2 + drift),
                                int(yf * H - ch2 + drift // 2)), card2)
        # caption chunk for this time
        for c in chunks:
            if c["s"] <= t < c["e"]:
                draw_caption(frame, c["text"])
                break
        if test:
            frame = frame.resize((tw, th), Image.LANCZOS)
        proc.stdin.write(frame.tobytes())
        if fi % 240 == 0:
            print(f"frame {fi}/{end_frame} shot {sh['id']}", flush=True)
    proc.stdin.close()
    proc.wait()
    print("ffmpeg exit", proc.returncode, "->", out_path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", default="script.json")
    ap.add_argument("--music", default="music_bed.wav")
    ap.add_argument("--out", required=True)
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--part", type=int, default=None,
                    help="part number 1-20 (see PART_RANGES); video-only, no music")
    ap.add_argument("--frames", default=None,
                    help="explicit range A-B inclusive, e.g. 396-461; video-only, no music")
    a = ap.parse_args()
    render(a.script, a.music, a.out, test=a.test, part=a.part, frames=a.frames)
