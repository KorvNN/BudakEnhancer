"""Slayt çizimleri: elle yazılmış SVG -> assets/art_*.png (rsvg-convert gerekir)."""
import subprocess
from pathlib import Path

OUT = Path(__file__).parent / "assets"
G, D, L, O, Y, B, V, K, W, S = "#2e8b57", "#163828", "#a9d3ba", "#f47230", "#f2a600", "#257de0", "#6a4ce2", "#1b1f1d", "#ffffff", "#c9d1cc"
BR = "#8a5a3c"


def leaf(x, y, a, s=1.0, c=G):
    return f'<g transform="translate({x} {y}) rotate({a}) scale({s})"><path d="M0 0C4 -12 18 -14 28 0C18 12 4 10 0 0Z" fill="{c}"/><path d="M3 0H22" stroke="{W}" stroke-opacity=".55" stroke-width="1.6" stroke-linecap="round"/></g>'


def stem(d, w=5, c=BR):
    return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


def dots(pts, r, c):
    return "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>' for x, y in pts)


def rect(x, y, w, h, c, r=0, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" {extra}/>'


def bell(x, y, w, h, c, sw=4):
    k = f"M{x} {y}C{x + w * .3} {y} {x + w * .33} {y - h} {x + w * .5} {y - h}S{x + w * .7} {y} {x + w} {y}"
    return f'<path d="{k}Z" fill="{c}" fill-opacity=".22"/><path d="{k}" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linecap="round"/>'


def shaker(x, y, a, body, cap, hole, letter, lc):
    return (f'<g transform="translate({x} {y}) rotate({a})"><path d="M-12 -14H12L16 26Q16 31 11 31H-11Q-16 31 -16 26Z" fill="{body}" stroke="{D}" stroke-width="2.5" stroke-linejoin="round"/>'
            f'<path d="M-13 -14Q-13 -30 0 -30T13 -14Z" fill="{cap}" stroke="{D}" stroke-width="2.5" stroke-linejoin="round"/>' + dots([(-5, -20), (0, -24), (5, -20)], 1.6, hole)
            + f'<text x="0" y="17" font-family="Arial,Liberation Sans" font-weight="bold" font-size="20" text-anchor="middle" fill="{lc}">{letter}</text></g>')


SOIL = f'<path d="M22 90Q50 74 78 90Z" fill="{BR}"/>'
ART = {
    "shakers": shaker(30, 46, -14, W, S, D, "S", D) + shaker(70, 46, 14, "#3a413d", S, D, "P", W) + dots([(14, 88), (26, 93), (40, 88)], 2.6, S) + dots([(60, 89), (74, 93), (87, 87)], 2.6, K),
    "bell": f'<path d="M8 84H92" stroke="{D}" stroke-width="3.5" stroke-linecap="round"/><path d="M50 22V84" stroke="{O}" stroke-width="3" stroke-dasharray="5 5"/>' + bell(10, 82, 80, 60, G, 5),
    "magnifier": f'<path d="M62 62L88 88" stroke="{BR}" stroke-width="11" stroke-linecap="round"/><circle cx="41" cy="41" r="29" fill="#edf3ef" stroke="{D}" stroke-width="6"/>'
                 + rect(24, 30, 10, 10, S) + rect(36, 30, 10, 10, O) + rect(48, 30, 10, 10, S) + rect(24, 42, 10, 10, O) + rect(36, 42, 10, 10, S) + rect(48, 42, 10, 10, K),
    "bandage": f'<g transform="rotate(-38 50 50)">{rect(6, 33, 88, 34, "#f3b98f", 17)}{rect(33, 33, 34, 34, "#e79a68")}' + dots([(43, 43), (57, 43), (43, 57), (57, 57), (50, 50)], 2.6, W) + dots([(17, 45), (24, 55), (77, 45), (84, 55)], 1.9, "#d98955") + "</g>",
    "pixels": "".join(rect(10 + 20 * c, 10 + 20 * r, 18, 18, {(0, 1): O, (2, 0): O, (1, 3): O, (3, 2): O}.get((r, c), L if (r + c) % 2 else S), 3) for r in range(4) for c in range(4)),
    "trophy": f'<path d="M28 22H12Q12 46 34 48M72 22H88Q88 46 66 48" fill="none" stroke="{Y}" stroke-width="6" stroke-linecap="round"/><path d="M26 12H74V34Q74 60 50 62Q26 60 26 34Z" fill="{Y}"/>' + rect(45, 60, 10, 16, "#d18e00") + rect(28, 76, 44, 12, D, 3) + leaf(38, 38, -30, .9, W),
    "blind": f'<circle cx="50" cy="50" r="38" fill="#f7d9b8" stroke="{D}" stroke-width="3"/><path d="M11 36Q50 26 89 36L88 55Q50 46 12 55Z" fill="{G}"/><path d="M87 38L99 28M87 46L98 52" stroke="{G}" stroke-width="6" stroke-linecap="round"/><path d="M36 70Q50 80 64 70" fill="none" stroke="{D}" stroke-width="4" stroke-linecap="round"/><path d="M50 52V61" stroke="{D}" stroke-width="3" stroke-linecap="round"/>',
    "seed": SOIL + f'<path d="M50 80C36 72 38 52 50 44C62 52 64 72 50 80Z" fill="{Y}" stroke="{D}" stroke-width="2.5"/><path d="M50 72Q46 62 51 52" fill="none" stroke="{D}" stroke-width="2"/>' + leaf(50, 45, -55, .75),
    "sprout": SOIL + stem("M50 82V42", 5, G) + leaf(50, 50, -35, 1.15) + leaf(50, 44, -145, 1.15),
    "plant": SOIL + stem("M50 82V20", 5, G) + "".join(leaf(50, y, a, s) for y, a, s in ((68, -25, 1.1), (62, -155, 1.1), (46, -30, 1.05), (40, -150, 1.05), (24, -50, .9), (22, -130, .9))),
    "tree": SOIL + stem("M50 86V44", 9) + stem("M50 62L28 42M50 56L73 38M50 48L48 22", 5) + "".join(leaf(x, y, a, 1, c) for x, y, a, c in
            ((28, 42, -90, G), (28, 42, -150, L), (28, 44, 170, G), (34, 46, -70, G), (48, 24, -90, G), (48, 26, -140, L), (48, 26, -40, G), (48, 34, -160, G), (73, 38, -90, L), (73, 38, -30, G), (73, 40, 5, G), (66, 43, -110, G), (50, 36, -15, G))),
    "shears": stem("M12 22Q40 24 60 34", 6) + leaf(22, 22, -60, .7) + leaf(34, 24, -80, .7) + f'<g transform="translate(4 4)"><path d="M55 48L84 10Q92 24 80 36L62 54Z" fill="{S}" stroke="{D}" stroke-width="2.5" stroke-linejoin="round"/><path d="M62 50L42 12Q34 26 42 36L54 56Z" fill="#e4e9e6" stroke="{D}" stroke-width="2.5" stroke-linejoin="round"/>'
              f'<path d="M55 54Q34 62 32 90M62 54Q80 64 78 90" fill="none" stroke="{O}" stroke-width="10" stroke-linecap="round"/><circle cx="58" cy="51" r="5" fill="{D}"/></g>',
    "chain": "".join(f'<rect x="{x}" y="{y}" width="38" height="22" rx="11" fill="none" stroke="{c}" stroke-width="7" transform="rotate(-38 {x + 19} {y + 11})"/>' for x, y, c in ((6, 60, G), (31, 40, O), (56, 20, G))),
    "target": dots([(46, 54)], 38, G) + dots([(46, 54)], 28, W) + dots([(46, 54)], 18, G) + dots([(46, 54)], 8, W) + f'<path d="M47 53L80 20" stroke="{D}" stroke-width="4" stroke-linecap="round"/><path d="M74 26L76 12L90 4L88 14L97 12L88 25Z" fill="{O}"/>',
    "flask": f'<path d="M40 10V38L14 80Q10 92 22 92H78Q90 92 86 80L60 38V10Z" fill="#edf3ef"/><path d="M28 58H72L86 80Q90 92 78 92H22Q10 92 14 80Z" fill="{L}"/><path d="M40 10V38L14 80Q10 92 22 92H78Q90 92 86 80L60 38V10" fill="none" stroke="{D}" stroke-width="4" stroke-linejoin="round"/><path d="M34 10H66" stroke="{D}" stroke-width="6" stroke-linecap="round"/>'
             + bell(26, 86, 48, 22, G, 3.5) + dots([(34, 66), (60, 64), (74, 80)], 3.2, K) + dots([(44, 63), (68, 72), (26, 78)], 3.2, W) + dots([(50, 48), (54, 24)], 2.8, L),
    "stairs": "".join(rect(8 + 21 * i, 88 - h, 19, h, c, 2) for i, (h, c) in enumerate(((16, S), (34, L), (50, G), (56, G)))) + f'<path d="M81 32V6" stroke="{D}" stroke-width="3.5" stroke-linecap="round"/><path d="M81 7L97 13L81 20Z" fill="{O}"/>',
    "snail": f'<path d="M6 84Q8 74 24 74H70Q76 74 77 62L78 46Q79 38 86 38Q95 38 95 50Q95 84 72 84Z" fill="#f3b98f" stroke="{D}" stroke-width="2.5" stroke-linejoin="round"/><path d="M84 39L80 24M90 39L94 25" stroke="{D}" stroke-width="3" stroke-linecap="round"/>' + dots([(80, 23), (94, 24)], 3.5, D) + dots([(44, 50)], 28, G) + f'<path d="M44 50Q50 44 54 52Q54 64 42 62Q30 58 32 46Q36 32 52 36Q66 42 62 60" fill="none" stroke="{W}" stroke-width="4.5" stroke-linecap="round"/>',
    "podium": rect(6, 60, 28, 30, L, 2) + rect(36, 44, 28, 46, S, 2) + rect(66, 70, 28, 20, S, 2) + "".join(f'<text x="{x}" y="{y}" font-family="Arial,Liberation Sans" font-weight="bold" font-size="18" text-anchor="middle" fill="{D}">{t}</text>' for x, y, t in ((20, 81, 2), (50, 68, 1), (80, 86, 3))) + dots([(20, 32)], 9, G) + f'<path d="M8 58Q8 43 20 43T32 58Z" fill="{G}"/>' + dots([(50, 16)], 9, "#8f9993") + '<path d="M38 42Q38 27 50 27T62 42Z" fill="#8f9993"/>',
    "texture": rect(8, 8, 84, 84, "#f3dfc4", 8) + "".join(f'<path d="M14 {y}q9 -9 18 0t18 0t18 0t18 0" fill="none" stroke="{BR}" stroke-width="3.5" stroke-linecap="round"/>' for y in (24, 38, 52, 66, 80)) + f'<circle cx="70" cy="68" r="22" fill="{O}" stroke="{W}" stroke-width="4"/><text x="70" y="78" font-family="Arial,Liberation Sans" font-weight="bold" font-size="29" text-anchor="middle" fill="{W}">?</text>',
    "camera": rect(6, 28, 88, 56, D, 9) + f'<path d="M32 30L38 16H62L68 30Z" fill="{D}"/>' + dots([(50, 56)], 21, W) + dots([(50, 56)], 16, G) + dots([(50, 56)], 8, D) + dots([(45, 50)], 3.5, W) + rect(76, 36, 10, 7, O, 2),
    "books": rect(12, 68, 76, 18, G, 3) + rect(18, 48, 66, 18, O, 3) + rect(14, 28, 70, 18, B, 3) + "".join(rect(x, y, 4, 18, W, 0, 'fill-opacity=".7"') for x, y in ((24, 68), (72, 68), (28, 48), (70, 48), (24, 28), (70, 28))) + leaf(48, 28, -70, .85),
}
TITLE = stem("M4 66Q50 74 96 52T204 40", 7) + stem("M62 69Q78 92 104 94M120 46Q130 22 154 14", 5) + "".join(leaf(x, y, a, s, c) for x, y, a, s, c in (
    (30, 69, -60, 1, L), (46, 71, 50, .95, G), (76, 62, -80, 1.1, G), (104, 94, 8, 1.1, L), (86, 89, 70, .8, G), (106, 48, 45, 1, G), (133, 26, -120, .9, G), (154, 14, -20, 1.1, L), (150, 40, 55, 1, L), (172, 38, -65, 1, G), (204, 40, -10, 1.1, G))) + dots([(140, 43), (94, 53)], 4.5, O)

if __name__ == "__main__":
    for name, body in [*ART.items(), ("branch", TITLE)]:
        w = 240 if name == "branch" else 100
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{'0 -12 240 122' if w > 100 else '-6 -6 112 112'}">{body}</svg>'
        subprocess.run(["rsvg-convert", "-w", str(w * 6), "-o", OUT / f"art_{name}.png"], input=svg.encode(), check=True)
