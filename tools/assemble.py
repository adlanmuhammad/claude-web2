"""Assemble the final, self-contained index.html (mirrored scene).

All geometry is in half-pixel units of the 2000x1116 artwork (viewBox 0 0 4000 2232).
Mirroring: x' = 4000 - x.
"""
import json, math, re, sys, numpy as np, cv2, potrace
from scipy import ndimage as ndi

SEG, OUT = sys.argv[1], sys.argv[2]
W2, H2 = 4000, 2232
regs = json.load(open(f"{SEG}/regions.json"))
skymask = json.load(open(f"{SEG}/skymask.json"))["d"]
objs = json.load(open(f"{SEG}/sky_objects.json"))
SC = ["night", "morning", "day", "evening"]
PFX = ["n", "m", "d", "e"]

# ------------------------------------------------------------------ paths
def parse(d):
    out = []
    for cmd, args in re.findall(r"([MLCZ])([^MLCZ]*)", d):
        nums = list(map(float, re.findall(r"-?\d+(?:\.\d+)?", args)))
        out.append((cmd, nums))
    return out

class PathWriter:
    """Minimal SVG path text: implicit command repetition, '-' doubles as separator.
    All coordinates here are integers (half-pixel units)."""
    def __init__(self):
        self.s, self.last, self.digit = [], None, False
    def cmd(self, c, nums):
        if c != self.last or c in "Mz":
            self.s.append(c); self.digit = False
        for v in nums:
            t = str(int(round(v)))
            if self.digit and not t.startswith("-"):
                self.s.append(" ")
            self.s.append(t); self.digit = True
        self.last = c
    def text(self):
        return "".join(self.s)

def compact(d, flip=True):
    """absolute M/L/C/Z -> (mirrored) relative path text"""
    w = PathWriter()
    cx = cy = sx = sy = 0
    for cmd, n in parse(d):
        if flip:
            n = [W2 - v if i % 2 == 0 else v for i, v in enumerate(n)]
        if cmd == "M":
            cx, cy = n[0], n[1]; sx, sy = cx, cy
            w.cmd("M", [cx, cy])
        elif cmd == "L":
            for k in range(0, len(n), 2):
                dx, dy = n[k] - cx, n[k + 1] - cy
                if dx == 0 and dy == 0: continue
                if dx == 0: w.cmd("v", [dy])
                elif dy == 0: w.cmd("h", [dx])
                else: w.cmd("l", [dx, dy])
                cx, cy = n[k], n[k + 1]
        elif cmd == "C":
            for k in range(0, len(n), 6):
                w.cmd("c", [n[k] - cx, n[k + 1] - cy, n[k + 2] - cx, n[k + 3] - cy, n[k + 4] - cx, n[k + 5] - cy])
                cx, cy = n[k + 4], n[k + 5]
        elif cmd == "Z":
            w.cmd("z", []); cx, cy = sx, sy
    return w.text()

def fx(x):      # mirror an x given in pixel units -> half-px units
    return round(2 * (2000 - x))

# ------------------------------------------------------------------ paints
def paint(p, gid):
    if "flat" in p:
        return p["flat"], ""
    stops = "".join(
        f'<stop offset="{o:g}" stop-color="{c}"/>' if o not in (0, 0.0) else f'<stop stop-color="{c}"/>'
        for o, c in p["stops"])
    g = (f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{fx(p["x1"])}" y1="{2*p["y1"]}" '
         f'x2="{fx(p["x2"])}" y2="{2*p["y2"]}">{stops}</linearGradient>')
    return f"url(#{gid})", g

# ------------------------------------------------------ wall = hero background (HSL)
# Tembok bukan SVG lagi: warnanya = background hero, hsl(var(--dc-h) var(--dc-s) var(--dc-l)).
# Transisi hanya mengubah 3 angka itu (hue, saturation, lightness).
WALL_HSL = {                      # (hue, sat %, light %)
    "night":   (231, 55, 17),     # biru tengah malam
    "morning": (258, 31, 24),     # ungu-plum fajar
    "day":     (218, 48, 29),     # biru segar siang
    "evening": (261, 32, 19),     # ungu-plum senja
}
NAMES_ID = {"night": "malam", "morning": "pagi", "day": "siang", "evening": "sore"}

