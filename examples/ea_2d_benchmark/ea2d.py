"""ea_2d_benchmark の 9 つのテスト(test1/〜test8b/)が共有する部品。データの読み取り、入力と設定の書き出し、計算した結果の
読み取り、参加モデルの幅との比べ方(図の部品は eafig.py、1 次元の解は swe1d.py)。numpy だけを使う

テストのディレクトリの中の約束:
  param.txt               注釈付きの設定(既定の計算)。入力は input/、結果は result/(test6 は input_6a/・result_6a/)
  param_<ケース>.txt      make_inputs.py が param.txt の値を差し替えて書く。結果は result_<ケース>/
  input*/probes.csv       出力点ごとに、平均するプローブ(セル)と重み

量の定義(数表と README):
  幅         報告書の図から読んだ、参加したモデルの値の下限〜上限(data_ea2013/bands.csv.gz)。判定に使うのは、浅水流方程式を
             省略せずに解くモデルの幅。報告書が例外とした計算を含む幅は、図だけに使う(Test 3・5)
  幅の中     幅を図の読み取りの分解能(縦・横とも 1 画素)だけ広げた範囲に入る時刻の割合。図の凡例に隠れた時刻と、計算もモデルも
             水が届いていない時刻は数えない
  はずれ     幅の外にあるときの、幅の縁からの差の最大(+ = 上、− = 下)
  計算の値   出力点を囲むセルの値の、双 1 次補間の重みの平均(Test 7 の氾濫原は、点を含むセルの値)
"""
import csv
import gzip
import math
import os
import re

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA, DATA8 = os.path.join(ROOT, "data_ea2013"), os.path.join(ROOT, "data_test8")
DRY = 9999.0                 # 計算領域の外の地盤高(使われない)
G = 9.8                      # 重力加速度 (m/s2。ENCflow と同じ値)


# ---- データの読み取り --------------------------------------------------------------------------------------------------
def text(name):
    p = os.path.join(DATA, name)
    with (gzip.open(p, "rt") if name.endswith(".gz") else open(p)) as f:
        return f.read()


def table(name):
    """data_ea2013/ の CSV(.gz)の行(辞書)。# の行は説明"""
    return list(csv.DictReader(r for r in text(name).splitlines(True) if not r.startswith("#")))


def cell_table(name):
    """格子のセルの表(Test 5・7)の (Grid, 行)。格子は説明の行の x0・y0(南西の角)・nx・ny"""
    h = dict(re.findall(r"(x0|y0|nx|ny|dx) = ([\d.]+)", "".join(r for r in text(name).splitlines(True)[:3] if r.startswith("#"))))
    return h, table(name)


def series(test, what):
    return [(float(r["t_min"]), float(r["value"])) for r in table("series.csv") if r["test"] == test and r["what"] == what]


def points(test, scale=1.0):
    return [(r["point"], float(r["x_m"]) * scale, float(r["y_m"]) * scale) for r in table("points.csv") if r["test"] == test]


def profile(test, kind, a, b):
    r = np.array([[float(v[a]), float(v[b])] for v in table("profiles.csv") if v["test"] == test and v["kind"] == kind])
    return r[:, 0], r[:, 1]


# ---- 格子と入力の書き出し ----------------------------------------------------------------------------------------------
class Grid:
    """正方格子。x0・y0 = 南西の角、行 0 = 北端。セル番号 (i, j) は西から・北から 1 始まり"""
    def __init__(s, x0, y0, nx, ny, dx):
        s.x0, s.y0, s.nx, s.ny, s.dx = x0, y0, nx, ny, dx
        s.xc, s.yc = x0 + dx * (np.arange(nx) + 0.5), y0 + dx * (ny - np.arange(ny) - 0.5)
        s.X, s.Y = np.meshgrid(s.xc, s.yc)
        s.ext = (x0, x0 + nx * dx, y0, y0 + ny * dx)

    def cell(s, x, y):
        return int((x - s.x0) // s.dx) + 1, s.ny - int((y - s.y0) // s.dx)

    def around(s, x, y, mask):
        """点を囲む 4 つのセルの中心の双 1 次補間の重み [(i, j, w)]。計算領域の外のセルは除いて重みをそろえる"""
        fx, fy = (x - s.x0) / s.dx - 0.5, (y - s.y0) / s.dx - 0.5
        i0, k0 = math.floor(fx + 1e-9), math.floor(fy + 1e-9)
        out = []
        for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):
            w = abs(1 - a - (fx - i0)) * abs(1 - b - (fy - k0))
            i, j = i0 + a, s.ny - 1 - k0 - b
            if w > 1e-6 and 0 <= i < s.nx and 0 <= j < s.ny and mask[j, i]:
                out.append((i + 1, j + 1, w))
        t = sum(w for *_, w in out)
        return [(i, j, w / t) for i, j, w in out]


