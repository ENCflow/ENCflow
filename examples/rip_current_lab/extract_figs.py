#!/usr/bin/env python3
"""Haller・Dalrymple・Svendsen (2002) の PDF の図(ベクタ図形)から、計測値を数値として取り出す

  使い方: python3 extract_figs.py <論文の PDF> [出力の CSV]   (既定 data_haller2002/measured.csv)
  要るもの: pdftocairo(poppler-utils)。Python は標準ライブラリだけ

  論文の図は、グラフがベクタ図形のまま PDF に入っている。pdftocairo -svg でページを SVG にし、path の座標を
  読む。図ごとに、背景の白い矩形を枠とし、枠の下辺・左辺の目盛の短い線の位置に、図の目盛の数値(下の PANELS に
  手で書いた値。図を見て確かめた)を 1 次式で当てはめる(当てはめの残差を表示する)。計測値は、丸印(図 13〜17・
  図 10)の中心か、計測点を結ぶ折れ線(図 9・18)の頂点として読む。読み取りの分解能は PDF の座標の丸めと線幅で
  決まり、目盛の 0.25 pt 分を誤差の目安として CSV に書く。手作業の読み取りではない。
"""
import os, re, subprocess, sys, tempfile
import xml.etree.ElementTree as ET

NS = "{http://www.w3.org/2000/svg}"

# ---------------------------------------------------------------- SVG の path を変換行列つきで読む
# (examples/tsunami_meander/extract_figs.py と同じ読み方)
def _matrix(t):
    if not t: return (1, 0, 0, 1, 0, 0)
    m = re.match(r"matrix\(([^)]*)\)", t.strip())
    if m: return tuple(float(v) for v in re.split(r"[ ,]+", m.group(1).strip()))
    m = re.match(r"translate\(([^)]*)\)", t.strip())
    v = [float(x) for x in re.split(r"[ ,]+", m.group(1).strip())]
    return (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0.0)
def _mul(a, b):
    return (a[0]*b[0] + a[2]*b[1], a[1]*b[0] + a[3]*b[1], a[0]*b[2] + a[2]*b[3], a[1]*b[2] + a[3]*b[3],
            a[0]*b[4] + a[2]*b[5] + a[4], a[1]*b[4] + a[3]*b[5] + a[5])
def _subpaths(d, m):
    toks = re.findall(r"[MLCZ]|-?\d*\.?\d+(?:[eE][-+]?\d+)?", d)
    subs, cur, i = [], [], 0
    def pt(k): return (m[0]*float(toks[k]) + m[2]*float(toks[k+1]) + m[4], m[1]*float(toks[k]) + m[3]*float(toks[k+1]) + m[5])
    curve = False
    while i < len(toks):
        t = toks[i]
        if t == "M":
            if cur: subs.append((cur, curve))
            cur = [pt(i+1)]; curve = False; i += 3
        elif t == "L": cur.append(pt(i+1)); i += 3
        elif t == "C": cur.append(pt(i+5)); curve = True; i += 7
        elif t == "Z": i += 1
        else: cur.append(pt(i)); i += 2
    if cur: subs.append((cur, curve))
    return subs
def read_page(pdf, page, tmp):
    svg = os.path.join(tmp, f"p{page}.svg")
    subprocess.run(["pdftocairo", "-svg", "-f", str(page), "-l", str(page), pdf, svg], check=True)
    out = []
    def walk(el, m):
        tag = el.tag.replace(NS, "")
        if tag in ("defs", "clipPath", "mask"): return
        mm = _mul(m, _matrix(el.get("transform"))) if el.get("transform") else m
        if tag == "path":
            subs = _subpaths(el.get("d"), mm)
            if subs:
                out.append(dict(stroke=el.get("stroke"), fill=el.get("fill"), sw=float(el.get("stroke-width") or 0), subs=subs))
        for ch in el: walk(ch, mm)
    walk(ET.parse(svg).getroot(), (1, 0, 0, 1, 0, 0))
    return out
def bbox(pts):
    xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
    return min(xs), max(xs), min(ys), max(ys)
WHITE = "rgb(100%, 100%, 100%)"
def dark(c):
    """線の色が黒か濃い灰色(ページによって rgb(0%,0%,0%) と rgb(13.7%,12.2%,12.5%) がある)"""
    m = re.match(r"rgb\(([\d.]+)%, *([\d.]+)%, *([\d.]+)%\)", c or "")
    return bool(m) and all(float(v) < 30 for v in m.groups())

