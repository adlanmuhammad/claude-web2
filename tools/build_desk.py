"""Ilustrasi meja -> SVG inline untuk index.html (warna objek mengikuti var(--dc-wall))."""
import re, sys, json, numpy as np, cv2, potrace
src, alpha_png, out = sys.argv[1], sys.argv[2], sys.argv[3]
s = open(src).read()
VH = 1400                                                    # kanvas diperpanjang: kaki meja selalu sampai bawah section
# 1) kaki meja diperpanjang
desk = re.findall(r'<path d="M773\.189 637\.97[^"]*"', s)
for d in desk: s = s.replace(d, d.replace('V854', f'V{VH}'))
s = s.replace('viewBox="0 0 773 860"', f'viewBox="0 0 773 {VH}"').replace('<rect width="773" height="860" fill="white"/>', f'<rect width="773" height="{VH}" fill="white"/>')
# 2) token MIX(a,t) -> kelas CSS color-mix dengan warna tembok
cls, css = {}, []
def cname(attr, a, t):
    k = (attr, a, t)
    if k not in cls:
        n = f'k{len(cls):x}'; cls[k] = n
        css.append(f'.dk-art .{n}{{{attr}:color-mix(in srgb,var(--dc-wall),{"#fff" if t == "255" else "#000"} {float(a) * 100:.1f}%)}}')
    return cls[k]
def fix(m):
    tag = m.group(0); names = []
    def rep(mm): names.append(cname(mm.group(1), mm.group(2), mm.group(3))); return ''
    tag = re.sub(r'\s(fill|stroke)="MIX\(([\d.]+),(\d+)\)"', rep, tag)
    if names:
        tag = tag.replace(' class="', ' class="' + ' '.join(names) + ' ') if ' class="' in tag else re.sub(r'^<(\w+)', lambda q: f'<{q.group(1)} class="{" ".join(names)}"', tag)
    return tag
s = re.sub(r'<[a-zA-Z]+\b[^>]*MIX\([^>]*>', fix, s)
assert 'MIX(' not in s
# 3) kerangka <svg>: tanpa width/height, isi dibungkus #dkArt (dipakai ulang untuk highlight hover)
head = re.match(r'<svg[^>]*>', s).group(0)
body = s[len(head):s.rindex('</svg>')]
R = {"poster": [86, 8, 688, 276], "komputer": [316, 393, 596, 641], "hp": [623, 501, 690, 641], "gantungan": [644, 250, 706, 472]}
clips = ''.join(f'<clipPath id="dkC_{k}"><rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}"/></clipPath>' for k, (x0, y0, x1, y1) in R.items())
glow = ('<filter id="dkGlow" x="-30%" y="-30%" width="160%" height="160%" color-interpolation-filters="sRGB">'
        '<feComponentTransfer><feFuncR type="linear" slope="1.25"/><feFuncG type="linear" slope="1.25"/><feFuncB type="linear" slope="1.25"/></feComponentTransfer>'
        '<feDropShadow dx="0" dy="0" stdDeviation="1.2" flood-color="#fff1d6" flood-opacity=".9"/>'
        '<feDropShadow dx="0" dy="0" stdDeviation="7" flood-color="#ffd696" flood-opacity=".75"/></filter>')
# area hover = bentuk objek itu sendiri (bukan potongan kotak)
def rr(x, y, w, h, r): return f'M{x+r} {y}H{x+w-r}A{r} {r} 0 0 1 {x+w} {y+r}V{y+h-r}A{r} {r} 0 0 1 {x+w-r} {y+h}H{x+r}A{r} {r} 0 0 1 {x} {y+h-r}V{y+r}A{r} {r} 0 0 1 {x+r} {y}Z'
pins = ''.join(f'M{cx-12} {cy}a12 12 0 1 0 24 0a12 12 0 1 0-24 0Z' for cx in (98, 675) for cy in (11, 263))
SHAPE = {"poster": rr(98, 11, 577.2, 252, 2),                    # seluruh papan poster, pin dikecualikan
         "komputer": rr(317.7, 395, 276.7, 183.2, 19.2) + 'M419.2 578.2H492.9V618H419.2Z',   # badan + leher, berhenti sebelum keyboard
         "hp": rr(625.9, 502.7, 61.9, 108, 8)}                          # hanya badan HP, tanpa holder