def bilin(g, mask, P):
    """出力点 P = [(点, x, y)] のまわりのセルのプローブ [(点, i, j, 重み)]"""
    return [(n, i, j, w) for n, x, y in P for i, j, w in g.around(x, y, mask)]


def cells(key, k, ij):
    return "".join("  %s(:,%d,%d) = %d, %d\n" % (key, m, k, i, j) for m, (i, j) in enumerate(ij, 1))


def pairs(key, k, tv):
    return "".join("  %s(:,%d,%d) = %.8g, %.6g\n" % (key, m, k, t, v) for m, (t, v) in enumerate(tv, 1))


def bound(kind, ij, tv, k=1):
    """境界条件の 1 組: kind = stage(水位)・inflow(格子の枠からの流入)・source(領域の中のセルへの流入)。tv = [(分, 値)]"""
    c = {"stage": "stage", "inflow": "inflow", "source": "src"}[kind]
    return "&list_bound_%s\n%s%s/\n" % (kind, cells(c + "_cell", k, ij), pairs(c + "_val", k, tv))


def write(d, g, z, mask, probes, bc=None, h0=None, rn=None, files=None, lines=()):
    """入力のディレクトリ d に、地盤高・計算領域・(粗度係数・初期の水深)・境界条件・プローブと、files(名前 → 中身)を書く。
    probes = [(点, i, j, 重み)]、lines = 流量の測線 [(右岸の i, j, 左岸の i, j)]"""
    os.makedirs(d, exist_ok=True)
    save = lambda name, a, fmt: np.savetxt(os.path.join(d, name), a, fmt=fmt)
    save("z.txt", np.where(mask & np.isfinite(z), z, DRY), "%.5f")
    save("mask.txt", mask.astype(int), "%d")
    if rn is not None:
        save("rn.txt", rn, "%.5f")
    if h0 is not None:
        save("h0.txt", h0, "%.5f")
    f = dict(files or {})
    if bc:
        f["boundary.txt"] = bc
    f["record.txt"] = ("&list_record\n  pbxytype = 0\n" + "".join("  pbxy(:,%d) = %d, %d\n" % (n, i, j) for n, (_, i, j, _) in enumerate(probes, 1))
                       + "".join("  flxy(:,%d) = %d, %d, %d, %d\n" % ((n,) + v) for n, v in enumerate(lines, 1)) + "/\n")
    f["probes.csv"] = ("# x0=%.10g y0=%.10g nx=%d ny=%d dx=%g cells=%d\nno,point,w,i,j,z_m\n" % (g.x0, g.y0, g.nx, g.ny, g.dx, mask.sum())
                       + "".join("%d,%s,%.6f,%d,%d,%.5f\n" % (n, p, w, i, j, z[j - 1, i - 1]) for n, (p, i, j, w) in enumerate(probes, 1)))
    for name, t in f.items():
        with open(os.path.join(d, name), "w") as o:
            o.write(t)
    print("%s: %d x %d cells of %g m, %d active, %d probes" % (os.path.basename(d), g.nx, g.ny, g.dx, mask.sum(), len(probes)))


def param_value(s, k):
    """設定の本文 s の k の値(文字列)"""
    m = re.search(r"(?m)^  %s = ('[^']*'|[^\s!,]+)" % re.escape(k), s)
    return m.group(1) if m else None