# ---------------------------------------------------------------- 図と目盛
XT = [-1.5, -1.0, -0.5, 0.0, 0.5]
XT18 = [-1.0, -0.5, 0.0, 0.5]
YT18 = [-5.0, 0.0, 5.0, 10.0, 15.0, 20.0]
# (図, 試験, 量, 測線, ページ, 枠の左上の目安 (x, y)、x の目盛の値、y の目盛の値(下から)、読み方)
#   読み方: "circle" = 丸印の中心 / "poly:<凡例の並び>" = 折れ線の頂点(折れ線の順は凡例の順)
PANELS = [
    ("Fig13", "E", "H", "bar", 15, (90, 84), XT, [0, 1, 2, 3, 4, 5], "circle"),
    ("Fig13", "E", "MWL", "bar", 15, (90, 211), XT, [-0.2, 0.0, 0.2, 0.4], "circle"),
    ("Fig13", "E", "H", "channel", 15, (348, 84), XT, [0, 1, 2, 3, 4, 5], "circle"),
    ("Fig13", "E", "MWL", "channel", 15, (348, 211), XT, [-0.2, 0.0, 0.2, 0.4], "circle"),
    ("Fig14", "C", "H", "bar", 15, (90, 462), XT, [0, 2, 4, 6], "circle"),
    ("Fig14", "C", "MWL", "bar", 15, (90, 590), XT, [-0.4, -0.2, 0.0, 0.2, 0.4, 0.6, 0.8], "circle"),
    ("Fig14", "C", "H", "channel", 15, (348, 462), XT, [0, 2, 4, 6], "circle"),
    ("Fig14", "C", "MWL", "channel", 15, (348, 590), XT, [-0.4, -0.2, 0.0, 0.2, 0.4, 0.6, 0.8], "circle"),
    ("Fig15", "D", "H", "bar", 16, (90, 84), XT, [0, 5, 10], "circle"),
    ("Fig15", "D", "MWL", "bar", 16, (90, 211), XT, [-0.5, 0.0, 0.5, 1.0, 1.5], "circle"),
    ("Fig15", "D", "H", "channel", 16, (348, 84), XT, [0, 5, 10], "circle"),
    ("Fig15", "D", "MWL", "channel", 16, (348, 211), XT, [-0.5, 0.0, 0.5, 1.0, 1.5], "circle"),
    ("Fig16", "B", "H", "bar", 16, (90, 462), XT, [0, 2, 4, 6], "circle"),
    ("Fig16", "B", "MWL", "bar", 16, (90, 590), XT, [-0.2, 0.0, 0.2, 0.4, 0.6], "circle"),
    ("Fig16", "B", "H", "channel", 16, (348, 462), XT, [0, 2, 4, 6], "circle"),
    ("Fig16", "B", "MWL", "channel", 16, (348, 590), XT, [-0.2, 0.0, 0.2, 0.4, 0.6], "circle"),
    ("Fig17", "G", "H", "bar", 17, (90, 84), XT, [0, 2, 4, 6, 8], "circle"),
    ("Fig17", "G", "MWL", "bar", 17, (90, 211), XT, [-0.4, -0.2, 0.0, 0.2, 0.4, 0.6, 0.8], "circle"),
    ("Fig17", "G", "H", "channel", 17, (348, 84), XT, [0, 2, 4, 6, 8], "circle"),
    ("Fig17", "G", "MWL", "channel", 17, (348, 211), XT, [-0.4, -0.2, 0.0, 0.2, 0.4, 0.6, 0.8], "circle"),
    ("Fig10", "B", "Uh", "x'=0.08", 12, (91, 70), [0.0, 0.2, 0.4, 0.5, 0.6, 0.8], [-200, -150, -100, -50, 0, 50], "circle"),
    ("Fig9", "*", "Uh", "*", 11, (89, 537), [-1.0 + 0.2 * k for k in range(11)], [0, 20, 40, 60, 80, 100], "poly:fig9"),
    ("Fig18", "E", "V", "*", 17, (319, 400), XT18, YT18, "poly:0.01,0.23,0.26,0.30"),
    ("Fig18", "C", "V", "*", 17, (319, 508), XT18, YT18, "poly:0.01,0.23,0.26,0.30,0.34"),
    ("Fig18", "D", "V", "*", 17, (319, 617), XT18, YT18, "poly:0.01,0.23,0.26,0.30"),
    ("Fig18", "B", "V", "*", 17, (444, 400), XT18, YT18, "poly:0.01,0.12,0.23,0.34"),
    ("Fig18", "G", "V", "*", 17, (444, 508), XT18, YT18, "poly:0.01,0.23,0.26,0.30"),
]