# Stage = potongan artwork yang tidak berisi tembok/lantai: x 900..2000 (mirrored), y 0..960
# (y 960 = ujung bawah tirai -> batas bawah section).
SX0, SY1 = 900, 960
SW = 2000 - SX0
VB = f"{2*SX0} 0 {2*SW} {2*SY1}"

# Tirai/kusen/kosen: satu warna (putih atau hitam) + transparansi, dihitung relatif ke warna tembok
# asli (malam) sehingga mengikuti warna background apa pun.
WALL_REF = np.array([0x16, 0x1b, 0x3c], float)
DROP = {12, 48, 49}               # tembok, tembok bawah jendela, lantai
def _rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
def _alpha(h, sign):
    d = _rgb(h) - WALL_REF
    a = np.mean(d / (255 - WALL_REF)) if sign > 0 else np.mean(-d / WALL_REF)
    return float(np.clip(a, 0, 1))

# -------------------------------------------------------- evening rim light
def pl_to_d(pl, ox=0, oy=0):
    o = []
    for c in pl:
        o.append(f"M{round(2*(c.start_point.x+ox))} {round(2*(c.start_point.y+oy))}")
        for sg in c.segments:
            if sg.is_corner: o.append(f"L{round(2*(sg.c.x+ox))} {round(2*(sg.c.y+oy))}L{round(2*(sg.end_point.x+ox))} {round(2*(sg.end_point.y+oy))}")
            else: o.append("C" + " ".join(f"{round(2*(p.x+ox))} {round(2*(p.y+oy))}" for p in (sg.c1, sg.c2, sg.end_point)))
        o.append("Z")
    return "".join(o)

# ------------------------------------------------------------------ stars
SP = "M0-6C.8-1 1-.8 6 0C1 .8.8 1 0 6C-.8 1-1 .8-6 0C-1-.8-.8-1 0-6z"   # 4-point sparkle, r=6
TWINKLE = {(306, 146), (372, 287), (467, 38), (745, 313), (746, 35)}
static_stars, tw_stars = [], []
for st in objs["stars"]:
    if st["peak"] < 150 or max(st["w"], st["h"]) > 2.5 * min(st["w"], st["h"]):
        continue
    x, y = st["x"], st["y"]
    op = min(1, st["peak"] / 215)
    if st["kind"] == "spark":
        sc = round(max(st["w"], st["h"]) / 2 / 6 * 2, 2)          # half-px units
        if (round(x), round(y)) in TWINKLE:
            tw_stars.append((2000 - x, y, max(st["w"], st["h"])))
        else:
            static_stars.append(f'<use href="#dcSp" transform="translate({fx(x)} {round(2*y)})scale({sc:g})"' + (f' opacity="{op:.2f}"' if op < .97 else "") + "/>")
    else:
        r = max(1.0, (min(st["w"], st["h"]) - 2) / 2) * 2
        static_stars.append(f'<circle cx="{fx(x)}" cy="{round(2*y)}" r="{r:g}"' + (f' opacity="{op:.2f}"' if op < .97 else "") + "/>")

# ------------------------------------------------------------------- moon
mo = objs["moon"]
mcx, mcy = 2000 - mo["center"][0], mo["center"][1]           # mirrored, px
MB = 150                                                       # half-size of moon box (px)
moon_d = compact(mo["d"])
craters = "".join(f'<ellipse cx="{fx(c[0])}" cy="{round(2*c[1])}" rx="{max(2, round(2*c[2]*.8))}" ry="{max(2, round(2*c[3]*.8))}"/>' for c in mo["craters"])
# moon zone (where the moon may travel) in px; mask = sky shapes only
# Moon path: semicircle (left -> right) around ARC_C, through the moon's original night position.
# Chosen so the moon is fully hidden behind the left peak/frame at RISE_DEG and behind the
# right mountain at SET_DEG (angles are relative to the night position, + = clockwise/right).
ARC_C = (1495.0, 410.0)                                         # mirrored px
ARC_R = math.hypot(mcx - ARC_C[0], mcy - ARC_C[1])
RISE_DEG, SET_DEG = -75, 143
ZX0, ZX1 = max(0, ARC_C[0] - ARC_R - MB), min(2000, ARC_C[0] + ARC_R + MB)
ZY0, ZY1 = 0, 760
mask_svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='{round(2*ZX0)} {2*ZY0} {round(2*(ZX1-ZX0))} {2*(ZY1-ZY0)}' "
            f"preserveAspectRatio='none'><path d='{compact(skymask)}'/></svg>")
