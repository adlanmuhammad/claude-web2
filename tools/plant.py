"""Tanaman pot meja (vektor, gaya flat seperti pohon di luar jendela)."""
import math, random
def plant_svg(tone, base_x=140, desk_y=638):
    rnd = random.Random(7)
    pot_top, pot_h, pot_w_top, pot_w_bot = desk_y - 84, 84, 92, 70
    clay, clay_dk, clay_lt = tone('#7E4A3C', .85), tone('#5A3329', .85), tone('#9A604C', .85)    # tanah liat redup, bernada ruangan
    leaf_dk, leaf_md, leaf_lt, rib = tone('#24524A', .5), tone('#336E5E', .5), tone('#4A8A70', .5), tone('#7FB497', .5)
    soil = tone('#3A2A22', .6)
    out = ['<g id="plant">']
    # daun: tiap daun = 2 bidang (sisi gelap & terang) + tulang daun tipis, ditata seperti tanaman sungguhan
    leaves = []
    for i in range(13):
        a = -90 + (i - 6) * 13 + rnd.uniform(-6, 6)               # sudut kipas
        L = 122 - abs(i - 6) * 8 + rnd.uniform(-16, 14)           # tengah lebih tinggi, panjang bervariasi
        W = 26 + rnd.uniform(-4, 6)
        bx = base_x + (i - 6) * 3.2 + rnd.uniform(-2, 2)
        leaves.append((abs(i - 6), a, L, W, bx))
    leaves.sort(key=lambda t: -t[0])                               # daun luar di belakang, daun tengah di depan
    for k, (_, a, L, W, bx) in enumerate(leaves):
        r = math.radians(a); by = pot_top + 4
        stem = L * .38
        sx, sy = bx + stem * math.cos(r), by + stem * math.sin(r)          # pangkal helai
        droop = (abs(a + 90) / 80) ** 1.6 * 1.1 * (1 if a > -90 else -1)   # daun luar melengkung turun
        tx, ty = sx + L * .62 * math.cos(r + droop), sy + L * .62 * math.sin(r + droop)
        nx, ny = -math.sin(r), math.cos(r)                                   # normal
        mx, my = (sx + tx) / 2, (sy + ty) / 2
        c1 = (mx + nx * W * .55, my + ny * W * .55); c2 = (mx - nx * W * .55, my - ny * W * .55)
        sh = [leaf_dk, leaf_md][k % 2]; li = [leaf_md, leaf_lt][k % 2]
        out.append(f'<path d="M{bx:.1f} {by:.1f}Q{(bx + sx) / 2 + nx * 3:.1f} {(by + sy) / 2 + ny * 3:.1f} {sx:.1f} {sy:.1f}" stroke="{leaf_dk}" stroke-width="2.4" stroke-linecap="round"/>')
        out.append(f'<path d="M{sx:.1f} {sy:.1f}Q{c1[0]:.1f} {c1[1]:.1f} {tx:.1f} {ty:.1f}Q{mx:.1f} {my:.1f} {sx:.1f} {sy:.1f}Z" fill="{sh}"/>')
        out.append(f'<path d="M{sx:.1f} {sy:.1f}Q{c2[0]:.1f} {c2[1]:.1f} {tx:.1f} {ty:.1f}Q{mx:.1f} {my:.1f} {sx:.1f} {sy:.1f}Z" fill="{li}"/>')
        out.append(f'<path d="M{sx:.1f} {sy:.1f}Q{mx:.1f} {my:.1f} {tx:.1f} {ty:.1f}" stroke="{rib}" stroke-width=".9" stroke-opacity=".55" fill="none"/>')
    # pot: bibir pot, badan meruncing, sisi gelap kiri (cahaya dari jendela di kanan)
    x0, x1 = base_x - pot_w_top / 2, base_x + pot_w_top / 2
    b0, b1 = base_x - pot_w_bot / 2, base_x + pot_w_bot / 2
    out.append(f'<ellipse cx="{base_x}" cy="{pot_top + 4}" rx="{pot_w_top / 2 - 4}" ry="5" fill="{soil}"/>')
    out.append(f'<path d="M{x0 + 4} {pot_top + 12}L{b0} {desk_y}H{b1}L{x1 - 4} {pot_top + 12}Z" fill="{clay}"/>')
    out.append(f'<path d="M{x0 + 4} {pot_top + 12}L{b0} {desk_y}H{b0 + 16}L{x0 + 22} {pot_top + 12}Z" fill="{clay_dk}" fill-opacity=".7"/>')
    out.append(f'<path d="M{x1 - 18} {pot_top + 12}L{b1 - 10} {desk_y}H{b1}L{x1 - 4} {pot_top + 12}Z" fill="{clay_lt}" fill-opacity=".55"/>')
    out.append(f'<rect x="{x0}" y="{pot_top}" width="{pot_w_top}" height="14" rx="3" fill="{clay_lt}"/>')
    out.append(f'<rect x="{x0}" y="{pot_top + 10}" width="{pot_w_top}" height="4" fill="{clay_dk}" fill-opacity=".45"/>')
    out.append('</g>')
    return '\n'.join(out)
