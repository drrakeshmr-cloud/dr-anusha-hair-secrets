"""Dr Anusha's Hair Secrets - 30s vertical reel (1080x1920, 30fps), brand colours from the label.
Run:  python3 make_reel.py                  -> renders the reel with the drawn bottle
      python3 make_reel.py bottle.png       -> uses a real product cut-out (transparent PNG) instead
      PREVIEW=1,5,12 python3 make_reel.py   -> stills only
"""
import math, random, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1080, 1920, 30, 30.0
N = int(FPS * DUR)
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "dr_anusha_hair_oil_reel_30s.mp4")
PREV_DIR = os.environ.get("PREV_DIR", HERE)

SERIF_B = "/usr/share/fonts/truetype/crosextra/Caladea-Bold.ttf"
SERIF_BI = "/usr/share/fonts/truetype/crosextra/Caladea-BoldItalic.ttf"
SERIF_I = "/usr/share/fonts/truetype/crosextra/Caladea-Italic.ttf"
FONT_DIR = os.path.join(HERE, "fonts")
def _font(*names):
    for n in names:
        p = os.path.join(FONT_DIR, n)
        if os.path.exists(p): return p
    raise FileNotFoundError(names)
# Brand font: put the real Dreaming Outloud Sans file in fonts/ and it is used automatically;
# otherwise Patrick Hand (closest free look-alike) is used.
BRAND = _font("DreamingOutloudSans-Regular.ttf", "DreamingOutloudSans.ttf", "DreamingOutloudSans-Regular.otf",
              "Dreaming Outloud Sans.ttf", "PatrickHand-Regular.ttf")
SCRIPT = _font("DancingScript-Bold.ttf")
SANS_M = _font("Poppins-Medium.ttf")
SANS_SB = _font("Poppins-SemiBold.ttf")
SANS_B = _font("Poppins-Bold.ttf")
SANS_XB = _font("Poppins-ExtraBold.ttf")
SANS_BL = _font("Poppins-Black.ttf")

# brand palette (from the label)
YEL = (255, 184, 0)
YEL_L = (255, 214, 102)
CREAM = (247, 245, 233)
CREAM_D = (236, 230, 205)
BROWN = (122, 58, 18)
BROWN_D = (74, 34, 10)
SKIN = (253, 221, 150)
WHITE = (255, 255, 255)
WA = (37, 211, 102)

_fc = {}
def F(path, size):
    k = (path, size)
    if k not in _fc: _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, b): return clamp((t - a) / (b - a))
def ease_out(x): return 1 - (1 - x) ** 3
def ease_in_out(x): return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def ease_back(x):
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def fade_window(t, a, b, fin=0.6, fout=0.5):
    return min(ease_out(prog(t, a, a + fin)), 1 - ease_in_out(prog(t, b - fout, b)))