def write_param(here, case, kv=None, inp=None, enc=None, note=None, param="param.txt"):
    """here の param の値を差し替えて param_<case>.txt を書く。kv = {名前: 値}、inp = 入力のディレクトリ(省略 = 元と同じ)、
    enc = 足す &list_enc の行、note = {元の注釈: 新しい注釈}"""
    with open(os.path.join(here, param)) as f:
        s = f.read()
    s = s[s.index("&list_sysparam"):]
    src, name = param_value(s, "dir_data").strip("'"), "param_%s.txt" % case
    kv = dict(kv or {}, dir_result="'result_%s'" % case, dir_data="'%s'" % (inp or src))
    for k in kv:
        assert param_value(s, k) is not None, (case, k)
    for a in note or ():
        assert a in s, (case, a)
    out = []
    for line in s.splitlines():
        a, c = (re.split(r"\s*(?=! )", line, maxsplit=1) + [""])[:2]       # 名前 = 値 と注釈(桁をそろえ直す)
        m = re.match(r"  ([\w(:,)]+) = (.*)", a)
        if m:
            v = str(kv[m.group(1)]) if m.group(1) in kv else m.group(2)
            v = v.replace("'%s/" % src, "'%s/" % (inp or src)).replace("'%s'" % param, "'%s'" % name)
            if m.group(1) == "dir_data" and enc:
                out.append("  fn_enc = '%s'" % name)
            if m.group(1) == "dt":
                c = "! 時間刻み (s)"
            if m.group(1) == "dx" and "dx" in kv:
                c = "! 格子間隔 (m)"
            a = "  %s = %s" % (m.group(1), v)
        for x, y in (note or {}).items():
            c = c.replace(x, y)
        out.append(a.ljust(max(line.index("! "), len(a) + 1)) + c if c else a)
    with open(os.path.join(here, name), "w") as f:
        f.write("! ケース %s(make_inputs.py が %s から書いた)\n" % (case, param) + "\n".join(out) + "\n" + ("&list_enc\n%s/\n" % enc if enc else ""))


def check_grid(here, g, param="param.txt"):
    """param.txt の nx・ny・dx が、作った格子と同じであることを確かめる"""
    with open(os.path.join(here, param)) as f:
        s = f.read()
    v = [float(param_value(s, k)) for k in ("nx", "ny", "dx", "dy")]
    assert v == [g.nx, g.ny, g.dx, g.dx], (param, v, g.nx, g.ny, g.dx)


NB4 = "  p_diagratio = 0          ! 斜めのエッジを使わない(4 近傍)\n"
ADV1 = "  f_advection_scheme = 1   ! 移流項は非保存形(旧互換)\n"
ADV2 = "  f_advection_scheme = 2   ! 移流項は運動量保存形。面の流速は 1 次精度の風上\n"
CORNER = "  f_opening_dynamic = 4    ! 既定の 3 に加えて、壁の角を切る斜めのエッジを閉じる(角の規則)\n"


