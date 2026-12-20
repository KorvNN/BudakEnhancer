"""README'deki ağaç diyagramı: assets/ (gerçek layer çıktıları) -> docs/images/tree.svg"""
import base64
import json
from pathlib import Path

import cv2

from art import ART, D, G, L, O, S, stem, leaf

HERE = Path(__file__).parent
data = json.loads((HERE / "assets/data.json").read_text())
tree, info = data["tree"], data["info"]
SHORT = {"refill_dct": "Refill", "filled_median": "Median fix", "filled_bilateral": "Bilat. fix", "nlm(0.4)": "NLM 0.4", "nlm(0.6)": "NLM 0.6", "nlm(0.8)": "NLM 0.8",
         "dct": "DCT", "bilateral": "Bilateral", "gaussian": "Gaussian", "nlm_guided(0.3)": "Guide .3", "nlm_guided(0.5)": "Guide .5", "dct_wiener": "Wiener",
         "detail(0.3)": "Detail .3", "detail(0.6)": "Detail .6", "flat_smooth": "Flat"}
W, H, X0, X1 = 1280, 1010, 104, 1264
ROW = {0: (60, 112), 1: (262, 84), 2: (478, 54), 3: (668, 62)}  # kat: (üst y, kenar)
MUTED = "#5f6662"
out = []


def photo(name, x, y, z, color=None, width=3, opacity=1.0, r=8):
    im = cv2.imread(str(HERE / f"assets/{name}.png"), 0)
    im = cv2.resize(im, (int(z * 2), int(z * 2)), interpolation=cv2.INTER_AREA)
    b = base64.b64encode(cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 82])[1]).decode()
    cid = f"c{len(out)}"
    out.append(f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{z}" height="{z}" rx="{r}"/></clipPath>'
               f'<image x="{x}" y="{y}" width="{z}" height="{z}" opacity="{opacity}" clip-path="url(#{cid})" href="data:image/jpeg;base64,{b}"/>')
    if color:
        out.append(f'<rect x="{x}" y="{y}" width="{z}" height="{z}" rx="{r}" fill="none" stroke="{color}" stroke-width="{width}"/>')


def text(t, x, y, size=15, color=D, bold=False, anchor="start"):
    t = t.replace("&", "&amp;")
    out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}"{" font-weight=" + chr(34) + "700" + chr(34) if bold else ""}>{t}</text>')


def icon(name, x, y, z):
    out.append(f'<g transform="translate({x} {y}) scale({z / 100})">{ART[name]}</g>')


def branch(a, b, color, width):
    (x1, y1), (x2, y2) = a, b
    m = (y2 - y1) * 0.6
    d = f"M{x1:.1f} {y1:.1f}C{x1:.1f} {y1 + m:.1f} {x2:.1f} {y2 - m:.1f} {x2:.1f} {y2:.1f}"
    out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>')
    return d


win = tuple(info["tree_path"])
levels = [[dict(n, path=tuple(n["path"])) for n in tree if len(n["path"]) == d + 1] for d in range(4)]
kept = [levels[0]] + [sorted(levels[d], key=lambda n: n["score"])[:3] for d in (1, 2)]
pos, state = {}, {}
for d, lv in enumerate(levels):
    if d:
        order = [n["path"] for n in levels[d - 1]]
        lv.sort(key=lambda n: (order.index(n["path"][:-1]), n["id"]))
    for i, n in enumerate(lv):
        pos[n["path"]] = 640 if d == 0 else X0 + (X1 - X0) * (i + 0.5) / len(lv)
        state[n["path"]] = "win" if win[:len(n["path"])] == n["path"] else "keep" if d < 3 and any(k["path"] == n["path"] for k in kept[d]) else "out"

# zemin ve kat şeritleri
out.append(f'<rect width="{W}" height="{H}" rx="18" fill="#ffffff"/>')
for d, (a, b) in {1: ("Level 1", "9 branches"), 2: ("Level 2", "18 branches"), 3: ("Level 3", "15 branches")}.items():
    y, z = ROW[d]
    out.append(f'<rect x="12" y="{y - 16}" width="{W - 24}" height="{z + 62}" rx="14" fill="#f3f8f5"/>')
    text(a, 24, y + z / 2 - 2, 17, G, True)
    text(b, 24, y + z / 2 + 17, 12.5, MUTED)

# dallar: önce elenenler, en son kazanan
style = {"out": ("#cdd6d0", 1.6), "keep": (G, 3.5), "win": (O, 6)}
flow = []
for want in ("out", "keep", "win"):
    for d in (1, 2, 3):
        for n in levels[d]:
            if state[n["path"]] != want:
                continue
            py, pz = ROW[d - 1]
            p = branch((pos[n["path"][:-1]], py + pz + (2 if d == 1 else 42)), (pos[n["path"]], ROW[d][0] - 2), *style[want])
            if want == "win":
                flow.append(p)