mask_uri = "data:image/svg+xml," + mask_svg.replace("<", "%3C").replace(">", "%3E").replace("#", "%23").replace('"', "'")
pct = lambda v, tot: f"{100 * v / tot:.4g}%"

def glass_clip(x0, y0, x1, y1):      # clip-path inset (relatif kotak elemen) agar hanya tampak di kaca
    w, h = x1 - x0, y1 - y0
    return (f"clip-path:inset({100*max(0, -y0)/h:.3f}% {100*max(0, x1 - 1802)/w:.3f}% "
            f"{100*max(0, y1 - 732)/h:.3f}% {100*max(0, 1217 - x0)/w:.3f}%)")
zone_style = (f"left:{pct(ZX0 - SX0, SW)};top:{pct(ZY0, SY1)};width:{pct(ZX1 - ZX0, SW)};height:{pct(ZY1 - ZY0, SY1)};" + glass_clip(ZX0, ZY0, ZX1, ZY1))
moon_style = (f"left:{pct(mcx - MB - ZX0, ZX1 - ZX0)};top:{pct(mcy - MB - ZY0, ZY1 - ZY0)};"
              f"width:{pct(2 * MB, ZX1 - ZX0)};height:{pct(2 * MB, ZY1 - ZY0)}")
arc_x = f"{100 * (ARC_C[0] - mcx) / (2 * MB):.4g}%"          # arc centre relative to moon box
arc_y = f"{100 * (ARC_C[1] - mcy) / (2 * MB):.4g}%"
mvb = f"{round(2*(mcx-MB))} {round(2*(mcy-MB))} {4*MB} {4*MB}"
# glow falloff fitted from the night image (brightness above sky vs. distance)
moon_glow = (f'<svg class="dc-moon-glow" viewBox="{mvb}"><radialGradient id="dcMg" cx="{round(2*mcx)}" cy="{round(2*mcy)}" r="{2*MB}" gradientUnits="userSpaceOnUse">'
             '<stop offset=".3" stop-color="#ffefb0" stop-opacity=".26"/><stop offset=".37" stop-color="#ffefb0" stop-opacity=".19"/>'
             '<stop offset=".43" stop-color="#ffefb0" stop-opacity=".14"/><stop offset=".5" stop-color="#ffefb0" stop-opacity=".09"/>'
             '<stop offset=".6" stop-color="#ffefb0" stop-opacity=".045"/><stop offset=".73" stop-color="#ffefb0" stop-opacity=".016"/>'
             '<stop offset="1" stop-color="#ffefb0" stop-opacity="0"/></radialGradient>'
             f'<circle cx="{round(2*mcx)}" cy="{round(2*mcy)}" r="{2*MB}" fill="url(#dcMg)"/></svg>')
moon_body = (f'<svg viewBox="{mvb}"><path fill="{mo["body"]}" d="{moon_d}"/><g fill="{mo["crater"]}">{craters}</g></svg>')

# ---------------------------------------------------------------- birds
# 3 burung terbang kanan -> kiri, di-mask ke langit (lewat di belakang kusen/tirai/gunung).
BX0, BX1, BY0, BY1 = 1080, 1960, 0, 700
# Birds fly IN FRONT of the clouds: their mask = sky + cloud regions (still behind frame/curtains/mountains).
_lab = np.load(f"{SEG}/labels_final.npy")
_skycloud = np.isin(_lab, [5, 7, 13, 14, 18, 20, 27] + [16, 19, 21, 24, 25])   # SKY + CLOUD region ids
_skycloud = cv2.dilate(_skycloud.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0  # close AA seams between them
_pl = potrace.Bitmap(~_skycloud).trace(turdsize=20, alphamax=0.75, opticurve=True, opttolerance=0.3)
birdmask_d = compact(pl_to_d(_pl))
bmask_svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='{2*BX0} {2*BY0} {2*(BX1-BX0)} {2*(BY1-BY0)}' "
             f"preserveAspectRatio='none'><path d='{birdmask_d}'/></svg>")