# ---- 計算した結果の読み取り --------------------------------------------------------------------------------------------
class Case:
    """1 つの計算。here = テストのディレクトリ、param = 設定のファイル名"""
    def __init__(s, here, case=""):
        s.here, s.name = here, case
        with open(os.path.join(here, "param%s.txt" % (("_" + case) if case else ""))) as f:
            t = f.read()
        s.inp, s.res = (os.path.join(here, param_value(t, k).strip("'")) for k in ("dir_data", "dir_result"))
        s.dt_file = float(param_value(t, "dt_file"))
        s._p = s._g = None

    @property
    def done(s):
        """終わりまで計算したか(最大水深は最後に書かれる)"""
        return os.path.exists(os.path.join(s.res, "H9999.bil"))

    @property
    def grid(s):
        """(Grid, 地盤高(領域の外は nan))"""
        if s._g is None:
            with open(os.path.join(s.inp, "probes.csv")) as f:
                h = dict(v.split("=") for v in f.readline()[1:].split())
            g = Grid(float(h["x0"]), float(h["y0"]), int(h["nx"]), int(h["ny"]), float(h["dx"]))
            z = np.loadtxt(os.path.join(s.inp, "z.txt"), ndmin=2)
            s._g = g, np.where(np.loadtxt(os.path.join(s.inp, "mask.txt"), ndmin=2) > 0, z, np.nan)
        return s._g

    def field(s, name):
        """分布の出力(H0001 など)。領域の外は nan"""
        g, z = s.grid
        a = np.fromfile(os.path.join(s.res, name + ".bil"), "<f4").reshape(g.ny, g.nx).astype(float)
        return np.where(np.isfinite(z), a, np.nan)

    def at(s, t, kind="H"):
        """時刻 t (s) の分布。その時刻の出力がなければ None"""
        n = t / s.dt_file
        p = "%s%04d" % (kind, round(n))
        return s.field(p) if abs(n - round(n)) < 1e-6 and os.path.exists(os.path.join(s.res, p + ".bil")) else None

    @property
    def points(s):
        """{点: {t(分), z, h, level, speed}}"""
        if s._p is None:
            P, out = {}, {}
            with open(os.path.join(s.inp, "probes.csv")) as f:
                for r in csv.DictReader(v for v in f if not v.startswith("#")):
                    a = np.genfromtxt(os.path.join(s.res, "probes", "probe%04d.csv" % int(r["no"])), delimiter=",", comments="#", invalid_raise=False)
                    P.setdefault(r["point"], []).append((float(r["w"]), a[np.isfinite(a[:, 1])]))
            n = min(len(a) for v in P.values() for _, a in v)
            for k, v in P.items():
                q = lambda c: sum(w * a[:n, c] for w, a in v)
                out[k] = {"t": v[0][1][:n, 1], "z": q(2)[0], "h": q(3), "level": q(2) + q(3), "speed": q(6)}
            s._p = out
        return s._p

    def table(s, name):
        """結果の中の時系列(fluxes/ や structures/ の CSV)の数値の行"""
        a = np.genfromtxt(os.path.join(s.res, name), delimiter=",", comments="#", invalid_raise=False)
        return a[np.isfinite(a[:, 1])]

    def volume(s, name="H9999"):
        g, _ = s.grid
        return float(np.nansum(s.field(name))) * g.dx**2


def complete(here, cases, fig):
    """図 fig が使う計算がすべて終わっているか。終わっていなければ、その図は描き直さない(線の欠けた図で、もとの図を上書きしない)"""
    v = [c for c in cases if not Case(here, c).done]
    if v:
        print("%s: not redrawn (needs make sens; not computed yet: %s)" % (fig, ", ".join(v)))
    return not v


def inflow_volume(tq, tend):
    """流入の時系列 [(分, m³/s)] の、tend 分までの水の量 (m³)"""
    t, q = np.array(tq).T
    T = np.append(t[t < tend], tend)
    return float(np.trapezoid(np.interp(T, t, q), T * 60))


# ---- 参加モデルの幅 ----------------------------------------------------------------------------------------------------
def load_bands():
    """{(テスト, 点, 量): (時刻 分, 例外を含む幅 [下限, 上限], 浅水流方程式のモデルの幅)} と、読み取りの分解能 {…: (時間, 値)}"""
    out, res = {}, {}
    for r in table("bands.csv.gz"):
        k = r["test"], r["point"], r["what"]
        out.setdefault(k, []).append([float(r[c] or "nan") for c in ("t_min", "lo", "hi", "lo_f", "hi_f")])
        res[k] = float(r["px"])
    for k, v in out.items():
        a = np.array(v)
        d = np.diff(a[:, 0])
        res[k] = np.median(d) / 2, res[k]
        g = np.flatnonzero(d > 1.8 * np.median(d))            # 図の凡例に隠れた時刻は行がない。欠測の行を入れて切り離す
        a = np.insert(a, g + 1, np.c_[(a[g, 0] + a[g + 1, 0]) / 2, np.full((len(g), 4), np.nan)], axis=0)
        out[k] = a[:, 0], a[:, 1:3], a[:, 3:5]
    return out, res


BANDS, RES = load_bands()
QUANTITY = ("level", "speed", "discharge")


def keys_of(*tests):
    """テストの系列。水位、流速、流量の順(8B は流量が先)"""
    o = lambda k: (tests.index(k[0]), QUANTITY.index(k[2]) if k[0] != "8B" else k[1] != "MH", k[1][0] != "M", (len(k[1]), k[1]))
    return sorted((k for k in BANDS if k[0] in tests), key=o)


def band_end(key):
    """報告書の図に載っている終わりの時刻 (分) と、そのときの(浅水流方程式のモデルの)幅の下限・上限"""
    t, _, F = BANDS[key]
    k = np.flatnonzero(np.isfinite(F[:, 0]))[-1]
    return t[k], F[k, 0], F[k, 1]