for d, lv in enumerate(levels):
    y, z = ROW[d]
    for n in lv:
        x, st = pos[n["path"]], state[n["path"]]
        photo(f"node_{n['id']:02d}", x - z / 2, y, z, {"win": O, "keep": G}.get(st), 4 if st == "win" else 3, 0.45 if st == "out" else 1)
        if d:
            c = "#7b8580" if st == "out" else D
            f = 15 if d == 1 else 12.5
            text(SHORT[n["path"][-1]], x, y + z + 17, f, c, st != "out", "middle")
            text(f"{n['score']:.0f}" if d == 1 else f"{n['score']:.1f}", x, y + z + 34, f, {"win": "#c2501a", "keep": G, "out": c}[st], True, "middle")
    if d in (1, 2):
        for r, n in enumerate(kept[d], 1):
            x = pos[n["path"]] - z / 2
            out.append(f'<circle cx="{x}" cy="{y}" r="12" fill="{O if state[n["path"]] == "win" else G}" stroke="#fff" stroke-width="2"/>')
            text(str(r), x, y + 5, 14, "#fff", True, "middle")

# üst sıra: gürültülü -> onarılmış
photo("node_noisy", 300, 60, 112)
text("Noisy input", 356, 48, 16, D, True, "middle")
text(f"{info['tree_noisy']:.1f} dB", 356, 192, 15, MUTED, True, "middle")
out.append(f'<path d="M424 116H566" stroke="{G}" stroke-width="4" stroke-linecap="round"/><path d="M560 107L574 116L560 125" fill="none" stroke="{G}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')
icon("magnifier", 440, 62, 44)
icon("bandage", 500, 62, 44)
text("measure + repair", 495, 141, 14, MUTED, anchor="middle")
text("Repaired photo", 640, 48, 16, D, True, "middle")
text("score 516", 712, 121, 15, MUTED, True)
out.append(f'<g transform="translate(930 44) scale(1.35)">' + stem("M4 66Q50 74 96 52T204 40", 6) + stem("M62 69Q78 92 104 94M120 46Q130 22 154 14", 4)
           + "".join(leaf(*a) for a in ((30, 69, -60, 1, L), (46, 71, 50, .95, G), (76, 62, -80, 1.1, G), (104, 94, 8, 1.1, L), (106, 48, 45, 1, G), (133, 26, -120, .9, G), (154, 14, -20, 1.1, L), (172, 38, -65, 1, G), (204, 40, -10, 1.1, G))) + "</g>")

# alt sıra: açıklama ve sonuç
wx, wy = pos[win], ROW[3][0] + ROW[3][1] + 42
flow.append(branch((wx, wy), (wx, 838), O, 6))
photo("node_final", wx - 70, 840, 140, O, 5, r=10)
text("Budak output", wx + 88, 890, 20, D, True)
text(f"{info['tree_final']:.1f} dB", wx + 88, 922, 28, "#c2501a", True)
text("42 branches tried", wx + 88, 946, 14, MUTED)
icon("trophy", wx - 142, 872, 62)
for i, (ic, a, b) in enumerate((("sprout", "Grow", "try filters on every kept branch"), ("shears", "Prune", "keep the best 3 at each level"), ("trophy", "Pick", "lowest score wins"))):
    x, y = 30 + (i % 2) * 330, 846 + (i // 2) * 72
    icon(ic, x, y, 54)
    text(a, x + 66, y + 24, 18, G, True)
    text(b, x + 66, y + 44, 14, MUTED)
text("Number = estimated error, lower is better", 360, 958, 14, MUTED)

# kazanan yolda akan ışık (desteklemeyen yerde düz çizgi kalır)
for p in flow:
    out.append(f'<path d="{p}" fill="none" stroke="#fff" stroke-opacity=".75" stroke-width="2" stroke-dasharray="3 15" stroke-linecap="round"><animate attributeName="stroke-dashoffset" from="18" to="0" dur="1s" repeatCount="indefinite"/></path>')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Arial, Helvetica, Liberation Sans, sans-serif" role="img">'
       "<title>Budak's search tree on a real photo: 42 branches, the best three kept at each level, winner Bilateral, Guided NLM, Wiener</title>" + "".join(out) + "</svg>")
dst = HERE.parent / "docs/images/tree.svg"
dst.write_text(svg)
print(dst.stat().st_size // 1024, "KB")
