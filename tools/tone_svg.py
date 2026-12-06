"""Selaraskan warna aset vektor dengan ambience ruangan.
- Warna netral & keluarga navy (papan poster, garis poster, lampu, ring) -> putih/hitam transparan,
  relatif ke warna tembok, sehingga otomatis mengikuti warna tembok di semua suasana.
- Warna aksen (logo Figma, ikon, kayu meja) & karakter gantungan kunci -> tetap opak, ditarik ke
  rona ruangan di ruang warna OKLab (chroma diturunkan, hue sedikit digeser ke hue tembok)."""
import re, sys, math
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()
import os
WALL = tuple(int(v) for v in os.environ.get('DC_WALL', '54,42,80').split(','))   # warna tembok suasana
def lin(c): c /= 255; return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
def gam(c): c = min(max(c, 0), 1); return 255 * (12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055)
def to_lab(rgb):
    r, g, b = (lin(float(v)) for v in rgb)
    l = (.4122214708*r + .5363325363*g + .0514459929*b) ** (1/3); m = (.2119034982*r + .6806995451*g + .1073969566*b) ** (1/3); q = (.0883024619*r + .2817188376*g + .6299787005*b) ** (1/3)
    return (.2104542553*l + .7936177850*m - .0040720468*q, 1.9779984951*l - 2.4285922050*m + .4505937099*q, .0259040371*l + .7827717662*m - .8086757660*q)
def from_lab(L, A, B):
    l = (L + .3963377774*A + .2158037573*B) ** 3; m = (L - .1055613458*A - .0638541728*B) ** 3; q = (L - .0894841775*A - 1.2914855480*B) ** 3
    return tuple(round(gam(v)) for v in (4.0767416621*l - 3.3077115913*m + .2309699292*q, -1.2684380046*l + 2.6097574011*m - .3413193965*q, -.0041960863*l - .7034186147*m + 1.7076147010*q))
WL, WA, WB = to_lab(WALL); WH = math.atan2(WB, WA)
def hexrgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
def tone(h, k):                             # k = kekuatan penyelarasan (0..1)
    L, A, B = to_lab(hexrgb(h)); C = math.hypot(A, B); H = math.atan2(B, A)
    d = math.atan2(math.sin(WH - H), math.cos(WH - H))
    H += d * .22 * k; C *= 1 - .30 * k
    L = L * (1 - .12 * k) + WL * .12 * k
    A, B = C * math.cos(H), C * math.sin(H)
    A, B = A * (1 - .15 * k) + WA * .15 * k, B * (1 - .15 * k) + WB * .15 * k
    return '#%02x%02x%02x' % from_lab(L, A, B)
VARMODE = os.environ.get('DC_VAR') == '1'
def wallmix(a, t):   # warna = campuran tembok dengan hitam/putih; di mode VAR jadi token untuk CSS color-mix
    if VARMODE: return f'MIX({a:.3f},{t})'
    return '#%02x%02x%02x' % tuple(round(WALL[i] * (1 - a) + t * a) for i in range(3))
def overlay(h):                             # -> (warna, opacity)
    c = hexrgb(h)
    lum = lambda v: .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    if lum(c) >= lum(WALL):
        a = sum((c[i] - WALL[i]) / (255 - WALL[i]) for i in range(3)) / 3; col = '#fff'
    else:
        a = sum((WALL[i] - c[i]) / WALL[i] for i in range(3)) / 3; col = '#000'
    a = min(max(a * 1.15 + .06, .06), .92)
    t = 255 if col == '#fff' else 0
    return wallmix(a, t), None
def kind(h):
    L, A, B = to_lab(hexrgb(h)); C = math.hypot(A, B); Hd = math.degrees(math.atan2(B, A)) % 360
    if C < .015: return 'neutral'
    if 235 <= Hd <= 272 and C < .105 and L < .7: return 'neutral'      # navy / biru poster
    return 'accent'
def first_xy(tag):
    m = re.search(r'\bd="M\s*([-\d.]+)[ ,]([-\d.]+)', tag) or re.search(r'\bx="([-\d.]+)"[^>]*\by="([-\d.]+)"', tag) or re.search(r'\bcx="([-\d.]+)"[^>]*\bcy="([-\d.]+)"', tag)
    return (float(m.group(1)), float(m.group(2))) if m else (None, None)
CHAR = (640, 300, 712, 472)                 # karakter gantungan kunci (koordinat SVG)
stats = {'overlay': 0, 'accent': 0, 'char': 0}
def fix(m):
    tag = m.group(0)
    if 'id="bulb"' in tag or 'url(#' in tag: return tag
    mo = re.search(r'fill="(black|white|#000000|#FFFFFF)" fill-opacity="([\d.]+)"', tag)
    if mo:
        al = float(mo.group(2)); t = 255 if mo.group(1) in ('white', '#FFFFFF') else 0
        c = wallmix(al, t)
        stats['overlay'] += 1
        return tag.replace(mo.group(0), f'fill="{c}"')
    if 'fill="#60B5FF"' in tag and 'width="577.24"' in tag:      # alas biru di bawah papan poster (tak pernah terlihat)
        return tag.replace('fill="#60B5FF"', 'fill="#60B5FF" fill-opacity="0"')
    if 'fill="#202E42"' in tag and 'width="577.24"' in tag:       # papan poster: tetap opak, nada ruangan
        mon = wallmix(.31, 0)            # = bezel monitor (hitam 31% di atas tembok)
        return tag.replace('fill="#202E42"', f'fill="{mon}"')
    x, y = first_xy(tag)
    in_char = x is not None and CHAR[0] <= x <= CHAR[2] and CHAR[1] <= y <= CHAR[3]
    def rep(mm):
        attr, h = mm.group(1), mm.group(2).upper()
        if in_char:
            stats['char'] += 1; return f'{attr}="{tone(h, .3)}"'      # gantungan kunci: warna lebih pekat
        if kind(h) == 'neutral':
            col, _ = overlay(h); stats['overlay'] += 1
            return f'{attr}="{col}"'
        stats['accent'] += 1
        return f'{attr}="{tone(h, 1.0 if h == "#493815" else .7)}"'
    return re.sub(r'\b(fill|stroke)="(#[0-9A-Fa-f]{6})"', rep, tag)
s = re.sub(r'<(path|rect|circle|ellipse|line)\b[^>]*>', fix, s)
open(dst, 'w').write(s); print(stats)