hl = ''.join(f'<g class="dk-hl" data-k="{k}"><path fill-rule="evenodd" d="{d}" fill="#fff4e0" fill-opacity=".16" filter="url(#dkGlow)"/></g>' for k, d in SHAPE.items())
# pin poster: sorotan (termasuk pendarnya) dipotong bersih di area pin, jadi pin tidak ikut menyala
pinmask = ('<mask id="dkPinMask" maskUnits="userSpaceOnUse" x="0" y="0" width="773" height="300"><rect width="773" height="300" fill="#fff"/>'
           + ''.join(f'<circle cx="{cx}" cy="{cy}" r="15" fill="#000"/>' for cx in (98, 675) for cy in (11, 263)) + '</mask>')
hl = hl.replace('<g class="dk-hl" data-k="poster">', '<g class="dk-hl" data-k="poster" mask="url(#dkPinMask)">')
clips += pinmask
hl += '<g class="dk-hl" data-k="gantungan" filter="url(#dkGlow)"><g clip-path="url(#dkC_gantungan)"><use href="#dkArt"/></g></g>'
R.update({"poster": [98, 11, 675, 263], "komputer": [317, 395, 595, 618], "hp": [625, 502, 688, 611]})
# 4) siluet untuk lapisan cahaya (mask)
a = cv2.imread(alpha_png, cv2.IMREAD_UNCHANGED)[..., 3] > 25; K = a.shape[1] / 773
m = cv2.morphologyEx(a.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
pl = potrace.Bitmap(~m).trace(turdsize=20, alphamax=1.0, opticurve=True, opttolerance=.5)
d = ''.join(f"M{c.start_point.x / K:.0f} {c.start_point.y / K:.0f}" + ''.join(
    (f"L{g.c.x / K:.0f} {g.c.y / K:.0f}L{g.end_point.x / K:.0f} {g.end_point.y / K:.0f}" if g.is_corner else
     "C" + ' '.join(f"{p.x / K:.0f} {p.y / K:.0f}" for p in (g.c1, g.c2, g.end_point))) for g in c.segments) + 'Z' for c in pl)
d = re.sub(r'M773 638.*?Z', '', d) if False else d
# bayangan statis (pengganti CSS drop-shadow): siluet buram, digeser ke kiri-bawah (menjauhi jendela)
shadow = (f'<filter id="dkSh" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="7"/></filter>'
          f'<path transform="translate(-12 10)" fill="#100828" fill-opacity=".35" filter="url(#dkSh)" fill-rule="evenodd" d="{d}"/>')
svg = (f'<svg class="dk-art" viewBox="0 0 773 {VH}" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false">'
       f'<defs>{clips}{glow}</defs><g class="dk-shadow">{shadow}</g><g id="dkArt">{body}</g>{hl}</svg>')
svg = svg.replace('xlink:href=', 'href=')
mask = f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 773 {VH}'><path fill-rule='evenodd' d='{d}'/><rect x='69.5' y='660' width='38.4' height='{VH - 660}'/><rect x='665.3' y='660' width='38.4' height='{VH - 660}'/></svg>"
mask_uri = 'data:image/svg+xml,' + mask.replace('<', '%3C').replace('>', '%3E').replace('#', '%23')
json.dump({"svg": svg, "css": '\n'.join(css), "mask": mask_uri, "rects": R, "vh": VH}, open(out, 'w'))
print('svg', len(svg), 'css classes', len(cls), 'mask', len(mask_uri))
