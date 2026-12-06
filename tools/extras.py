"""Keyboard (vektor, warna keluarga monitor) + gantungan kunci baru (file pengguna)."""
import re, os
WALL = tuple(int(v) for v in os.environ.get('DC_WALL', '54,42,80').split(','))
def mix(a, to=0):   # campur warna tembok dengan hitam (to=0) / putih (to=255)
    if os.environ.get('DC_VAR') == '1': return f'MIX({a:.3f},{to})'
    return '#%02x%02x%02x' % tuple(round(v * (1 - a) + to * a) for v in WALL)
def keyboard_svg(cx=456.0, desk_y=638.0, w=196.0):
    x0, x1 = cx - w / 2, cx + w / 2
    top, front = desk_y - 12, desk_y - 7                    # permukaan atas (miring) & sisi depan
    o = ['<g id="keyboard">']
    o.append(f'<path d="M{x0 + 6:.1f} {top}H{x1 - 6:.1f}L{x1:.1f} {front}H{x0:.1f}Z" fill="{mix(.05, 255)}"/>')         # permukaan atas
    o.append(f'<rect x="{x0:.1f}" y="{front}" width="{w:.1f}" height="{desk_y - front:.1f}" rx="1.6" fill="{mix(.31)}"/>')  # sisi depan
    o.append(f'<rect x="{x0 + 2:.1f}" y="{front}" width="{w - 4:.1f}" height=".9" fill="{mix(.10, 255)}"/>')                   # pantulan tepi
    # dua baris tuts: tutup tuts terlihat sebagai garis-garis pendek terang di permukaan atas
    for row, (y, inset) in enumerate(((top + 1.6, 9.0), (top + 3.4, 6.5))):
        n = 16; span = w - 2 * inset; kw = span / n
        for k in range(n):
            if row == 1 and 6 <= k <= 9:                    # spasi
                if k == 6: o.append(f'<rect x="{x0 + inset + kw * 6 + .6:.1f}" y="{y:.1f}" width="{kw * 4 - 1.2:.1f}" height="1.3" rx=".5" fill="{mix(.17, 255)}"/>')
                continue
            o.append(f'<rect x="{x0 + inset + kw * k + .6:.1f}" y="{y:.1f}" width="{kw - 1.2:.1f}" height="1.3" rx=".5" fill="{mix(.17, 255)}"/>')
    o.append('</g>')
    return '\n'.join(o)
def keychain_svg(path, pin=(675.0, 263.0), ring_cx=27.75, ring_inner_top=4.0, shaft_r=2.0):
    """Ring digantung di batang pin: tepi dalam atas ring bertumpu di batang pin, kepala pin menutupi bagian atas ring."""
    k = open(path).read()
    inner = k[k.index('>', k.index('<svg')) + 1:k.rindex('</svg>')]
    tx, ty = pin[0] - ring_cx, pin[1] - shaft_r - ring_inner_top
    return f'<g id="keychain" transform="translate({tx:.2f} {ty:.2f})">{inner}</g>'
def swap_keychain(s, new):
    """hapus gantungan kunci lama (semua elemen di area gantungan, kecuali pin), sisipkan yang baru di bawah pin."""
    def old(m):
        t = m.group(0)
        mm = re.search(r'\bd="M\s*([-\d.]+)[ ,]([-\d.]+)', t)
        return '' if (mm and 640 <= float(mm.group(1)) <= 712 and 248 <= float(mm.group(2)) <= 475) else t
    s = re.sub(r'<path\b[^>]*?/>', old, s)
    i = s.index('<circle cx="675" cy="11"')                     # pin poster digambar setelah gantungan -> pin di depan ring
    return s[:i] + new + '\n' + s[i:]

def mouse_svg(cx=576.0, desk_y=638.0, w=24.0, h=7.5):
    x0, x1 = cx - w / 2, cx + w / 2
    return (f'<g id="mouse"><path d="M{x0:.1f} {desk_y}C{x0:.1f} {desk_y - h:.1f} {cx - 3:.1f} {desk_y - h:.1f} {cx + 2:.1f} {desk_y - h:.1f}'
            f'C{x1 - 2:.1f} {desk_y - h:.1f} {x1:.1f} {desk_y - h * .55:.1f} {x1:.1f} {desk_y}Z" fill="{mix(.31)}"/>'
            f'<path d="M{x0 + 3:.1f} {desk_y - h * .62:.1f}C{cx - 4:.1f} {desk_y - h + .9:.1f} {cx + 4:.1f} {desk_y - h + .9:.1f} {x1 - 3:.1f} {desk_y - h * .55:.1f}" '
            f'stroke="{mix(.14, 255)}" stroke-width="1" fill="none" stroke-linecap="round"/>'
            f'<rect x="{x0:.1f}" y="{desk_y - 1.2:.1f}" width="{w:.1f}" height="1.2" fill="{mix(.5)}"/></g>')
# cahaya lembut dari layar (sore & malam). k = kekuatan
def glow_defs(k):
    c = '#b8d2ff'
    st = lambda a: f'<stop stop-color="{c}" stop-opacity="{a * k:.3f}"/><stop offset=".45" stop-color="{c}" stop-opacity="{a * k * .35:.3f}"/><stop offset="1" stop-color="{c}" stop-opacity="0"/>'
    return (f'<radialGradient id="gWallGlow">{st(.30)}</radialGradient>'
            f'<radialGradient id="gDeskGlow">{st(.40)}</radialGradient>'
            f'<radialGradient id="gPhoneGlow">{st(.26)}</radialGradient>')
def wall_glow(): return ('<g class="screenglow"><ellipse cx="456" cy="468" rx="230" ry="160" fill="url(#gWallGlow)"/>'
                         '<ellipse cx="657" cy="556" rx="62" ry="78" fill="url(#gPhoneGlow)"/></g>')
def desk_glow(k): return (f'<g class="screenglow"><ellipse cx="460" cy="640" rx="190" ry="16" fill="url(#gDeskGlow)"/>'
                          f'<ellipse cx="657" cy="640" rx="48" ry="8" fill="url(#gPhoneGlow)"/>'
                          f'<rect x="328" y="407" width="256" height="123" fill="#d8e6ff" fill-opacity="{.10 * k:.3f}"/></g>')