def verdict(key, s, tmax=1e9):
    """計算 s = {t, z, 量} が幅の中にある割合 (%)、はずれの最大(符号付き)。tmax 分まで"""
    t, A, F = BANDS[key]
    B, (dt, px) = np.where(np.isfinite(F), F, A), RES[key]
    y = np.array([np.interp(t + a, s["t"], s[key[2]]) for a in (0, -dt, dt)])
    ok = np.isfinite(B[:, 0]) & (t <= min(tmax, s["t"][-1]) + 1e-6)
    if key[2] == "level":                                     # 計算もモデルも水が届いていない(水位 = 地盤高)時刻
        ok &= ~((y[0] <= s["z"] + 3e-3) & (B[:, 0] <= s["z"] + 0.021))
    d = np.where(y > B[:, 1], y - B[:, 1], np.where(y < B[:, 0], y - B[:, 0], 0))
    d = np.take_along_axis(d, abs(d).argmin(0)[None], 0)[0][ok]
    return (100 * np.mean(abs(d) <= px), d[np.argmax(abs(d))]) if len(d) else (np.nan, np.nan)


def series_table(tests, P, names=None):
    """系列ごとの、幅の中の割合・はずれ・計算とモデルの最大値と終わりの値を表示する。P = {テスト: {点: 系列}}"""
    print("series: share of the time inside the range of the full shallow-water models (%), largest deviation; peak and end: ENCflow, range")
    for k in keys_of(*tests):
        if P.get(k[0]) is None or k[1] not in P[k[0]]:
            continue
        s, (t, _, F) = P[k[0]][k[1]], BANDS[k]
        y, (a, b) = s[k[2]], verdict(k, s)
        ok = np.isfinite(F[:, 0])
        print("  %-3s %-5s %-9s %5.1f  %+.4f   peak %.3f at %7.1f min [%.3f, %.3f]   end %.3f [%.3f, %.3f]" % (
            k + (a, b, y.max(), s["t"][y.argmax()], F[ok, 0].max(), F[ok, 1].max(), np.interp(t[ok][-1], s["t"], y), F[ok, 0][-1], F[ok, 1][-1])))


def sensitivity(tests, base, cases):
    """既定の計算 base = {点: 系列} から 1 つだけ変えた計算 [(名前, {点: 系列})] の、幅の中の割合と、水位の差を表示する"""
    print("sensitivity: mean share (%) of the levels / speeds in the range, the default over the same time, RMS and largest difference of the levels (m)")
    for name, a in cases:
        K, end = [k for k in keys_of(*tests) if k[1] in a], min(next(iter(a.values()))["t"][-1], next(iter(base.values()))["t"][-1])
        m = lambda s, q: np.nanmean([verdict(k, s[k[1]], end)[0] for k in K if k[2] == q]) if any(k[2] == q for k in K) else np.nan
        T = base[K[0][1]]["t"]
        T = T[T <= end + 1e-6]
        d = np.array([np.interp(T, a[k[1]]["t"], a[k[1]]["level"]) - np.interp(T, base[k[1]]["t"], base[k[1]]["level"]) for k in K if k[2] == "level"])
        print("  %-10s %5.1f / %5.1f   default %5.1f / %5.1f   rms %.4f  max %+.3f" % (
            name, m(a, "level"), m(a, "speed"), m(base, "level"), m(base, "speed"), np.sqrt((d**2).mean()), d.flat[abs(d).argmax()]))


def read_reference(here, name):
    """refs.py が書いた解 result_ref/<name>.csv の列(なければ None)"""
    p = os.path.join(here, "result_ref", name + ".csv")
    if not os.path.exists(p):
        return None
    with open(p) as f:
        r = list(csv.reader(f))
    return {k: np.array([float(v[i]) for v in r[1:]]) for i, k in enumerate(r[0])}


def write_reference(here, name, head, rows):
    """refs.py の解を result_ref/<name>.csv に書く"""
    os.makedirs(os.path.join(here, "result_ref"), exist_ok=True)
    with open(os.path.join(here, "result_ref", name + ".csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows([["%.6g" % v if i == 0 else "%.5f" % v for i, v in enumerate(r)] for r in rows])
    print("result_ref/%s.csv" % name)
