"""Generate the Mini Subway home-screen UI sprites (offline, Pillow only).

Usage (from the repository root):
    python3 Tools/ui/build_home_ui.py [--repo .] [--no-mockup]

Outputs (all regenerated, never hand-edited):
    Assets/Resources/MiniSubwayUI/*.png       sprites loaded at runtime by MiniSubwayHomeMenu
    docs/images/home_menu_mockup.png         2D layout mock-up (NOT a Unity screenshot)

Every element is drawn at the pixel size it occupies on the 1080x1920 reference canvas
(CanvasScaler reference resolution), so the sprites are used 1:1 without 9-slicing,
except rounded_white.png which is 9-sliced and tinted for modals and rows.
Text is NOT baked into button sprites: labels are uGUI Text using the bundled fonts,
so they stay editable and translatable. Only the logo is baked.
"""
import argparse
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SS = 3  # supersampling factor for anti-aliasing

# Palette (sRGB)
NAVY = (22, 48, 104)
NAVY_DARK = (12, 28, 66)
BLUE = (46, 128, 232)
BLUE_LIGHT = (96, 176, 255)
PURPLE = (126, 74, 222)
PURPLE_LIGHT = (176, 128, 255)
GOLD = (255, 196, 40)
GOLD_LIGHT = (255, 228, 120)
ORANGE = (255, 150, 20)
ORANGE_LIGHT = (255, 206, 70)
GREEN = (84, 196, 60)
GREEN_LIGHT = (150, 232, 100)
WHITE = (255, 255, 255)
CREAM = (255, 246, 222)

# Layout on the 1080x1920 reference canvas: name -> (x, y, w, h), origin top-left.
# MiniSubwayHomeMenu.cs uses the same numbers (keep both in sync).
LAYOUT = {
    "card": (30, 50, 500, 180),
    "coin_pill": (560, 70, 320, 100),
    "gear_button": (910, 56, 128, 128),
    "logo": (470, 250, 590, 440),
    "btn_learn": (30, 1010, 300, 220),
    "btn_reflex": (30, 1260, 300, 220),
    "btn_results": (30, 1510, 300, 220),
    "btn_play": (500, 1190, 550, 230),
    "tip_banner": (430, 1590, 620, 200),
}


# ----------------------------------------------------------------------------- helpers
def canvas(w, h):
    return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))


