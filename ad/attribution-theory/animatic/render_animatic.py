#!/usr/bin/env python3
"""Render the IRON MIND 'Change the Story' timing animatic (1080x1920, 30fps, 88s).

A 2D motion-graphics animatic: shot labels, stand-in silhouettes, on-screen text,
burned-in captions, a synthesised music bed and SFX. No voiceover, not the final film.

Usage:  python3 render_animatic.py [output_dir]
Needs:  Pillow, numpy, ffmpeg on PATH, Inter font (falls back to DejaVu).
Writes: iron-mind-attribution-animatic.mp4 and captions.srt into output_dir.
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, DUR = 1080, 1920, 30, 88.0
ORANGE = (223, 100, 55)
WHITE = (245, 245, 245)
GREY = (170, 172, 176)
CHAR = (30, 30, 30)

OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), ".."))


def font(name, size):
    for p in (f"/usr/share/fonts/opentype/inter/{name}.otf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


F = {
    "cap": font("Inter-Bold", 50), "thought": font("Inter-MediumItalic", 50),
    "big": font("InterDisplay-Black", 104), "mid": font("Inter-Bold", 56),
    "small": font("Inter-SemiBold", 30), "tiny": font("Inter-Medium", 26),
    "label": font("Inter-Bold", 30), "end": font("InterDisplay-Bold", 76),
    "brand": font("InterDisplay-Black", 88),
}

# ---------------------------------------------------------------- timeline
SHOTS = [  # start, end, shot id, description shown in the slate
    (0.0, 3.5, "1.1", "Kitchen, dusk. Adam pushes the book away."),
    (3.5, 5.5, "1.2", "Floodlit pitch. Penalty hits the post."),
    (5.5, 7.5, "1.3", "Classroom. Wrong answer, hand lowers."),
    (7.5, 10.5, "1.4", "Corridor. Confident kids in focus, Adam soft."),
    (10.5, 15.0, "1.5", "Kitchen push-in. Mum pauses in doorway."),
    (15.0, 18.0, "2.1", "FREEZE. Dust motes stop. Text stamps in."),
    (18.0, 23.0, "2.2", "Words harden into iron blocks on his shoulders."),
    (23.0, 30.0, "2.3", "Split screen: two explanations."),
    (30.0, 34.0, "3.1", "The cycle draws itself."),
    (34.0, 40.0, "3.2", "Loop repeats, faster; the groove deepens."),
    (40.0, 45.0, "3.3", "Bedroom. He looks at the boots, leaves them."),
    (45.0, 47.0, "4.1", "MATCH CUT boots > gym floor. Coach at eye level."),
    (47.0, 52.5, "4.2", "Over-shoulder. Coach listens."),
    (52.5, 56.0, "4.3", "ECU journal: 'AFTER A SETBACK'."),
    (56.0, 58.5, "4.4", "Agility drill. Clips a rung. Pauses, exhales."),
    (58.5, 62.0, "4.5", "CU face. Thought settles."),
    (62.0, 65.0, "4.6", "Second attempt, clean. Small nod, fist bump."),
    (65.0, 68.0, "5.1", "SAME kitchen frame as 1.1, now golden hour."),
    (68.0, 71.0, "5.2", "Crosses out, pauses, tries a new approach."),
    (71.0, 74.0, "5.3", "Mum in doorway, chooses not to step in."),
    (74.0, 80.0, "5.4", "He asks for help. She sits beside him."),
    (80.0, 82.0, "6.1", "Orange light-leak dissolve to charcoal."),
    (82.0, 88.0, "6.2", "End card. Hold 2s+."),
]
SCENES = [(0, 15, "SCENE 1 · I'M JUST NOT GOOD ENOUGH"), (15, 30, "SCENE 2 · THE PSYCHOLOGY"),
          (30, 45, "SCENE 3 · THE CYCLE"), (45, 65, "SCENE 4 · THE IRON MIND APPROACH"),
          (65, 80, "SCENE 5 · THE CHANGE"), (80, 88, "SCENE 6 · CALL TO ACTION")]

CAPTIONS = [  # start, end, text  (VO = narrator; others labelled)
    (1.5, 3.8, "ADAM (internal): I'm just not clever enough."),
    (4.0, 8.0, "Sometimes, the biggest thing holding your child back isn't their ability."),
    (8.4, 13.2, "It's the explanation they give themselves when things go wrong."),
    (16.5, 22.0, "In psychology, Attribution Theory helps us understand how we explain our successes and failures."),
    (22.4, 27.5, "And those explanations can influence what we believe we're capable of."),
    (30.5, 36.6, "When a young person starts seeing setbacks as proof that they aren't capable, they may stop trying."),
    (37.0, 44.3, "Not because they don't care, but because they've started to believe that trying won't make a difference."),
    (46.0, 47.8, "COACH: What happened?"),
    (49.0, 52.4, "At Iron Mind, we combine practical mentoring with physical challenges"),
    (52.5, 55.9, "COACH: What was within your control?"),
    (56.0, 58.4, "COACH: What could you do differently next time?"),
    (58.5, 61.9, "ADAM (internal): I didn't get it right today. But I know what I can work on."),
    (62.0, 65.0, "...to help young people reflect, take ownership, and develop more useful ways of responding to setbacks."),
    (65.5, 68.4, "The goal isn't to make every challenge easy."),
    (68.6, 74.0, "It's to help young people understand their choices, build confidence through action,"),
    (74.0, 76.0, "ADAM: Mum, can you check this bit with me?"),
    (76.0, 79.8, "...and recognise that one setback doesn't define who they are."),
    (81.5, 84.2, "Help them build the mindset to face what's next."),
    (84.4, 87.0, "Discover Iron Mind mentoring."),
]

THOUGHTS = [  # start, end, text, (x, y) as fractions
    (3.6, 15.0, "“I'm rubbish at this.”", (0.30, 0.12)),
    (5.6, 15.0, "“I always mess things up.”", (0.68, 0.19)),
    (7.6, 15.0, "“What's the point of trying?”", (0.40, 0.26)),
]


# ---------------------------------------------------------------- helpers
def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def fade(t, s, e, f=0.35):
    return ease((t - s) / f) * ease((e - t) / f)


def mix(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def wrap(draw, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=fnt) <= maxw:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def text_c(img, xy, text, fnt, fill, alpha=1.0, maxw=900, spacing=12):
    """Centred, wrapped text drawn with alpha onto img (RGBA overlay)."""
    if alpha <= 0.01:
        return
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    lines = wrap(d, text, fnt, maxw)
    lh = fnt.size + spacing
    y = xy[1] - lh * len(lines) / 2
    for ln in lines:
        d.text((xy[0] - d.textlength(ln, font=fnt) / 2, y), ln, font=fnt, fill=fill + (int(255 * alpha),))
        y += lh
    img.alpha_composite(layer)


# Grade keyframes: (time, top colour, bottom colour)
GRADE = [(0, (34, 44, 52), (12, 16, 20)), (15, (28, 34, 44), (8, 10, 14)), (30, (20, 24, 30), (6, 7, 9)),
         (45, (52, 50, 48), (20, 19, 18)), (65, (92, 64, 40), (34, 22, 14)), (80, (30, 30, 30), (0, 0, 0)),
         (88, (30, 30, 30), (0, 0, 0))]
_grad = np.linspace(0, 1, H)[:, None, None]


def background(t):
    for (t0, a0, b0), (t1, a1, b1) in zip(GRADE, GRADE[1:]):
        if t0 <= t <= t1:
            k = ease((t - t0) / max(0.001, min(2.5, t1 - t0))) if t - t0 < 2.5 else 1.0
            top, bot = np.array(mix(a0, a1, k)), np.array(mix(b0, b1, k))
            break
    arr = (top * (1 - _grad) + bot * _grad).astype(np.uint8)
    arr = np.broadcast_to(arr, (H, W, 3))
    return Image.fromarray(np.ascontiguousarray(arr)).convert("RGBA")


def boy(d, cx, cy, s=1.0, slump=0.0, col=(120, 128, 136), look=0.0):
    """Stand-in silhouette: head + shoulders. slump 0..1 drops head/shoulders."""
    hy = cy - 150 * s + 40 * slump * s
    d.rounded_rectangle([cx - 120 * s, cy - 60 * s + 25 * slump * s, cx + 120 * s, cy + 220 * s],
                        radius=int(90 * s), fill=col)
    d.ellipse([cx - 62 * s + look * 20, hy - 62 * s, cx + 62 * s + look * 20, hy + 62 * s], fill=col)


def table(d, y, col=(60, 66, 72)):
    d.rectangle([90, y, W - 90, y + 18], fill=col)


def book(d, x, y, open_=0.0, col=(220, 220, 215)):
    d.rectangle([x - 90, y - 12, x + 90, y], fill=col)
    d.line([x, y - 14, x, y], fill=(150, 60, 50), width=3)


# ---------------------------------------------------------------- scenes
def scene1(img, d, t):
    cx, cy = W // 2, int(H * 0.47)
    sid = next(s for s in SHOTS if s[0] <= t < s[1])[2]
    if sid in ("1.1", "1.5"):
        table(d, cy + 120)
        bx = W // 2 + (0 if t < 1.2 else -min(140, (t - 1.2) * 160)) if sid == "1.1" else W // 2 - 140
        book(d, int(bx + 0), cy + 118)
        boy(d, cx, cy, slump=ease((t - 1.0) / 2.0) if sid == "1.1" else 0.8)
        if sid == "1.5":  # mum, out of focus, in doorway
            a = fade(t, 11.5, 15.2, 1.0)
            d.rounded_rectangle([W - 240, cy - 420, W - 150, cy - 40], radius=40, fill=mix((34, 44, 52), (70, 76, 84), a))
    elif sid == "1.2":
        d.rectangle([140, cy - 380, W - 140, cy - 370], fill=(200, 200, 200))
        d.rectangle([140, cy - 380, 150, cy - 120], fill=(200, 200, 200))
        d.rectangle([W - 150, cy - 380, W - 140, cy - 120], fill=(200, 200, 200))
        k = ease((t - 3.7) / 0.6)
        bx, by = lerp(cx, W - 150, k), lerp(cy + 260, cy - 300, k)
        if t > 4.3:
            bx, by = W - 150 - (t - 4.3) * 120, cy - 300 + (t - 4.3) * 300
        d.ellipse([bx - 26, by - 26, bx + 26, by + 26], fill=WHITE)
        boy(d, cx - 40, cy + 380, s=0.8, slump=ease((t - 4.5) / 0.6))
    elif sid == "1.3":
        d.rectangle([180, cy - 300, W - 180, cy - 80], outline=(90, 96, 104), width=6)
        boy(d, cx, cy + 140, slump=ease((t - 6.4) / 0.6))
        hand_y = lerp(cy - 140, cy + 60, ease((t - 6.4) / 0.6))
        d.rounded_rectangle([cx + 130, hand_y, cx + 165, hand_y + 160], radius=16, fill=(120, 128, 136))
    elif sid == "1.4":
        for i, x in enumerate((250, 430, 620, 800)):
            boy(d, x, cy - 120 + (i % 2) * 20, s=0.55, col=(150, 156, 164), look=math.sin(t * 6 + i) * 0.5)
        blur = Image.new("RGBA", img.size, (0, 0, 0, 0))
        boy(ImageDraw.Draw(blur), 260, cy + 360, s=1.2, slump=0.6, col=(70, 76, 82, 230))
        img.alpha_composite(blur)
    first = t < 3.8
    if first:
        text_c(img, (W // 2, int(H * 0.22)), "“I'm just not clever enough.”", F["thought"], GREY,
               fade(t, 1.3, 3.9, 0.4))
    for s, e, txt, (fx, fy) in THOUGHTS:
        if s <= t <= e:
            drift = (t - s) * 6
            text_c(img, (int(W * fx), int(H * fy - drift)), txt, F["thought"], GREY, fade(t, s, e, 0.6) * 0.85, maxw=600)


def scene2(img, d, t):
    cx, cy = W // 2, int(H * 0.50)
    if t < 23:
        table(d, cy + 120, (52, 58, 66))
        boy(d, cx, cy, slump=0.8 + 0.2 * ease((t - 19) / 1.5))
        # suspended dust motes
        rng = np.random.default_rng(3)
        for x, y in rng.uniform([100, 300], [W - 100, cy], (40, 2)):
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(150, 160, 170))
        drop = ease((t - 18.2) / 1.6)
        if t < 18.2:
            k = ease((t - 15.4) / 0.25)
            text_c(img, (cx, int(H * 0.25)), "I'M NOT\nGOOD ENOUGH".replace("\n", " "), F["big"], WHITE, k, maxw=760)
        else:
            y0 = lerp(H * 0.20, cy - 340, drop)
            for i, w in enumerate(("I'M NOT", "GOOD", "ENOUGH")):
                tw = d.textlength(w, font=F["mid"]) + 50
                y = y0 + i * 86
                d.rectangle([cx - tw / 2, y, cx + tw / 2, y + 80], fill=(48, 48, 50), outline=(90, 90, 92), width=3)
                d.text((cx - tw / 2 + 25, y + 8), w, font=F["mid"], fill=(200, 200, 200))
    else:
        a = ease((t - 23) / 0.8)
        d.rectangle([W // 2, 0, W, H], fill=mix((20, 24, 30), (58, 48, 40), a))
        d.line([W // 2, 260, W // 2, H - 380], fill=(90, 90, 90), width=2)
        lx, rx, by = W // 4, 3 * W // 4, int(H * 0.50)
        boy(d, lx, by, s=0.6, slump=1.0)
        lift = ease((t - 24.5) / 1.5)
        boy(d, rx, by, s=0.6, slump=1.0 - 0.6 * lift, col=(150, 140, 130))
        for x, yoff, c in ((lx, 0, (48, 48, 50)), (rx, -40 * lift, mix((48, 48, 50), (140, 110, 90), lift))):
            for i in range(3):
                d.rectangle([x - 70, by - 230 + yoff + i * 26 - 40, x + 70, by - 230 + yoff + i * 26 - 18], fill=c)
        text_c(img, (lx, int(H * 0.27)), "“I failed because I'm stupid.”", F["thought"], GREY, ease((t - 23.6) / 0.6), maxw=440)
        text_c(img, (rx, int(H * 0.27)), "“I struggled because I wasn't prepared this time.”",
               F["thought"], WHITE, ease((t - 24.4) / 0.6), maxw=440)
        text_c(img, (lx, int(H * 0.62)), "PERMANENT", F["label"], (150, 150, 150), ease((t - 26) / 0.5))
        text_c(img, (lx, int(H * 0.645)), "OUT OF MY CONTROL", F["tiny"], (130, 130, 130), ease((t - 26.3) / 0.5))
        text_c(img, (rx, int(H * 0.62)), "CHANGEABLE", F["label"], ORANGE, ease((t - 26.6) / 0.5))
        text_c(img, (rx, int(H * 0.645)), "WITHIN MY CONTROL", F["tiny"], (230, 200, 180), ease((t - 26.9) / 0.5))


NODES = ["SETBACK", "NEGATIVE\nEXPLANATION", "LOWER\nCONFIDENCE", "AVOIDANCE"]


def scene3(img, d, t):
    cx, cy, R = W // 2, int(H * 0.40), 300
    if t < 40:
        draw = ease((t - 30) / 2.5)
        thick = int(4 + 10 * ease((t - 34) / 6))
        d.arc([cx - R, cy - R, cx + R, cy + R], -90, -90 + 360 * draw, fill=(200, 200, 200), width=thick)
        # travelling dot, speeding up
        if t > 32.5:
            u = t - 32.5
            ang = -90 + 360 * (u / 2.2 + 0.08 * u * u / 2.2)
            px, py = cx + R * math.cos(math.radians(ang)), cy + R * math.sin(math.radians(ang))
            d.ellipse([px - 14, py - 14, px + 14, py + 14], fill=WHITE)
        for i, name in enumerate(NODES):
            ang = math.radians(-90 + 90 * i)
            nx, ny = cx + R * math.cos(ang), cy + R * math.sin(ang)
            a = ease((t - 30.4 - i * 0.6) / 0.4)
            if a > 0:
                d.rounded_rectangle([nx - 170, ny - 62, nx + 170, ny + 62], radius=18, fill=(30, 30, 30),
                                    outline=(200, 200, 200), width=3)
                lines = name.split("\n")
                for j, ln in enumerate(lines):
                    tw = d.textlength(ln, font=F["label"])
                    d.text((nx - tw / 2, ny - 18 * len(lines) + j * 36), ln, font=F["label"], fill=WHITE)
    else:
        floor = int(H * 0.60)
        d.rectangle([0, floor, W, floor + 4], fill=(50, 54, 60))
        d.rectangle([110, floor - 520, 300, floor], outline=(60, 64, 70), width=6)  # door
        # boots with orange rim
        for x in (200, 290):
            d.rounded_rectangle([x - 40, floor - 60, x + 50, floor], radius=18, fill=(14, 14, 14))
            d.line([x - 30, floor - 30, x + 40, floor - 30], fill=ORANGE, width=5)
        turn = ease((t - 42.2) / 1.0)
        boy(d, 740, floor - 300, s=0.9, slump=0.5, look=-1 + 2 * turn)
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        g = ImageDraw.Draw(glow)
        if t > 42.8:  # phone light
            g.ellipse([700, floor - 360, 860, floor - 200], fill=(90, 130, 200, 70))
        img.alpha_composite(glow)


def scene4(img, d, t):
    floor = int(H * 0.55)
    d.rectangle([0, floor, W, H], fill=(24, 24, 24))
    d.rectangle([W - 300, 560, W - 120, 640], fill=mix((40, 40, 40), ORANGE, 0.55))  # wall graphic
    sid = next(s for s in SHOTS if s[0] <= t < s[1])[2]
    if sid in ("4.1", "4.2"):
        d.rectangle([300, floor - 140, 520, floor], fill=(60, 60, 60))  # plyo box
        boy(d, 410, floor - 330, s=0.8, slump=0.4, col=(110, 110, 112))
        boy(d, 720, floor - 260, s=0.95, col=(70, 70, 72))  # coach crouched, eye level
        d.ellipse([705, floor - 470, 790, floor - 455], fill=ORANGE)  # chest logo hint
    elif sid == "4.3":
        d.rounded_rectangle([130, 330, W - 130, 1130], radius=20, fill=(240, 236, 228))
        d.text((190, 380), "AFTER A SETBACK", font=F["mid"], fill=(30, 30, 30))
        prompts = ["1. What happened?", "2. What was within my control?", "3. What will I do differently next time?"]
        for i, p in enumerate(prompts):
            d.text((190, 500 + i * 160), p, font=F["small"], fill=(80, 80, 80))
        hand = "Didn't warm up properly. Rushed it."
        n = int(len(hand) * clamp((t - 53.6) / 1.8))
        d.text((190, 875), hand[:n], font=F["thought"], fill=(40, 40, 40))
    elif sid in ("4.4", "4.6"):
        for i in range(7):
            x = 160 + i * 115
            d.rectangle([x, floor + 20, x + 8, floor + 130], fill=ORANGE if sid == "4.6" else (140, 140, 140))
        d.line([160, floor + 20, 860, floor + 20], fill=(140, 140, 140), width=6)
        d.line([160, floor + 130, 860, floor + 130], fill=(140, 140, 140), width=6)
        if sid == "4.4":
            px = lerp(180, 520, ease((t - 56.0) / 1.1))
            stumble = 30 * ease((t - 57.0) / 0.2) if t < 58 else 30
            boy(d, px, floor - 170 + stumble, s=0.7, slump=0.3, col=(110, 110, 112))
        else:
            px = lerp(180, 860, ease((t - 62.2) / 2.2))
            boy(d, px, floor - 190, s=0.7, col=(130, 128, 126))
            if t > 64.4:
                boy(d, 980, floor - 210, s=0.75, col=(70, 70, 72))
    elif sid == "4.5":
        boy(d, W // 2, int(H * 0.50), s=1.6, col=(130, 124, 118))
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse([700, 300, 1000, 600], fill=ORANGE + (40,))
        img.alpha_composite(glow)
        k = ease((t - 58.7) / 0.6)
        # settled thought: arrives with a small drop and then holds still
        y = int(H * 0.20 + 30 * (1 - k))
        text_c(img, (W // 2, y), "“I didn't get it right today.", F["thought"], WHITE, k, maxw=900)
        k2 = ease((t - 59.9) / 0.6)
        text_c(img, (W // 2, y + 80), "But I know what I can work on.”", F["thought"], ORANGE, k2, maxw=900)
    for s, e, q in ((46.0, 47.8, "What happened?"), (52.5, 55.9, "What was within your control?"),
                    (56.0, 58.4, "What could you do differently next time?")):
        if s <= t <= e and sid != "4.3":
            text_c(img, (W // 2, int(H * 0.17)), q, F["mid"], WHITE, fade(t, s, e, 0.3), maxw=860)


def scene5(img, d, t):
    cx, cy = W // 2, int(H * 0.47)
    sid = next(s for s in SHOTS if s[0] <= t < s[1])[2]
    sun = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sun).polygon([(W, 200), (W, 700), (200, cy + 120), (500, cy + 120)], fill=(255, 190, 120, 26))
    img.alpha_composite(sun)
    table(d, cy + 120, (120, 92, 66))
    book(d, cx - 20, cy + 118, col=(245, 238, 225))
    if sid in ("5.1", "5.2", "5.4"):
        reset = 1 if sid == "5.2" and 69.0 < t < 69.8 else 0
        boy(d, cx, cy, slump=0.15 + 0.25 * reset, col=(150, 130, 112), look=0.3 if sid == "5.4" else 0)
    if sid == "5.1" and 65.6 < t < 66.6:  # two pen taps
        tap = int((t - 65.6) * 4) % 2
        d.line([cx + 70, cy + 60 + tap * 20, cx + 110, cy + 115], fill=WHITE, width=6)
    if sid == "5.2":
        k = ease((t - 68.3) / 0.5)
        d.line([cx - 100, cy + 108, cx - 100 + 160 * k, cy + 108], fill=(200, 60, 50), width=4)
        if t > 70.0:
            text_c(img, (cx, int(H * 0.22)), "(tries a different approach)", F["tiny"], (240, 220, 200), ease((t - 70) / 0.4))
    if sid in ("5.3",):
        step = 40 * ease((t - 71.8) / 0.5) - 40 * ease((t - 72.6) / 0.5)
        boy(d, W - 230 - step, cy - 80, s=0.9, col=(160, 128, 100))
    if sid == "5.4":
        mx = lerp(W - 230, cx + 280, ease((t - 76.0) / 1.5))
        boy(d, mx, cy + 10, s=0.9, col=(160, 128, 100), look=-0.5)


_leak = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(_leak).ellipse([-300, 200, 900, 1400], fill=ORANGE + (90,))
from PIL import ImageFilter  # noqa: E402
LEAK = np.asarray(_leak.filter(ImageFilter.GaussianBlur(160))).astype(np.float32)


def scene6(img, d, t):
    la = fade(t, 80.0, 82.0, 0.8)
    if la > 0:
        img.alpha_composite(Image.fromarray((LEAK * [1, 1, 1, la]).astype(np.uint8), "RGBA"))
    cx = W // 2
    text_c(img, (cx, int(H * 0.20)), "CHANGE THE STORY.", F["end"], WHITE, ease((t - 82.0) / 0.5), maxw=980)
    a2 = ease((t - 83.2) / 0.5)
    if a2 > 0:
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        g = ImageDraw.Draw(layer)
        a, b = "CHANGE WHAT HAPPENS ", "NEXT."
        f = F["end"]
        y = int(H * 0.25)
        line1 = "CHANGE WHAT"
        g.text((cx - g.textlength(line1, font=f) / 2, y), line1, font=f, fill=WHITE + (int(255 * a2),))
        line2a, line2b = "HAPPENS ", "NEXT."
        w2 = g.textlength(line2a + line2b, font=f)
        x2 = cx - w2 / 2
        g.text((x2, y + 92), line2a, font=f, fill=WHITE + (int(255 * a2),))
        g.text((x2 + g.textlength(line2a, font=f), y + 92), line2b, font=f, fill=ORANGE + (int(255 * a2),))
        img.alpha_composite(layer)
    a3 = ease((t - 84.6) / 0.6)
    if a3 > 0:
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        g = ImageDraw.Draw(layer)
        al = int(255 * a3)
        # placeholder logo mark (swap for the real vector logo in finishing)
        g.rounded_rectangle([cx - 46, 720, cx + 46, 812], radius=18, outline=ORANGE + (al,), width=8)
        g.text((cx - g.textlength("IM", font=F["label"]) / 2, 748), "IM", font=F["label"], fill=ORANGE + (al,))
        g.text((cx - g.textlength("IRON MIND", font=F["brand"]) / 2, 830), "IRON MIND", font=F["brand"], fill=WHITE + (al,))
        for i, s in enumerate(("Practical mentoring for young people aged 10–18.", "Dubai  |  One-to-One Mentoring")):
            g.text((cx - g.textlength(s, font=F["small"]) / 2, 950 + i * 46), s, font=F["small"], fill=GREY + (al,))
        btn = "BOOK AN INTRODUCTORY CALL"
        bw = g.textlength(btn, font=F["label"]) + 80
        g.rounded_rectangle([cx - bw / 2, 1070, cx + bw / 2, 1150], radius=40, fill=ORANGE + (al,))
        g.text((cx - bw / 2 + 40, 1092), btn, font=F["label"], fill=(255, 255, 255, al))
        img.alpha_composite(layer)


def overlay(img, d, t):
    # slate (animatic labelling) in top safe zone
    scene = next(s for s in SCENES if s[0] <= t < s[1] or (t >= 88 - 1e-6 and s[1] == 88))
    shot = next((s for s in SHOTS if s[0] <= t < s[1]), SHOTS[-1])
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(layer)
    g.text((60, 60), "IRON MIND · ANIMATIC · NOT FINAL", font=F["tiny"], fill=ORANGE + (200,))
    g.text((60, 96), scene[2], font=F["tiny"], fill=(220, 220, 220, 190))
    g.text((60, 132), f"SHOT {shot[2]}  ·  {shot[3]}", font=F["tiny"], fill=(180, 180, 180, 170))
    tc = f"{int(t // 60):02d}:{t % 60:05.2f}"
    g.text((W - 60 - g.textlength(tc, font=F["tiny"]), 60), tc, font=F["tiny"], fill=(200, 200, 200, 190))
    img.alpha_composite(layer)
    # captions at ~66% height
    for s, e, txt in CAPTIONS:
        if s <= t <= e:
            a = fade(t, s, e, 0.15)
            layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
            g = ImageDraw.Draw(layer)
            lines = wrap(g, txt, F["cap"], 900)[:3]
            lh = 64
            top = int(H * 0.69) - lh * len(lines) / 2
            maxw = max(g.textlength(l, font=F["cap"]) for l in lines)
            g.rounded_rectangle([W / 2 - maxw / 2 - 30, top - 18, W / 2 + maxw / 2 + 30, top + lh * len(lines) + 10],
                                radius=14, fill=(20, 20, 20, int(180 * a)))
            for i, l in enumerate(lines):
                col = (230, 200, 180) if txt.startswith(("ADAM", "COACH")) else WHITE
                g.text((W / 2 - g.textlength(l, font=F["cap"]) / 2, top + i * lh), l, font=F["cap"],
                       fill=col + (int(255 * a),))
            img.alpha_composite(layer)


def frame(t):
    img = background(t)
    d = ImageDraw.Draw(img)
    [scene1, scene2, scene3, scene4, scene5, scene6][min(5, [i for i, s in enumerate(SCENES) if s[0] <= t][-1])](img, d, t)
    # freeze flash at 15s, match-cut flash at 45s
    for ft in (15.0, 45.0):
        if ft <= t < ft + 0.12:
            img.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, int(120 * (1 - (t - ft) / 0.12)))))
    overlay(img, ImageDraw.Draw(img), t)
    # fade in/out
    k = min(ease(t / 0.6), ease((DUR - t) / 0.8))
    if k < 1:
        img.alpha_composite(Image.new("RGBA", img.size, (0, 0, 0, int(255 * (1 - k)))))
    return img.convert("RGB")


# ---------------------------------------------------------------- audio
SR = 48000


def audio():
    n = int(SR * DUR)
    tt = np.arange(n) / SR
    out = np.zeros(n)

    def env(s, e, a=1.5, r=1.5):
        return np.clip((tt - s) / a, 0, 1) * np.clip((e - tt) / r, 0, 1)

    def tone(f, s, e, amp, a=1.5, r=1.5, harm=(1, .35, .15)):
        sig = sum(h * np.sin(2 * np.pi * f * (i + 1) * tt) for i, h in enumerate(harm))
        return amp * env(s, e, a, r) * sig * (1 + 0.15 * np.sin(2 * np.pi * 0.2 * tt))

    D2, A2, F2 = 73.42, 110.0, 87.31
    out += tone(D2, 0, 15.5, .20, 3, 1.5)                                   # cello drone
    out += tone(D2 * 2 ** (-1 / 12), 15, 30.5, .18, .2, 1.0)                 # semitone down at freeze
    out += tone(A2 * 2 ** (-1 / 12), 15.2, 30.5, .07, 2, 1.0)                # cluster
    out += tone(D2 * 2 ** (1 / 12) * 0.75 + 0, 15.2, 30.5, .05, 2, 1.0)
    out += tone(D2, 30, 44.5, .14, 1, .3)
    # pulse 60bpm speeding up, cuts at 44.5
    beat, bt = 30.5, 1.0
    while beat < 44.4:
        i = (tt >= beat) & (tt < beat + 0.25)
        out[i] += 0.25 * np.sin(2 * np.pi * 55 * (tt[i] - beat)) * np.exp(-(tt[i] - beat) * 18)
        beat += bt
        bt = max(0.62, bt * 0.975)

    def piano(f, s, amp=.18, dec=2.2):
        i = (tt >= s) & (tt < s + 4)
        x = tt[i] - s
        out[i] += amp * np.exp(-x * dec) * (np.sin(2 * np.pi * f * x) + .4 * np.sin(4 * np.pi * f * x)
                                              + .15 * np.sin(6 * np.pi * f * x)) * np.clip(x / .005, 0, 1)

    # Dm -> F -> (Scene 5) D major; Scene 6 resolve
    seqs = [(45.0, [293.66, 349.23, 440.0]), (49.0, [261.63, 349.23, 440.0]), (53.0, [349.23, 440.0, 523.25]),
            (57.0, [293.66, 349.23, 440.0]), (61.0, [349.23, 440.0, 523.25, 587.33])]
    for s, notes in seqs:
        for j, f in enumerate(notes):
            piano(f, s + j * 0.9)
    out += tone(F2, 45, 65.5, .08, 3, 1.5)
    for s, notes in [(65.0, [293.66, 369.99, 440.0]), (69.0, [246.94, 293.66, 369.99]), (73.0, [329.63, 392.0, 493.88]),
                     (77.0, [293.66, 369.99, 440.0, 587.33])]:
        for j, f in enumerate(notes):
            piano(f, s + j * 0.7, .15)
    out += tone(D2, 65, 80.5, .10, 2, 1.0) + tone(146.83 * 1.26, 65, 80.5, .04, 3, 1.0)
    for f in (146.83, 185.0, 220.0, 293.66):  # warm resolving chord
        out += tone(f, 80, 88, .06, 1.5, 2.0)

    rng = np.random.default_rng(1)

    def sfx_noise(s, e, amp, rise=False, lp=0.05):
        i = (tt >= s) & (tt < e)
        x = rng.standard_normal(i.sum())
        y = np.zeros_like(x)
        for k in range(1, len(x)):  # one-pole lowpass
            y[k] = y[k - 1] + lp * (x[k] - y[k - 1])
        shape = np.linspace(0, 1, len(x)) ** 3 if rise else np.exp(-np.linspace(0, 6, len(x)))
        out[i] += amp * y * shape * 6

    sfx_noise(1.2, 2.0, .10)                       # book slide
    sfx_noise(14.4, 15.0, .25, rise=True, lp=.2)   # reversed cymbal into freeze
    sfx_noise(44.6, 45.0, .20, rise=True, lp=.3)   # whoosh into match cut
    sfx_noise(79.6, 80.4, .12, rise=True, lp=.1)   # light-leak swell

    def thud(s, f=48, amp=.6):
        i = (tt >= s) & (tt < s + 1.2)
        x = tt[i] - s
        out[i] += amp * np.sin(2 * np.pi * (f + 30 * np.exp(-x * 8)) * x) * np.exp(-x * 4)

    thud(4.1, 90, .25)       # ball hits post
    thud(19.8)               # iron weight lands
    thud(42.9, 2000, .05)    # headphones click (short tick)
    for s in (65.65, 65.9):  # two pen taps
        thud(s, 1500, .06)
    out = np.tanh(out * 1.2)
    out /= np.max(np.abs(out)) / 0.7
    st = np.stack([out, out], 1)
    st = (st * 32767).astype(np.int16)
    path = os.path.join(OUT, "_animatic_audio.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(st.tobytes())
    return path


def srt():
    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    with open(os.path.join(OUT, "captions.srt"), "w") as f:
        for i, (s, e, txt) in enumerate(CAPTIONS, 1):
            f.write(f"{i}\n{ts(s)} --> {ts(e)}\n{txt}\n\n")


def main():
    os.makedirs(OUT, exist_ok=True)
    srt()
    wav = audio()
    mp4 = os.path.join(OUT, "iron-mind-attribution-animatic.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = int(DUR * FPS)
    for i in range(total):
        p.stdin.write(frame(i / FPS).tobytes())
        if i % 300 == 0:
            print(f"frame {i}/{total}", flush=True)
    p.stdin.close()
    p.wait()
    os.remove(wav)
    print("wrote", mp4)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "--stills":
        os.makedirs(OUT, exist_ok=True)
        for s in (2, 6, 9, 12, 17, 20, 26, 32, 38, 42, 46, 54, 57, 60, 63, 66, 70, 72, 75, 81, 86):
            frame(float(s)).resize((540, 960)).save(os.path.join(OUT, f"still_{s:02d}.png"))
    else:
        main()