# ---------------- background ----------------
def make_bg():
    small = Image.new("RGB", (W // 4, H // 4))
    px = small.load()
    cx, cy = W / 8, H * 0.45 / 4
    maxd = math.hypot(W / 8, H * 0.6 / 4)
    for y in range(H // 4):
        for x in range(W // 4):
            k = clamp(math.hypot(x - cx, y - cy) / maxd) ** 1.6
            px[x, y] = tuple(int(CREAM[i] * (1 - k) + CREAM_D[i] * k) for i in range(3))
    bg = small.resize((W, H), Image.BICUBIC).convert("RGBA")
    # yellow side bands like the label panels
    d = ImageDraw.Draw(bg)
    d.rectangle([0, 0, 46, H], fill=YEL)
    d.rectangle([W - 46, 0, W, H], fill=YEL)
    d.line([62, 0, 62, H], fill=YEL, width=3)
    d.line([W - 63, 0, W - 63, H], fill=YEL, width=3)
    return bg

def leaf_outline(size, color, alpha, filled=False):
    s = size * 4
    im = Image.new("RGBA", (s, s * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    box = [s * .15, s * .1, s * .85, s * 1.9]
    if filled:
        d.ellipse(box, fill=color + (alpha,))
    else:
        d.ellipse(box, outline=color + (alpha,), width=max(3, s // 12))
        d.line([s * .5, s * .3, s * .5, s * 1.7], fill=color + (alpha,), width=max(2, s // 18))
    return im.resize((size, size * 2), Image.LANCZOS)

random.seed(7)
SPARK = [dict(x=random.uniform(80, W - 80), y=random.uniform(0, H), r=random.uniform(10, 26),
              sp=random.uniform(15, 40), ph=random.uniform(0, 6.28)) for _ in range(16)]
LEAVES = [dict(x=random.uniform(40, W - 120), y=random.uniform(0, H), sp=random.uniform(25, 55),
               rot=random.uniform(0, 360), rs=random.uniform(-25, 25),
               im=leaf_outline(random.randint(34, 70), YEL if i % 3 else BROWN, random.randint(110, 190)))
          for i in range(10)]

def star(d, cx, cy, r, col):
    pts = []
    for i in range(8):
        rr = r if i % 2 == 0 else r * 0.22
        an = i * math.pi / 4 - math.pi / 2
        pts.append((cx + rr * math.cos(an), cy + rr * math.sin(an)))
    d.polygon(pts, fill=col)

def draw_ambient(img, t):
    for l in LEAVES:
        y = (l["y"] + l["sp"] * t) % (H + 300) - 150
        x = l["x"] + 40 * math.sin(t * .6 + l["rot"])
        im = l["im"].rotate(l["rot"] + l["rs"] * t, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(im, (int(x), int(y)))
    d = ImageDraw.Draw(img)
    for p in SPARK:
        y = (p["y"] - p["sp"] * t) % (H + 60) - 30
        s = 0.35 + 0.65 * abs(math.sin(t * 1.6 + p["ph"]))
        star(d, p["x"], y, p["r"] * s, YEL + (int(200 * s),))

# ---------------- bottle (drawn to match the real one) ----------------
def draw_girl(d, cx, cy, u):
    """Simplified version of the label illustration: wavy hair, face, yellow leaves."""
    # leaves wreath
    for side in (-1, 1):
        for i in range(4):
            ang = math.radians(-60 + i * 40)
            lx = cx + side * (62 * u + 10 * u * math.cos(ang))
            ly = cy - 40 * u + i * 30 * u
            d.ellipse([lx - 9*u, ly - 18*u, lx + 9*u, ly + 18*u], outline=YEL, width=int(3*u))
    for i in range(5):
        lx = cx - 50*u + i * 25*u
        d.ellipse([lx - 14*u, cy + 72*u, lx + 14*u, cy + 84*u], outline=YEL, width=int(3*u))
    # hair: long wavy mass
    for (ox, oy, r) in [(-30, -48, 34), (4, -62, 36), (36, -46, 32), (50, -12, 30), (-50, -14, 30),
                        (-56, 22, 28), (56, 26, 28), (-52, 56, 26), (52, 60, 26), (0, 40, 52),
                        (-30, 74, 22), (28, 76, 22), (-62, 48, 18), (64, 50, 18)]:
        d.ellipse([cx + (ox - r)*u, cy + (oy - r)*u, cx + (ox + r)*u, cy + (oy + r)*u], fill=BROWN)
    # neck + face (slightly turned, like the label)
    d.polygon([(cx - 8*u, cy + 4*u), (cx + 12*u, cy + 4*u), (cx + 14*u, cy + 30*u), (cx - 6*u, cy + 30*u)], fill=SKIN)
    d.ellipse([cx - 26*u, cy - 46*u, cx + 22*u, cy + 12*u], fill=SKIN)
    # hair fringe sweeping over the right of the face
    d.pieslice([cx - 4*u, cy - 66*u, cx + 50*u, cy - 6*u], 100, 260, fill=BROWN)
    # brows, eyes, lips
    d.arc([cx - 22*u, cy - 30*u, cx - 6*u, cy - 18*u], 200, 330, fill=BROWN_D, width=int(2*u))
    d.arc([cx - 2*u, cy - 30*u, cx + 12*u, cy - 18*u], 210, 340, fill=BROWN_D, width=int(2*u))
    d.ellipse([cx - 19*u, cy - 21*u, cx - 9*u, cy - 15*u], fill=BROWN_D)
    d.ellipse([cx + 0*u, cy - 21*u, cx + 9*u, cy - 15*u], fill=BROWN_D)
    d.chord([cx - 13*u, cy - 6*u, cx + 1*u, cy + 4*u], 0, 360, fill=(110, 30, 20))
    # hand by the ear
    d.ellipse([cx + 14*u, cy - 26*u, cx + 30*u, cy + 2*u], fill=SKIN)
    # yellow collar
    d.polygon([(cx - 24*u, cy + 30*u), (cx - 2*u, cy + 70*u), (cx - 10*u, cy + 30*u)], fill=YEL)
    d.polygon([(cx + 22*u, cy + 30*u), (cx + 2*u, cy + 70*u), (cx + 12*u, cy + 30*u)], fill=YEL)

def make_bottle():
    S = 3
    u = S
    bw, bh = 360 * u, 860 * u
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # black flip cap
    d.rounded_rectangle([105*u, 0, 255*u, 170*u], radius=14*u, fill=(18, 18, 18, 255))
    d.rounded_rectangle([96*u, 40*u, 264*u, 58*u], radius=6*u, fill=(30, 30, 30, 255))
    d.line([120*u, 12*u, 120*u, 160*u], fill=(70, 70, 70, 255), width=5*u)
    # shoulder + body (dark amber PET)
    body = (52, 24, 12, 255)
    d.rounded_rectangle([20*u, 150*u, 340*u, 860*u], radius=60*u, fill=body)
    # glass shading
    hl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    hd.rounded_rectangle([42*u, 200*u, 62*u, 820*u], radius=10*u, fill=(255, 200, 140, 90))
    hd.rounded_rectangle([310*u, 220*u, 320*u, 800*u], radius=5*u, fill=(255, 200, 140, 60))
    hd.rounded_rectangle([30*u, 158*u, 330*u, 190*u], radius=14*u, fill=(160, 80, 30, 70))
    im.alpha_composite(hl.filter(ImageFilter.GaussianBlur(6*u)))
    d = ImageDraw.Draw(im)
    # label
    d.rectangle([20*u, 250*u, 340*u, 800*u], fill=(246, 234, 210, 255))
    d.rectangle([316*u, 250*u, 340*u, 800*u], fill=(230, 140, 40, 255))   # orange side panel
    d.rectangle([20*u, 250*u, 28*u, 800*u], fill=(230, 140, 40, 255))
    def ctext(y, s, font, fill, cx=170*u):
        bb = d.textbbox((0, 0), s, font=font)
        d.text((cx - (bb[2]-bb[0]) / 2 - bb[0], y), s, font=font, fill=fill)
    ctext(282*u, "Dr Anusha's", F(BRAND, 44*u), (30, 22, 18))
    ctext(328*u, "Hair Secrets", F(BRAND, 44*u), (30, 22, 18))
    star(d, 108*u, 400*u, 14*u, (230, 150, 30))
    star(d, 92*u, 388*u, 7*u, (230, 150, 30))
    draw_girl(d, 172*u, 520*u, 1.05*u)
    star(d, 228*u, 652*u, 10*u, (230, 150, 30))
    ctext(686*u, "HOME-MADE HAIR OIL", F(SERIF_B, 20*u), (30, 22, 18))
    ctext(716*u, "100ml", F(SERIF_B, 28*u), (30, 22, 18))
    return im.resize((bw // S, bh // S), Image.LANCZOS)

def load_bottle():
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        p = Image.open(sys.argv[1]).convert("RGBA")
        k = 860 / p.height
        return p.resize((int(p.width * k), 860), Image.LANCZOS)
    return make_bottle()

# ---------------- text helpers ----------------
def text_layer(s, font, fill, spacing=0, shadow=True, stroke=0, stroke_fill=None):
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    widths = [tmp.textlength(c, font=font) + spacing for c in s] if spacing else None
    tw = int(sum(widths) - spacing) if spacing else int(tmp.textlength(s, font=font))
    asc, desc = font.getmetrics()
    pad = 30
    im = Image.new("RGBA", (tw + pad * 2, asc + desc + pad * 2), (0, 0, 0, 0))
    def put(dd, col, off=(0, 0)):
        if spacing:
            x = pad
            for c, w in zip(s, widths):
                dd.text((x + off[0], pad + off[1]), c, font=font, fill=col, stroke_width=stroke,
                        stroke_fill=stroke_fill or col); x += w
        else:
            dd.text((pad + off[0], pad + off[1]), s, font=font, fill=col, stroke_width=stroke,
                    stroke_fill=stroke_fill or col)
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        put(ImageDraw.Draw(sh), (120, 70, 0, 60), (0, 4))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    put(ImageDraw.Draw(im), fill)
    return im

_tl = {}
def TL(key, *a, **k):
    if key not in _tl: _tl[key] = text_layer(*a, **k)
    return _tl[key]

def paste_center(img, layer, cx, cy, alpha=1.0, scale=1.0):
    if alpha <= 0.01 or scale <= 0.01: return
    l = layer
    if abs(scale - 1) > 0.01:
        l = l.resize((max(1, int(l.width * scale)), max(1, int(l.height * scale))), Image.BICUBIC)
    if alpha < 0.999:
        l = l.copy(); l.putalpha(l.split()[3].point(lambda v: int(v * alpha)))
    img.alpha_composite(l, (int(cx - l.width / 2), int(cy - l.height / 2)))

# ---------------- timeline ----------------
#  0.0 -  4.5  brand intro (logo-style)
#  4.5 -  9.5  bottle rises: Home-made Hair Oil, 100ml
#  9.5 - 15.0  Your Haircare Solution
# 15.0 - 21.0  ingredients orbit the bottle
# 21.0 - 25.5  Buy Now ₹250
# 25.5 - 30.0  For Your Order -> WhatsApp 9497282456
BOTTLE = BOTTLE_GLOW = WA_ICON = SHADOW = None

def bottle_pose(t):
    """returns (cx, cy, scale, alpha) of the bottle or None."""
    if t < 4.5 or t > 25.5: return None
    rise = ease_out(prog(t, 4.5, 6.0))
    cy = H * 0.62 + (1 - rise) * 1200 + 12 * math.sin(t * 1.6)
    cx = W / 2
    sc = 1.0
    # ingredients: shrink a bit
    k = ease_in_out(prog(t, 14.8, 15.6)) * (1 - ease_in_out(prog(t, 20.6, 21.4)))
    sc -= 0.22 * k
    cy += 20 * k
    # price: move left
    kp = ease_in_out(prog(t, 20.8, 21.8))
    cx -= 190 * kp
    sc -= 0.08 * kp
    ex = ease_in_out(prog(t, 24.9, 25.5))
    cy += ex * 1300
    return cx, cy, sc

def draw_bottle(img, t):
    p = bottle_pose(t)
    if not p: return
    cx, cy, sc = p
    ga = 0.7 + 0.3 * math.sin(t * 2.2)
    paste_center(img, BOTTLE_GLOW, cx, cy + 30, alpha=ga, scale=sc)
    paste_center(img, SHADOW, cx, cy + BOTTLE.height * sc / 2 + 10, alpha=0.8, scale=sc)
    b = BOTTLE.rotate(2.5 * math.sin(t * 1.1), resample=Image.BICUBIC, expand=True)
    paste_center(img, b, cx, cy, scale=sc)
    # shine sweep
    for (a0, a1) in [(6.2, 7.3), (17.0, 18.0)]:
        sw = prog(t, a0, a1)
        if 0 < sw < 1:
            band = Image.new("RGBA", b.size, (0, 0, 0, 0))
            x0 = -200 + sw * (b.width + 400)
            ImageDraw.Draw(band).polygon([(x0, 0), (x0 + 70, 0), (x0 - 180, b.height), (x0 - 250, b.height)],
                                         fill=(255, 255, 240, 120))
            band = band.filter(ImageFilter.GaussianBlur(10))
            band.putalpha(Image.composite(band.split()[3], Image.new("L", b.size, 0), b.split()[3]))
            paste_center(img, band, cx, cy, scale=sc)

def scene_intro(img, t):
    if t > 4.6: return
    # logo-like: big wreath of leaves + text
    k = ease_out(prog(t, 0.2, 1.4)) * (1 - ease_in_out(prog(t, 4.0, 4.6)))
    d = ImageDraw.Draw(img)
    R = 300
    cx, cy = W / 2, H * 0.40
    nleaf = int(18 * ease_out(prog(t, 0.2, 1.8)))
    for i in range(nleaf):
        an = math.pi * 0.62 + i * (math.pi * 1.76 / 18)
        lx, ly = cx + 450 * math.cos(an), cy + 300 * math.sin(an)
        lf = leaf_outline(46, YEL, int(255 * k)).rotate(-math.degrees(an) + 0, expand=True)
        img.alpha_composite(lf, (int(lx - lf.width / 2), int(ly - lf.height / 2)))
    for i, (sx, sy, r) in enumerate([(-300, -330, 44), (-360, -290, 22), (320, 330, 34), (380, 290, 18)]):
        s = abs(math.sin(t * 2 + i))
        star(d, cx + sx, cy + sy, r * (0.5 + 0.5 * s) * k, YEL + (int(255 * k),))
    up = ease_out(prog(t, 0.6, 1.6))
    a1 = fade_window(t, 0.6, 4.6, 0.8, 0.6)
    paste_center(img, TL("dr", "Dr Anusha's", F(BRAND, 165), BROWN, stroke=2), W/2, cy - 70 + (1-up)*50, a1)
    up2 = ease_out(prog(t, 1.1, 2.1))
    paste_center(img, TL("hs", "Hair Secrets", F(BRAND, 165), BROWN, stroke=2), W/2, cy + 80 + (1-up2)*50,
                 fade_window(t, 1.1, 4.6, 0.8, 0.6))
    a3 = fade_window(t, 2.2, 4.6, 0.7, 0.6)
    paste_center(img, TL("sub", "HOME-MADE HAIR OIL", F(SANS_B, 58), BROWN, spacing=8), W/2, H*0.66, a3)
    lk = ease_out(prog(t, 2.4, 3.2)) * (1 - ease_in_out(prog(t, 4.0, 4.6)))
    if lk > 0:
        d.line([W/2 - 300*lk, H*0.70, W/2 + 300*lk, H*0.70], fill=YEL + (255,), width=6)

def scene_homemade(img, t):
    a = fade_window(t, 5.0, 9.6, 0.7, 0.5)
    if a <= 0: return
    k = ease_back(prog(t, 5.0, 5.9))
    paste_center(img, TL("hm", "Home-made", F(SCRIPT, 150), BROWN), W/2, H*0.105, a, 0.6 + 0.4 * k)
    k2 = ease_back(prog(t, 5.5, 6.4))
    paste_center(img, TL("ho", "HAIR OIL", F(SANS_BL, 150), YEL, spacing=10, stroke=5, stroke_fill=BROWN), W/2, H*0.19,
                 fade_window(t, 5.5, 9.6, .6, .5), 0.6 + 0.4 * k2)
    # 100ml tag
    k3 = ease_back(prog(t, 6.6, 7.4))
    if k3 > 0:
        tag = TL("ml", "100 ml", F(SANS_XB, 64), WHITE, shadow=False)
        bgl = Image.new("RGBA", (tag.width + 20, tag.height - 10), (0, 0, 0, 0))
        ImageDraw.Draw(bgl).rounded_rectangle([0, 0, bgl.width - 1, bgl.height - 1], radius=bgl.height // 2, fill=BROWN)
        bgl.alpha_composite(tag, (10, -5))
        paste_center(img, bgl, W * 0.80, H * 0.43, fade_window(t, 6.6, 9.6, .4, .5), k3)

def scene_solution(img, t):
    if t < 9.6 or t > 15.2: return
    words = [("Your", F(SCRIPT, 120), BROWN, 0), ("Haircare", F(SCRIPT, 175), BROWN, 0),
             ("SOLUTION", F(SANS_XB, 124), YEL, 8)]
    ys = [H * 0.075, H * 0.145, H * 0.22]
    for i, (w, f, c, sp) in enumerate(words):
        t0 = 9.8 + i * 0.55
        a = fade_window(t, t0, 15.2, 0.5, 0.5)
        k = ease_back(prog(t, t0, t0 + 0.7))
        paste_center(img, TL("sol" + w, w, f, c, spacing=sp, stroke=5 if c == YEL else 0, stroke_fill=BROWN), W/2 + (1 - k) * (220 if i % 2 else -220), ys[i], a)
    # oil drops falling on the bottle cap
    p = bottle_pose(t)
    if p:
        cx, cy, sc = p
        top = cy - BOTTLE.height * sc / 2
        for i, t0 in enumerate([11.8, 12.5, 13.2]):
            k = prog(t, t0, t0 + 0.7)
            if 0 < k < 1:
                y = H * 0.27 + ease_in_out(k) * (top - H * 0.27 - 40)
                al = int(255 * (1 - prog(k, .85, 1)))
                dl = Image.new("RGBA", (60, 90), (0, 0, 0, 0))
                dd = ImageDraw.Draw(dl)
                dd.ellipse([10, 30, 50, 80], fill=YEL + (al,))
                dd.polygon([(30, 0), (12, 48), (48, 48)], fill=YEL + (al,))
                dd.ellipse([20, 48, 30, 62], fill=(255, 250, 220, al))
                img.alpha_composite(dl, (int(cx - 30), int(y)))

INGR = ["Rosemary", "Tulsi", "Coconut Oil", "Amla", "Black Cumin"]
def chip(label):
    tl = text_layer(label, F(SANS_B, 44), BROWN, shadow=False)
    w, h = tl.width + 50, tl.height - 6
    im = Image.new("RGBA", (w + 30, h + 30), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([15, 21, 15 + w, 21 + h], radius=h // 2, fill=(150, 90, 0, 90))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([15, 15, 15 + w, 15 + h], radius=h // 2, fill=YEL_L, outline=YEL, width=4)
    # leaf icon
    lf = leaf_outline(22, BROWN, 255, filled=True).rotate(-30, expand=True)
    im.alpha_composite(lf, (36, 15 + (h - lf.height) // 2))
    im.alpha_composite(tl, (15 + 30, 15 - 18))
    return im
CHIPS = None

def scene_ingredients(img, t):
    if t < 15.0 or t > 21.2: return
    a = fade_window(t, 15.2, 21.2, 0.6, 0.6)
    paste_center(img, TL("ing", "Made with", F(SCRIPT, 115), BROWN), W/2, H*0.085, a)
    paste_center(img, TL("ing2", "GOODNESS OF", F(SANS_XB, 90), YEL, spacing=8, stroke=4, stroke_fill=BROWN), W/2, H*0.15, a)
    pos = [(0.235, 0.36), (0.78, 0.44), (0.235, 0.56), (0.78, 0.66), (0.245, 0.78)]
    for i, c in enumerate(CHIPS):
        t0 = 15.9 + i * 0.5
        k = ease_back(prog(t, t0, t0 + 0.6))
        al = fade_window(t, t0, 21.2, 0.3, 0.5)
        bob = 8 * math.sin(t * 2 + i)
        paste_center(img, c, W * pos[i][0], H * pos[i][1] + bob, al, k)

def scene_price(img, t):
    if t < 21.0 or t > 25.6: return
    a = fade_window(t, 21.2, 25.6, 0.6, 0.6)
    paste_center(img, TL("buy", "BUY NOW", F(SANS_BL, 140), BROWN, spacing=10), W/2, H*0.12, a,
                 0.7 + 0.3 * ease_back(prog(t, 21.2, 22.0)))
    k = ease_back(prog(t, 21.9, 22.8))
    if k <= 0: return
    pulse = 1 + 0.04 * math.sin((t - 22.8) * 5) if t > 22.8 else 1
    R = 200
    badge = Image.new("RGBA", (R * 2 + 90, R * 2 + 90), (0, 0, 0, 0))
    bd = ImageDraw.Draw(badge)
    c = R + 45
    for i in range(24):
        an = i * math.pi / 12 + t * 0.4
        r1 = R + 32 if i % 2 == 0 else R + 6
        bd.polygon([(c + R * .8 * math.cos(an - .13), c + R * .8 * math.sin(an - .13)),
                    (c + r1 * math.cos(an), c + r1 * math.sin(an)),
                    (c + R * .8 * math.cos(an + .13), c + R * .8 * math.sin(an + .13))], fill=YEL + (255,))
    bd.ellipse([c - R, c - R, c + R, c + R], fill=BROWN + (255,))
    bd.ellipse([c - R + 14, c - R + 14, c + R - 14, c + R - 14], outline=YEL_L + (255,), width=4)
    def ct(y, s, font, fill):
        bb = bd.textbbox((0, 0), s, font=font)
        bd.text((c - (bb[2] - bb[0]) / 2 - bb[0], y - (bb[3] - bb[1]) / 2 - bb[1]), s, font=font, fill=fill)
    ct(c - 100, "ONLY", F(SANS_B, 46), YEL_L)
    ct(c + 5, "₹250", F(SANS_BL, 124), WHITE)
    ct(c + 105, "100 ml", F(SANS_SB, 38), YEL_L)
    paste_center(img, badge, W * 0.72, H * 0.42, a, k * pulse)
    d = ImageDraw.Draw(img)
    for i in range(5):
        s = abs(math.sin(t * 3 + i * 1.7))
        star(d, W*0.72 + 270 * math.cos(i * 1.3), H*0.42 + 270 * math.sin(i * 1.3), 26 * s, YEL + (int(240 * s * a),))

def wa_icon(size):
    s = size * 3
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([s*.06, s*.04, s*.94, s*.88], fill=WHITE + (255,))
    d.polygon([(s*.12, s*.98), (s*.2, s*.68), (s*.4, s*.84)], fill=WHITE + (255,))
    d.ellipse([s*.14, s*.12, s*.86, s*.80], fill=WA + (255,))
    hs = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(hs).rounded_rectangle([s*.42, s*.22, s*.58, s*.70], radius=int(s*.08), fill=WHITE + (255,))
    im.alpha_composite(hs.rotate(40, center=(s*.5, s*.46), resample=Image.BICUBIC))
    return im.resize((size, size), Image.LANCZOS)

def scene_cta(img, t):
    if t < 25.3: return
    paste_center(img, TL("dr2", "Dr Anusha's", F(BRAND, 140), BROWN, stroke=2), W/2, H*0.10, ease_out(prog(t, 25.3, 26.0)))
    paste_center(img, TL("hs2", "Hair Secrets", F(BRAND, 140), BROWN, stroke=2), W/2, H*0.165, ease_out(prog(t, 25.5, 26.2)))
    paste_center(img, TL("hm2", "Home-made Hair Oil  •  ₹250", F(SANS_B, 52), (196, 110, 0)), W/2, H*0.225,
                 ease_out(prog(t, 25.7, 26.4)), 1.0)
    k = ease_back(prog(t, 25.6, 26.5))
    if k > 0:
        paste_center(img, BOTTLE_GLOW, W/2, H*0.43, 0.8 * k, 0.6)
        paste_center(img, BOTTLE, W/2, H*0.425 + 8 * math.sin(t * 1.6), 1.0, 0.52 * k)
    paste_center(img, TL("fyo", "For Your Order", F(SCRIPT, 110), BROWN), W/2, H*0.645, ease_out(prog(t, 26.3, 27.0)))
    k2 = ease_back(prog(t, 26.8, 27.7))
    if k2 > 0:
        pulse = 1 + 0.035 * math.sin((t - 27.7) * 6) if t > 27.7 else 1
        pw, ph = 900, 230
        pill = Image.new("RGBA", (pw + 60, ph + 60), (0, 0, 0, 0))
        sh = Image.new("RGBA", pill.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([30, 42, 30 + pw, 42 + ph], radius=ph // 2, fill=(0, 80, 30, 110))
        pill.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
        pd = ImageDraw.Draw(pill)
        pd.rounded_rectangle([30, 30, 30 + pw, 30 + ph], radius=ph // 2, fill=WA + (255,))
        pill.alpha_composite(WA_ICON, (70, 30 + (ph - WA_ICON.height) // 2))
        pd.text((260, 60), "WhatsApp", font=F(SANS_SB, 52), fill=(235, 255, 240))
        pd.text((258, 126), "94972 82456", font=F(SANS_XB, 88), fill=WHITE)
        paste_center(img, pill, W/2, H*0.775, 1.0, k2 * pulse)
    if t > 28.0:
        blink = 0.5 + 0.5 * math.sin((t - 28) * 5)
        paste_center(img, TL("tap", "Message us now to order!", F(SANS_SB, 48), BROWN), W/2, H*0.88,
                     ease_out(prog(t, 28.0, 28.5)) * (0.6 + 0.4 * blink))

def render(t, BG):
    img = BG.copy()
    draw_ambient(img, t)
    draw_bottle(img, t)
    for sc in (scene_intro, scene_homemade, scene_solution, scene_ingredients, scene_price, scene_cta):
        sc(img, t)
    fa = min(prog(t, 0, 0.4), 1 - prog(t, DUR - 0.4, DUR))
    if fa < 1:
        img = Image.blend(Image.new("RGBA", (W, H), CREAM + (255,)), img, fa)
    return img.convert("RGB")

def setup():
    global BOTTLE, BOTTLE_GLOW, WA_ICON, SHADOW, CHIPS
    BOTTLE = load_bottle()
    g = Image.new("RGBA", (BOTTLE.width + 800, BOTTLE.height + 700), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([260, 250, g.width - 260, g.height - 250], fill=YEL + (150,))
    BOTTLE_GLOW = g.filter(ImageFilter.GaussianBlur(90))
    SHADOW = Image.new("RGBA", (440, 90), (0, 0, 0, 0))
    ImageDraw.Draw(SHADOW).ellipse([20, 20, 420, 70], fill=(90, 50, 10, 120))
    SHADOW = SHADOW.filter(ImageFilter.GaussianBlur(12))
    WA_ICON = wa_icon(150)
    CHIPS = [chip(x) for x in INGR]
    return make_bg()

def main():
    BG = setup()
    if os.environ.get("PREVIEW"):
        for t in map(float, os.environ["PREVIEW"].split(",")):
            render(t, BG).resize((540, 960), Image.LANCZOS).save(os.path.join(PREV_DIR, f"p_{t:05.1f}.png"))
        return
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-shortest", "-movflags", "+faststart", OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(N):
        p.stdin.write(render(f / FPS, BG).tobytes())
        if f % 150 == 0: print(f"frame {f}/{N}", flush=True)
    p.stdin.close(); p.wait()
    print("done:", OUT)

if __name__ == "__main__":
    main()
