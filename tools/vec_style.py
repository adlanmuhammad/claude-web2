"""Gaya ilustrasi kiri -> mengikuti pemandangan luar: siluet padat, gradasi lembut, tanpa garis gelap tegas."""
import sys, re, os, numpy as np, cv2, potrace
sys.path.insert(0, sys.argv[4]); from tone_svg_lib import tone          # noqa
src, alpha_png, dst = sys.argv[1], sys.argv[2], sys.argv[3]
s = open(src).read()
a = cv2.imread(alpha_png, cv2.IMREAD_UNCHANGED)[..., 3] > 20               # render 2x
K = 2.0
def silhouette(x0, y0, x1, y1, close=9):
    m = np.zeros_like(a); X0, Y0, X1, Y1 = int(x0 * K), int(y0 * K), int(x1 * K), int(y1 * K)
    m[Y0:Y1, X0:X1] = a[Y0:Y1, X0:X1]
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close, close)))
    n, lab, st, _ = cv2.connectedComponentsWithStats((1 - m).astype(np.uint8))
    for k in range(1, n):                                                   # isi lubang di dalam siluet
        x, y, w, h, ar = st[k]
        if x > 0 and y > 0 and x + w < m.shape[1] and y + h < m.shape[0]: m[lab == k] = 1
    pl = potrace.Bitmap(~(m > 0)).trace(turdsize=30, alphamax=1.0, opticurve=True, opttolerance=.4)
    d = []
    for c in pl:
        d.append(f"M{c.start_point.x / K:.1f} {c.start_point.y / K:.1f}")
        for sg in c.segments:
            if sg.is_corner: d.append(f"L{sg.c.x / K:.1f} {sg.c.y / K:.1f}L{sg.end_point.x / K:.1f} {sg.end_point.y / K:.1f}")
            else: d.append("C" + " ".join(f"{p.x / K:.1f} {p.y / K:.1f}" for p in (sg.c1, sg.c2, sg.end_point)))
        d.append("Z")
    return "".join(d)
body = tone('#202E42', 1.0)
# 1) lampu: siluet padat dengan gradasi (terang di sisi jendela/kanan-atas)
lamp_d = silhouette(30, 372, 285, 641)
defs = f'''<linearGradient id="gLamp" x1="40" y1="380" x2="270" y2="640" gradientUnits="userSpaceOnUse"><stop stop-color="{tone('#3A4A6A', 1.0)}"/><stop offset="1" stop-color="{body}"/></linearGradient>
<linearGradient id="gDesk" x1="0" y1="638" x2="0" y2="795" gradientUnits="userSpaceOnUse"><stop stop-color="#fff" stop-opacity=".16"/><stop offset=".22" stop-color="#fff" stop-opacity="0"/><stop offset=".23" stop-color="#000" stop-opacity=".28"/><stop offset="1" stop-color="#000" stop-opacity=".12"/></linearGradient>
<linearGradient id="gHaze" x1="0" y1="0" x2="0" y2="795" gradientUnits="userSpaceOnUse"><stop stop-color="#fff" stop-opacity=".06"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'''
s = s.replace('<defs>', '<defs>' + defs, 1)
def in_lamp(tag):
    mm = re.search(r'\bd="M\s*([-\d.]+)[ ,]([-\d.]+)', tag) or re.search(r'\bx="([-\d.]+)"[^>]*\by="([-\d.]+)"', tag)
    return mm and 30 <= float(mm.group(1)) <= 285 and 372 <= float(mm.group(2)) <= 641
s = re.sub(r'<(path|rect|circle|line)\b[^>]*?/>', lambda m: '' if ('id="bulb"' not in m.group(0) and in_lamp(m.group(0))) else m.group(0), s)
bulb = re.search(r'<path id="bulb"[^>]*/>', s).group(0)
from plant import plant_svg                                   # lampu meja diganti tanaman pot
s = s.replace(bulb, plant_svg(tone))
# 2) meja: pita cahaya di permukaan atas + bayangan di bawah papan (seperti lapisan gunung)
desk = re.search(r'<path d="M773\.189 637\.97[^"]*"[^>]*>', s).group(0)
dd = re.search(r'd="([^"]+)"', desk).group(1)
s = s.replace(desk, desk + f'\n<path d="{dd}" fill="url(#gDesk)"/>')
# 3) karakter: garis hitam pekat -> gelap lembut bernada ruangan
def soften(m):
    h = m.group(2)
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return f'{m.group(1)}="{tone("#3a3150", .3)}"' if max(r, g, b) < 40 else m.group(0)
def char_tag(m):
    tag = m.group(0); mm = re.search(r'\bd="M\s*([-\d.]+)[ ,]([-\d.]+)', tag)
    if mm and 640 <= float(mm.group(1)) <= 712 and 300 <= float(mm.group(2)) <= 472:
        return re.sub(r'\b(fill|stroke)="(#[0-9a-fA-F]{6})"', soften, tag)
    return tag
s = re.sub(r'<path\b[^>]*>', char_tag, s)
from extras import keyboard_svg, keychain_svg, swap_keychain, mouse_svg, glow_defs, wall_glow, desk_glow
s = swap_keychain(s, keychain_svg('/tmp/claude-0/-home-user-claude-web2/7361cad6-7aec-58b7-80fe-fd9a7e2abd14/scratchpad/vec/keychain.svg'))
pin = s.index('<circle cx="675" cy="11"')
s = s[:pin] + keyboard_svg() + '\n' + mouse_svg() + '\n' + s[pin:]     # keyboard & mouse di depan monitor
# bayangan kecil di bawah tiap kepala pin (pin di depan poster & ring gantungan kunci)
pins = re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="11"[^>]*/>', s)
sh = ''.join(f'<circle cx="{float(x) + 1.2:.1f}" cy="{float(y) + 2.2:.1f}" r="11.5" fill="#000" fill-opacity=".28"/>' for x, y in pins)
first_pin = s.index('<circle cx="675" cy="11"') if '<circle cx="675" cy="11"' in s else None
i = min(s.index(f'<circle cx="{x}" cy="{y}" r="11"') for x, y in pins)
s = s[:i] + sh + s[i:]
GLOW = float(os.environ.get('DC_GLOW', '0'))
if GLOW:
    s = s.replace('<defs>', '<defs>' + glow_defs(GLOW), 1)
    mon = s.index('<path d="M575.166 395H')                         # halo di tembok: di BELAKANG monitor
    s = s[:mon] + wall_glow() + '\n' + s[mon:]
    kb = s.index('<g id="keyboard">')                               # genangan cahaya di meja: di bawah keyboard
    s = s[:kb] + desk_glow(GLOW) + '\n' + s[kb:]
s = s.replace('width="773" height="795" viewBox="0 0 773 795"', 'width="773" height="860" viewBox="0 0 773 860"', 1)
s = s.replace('<rect width="773" height="795" fill="white"/>', '<rect width="773" height="860" fill="white"/>', 1)
open(dst, 'w').write(s); print('lamp path', len(lamp_d), 'bytes')