def lsq(p, v):
    n = len(p); mp = sum(p) / n; mv = sum(v) / n
    a = sum((x - mp) * (y - mv) for x, y in zip(p, v)) / sum((x - mp) ** 2 for x in p)
    b = mv - a * mp
    return a, b, max(abs(a * x + b - y) for x, y in zip(p, v))

def frame_of(paths, guess):
    """背景の白い矩形(塗り白・線なし)のうち、左上が guess に最も近いもの"""
    best = None
    for p in paths:
        if p["fill"] != WHITE or p["stroke"] not in (None, "none"): continue
        x0, x1, y0, y1 = bbox([q for s, _ in p["subs"] for q in s])
        if x1 - x0 < 60 or y1 - y0 < 40 or x1 - x0 > 500: continue
        d = abs(x0 - guess[0]) + abs(y0 - guess[1])
        if d < 6 and (best is None or d < best[0]): best = (d, (x0, x1, y0, y1))
    if best is None: raise RuntimeError(f"frame not found near {guess}")
    return best[1]

def ticks(paths, fr):
    x0, x1, y0, y1 = fr; xs, ys = set(), set()
    for p in paths:
        if not dark(p["stroke"]): continue
        for s, curve in p["subs"]:
            if curve or len(s) != 2: continue
            (ax, ay), (bx, by) = s
            if abs(ax - bx) < 0.05 and 0.5 < abs(ay - by) < 5 and min(abs(ay - y1), abs(by - y1)) < 0.3 and x0 - 0.3 <= ax <= x1 + 0.3:
                xs.add(round(ax, 2))
            if abs(ay - by) < 0.05 and 0.5 < abs(ax - bx) < 5 and min(abs(ax - x0), abs(bx - x0)) < 0.3 and y0 - 0.3 <= ay <= y1 + 0.3:
                ys.add(round(ay, 2))
    return sorted(xs), sorted(ys, reverse=True)

def inside(pts, fr, mrg=3.5):
    x0, x1, y0, y1 = fr; a0, a1, b0, b1 = bbox(pts)
    return x0 - mrg <= a0 and a1 <= x1 + mrg and y0 - mrg <= b0 and b1 <= y1 + mrg

def circles(paths, fr):
    out = set()
    for p in paths:
        if not dark(p["stroke"]) or p["fill"] not in (None, "none"): continue
        for s, curve in p["subs"]:
            if not curve: continue
            a0, a1, b0, b1 = bbox(s)
            if abs(a1 - a0 - 6.0) < 0.5 and abs(b1 - b0 - 6.0) < 0.5 and inside(s, fr):
                out.add((round(0.5 * (a0 + a1), 2), round(0.5 * (b0 + b1), 2)))
    return sorted(out)

def polylines(paths, fr):
    """枠の中の、3 点以上か長い 2 点の開いた折れ線(データの線)。描かれた順"""
    out = []
    x0, x1, y0, y1 = fr
    for p in paths:
        if not dark(p["stroke"]) or p["fill"] not in (None, "none"): continue
        for s, curve in p["subs"]:
            if curve: continue
            a0, a1, b0, b1 = bbox(s)
            if not inside(s, fr, 1.0): continue
            if (len(s) >= 3 and a1 - a0 > 8) or (len(s) == 2 and a1 - a0 > 15 and b1 - b0 > 0.5):
                # 枠線・目盛線・格子の点線は除く
                if abs(a0 - x0) < 0.3 and abs(a1 - x1) < 0.3: continue
                out.append(s)
    return out