def finish(img):
    w, h = img.size
    return img.resize((w // SS, h // SS), Image.LANCZOS)


def lerp_col(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(len(a)))


def vgradient(w, h, top, bottom):
    g = Image.new("RGBA", (1, h))
    for y in range(h):
        g.putpixel((0, y), lerp_col(top, bottom, y / max(1, h - 1)) + (255,))
    return g.resize((w, h))


def rr_mask(size, box, radius):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle(box, radius=radius, fill=255)
    return m


def paste_masked(dst, src, mask):
    layer = Image.new("RGBA", dst.size, (0, 0, 0, 0))
    layer.paste(src, (0, 0), mask)
    dst.alpha_composite(layer)


def shadow(dst, box, radius, offset, blur, alpha=110):
    m = rr_mask(dst.size, [box[0] + offset[0], box[1] + offset[1], box[2] + offset[0], box[3] + offset[1]], radius)
    m = m.filter(ImageFilter.GaussianBlur(blur))
    layer = Image.new("RGBA", dst.size, (0, 0, 0, 0))
    layer.putalpha(m.point(lambda v: v * alpha // 255))
    dst.alpha_composite(layer)


def glossy_rect(img, box, radius, top, bottom, lip, border=None, border_w=0, gloss=0.38):
    """Candy-style button: drop shadow, darker lip underneath, gradient face, top gloss, border."""
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    radius = int(radius)
    lip_h = int((y1 - y0) * 0.07)
    shadow(img, (x0, y0 + lip_h, x1, y1), radius, (0, 6 * SS), 6 * SS)
    # lip
    paste_masked(img, Image.new("RGBA", img.size, lip + (255,)), rr_mask(img.size, (x0, y0 + lip_h, x1, y1), radius))
    face = (x0, y0, x1, y1 - lip_h)
    if border:
        paste_masked(img, Image.new("RGBA", img.size, border + (255,)), rr_mask(img.size, face, radius))
        face = (x0 + border_w, y0 + border_w, x1 - border_w, y1 - lip_h - border_w)
        radius = max(2, radius - border_w)
    grad = Image.new("RGBA", img.size, (0, 0, 0, 0))
    grad.paste(vgradient(face[2] - face[0], face[3] - face[1], top, bottom), (face[0], face[1]))
    paste_masked(img, grad, rr_mask(img.size, face, radius))
    if gloss > 0:
        gh = int((face[3] - face[1]) * 0.45)
        gbox = (face[0] + radius // 2, face[1] + int(radius * 0.25), face[2] - radius // 2, face[1] + gh)
        gm = rr_mask(img.size, gbox, radius)
        fade = Image.new("L", img.size, 0)
        fade.paste(vgradient(1, gbox[3] - gbox[1], (int(255 * gloss),) * 3, (0, 0, 0)).convert("L").resize(
            (gbox[2] - gbox[0], gbox[3] - gbox[1])), (gbox[0], gbox[1]))
        g = Image.new("RGBA", img.size, (255, 255, 255, 0))
        g.putalpha(Image.composite(fade, Image.new("L", img.size, 0), gm))
        img.alpha_composite(g)
    return face


def star_points(cx, cy, r_out, r_in, n=5, rot=-90):
    pts = []
    for k in range(n * 2):
        r = r_out if k % 2 == 0 else r_in
        a = math.radians(rot + k * 180 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def draw_star(d, cx, cy, r, fill, outline=None, width=0):
    pts = star_points(cx, cy, r, r * 0.48)
    if outline:
        d.line(pts + [pts[0]], fill=outline, width=width, joint="curve")
    d.polygon(pts, fill=fill)


def coin(img, cx, cy, r):
    d = ImageDraw.Draw(img)
    d.ellipse((cx - r, cy - r + r * 0.06, cx + r, cy + r + r * 0.06), fill=(196, 112, 10))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(240, 160, 20))
    ri = r * 0.82
    grad = Image.new("RGBA", img.size, (0, 0, 0, 0))
    grad.paste(vgradient(int(2 * ri), int(2 * ri), (255, 236, 120), (250, 176, 30)), (int(cx - ri), int(cy - ri)))
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse((cx - ri, cy - ri, cx + ri, cy + ri), fill=255)
    paste_masked(img, grad, m)
    d = ImageDraw.Draw(img)
    draw_star(d, cx, cy + r * 0.02, r * 0.55, (255, 214, 60), (214, 128, 10), int(r * 0.09))
    d.ellipse((cx - r * 0.55, cy - r * 0.72, cx - r * 0.1, cy - r * 0.45), fill=(255, 255, 255, 120))


def text_font(name, size):
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "fonts", name)  # build-time only (logo)
    if not os.path.exists(path):
        path = os.path.join(here, "..", "..", "Assets", "Resources", "MiniSubwayUI", "Fonts", name)
    return ImageFont.truetype(path, size)


# ----------------------------------------------------------------------------- icons
def icon_book(img, cx, cy, s):
    d = ImageDraw.Draw(img)
    w, h = s, s * 0.62
    ol = (110, 62, 26)
    lw = int(s * 0.05)
    for side in (-1, 1):
        pts = [(cx, cy - h * 0.38), (cx + side * w * 0.5, cy - h * 0.5), (cx + side * w * 0.5, cy + h * 0.42), (cx, cy + h * 0.5)]
        d.polygon(pts, fill=CREAM)
        d.line(pts + [pts[0]], fill=ol, width=lw, joint="curve")
        for k in range(3):
            yy = cy - h * 0.18 + k * h * 0.2
            d.line((cx + side * w * 0.1, yy - h * 0.02, cx + side * w * 0.4, yy - h * 0.08), fill=(200, 160, 110), width=max(1, lw // 2))
    d.rectangle((cx - w * 0.52, cy + h * 0.42, cx + w * 0.52, cy + h * 0.56), fill=(196, 96, 30))
    d.line((cx, cy - h * 0.38, cx, cy + h * 0.5), fill=ol, width=lw)


def icon_runner(img, cx, cy, s):
    d = ImageDraw.Draw(img)
    lw = int(s * 0.13)
    head = (cx + s * 0.12, cy - s * 0.36)
    neck = (cx + s * 0.02, cy - s * 0.18)
    hip = (cx - s * 0.10, cy + s * 0.10)
    limbs = [
        [neck, hip],
        [neck, (cx + s * 0.22, cy - s * 0.02), (cx + s * 0.36, cy - s * 0.16)],
        [neck, (cx - s * 0.16, cy - s * 0.10), (cx - s * 0.30, cy + s * 0.02)],
        [hip, (cx + s * 0.12, cy + s * 0.22), (cx + s * 0.06, cy + s * 0.44)],
        [hip, (cx - s * 0.22, cy + s * 0.30), (cx - s * 0.40, cy + s * 0.28)],
    ]
    for col, width in (((70, 30, 150), lw + int(s * 0.07)), (WHITE, lw)):
        for path in limbs:
            d.line(path, fill=col, width=width, joint="curve")
            for p in path:
                d.ellipse((p[0] - width / 2, p[1] - width / 2, p[0] + width / 2, p[1] + width / 2), fill=col)
        r = s * 0.11 + (width - lw) / 2
        d.ellipse((head[0] - r, head[1] - r, head[0] + r, head[1] + r), fill=col)
    for bx, by, sc in ((cx - s * 0.42, cy - s * 0.22, 0.9), (cx + s * 0.44, cy + s * 0.12, 0.7)):
        pts = [(0, -0.22), (0.10, -0.22), (0.02, -0.02), (0.12, -0.02), (-0.06, 0.24), (0.0, 0.04), (-0.10, 0.04)]
        pts = [(bx + x * s * sc, by + y * s * sc) for x, y in pts]
        d.polygon(pts, fill=(255, 220, 60), outline=(200, 120, 10))


def icon_trophy(img, cx, cy, s):
    d = ImageDraw.Draw(img)
    ol = (176, 100, 8)
    lw = int(s * 0.06)
    for side in (-1, 1):
        box = (cx + side * s * 0.30 - s * 0.16, cy - s * 0.36, cx + side * s * 0.30 + s * 0.16, cy - s * 0.02)
        d.arc(box, 0, 360, fill=ol, width=int(s * 0.1))
        d.arc(box, 0, 360, fill=(255, 200, 50), width=int(s * 0.05))
    cup = [(cx - s * 0.30, cy - s * 0.42)]
    for k in range(17):
        a = math.pi * k / 16
        cup.append((cx - s * 0.30 * math.cos(a), cy - s * 0.12 + s * 0.24 * math.sin(a)))
    cup.append((cx + s * 0.30, cy - s * 0.42))
    d.polygon(cup, fill=(255, 196, 40))
    d.line(cup + [cup[0]], fill=ol, width=lw, joint="curve")
    d.rectangle((cx - s * 0.06, cy + s * 0.10, cx + s * 0.06, cy + s * 0.26), fill=(240, 170, 30), outline=ol, width=lw // 2)
    d.rounded_rectangle((cx - s * 0.24, cy + s * 0.24, cx + s * 0.24, cy + s * 0.40), radius=s * 0.04, fill=(220, 140, 20), outline=ol, width=lw // 2)
    d.ellipse((cx - s * 0.22, cy - s * 0.36, cx - s * 0.08, cy - s * 0.06), fill=(255, 245, 190, 170))
    draw_star(d, cx + s * 0.02, cy - s * 0.18, s * 0.11, (255, 236, 130))


def icon_shield(img, cx, cy, s):
    d = ImageDraw.Draw(img)
    pts = [(cx, cy - s * 0.48), (cx + s * 0.40, cy - s * 0.32), (cx + s * 0.36, cy + s * 0.10),
           (cx, cy + s * 0.48), (cx - s * 0.36, cy + s * 0.10), (cx - s * 0.40, cy - s * 0.32)]
    d.polygon(pts, fill=(214, 110, 10))
    inner = [(cx + (x - cx) * 0.80, cy + (y - cy) * 0.80) for x, y in pts]
    d.polygon(inner, fill=(255, 190, 40))
    d.polygon([(cx, cy - s * 0.38), (cx + s * 0.32, cy - s * 0.25), (cx, cy - s * 0.04)], fill=(255, 226, 120))
    draw_star(d, cx, cy + s * 0.02, s * 0.22, (255, 248, 210), (200, 100, 10), int(s * 0.04))


def icon_gear(img, cx, cy, s):
    d = ImageDraw.Draw(img)
    teeth = 8
    pts = []
    for k in range(teeth * 4):
        a = 2 * math.pi * k / (teeth * 4)
        r = s * (0.46 if (k % 4) in (1, 2) else 0.34)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=WHITE)
    d.ellipse((cx - s * 0.14, cy - s * 0.14, cx + s * 0.14, cy + s * 0.14), fill=(0, 0, 0, 0))


def icon_play(img, cx, cy, s):
    d = ImageDraw.Draw(img)
    pts = [(cx - s * 0.30, cy - s * 0.42), (cx + s * 0.42, cy), (cx - s * 0.30, cy + s * 0.42)]
    d.line(pts + [pts[0]], fill=NAVY, width=int(s * 0.16), joint="curve")
    d.polygon(pts, fill=(236, 244, 255))
    d.polygon([pts[0], (cx + s * 0.10, cy - s * 0.18), (cx - s * 0.30, cy - s * 0.05)], fill=WHITE)


def icon_plus(img, cx, cy, s):
    d = ImageDraw.Draw(img)
    t = s * 0.13
    d.rounded_rectangle((cx - s * 0.36, cy - t, cx + s * 0.36, cy + t), radius=t, fill=WHITE)
    d.rounded_rectangle((cx - t, cy - s * 0.36, cx + t, cy + s * 0.36), radius=t, fill=WHITE)


# ----------------------------------------------------------------------------- sprites
def sprite_button(w, h, top, bottom, lip, icon_fn, icon_scale=0.38):
    img = canvas(w, h)
    pad = 6 * SS
    face = glossy_rect(img, (pad, pad, w * SS - pad, h * SS - pad - 6 * SS), 34 * SS, top, bottom, lip,
                       border=(255, 255, 255), border_w=5 * SS)
    if icon_fn:
        cx = (face[0] + face[2]) / 2
        s = min(w, h) * SS * icon_scale
        icon_fn(img, cx, face[1] + (face[3] - face[1]) * 0.30, s)
    return finish(img)


def sprite_play(w, h):
    img = canvas(w, h)
    pad = 6 * SS
    face = glossy_rect(img, (pad, pad, w * SS - pad, h * SS - pad - 8 * SS), 60 * SS, ORANGE_LIGHT, ORANGE, (200, 90, 10),
                       border=(255, 240, 180), border_w=7 * SS, gloss=0.45)
    icon_play(img, face[0] + (face[3] - face[1]) * 0.62, (face[1] + face[3]) / 2, (face[3] - face[1]) * 0.56)
    return finish(img)


def sprite_card(w, h):
    img = canvas(w, h)
    pad = 6 * SS
    glossy_rect(img, (pad, pad, w * SS - pad, h * SS - pad), 30 * SS, (40, 82, 160), NAVY, NAVY_DARK,
                border=(120, 170, 240), border_w=4 * SS, gloss=0.18)
    return finish(img)


def sprite_portrait(face_png, size):
    img = canvas(size, size)
    pad = 4 * SS
    full = size * SS
    shadow(img, (pad, pad, full - pad, full - pad), 26 * SS, (0, 4 * SS), 4 * SS)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((pad, pad, full - pad, full - pad), radius=26 * SS, fill=WHITE)
    inner = (pad + 7 * SS, pad + 7 * SS, full - pad - 7 * SS, full - pad - 7 * SS)
    if face_png and os.path.exists(face_png):
        src = Image.open(face_png).convert("RGBA")
        sw, sh = src.size
        crop = src.crop((int(sw * 0.22), int(sh * 0.12), int(sw * 0.78), int(sh * 0.68)))
        crop = crop.resize((inner[2] - inner[0], inner[3] - inner[1]), Image.LANCZOS)
        bg = vgradient(crop.width, crop.height, (150, 210, 255), (90, 160, 235))
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        layer.paste(bg, (inner[0], inner[1]))
        layer.alpha_composite(crop, (inner[0], inner[1]))
        paste_masked(img, layer, rr_mask(img.size, inner, 20 * SS))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(inner, radius=20 * SS, outline=(70, 140, 230), width=3 * SS)
    return finish(img)


def sprite_pill(w, h):
    img = canvas(w, h)
    pad = 4 * SS
    glossy_rect(img, (pad + h * SS * 0.3, pad + 8 * SS, w * SS - pad, h * SS - pad - 4 * SS), (h * SS) // 2, (36, 72, 140), NAVY,
                NAVY_DARK, border=(110, 160, 235), border_w=3 * SS, gloss=0.15)
    r = (h * SS - 2 * pad) / 2
    coin(img, pad + r, h * SS / 2, r)
    return finish(img)


def sprite_square_button(size, top, bottom, lip, icon_fn, radius=26):
    img = canvas(size, size)
    pad = 5 * SS
    face = glossy_rect(img, (pad, pad, size * SS - pad, size * SS - pad), radius * SS, top, bottom, lip,
                       border=(255, 255, 255), border_w=4 * SS, gloss=0.3)
    icon_fn(img, (face[0] + face[2]) / 2, (face[1] + face[3]) / 2, (face[2] - face[0]) * 0.78)
    return finish(img)


def sprite_tip(w, h):
    img = canvas(w, h)
    pad = 6 * SS
    face = glossy_rect(img, (pad, pad, w * SS - pad, h * SS - pad), 32 * SS, (34, 76, 160), NAVY, NAVY_DARK,
                       border=GOLD, border_w=6 * SS, gloss=0.15)
    icon_shield(img, face[0] + (face[3] - face[1]) * 0.55, (face[1] + face[3]) / 2, (face[3] - face[1]) * 0.78)
    return finish(img)


def sprite_bar(w, h, top, bottom, back=False):
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    box = (0, 0, w * SS - 1, h * SS - 1)
    if back:
        d.rounded_rectangle(box, radius=h * SS // 2, fill=(10, 24, 56), outline=(80, 120, 200), width=2 * SS)
    else:
        grad = Image.new("RGBA", img.size, (0, 0, 0, 0))
        grad.paste(vgradient(w * SS, h * SS, top, bottom), (0, 0))
        paste_masked(img, grad, rr_mask(img.size, box, h * SS // 2))
    return finish(img)


def sprite_rounded_white(size=96, radius=36):
    img = canvas(size, size)
    ImageDraw.Draw(img).rounded_rectangle((0, 0, size * SS - 1, size * SS - 1), radius=radius * SS, fill=WHITE)
    return finish(img)


def sprite_coin(size=256):
    img = canvas(size, size)
    coin(img, size * SS / 2, size * SS / 2 - 3 * SS, size * SS * 0.46)
    return finish(img)


def sprite_clock(size=256):
    img = canvas(size, size)
    d = ImageDraw.Draw(img)
    c = size * SS / 2
    r = size * SS * 0.48
    d.ellipse((c - r, c - r, c + r, c + r), fill=(60, 64, 72))
    r2 = r * 0.88
    d.ellipse((c - r2, c - r2, c + r2, c + r2), fill=(250, 246, 236))
    for k in range(12):
        a = 2 * math.pi * k / 12
        l0 = r2 * (0.78 if k % 3 else 0.70)
        d.line((c + l0 * math.sin(a), c - l0 * math.cos(a), c + r2 * 0.9 * math.sin(a), c - r2 * 0.9 * math.cos(a)),
               fill=(40, 40, 48), width=int(SS * (6 if k % 3 == 0 else 3)))
    return finish(img)


def sprite_clock_hand(length, width):
    img = canvas(width, length)
    ImageDraw.Draw(img).rounded_rectangle((0, 0, width * SS - 1, length * SS - 1), radius=width * SS // 2, fill=(36, 36, 44))
    return finish(img)


def sprite_sky(w=540, h=960):
    """Backdrop: sky gradient, soft clouds and a distant pastel skyline (bottom 45%)."""
    img = Image.new("RGBA", (w, h))
    img.paste(vgradient(w, h, (70, 150, 236), (196, 232, 255)), (0, 0))
    clouds = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(clouds)
    for cx, cy, s in ((80, 120, 1.0), (420, 70, 1.3), (300, 260, 0.8), (500, 330, 0.9), (40, 380, 0.7)):
        for dx, dy, r in ((0, 0, 34), (36, -14, 42), (78, 0, 32), (38, 12, 36)):
            d.ellipse((cx + dx * s - r * s, cy + dy * s - r * s, cx + dx * s + r * s, cy + dy * s + r * s), fill=(255, 255, 255, 235))
    clouds = clouds.filter(ImageFilter.GaussianBlur(2.2))
    img.alpha_composite(clouds)
    d = ImageDraw.Draw(img)
    base = int(h * 0.62)
    import random
    rng = random.Random(3)
    for layer, col, hmin, hmax in ((0, (150, 186, 226), 90, 230), (1, (118, 158, 210), 60, 170)):
        x = -10
        while x < w:
            bw = rng.randint(34, 70)
            bh = rng.randint(hmin, hmax)
            d.rectangle((x, base - bh + layer * 30, x + bw, h), fill=col)
            for wy in range(base - bh + layer * 30 + 10, base + 40, 16):
                for wx in range(x + 6, x + bw - 8, 12):
                    d.rectangle((wx, wy, wx + 5, wy + 7), fill=lerp_col(col, (230, 240, 255), 0.35))
            x += bw + rng.randint(2, 10)
    for k in range(14):
        tx = rng.randint(0, w)
        r = rng.randint(18, 34)
        d.ellipse((tx - r, base + 36 - r, tx + r, base + 36 + r), fill=(96, 170, 90))
    return img


def sprite_logo(w, h):
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    W, H = w * SS, h * SS
    # skyline behind the title
    import random
    rng = random.Random(7)
    x = W * 0.06
    while x < W * 0.62:
        bw = rng.uniform(0.06, 0.10) * W
        bh = rng.uniform(0.14, 0.30) * H
        d.rounded_rectangle((x, H * 0.36 - bh, x + bw, H * 0.40), radius=4 * SS, fill=(28, 70, 150), outline=NAVY_DARK, width=3 * SS)
        for wy in range(int(H * 0.36 - bh + 12 * SS), int(H * 0.36), 16 * SS):
            for wx in range(int(x + 8 * SS), int(x + bw - 10 * SS), 14 * SS):
                d.rectangle((wx, wy, wx + 6 * SS, wy + 8 * SS), fill=(140, 200, 255))
        x += bw + 4 * SS
    # train (original design: rounded yellow cab, orange stripe, blue windows)
    tx0, ty0, tx1, ty1 = W * 0.58, H * 0.06, W * 0.97, H * 0.40
    d.rounded_rectangle((tx0 + 6 * SS, ty0 + 8 * SS, tx1 + 6 * SS, ty1 + 8 * SS), radius=40 * SS, fill=(0, 0, 0, 70))
    d.rounded_rectangle((tx0, ty0, tx1, ty1), radius=40 * SS, fill=(255, 200, 40), outline=NAVY_DARK, width=5 * SS)
    d.rectangle((tx0 + 4 * SS, ty1 - (ty1 - ty0) * 0.32, tx1 - 4 * SS, ty1 - (ty1 - ty0) * 0.20), fill=(255, 130, 20))
    d.rounded_rectangle((tx0 + (tx1 - tx0) * 0.52, ty0 + (ty1 - ty0) * 0.14, tx1 - (tx1 - tx0) * 0.08, ty0 + (ty1 - ty0) * 0.55),
                        radius=16 * SS, fill=(70, 150, 230), outline=NAVY_DARK, width=4 * SS)
    for k in range(2):
        wx = tx0 + (tx1 - tx0) * (0.10 + k * 0.20)
        d.rounded_rectangle((wx, ty0 + (ty1 - ty0) * 0.18, wx + (tx1 - tx0) * 0.15, ty0 + (ty1 - ty0) * 0.48),
                            radius=8 * SS, fill=(120, 190, 250), outline=NAVY_DARK, width=3 * SS)
    for lx in (0.62, 0.86):
        cx, cy = tx0 + (tx1 - tx0) * lx, ty1 - (ty1 - ty0) * 0.10
        d.ellipse((cx - 9 * SS, cy - 7 * SS, cx + 9 * SS, cy + 7 * SS), fill=(255, 250, 210))
    # title
    f_mini = text_font("LuckiestGuy-Regular.ttf", int(H * 0.25))
    f_sub = text_font("LuckiestGuy-Regular.ttf", int(H * 0.31))

    def title(text, font, cx, cy, top, bottom, stroke):
        bbox = d.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        ox, oy = cx - tw / 2 - bbox[0], cy - th / 2 - bbox[1]
        # outer outline + drop shadow
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((ox, oy + 10 * SS), text, font=font, fill=NAVY_DARK, stroke_width=stroke, stroke_fill=NAVY_DARK)
        img.alpha_composite(sh)
        ImageDraw.Draw(img).text((ox, oy), text, font=font, fill=NAVY, stroke_width=stroke, stroke_fill=NAVY)
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).text((ox, oy), text, font=font, fill=255)
        grad = Image.new("RGBA", img.size, (0, 0, 0, 0))
        grad.paste(vgradient(int(tw) + 4, int(th) + 4, top, bottom), (int(ox + bbox[0]) - 2, int(oy + bbox[1]) - 2))
        paste_masked(img, grad, m)

    title("MINI", f_mini, W * 0.40, H * 0.44, (255, 236, 90), (255, 160, 20), 9 * SS)
    title("SUBWAY", f_sub, W * 0.50, H * 0.74, (255, 255, 255), (206, 224, 255), 11 * SS)
    return finish(img)


# ----------------------------------------------------------------------------- mock-up
def mockup(out_dir, repo):
    """2D composition of the sprites at their layout positions (approximation of the uGUI result)."""
    W, H = 1080, 1920
    img = sprite_sky().resize((W, H), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    # crude track perspective so the mock-up reads like the 3D set
    vx, vy = W * 0.52, H * 0.50
    d.polygon([(vx - 20, vy), (vx + 20, vy), (W * 1.2, H), (-W * 0.2, H)], fill=(170, 110, 70))
    for k in range(26):
        t = (k / 26) ** 2.2
        y = vy + (H - vy) * t
        half = 20 + (W * 0.7) * t
        d.rectangle((vx - half, y, vx + half, y + 4 + 26 * t), fill=(120, 72, 40))
    for off in (-0.33, 0.33):
        d.line((vx + off * 40, vy, vx + off * W * 1.3, H), fill=(190, 196, 206), width=10)
    hero = os.path.join(repo, "docs", "images", "heroine_menu_pose.png")
    if os.path.exists(hero):
        hi = Image.open(hero).convert("RGBA")
        hi = hi.crop(hi.getbbox())
        scale = 1080 / hi.height
        hi = hi.resize((int(hi.width * scale), 1080), Image.LANCZOS)
        img.alpha_composite(hi, (int(W * 0.42 - hi.width / 2), 640))
    for name, (x, y, w, h) in LAYOUT.items():
        sp = Image.open(os.path.join(out_dir, name + ".png")).convert("RGBA")
        img.alpha_composite(sp, (x, y))
    por = Image.open(os.path.join(out_dir, "portrait.png")).convert("RGBA")
    img.alpha_composite(por, (48, 66))
    img.alpha_composite(Image.open(os.path.join(out_dir, "bar_back.png")).convert("RGBA"), (210, 170))
    fill = Image.open(os.path.join(out_dir, "bar_fill.png")).convert("RGBA")
    img.alpha_composite(fill.crop((0, 0, int(fill.width * 0.25), fill.height)), (210, 170))
    for cx, cy, s in ((600, 1060, 70), (650, 980, 56), (690, 915, 44), (720, 865, 34)):
        c = Image.open(os.path.join(out_dir, "coin_star.png")).convert("RGBA").resize((s * 2, s * 2), Image.LANCZOS)
        img.alpha_composite(c, (cx - s, cy - s))
    lil = lambda s: text_font("LilitaOne-Regular.ttf", s)
    d = ImageDraw.Draw(img)

    def t(text, xy, size, fill=WHITE, anchor="mm", stroke=4, stroke_fill=NAVY_DARK, align="center"):
        d.multiline_text(xy, text, font=lil(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill,
                         align=align, spacing=2)

    t("Joueur", (210, 95), 44, anchor="lm")
    t("Niveau 1", (210, 142), 34, anchor="lm")
    t("0", (775, 118), 52)
    t("Apprendre\nles commandes", (180, 1158), 34, stroke=3, stroke_fill=(20, 60, 140))
    t("Défi Réflexes\n20 secondes", (180, 1408), 34, stroke=3, stroke_fill=(60, 30, 130))
    t("Mes résultats", (180, 1665), 34, stroke=3, stroke_fill=(150, 80, 10))
    t("JOUER", (860, 1292), 92, stroke=7, stroke_fill=NAVY)
    t("Évite les obstacles,\ncollecte les pièces et\ndépasse ton record !", (830, 1688), 34, stroke=3, align="left")
    d.rectangle((0, H - 40, W, H), fill=(0, 0, 0, 140))
    d.text((W / 2, H - 20), "Maquette 2D de mise en page (pas une capture Unity)", font=lil(24), fill=WHITE, anchor="mm")
    return img


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    ap.add_argument("--no-mockup", action="store_true")
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    out = os.path.join(repo, "Assets", "Resources", "MiniSubwayUI")
    os.makedirs(out, exist_ok=True)

    def size(name):
        return LAYOUT[name][2], LAYOUT[name][3]

    sprites = {
        "card": sprite_card(*size("card")),
        "portrait": sprite_portrait(os.path.join(repo, "docs", "images", "heroine_face.png"), 148),
        "bar_back": sprite_bar(280, 30, None, None, back=True),
        "bar_fill": sprite_bar(280, 30, (255, 232, 90), (240, 170, 20)),
        "coin_pill": sprite_pill(*size("coin_pill")),
        "plus_button": sprite_square_button(76, GREEN_LIGHT, GREEN, (40, 120, 30), icon_plus, radius=18),
        "gear_button": sprite_square_button(128, BLUE_LIGHT, BLUE, (24, 70, 160), icon_gear),
        "logo": sprite_logo(*size("logo")),
        "btn_learn": sprite_button(*size("btn_learn"), BLUE_LIGHT, BLUE, (24, 70, 160), icon_book),
        "btn_reflex": sprite_button(*size("btn_reflex"), PURPLE_LIGHT, PURPLE, (70, 36, 150), icon_runner),
        "btn_results": sprite_button(*size("btn_results"), GOLD_LIGHT, (250, 170, 20), (190, 110, 10), icon_trophy),
        "btn_play": sprite_play(*size("btn_play")),
        "tip_banner": sprite_tip(*size("tip_banner")),
        "rounded_white": sprite_rounded_white(),
        "coin_star": sprite_coin(),
        "clock_face": sprite_clock(),
        "clock_hand": sprite_clock_hand(80, 12),
        "sky": sprite_sky(),
    }
    for name, im in sprites.items():
        im.save(os.path.join(out, name + ".png"), optimize=True)
    print("[ui] %d sprites -> %s" % (len(sprites), out))
    if not args.no_mockup:
        path = os.path.join(repo, "docs", "images", "home_menu_mockup.png")
        mockup(out, repo).convert("RGB").save(path, optimize=True)
        print("[ui] mock-up ->", path)


if __name__ == "__main__":
    main()