bird_mask = "data:image/svg+xml," + bmask_svg.replace("<", "%3C").replace(">", "%3E").replace("#", "%23").replace('"', "'")
bird_zone = f"left:{pct(BX0 - SX0, SW)};top:{pct(BY0, SY1)};width:{pct(BX1 - BX0, SW)};height:{pct(BY1 - BY0, SY1)};" + glass_clip(BX0, BY0, BX1, BY1)
# Sprite strip of a falcon's wingbeat, traced from the reference video (14 frames, facing left).
bs = json.load(open(f"{SEG}/bird_strip.json"))
BFW, BFH, BN = bs["fw"], bs["fh"], bs["n"]
BIRD_SVG = f'<svg viewBox="0 0 {BFW*BN} {BFH}"><use href="#dcBird"/></svg>'
FLY_DX, FLY_DROP, FLY_WAVE = -900, 34, 9            # px: jarak terbang, turun total, amplitudo naik-turun
birds = []
# (centre x, centre y, frame width px, wingbeat duration s)
for k, (cx, cy, w, flap) in enumerate([(1900, 176, 62, .95), (1960, 146, 53, .88), (2010, 202, 46, .8)]):
    h = w * BFH / BFW
    birds.append(f'<b class="dc-bird" data-dx="{100*FLY_DX/w:.1f}" data-dy="{100*FLY_DROP/h:.1f}" data-wave="{100*FLY_WAVE/h:.1f}" '
                 f'style="left:{pct(cx - w/2 - BX0, BX1 - BX0)};top:{pct(cy - h/2 - BY0, BY1 - BY0)};width:{pct(w, BX1 - BX0)};'
                 f'--flap:{flap}s;--flap-delay:-{k*.31:.2f}s">{BIRD_SVG}</b>')
birds_html = "".join(birds)

tw_html = "".join(
    f'<i style="left:{pct(x - s / 2 - SX0, SW)};top:{pct(y - s / 2, SY1)};width:{pct(s, SW)};animation-delay:{-k * 1.37:.2f}s"></i>'
    for k, (x, y, s) in enumerate(tw_stars))