HEADER = [
    "Haller, M. C., R. A. Dalrymple and I. A. Svendsen (2002): Experimental study of nearshore dynamics on a barred beach "
    "with rip channels. J. Geophys. Res., 107(C6), 3061. doi:10.1029/2001JC000955",
    "図 9・10・13〜18 の計測値。図のベクタ図形の座標を extract_figs.py で読んだ値(手作業の読み取りではない)。軸は図の枠と目盛線で校正",
    "座標: x' = (x - 12 m) / (x_swl - 12 m)(x は造波板から岸への距離、x_swl は静水の汀線。表 1)、"
    "y' = (y - 9.1 m) / 9.1 m(y は水槽の側壁から。y' = 0 が中央のバーの中心、y' = 0.5 が溝の中心)",
    "quantity: H = 波高 (cm)、MWL = 平均水位 (cm、静水面から)、Uh = 水深積分の岸沖の流量 (cm2/s、岸向きが正。連続式から求めた値)、"
    "V = 沿岸方向の流速 (cm/s、中央のバーから溝へ向かう +y が正。鉛直に一様と仮定した値)",
    "figure と transect: Fig13〜17 は試験 E・C・D・B・G の H と MWL の岸沖分布(bar = y' = 0.01、channel = y' = 0.5)、"
    "Fig9 は Uh の岸沖分布(y' = 0.12。試験 B は 0.07)、Fig10 は試験 B の x' = 0.08 での Uh の沿岸分布(coord は y')、"
    "Fig18 は V の岸沖分布(transect の y' ごと)",
    "coord_err・value_err: 読み取りの誤差の目安(目盛の 0.25 pt 分)",
]


def main():
    pdf = sys.argv[1]
    outp = sys.argv[2] if len(sys.argv) > 2 else os.path.join("data_haller2002", "measured.csv")
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        pages = {}
        for fig, test, q, tr, pg, guess, xv, yv, how in PANELS:
            if pg not in pages: pages[pg] = read_page(pdf, pg, tmp)
            paths = pages[pg]
            fr = frame_of(paths, guess)
            xt, yt = ticks(paths, fr)
            if len(xt) != len(xv) or len(yt) != len(yv):
                raise RuntimeError(f"{fig} {test} {q} {tr}: ticks x {xt} y {yt} != values {xv} {yv}")
            ax, bx, rx = lsq(xt, xv); ay, by, ry = lsq(yt, yv)
            ex, ey = abs(ax) * 0.25, abs(ay) * 0.25
            print(f"  {fig} {test} {q} {tr}: frame x[{fr[0]:.1f},{fr[1]:.1f}] y[{fr[2]:.1f},{fr[3]:.1f}]  fit residual x {rx:.4f} y {ry:.4f}")
            if how == "circle":
                for cx, cy in circles(paths, fr):
                    rows.append((fig, test, q, tr, ax * cx + bx, ay * cy + by, ex, ey))
            else:
                pls = polylines(paths, fr)
                if how == "poly:fig9":
                    # 図 9 の凡例: E(+)・C(×)・D(*)・B(○)・G(◇)・F(△)。線は点の数と最初の値で見分ける
                    for s in pls:
                        v = [(ax * x + bx, ay * y + by) for x, y in s]
                        if len(v) == 6: t, yy = "B", "0.07"
                        elif len(v) == 2: t, yy = "G", "0.12"
                        elif v[0][1] > 75: t, yy = "D", "0.12"
                        elif v[0][1] > 50: t, yy = "C", "0.12"
                        elif v[0][1] > 20: t, yy = "E", "0.12"
                        else: t, yy = "F", "0.12"
                        for xx, vv in v: rows.append((fig, t, q, "y'=" + yy, xx, vv, ex, ey))
                else:
                    labs = how.split(":")[1].split(",")
                    if len(pls) != len(labs): raise RuntimeError(f"{fig} {test}: {len(pls)} lines for {labs}")
                    for s, lab in zip(pls, labs):
                        for x, y in s: rows.append((fig, test, q, "y'=" + lab, ax * x + bx, ay * y + by, ex, ey))
    os.makedirs(os.path.dirname(outp) or ".", exist_ok=True)
    with open(outp, "w") as f:
        for line in HEADER:
            f.write("# " + line + "\n")
        f.write("figure,test,quantity,transect,coord,value,coord_err,value_err\n")
        for r in rows:
            f.write("%s,%s,%s,%s,%.4f,%.4f,%.4f,%.4f\n" % r)
    print(f"wrote {outp}: {len(rows)} rows")

if __name__ == "__main__":
    main()