# ---------------------------------------------------------------- scenes
view_regs = [g for g in regs if g["view"]]
defs_paths = "".join(f'<path id="dc{k:x}" d="{compact(g["d"])}"/>' for k, g in enumerate(view_regs))
# kaca jendela: gabungan semua region pemandangan (tanpa dilatasi), +1px agar tidak ada celah
_glass = np.isin(_lab, [g["id"] for g in view_regs])
_glass = cv2.dilate(_glass.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
GL_X0, GL_X1, GL_Y1 = 1217, 1802, 732
glass_d = f"M{2*GL_X0} 0H{2*GL_X1}V{2*GL_Y1}H{2*GL_X0}Z"
# kotak kaca (untuk canvas WebGL): bbox area kaca, mirrored, +2px
_gy, _gx = np.nonzero(_glass)
GX0, GX1, GY0, GY1 = GL_X0, GL_X1, 0, GL_Y1
gl_style = f"left:{pct(GX0 - SX0, SW)};top:{pct(GY0, SY1)};width:{pct(GX1 - GX0, SW)};height:{pct(GY1 - GY0, SY1)}"
gl_vb = f"{2*GX0} {2*GY0} {2*(GX1-GX0)} {2*(GY1-GY0)}"
gl_horizon = f"{(480 - GY0) / (GY1 - GY0):.3f}"        # garis cakrawala (relatif tinggi kotak kaca)
print("glass box", GX0, GY0, GX1, GY1, "horizon", gl_horizon)
scene_svgs = []
for si, name in enumerate(SC):
    grads, uses = [], []
    for k, g in enumerate(view_regs):
        f, gd = paint(g["paints"][si], f"dc{PFX[si]}{k:x}")
        if gd: grads.append(gd)
        uses.append(f'<use href="#dc{k:x}" fill="{f}"/>')
    extra = f'<g fill="#fff">{"".join(static_stars)}</g>' if name == "night" else ""
    cls = "dc-scene" + ("" if si == 0 else " is-off")
    scene_svgs.append(f'<svg class="{cls}" data-scene="{name}" viewBox="{VB}" preserveAspectRatio="none">'
                      f'<defs>{"".join(grads)}</defs><g clip-path="url(#dcGlass)">{"".join(uses)}{extra}</g></svg>')

# ------------------------------------------------- room overlay (static, 1 SVG)
room_parts, room_grads, kept = [], [], []
for g in regs:
    if g["view"] or g["id"] in DROP: continue
    p = g["paints"][0]                                   # warna malam = referensi
    cols = [p["flat"]] if "flat" in p else [c for _, c in p["stops"]]
    sign = 1 if np.mean([(_rgb(c) - WALL_REF).mean() for c in cols]) >= 0 else -1
    alphas = [_alpha(c, sign) for c in cols]
    if max(alphas) < .02: continue                       # praktis sama dengan tembok -> tidak perlu
    m = (_lab == g["id"])                                # path EXACT (tanpa dilatasi): overlay transparan tidak boleh tumpang tindih
    d = compact(pl_to_d(potrace.Bitmap(~m).trace(turdsize=6, alphamax=1.0, opticurve=True, opttolerance=0.3)))
    col = "#fff" if sign > 0 else "#000"
    if "flat" in p:
        room_parts.append(f'<path fill="{col}" fill-opacity="{alphas[0]:.3f}" d="{d}"/>')
    else:
        gid = f"dcR{g['id']}"
        st = "".join(f'<stop offset="{o:g}" stop-color="{col}" stop-opacity="{a:.3f}"/>' for (o, _), a in zip(p["stops"], alphas))
        room_grads.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{fx(p["x1"])}" y1="{2*p["y1"]}" x2="{fx(p["x2"])}" y2="{2*p["y2"]}">{st}</linearGradient>')
        room_parts.append(f'<path fill="url(#{gid})" d="{d}"/>')
    kept.append((g["id"], col, round(max(alphas), 3)))
room_svg = (f'<svg class="dc-room" viewBox="{VB}" preserveAspectRatio="none" aria-hidden="true">'
            f'<path fill="#fff" fill-opacity=".07" fill-rule="evenodd" d="M{2*(GL_X0-12)} 0H{2*(GL_X1+12)}V{2*(GL_Y1+12)}H{2*(GL_X0-12)}Z'
            f'M{2*GL_X0} 0V{2*GL_Y1}H{2*GL_X1}V0Z"/></svg>')
stars_clip = glass_clip(SX0, 0, 2000, SY1)
print("room overlay regions", kept)

# CSS: warna tembok per suasana (hanya angka HSL yang berubah)
wall_css = "\n".join(
    (f'.daycycle .dc-wall,.daycycle .dc-content::before' if n == "night" else
     f'.daycycle[data-ambient="{NAMES_ID[n]}"] .dc-wall,.daycycle[data-ambient="{NAMES_ID[n]}"] .dc-content::before')
    + f'{{--dc-h:{h};--dc-s:{s_}%;--dc-l:{l}%}}' for n, (h, s_, l) in WALL_HSL.items())
wall_fallback = "hsl({} {}% {}%)".format(*WALL_HSL["night"])
wall_css += "\n" + "\n".join(
    (".daycycle" if n == "night" else f'.daycycle[data-ambient="{NAMES_ID[n]}"]') + "{--dc-wall:hsl(%d %d%% %d%%)}" % WALL_HSL[n] for n in WALL_HSL)
desk = json.load(open(f"{SEG}/../vec_desk.json"))
def hot(k, r):
    x0, y0, x1, y1 = r; VHd = desk["vh"]
    return (f'left:{100*x0/773:.2f}%;top:{100*y0/VHd:.2f}%;width:{100*(x1-x0)/773:.2f}%;height:{100*(y1-y0)/VHd:.2f}%')

shared_defs = (f'<svg class="dc-defs" width="0" height="0" aria-hidden="true" focusable="false"><defs>'
               f'<clipPath id="dcGlass" clipPathUnits="userSpaceOnUse"><path d="{glass_d}"/></clipPath>'
               f'<path id="dcSp" d="{SP}"/>'
               f'<path id="dcBird" fill="currentColor" d="{bs["d"]}"/>'
               f'<g fill-rule="evenodd">{defs_paths}</g></defs></svg>')
# fill-rule must live on the referenced paths themselves (use > shadow tree inherits from <use>)
shared_defs = shared_defs.replace('<path id="dc', '<path fill-rule="evenodd" id="dc').replace('<path fill-rule="evenodd" id="dcSp"', '<path id="dcSp"')
shared_defs = shared_defs.replace('<g fill-rule="evenodd">', "").replace("</g></defs>", "</defs>")

# versi = jumlah pembaruan index.html di riwayat git repo + 1 (build ini)
import subprocess, datetime
REPO = "/home/user/claude-web2"
try:
    _n = len(subprocess.run(["git", "-C", REPO, "log", "--oneline", "--", "index.html"], capture_output=True, text=True, check=True).stdout.split("\n")) - 1
except Exception:
    _n = 0
VERSION = str(_n + 1)
_BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
_d = datetime.date.today()
VERSION_DATE = f"{_d.day} {_BULAN[_d.month - 1]} {_d.year}"
tpl = open("template.html").read()
html = (tpl.replace("{{DEFS}}", shared_defs)
           .replace("{{SCENES}}", "\n      ".join(scene_svgs))
           .replace("{{MASK}}", mask_uri)
           .replace("{{ZONE_STYLE}}", zone_style)
           .replace("{{MOON_STYLE}}", moon_style)
           .replace("{{MOON_GLOW}}", moon_glow)
           .replace("{{MOON_BODY}}", moon_body)
           .replace("{{ARC_X}}", arc_x).replace("{{ARC_Y}}", arc_y)
           .replace("{{RISE_DEG}}", str(RISE_DEG)).replace("{{SET_DEG}}", str(SET_DEG))
           .replace("{{TWINKLE}}", tw_html)
           .replace("{{GL_WALLS}}", ",".join("{} {} {}".format(*WALL_HSL[n]) for n in SC))
           .replace("{{GL_STYLE}}", gl_style).replace("{{GL_VB}}", gl_vb).replace("{{GL_HORIZON}}", gl_horizon)
           .replace("{{VERSION}}", VERSION).replace("{{VERSION_DATE}}", VERSION_DATE)
           .replace("{{ROOM}}", room_svg).replace("{{STARS_CLIP}}", stars_clip)
           .replace("{{DESK_SVG}}", desk["svg"]).replace("{{DESK_CSS}}", desk["css"]).replace("{{DESK_MASK}}", desk["mask"])
           .replace("{{DESK_RATIO}}", f"773/{desk['vh']}")
           .replace("{{HOT_POSTER}}", hot("poster", desk["rects"]["poster"])).replace("{{HOT_KOMPUTER}}", hot("komputer", desk["rects"]["komputer"]))
           .replace("{{HOT_HP}}", hot("hp", desk["rects"]["hp"])).replace("{{HOT_GANTUNGAN}}", hot("gantungan", desk["rects"]["gantungan"])).replace("{{WALL_CSS}}", wall_css).replace("{{WALL_FALLBACK}}", wall_fallback)
           .replace("{{STAGE_RATIO}}", f"{SW}/{SY1}").replace("{{STAGE_K}}", f"{SW/SY1:.6g}")
           .replace("{{BIRD_ZONE}}", bird_zone).replace("{{BIRD_MASK}}", bird_mask)
           .replace("{{BIRDS}}", birds_html)
           .replace("{{BIRD_RATIO}}", f"{BFW}/{BFH}").replace("{{BIRD_STRIP_W}}", f"{100*BN}%").replace("{{BIRD_STEPS}}", str(BN)))
open(OUT, "w").write(html)
import gzip
raw = html.encode()
print("index.html", len(raw), "bytes; gzip", len(gzip.compress(raw, 9)))
print("twinkle stars", len(tw_stars), "static", len(static_stars))
