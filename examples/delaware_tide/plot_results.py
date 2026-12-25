#!/usr/bin/env python3
"""delaware_tide: 計算した潮汐を分潮に分けて、NOAA の観測所の調和定数と比べる(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.webp      地形と、観測所・境界・流量を入れる所
  along.svg       川に沿った M2・M4・M6 の振幅と、M2 の遅れ
  others.svg      S2・N2・K1・O1 の振幅と遅れ
  level.svg       平均の水位の、Reedy Point からの上がり方
  shape.svg       Reedy Point・Philadelphia・Trenton での潮位の形(M2・M4・M6 の和)
  cause.svg       計算方法の違い(ENCflow の 2 つの設定と 1 次元の計算 model_1d.py)と、干潟・湿地の有無で比べる
  balance.svg     観測の潮から求めた、記念橋の流量(実測と比べる)と、区間ごとの粗度(model_1d.py)
  sens.svg        全ケースの、M2・M4・M6 の振幅の比(計算 ÷ 観測)

量の定義(数表と README):
  分潮        計測点の水位(標高 z + 水深 h。10 分ごと)に、平均と FIT の分潮の正弦波を最小二乗で当てたときの振幅と遅れ。期間は、
              助走の 3 日を除いた残りの 29 日(周期の近い M2 と N2 を分けるのに 27.6 日より長い記録が要る)。FIT には、川の中で
              生まれる複合の分潮を含める。感度のケース(m2*。M2・M4・M6 だけの潮位で 6 日)は、終わりの 2 日に M2・M4・M6・M8 を当てる
  遅れの差    (計算の遅れ − 観測の遅れ)÷ 分潮の角速度(分)。正は計算が遅い
  誤差        長さが振幅、向きが遅れの矢印(複素振幅)の、計算と観測の差の長さ。9 か所の二乗平均の平方根
  満ちる時間  M2・M4・M6 の和の、干潮から満潮までの時間
  距離        下流の境界の観測所から、深さ 3 m より深いセルをたどる最短の道のり
終わった計算(result_<ケース>/H9999.bil がある)の結果だけを扱う。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import heapq
import os
import sys

import numpy as np
from matplotlib import patheffects as path_effects

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "test", "Scripts"))
import make_init as mi  # noqa: E402
import figlib as F  # noqa: E402

plt, T = F.plt, F.T
F.HERE = HERE
FIGS = os.path.join(HERE, "en", "figs") if F.EN else os.path.join(HERE, "figs")
SPIN = 72.0                                    # 助走 (h)
FIT = dict(mi.SPEED, MS4=58.984104, MN4=57.423834, MU2=27.968208, L2=29.528479, MK3=44.025173, MO3=42.92714, MSF=1.0158958,
           M8=115.93642, MM=0.5443747, **{"2MS6": 87.96821, "2MN6": 86.40794, "2N2": 27.895355})
SHORT = {c: FIT[c] for c in ("M2", "M4", "M6", "M8")}      # 感度のケース(M2・M4・M6 だけの潮位)
FULL = (("base", T("既定(n = 0.025)", "default (n = 0.025)")), ("n020", "n = 0.020"), ("n030", "n = 0.030"), ("hcap", T("エッジ水深をそろえる", "edge depths matched")),
        ("hcap_noflat", T("エッジ水深 + 干潟・湿地なし", "edge depths, no flats or marshes")))
SENS = (("m2", T("既定(n = 0.025)", "default (n = 0.025)")), ("m2_hcap", T("エッジ水深をそろえる", "edge depths matched")),
        ("m2_reach", T("エッジ水深 + 区間ごとの粗度", "edge depths, roughness by reach")),
        ("m2_marsh", T("湿地の粗度 0.10", "marsh roughness 0.10")), ("m2_dx100", T("格子 100 m", "100 m grid")),
        ("m2_noflat", T("干潟・湿地なし", "no flats or marshes")), ("m2_canal", T("運河を延ばす", "canal extended")),
        ("m2_qhalf", T("川の流量 1/2", "half the river flow")), ("m2_qdouble", T("川の流量 2 倍", "twice the river flow")))
SHORTNAME = {"8537121": "Ship John Shoal", "8551910": "Reedy Point", "8551762": "Delaware City", "8540433": "Marcus Hook",
             "8538512": "Paulsboro", "8545240": "Philadelphia", "8545530": "Pier 11", "8546252": "Bridesburg",
             "8538886": "Tacony-Palmyra", "8539094": "Burlington", "8548989": "Newbold", "8539487": "Fieldsboro", "8539993": "Trenton"}
ST = mi.stations()
CMP = [k for k, s in enumerate(ST) if s["role"] == "compare"]
OLD = [k for k, s in enumerate(ST) if s["role"] == "old"]
REEDY = [s["station"] for s in ST].index("8551910")
MSL = np.array([float(s["msl_navd88_m"] or "nan") for s in ST])      # 平均海面 (m。NAVD88)


def save(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    F.figsave.save(fig, os.path.join(FIGS, name), dpi=F.DPI, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 計算の読み込みと分潮への分解
def finished(case):
    return os.path.isfile(os.path.join(HERE, "result_" + case, "H9999.bil"))


def series(case, k):
    """計測点 k(観測所の並び)の時刻 (h) と水位 (m)"""
    a = np.genfromtxt(os.path.join(HERE, "result_" + case, "probes", "probe%04d.csv" % (k + 1)), delimiter=",", comments="#")
    a = a[np.isfinite(a[:, 0])]
    return a[:, 0], a[:, 2] + a[:, 3]


def harmonics(t, eta, t0, t1, names):
    """(平均, {分潮: (振幅 m, 遅れ 度)})。期間は t0 〜 t1 (h)"""
    k = (t >= t0) & (t < t1)
    w = [np.radians(sp) * t[k] for sp in names.values()]
    a = np.column_stack([np.ones(k.sum())] + [f(x) for x in w for f in (np.cos, np.sin)])
    c = np.linalg.lstsq(a, eta[k], rcond=None)[0]
    return c[0], {m: (np.hypot(c[1 + 2 * i], c[2 + 2 * i]), np.degrees(np.arctan2(c[2 + 2 * i], c[1 + 2 * i])) % 360.0)
                  for i, m in enumerate(names)}


def analyse(case):
    """観測所ごとの (平均, {分潮: (振幅, 遅れ)})"""
    names, t0 = (SHORT, 96.0) if case.startswith("m2") else (FIT, SPIN)
    return [harmonics(*series(case, k), t0, 24.0 * mi.CASES[case]["days"], names) for k in range(len(ST))]


def lag(calc, obs, c):
    return ((calc[1] - obs[1] + 180.0) % 360.0 - 180.0) / mi.SPEED[c] * 60.0


def verr(calc, obs):
    """振幅と遅れを合わせた誤差 (m): 複素振幅の差の大きさ"""
    return abs(calc[0] * np.exp(1j * np.radians(calc[1])) - obs[0] * np.exp(1j * np.radians(obs[1])))


# ---------------------------------------------------------------- 川に沿った距離
def distance(g):
    """下流の境界の計測点からの道のり (km)。16 方向のつながりの最短経路"""
    ok = g.wet & (g.z < -3.0)
    pr = mi.probes(g)
    step = [(a, b) for a in range(-2, 3) for b in range(-2, 3) if (a, b) != (0, 0) and abs(a) + abs(b) != 4 and not (a % 2 == 0 and b % 2 == 0)]
    d = np.full(ok.shape, np.inf)
    i, j, _ = pr[0]
    d[j, i] = 0.0
    heap = [(0.0, j, i)]
    while heap:
        c, j, i = heapq.heappop(heap)
        if c > d[j, i]:
            continue
        for a, b in step:
            u, v = j + a, i + b
            if 0 <= u < g.ny and 0 <= v < g.nx and ok[u, v] and c + np.hypot(a, b) < d[u, v]:
                d[u, v] = c + np.hypot(a, b)
                heapq.heappush(heap, (d[u, v], u, v))
    out = []
    for i, j, _ in pr:                          # 計測点に近い、道のりの決まったセルの値
        jj, ii = np.nonzero(np.isfinite(d))
        m = np.argmin(np.hypot(jj - j, ii - i))
        out.append(d[jj[m], ii[m]] * g.dx / 1000.0)
    return np.array(out)


# ---------------------------------------------------------------- 数表
def tables(res, km):
    print("Observed / computed amplitude (m), ratio, and lag difference (min, positive = the computation is late)")
    for case in res:
        print("\n== %s" % case)
        print("%-16s %6s " % ("station", "km") + "".join("%-29s" % c for c in mi.SPEED) + "mean (m)")
        for k, s in enumerate(ST):
            mean, h = res[case][k]
            row = ""
            for c in mi.SPEED:
                if c in h:
                    o = s["tide"][c]
                    row += "%.3f %.3f x%.2f %+4.0f       " % (o[0], h[c][0], h[c][0] / o[0], lag(h[c], o, c))
            print("%-16s %6.1f %s%+.3f%s" % (SHORTNAME[s["station"]], km[k], row, mean, "" if s["role"] != "old" else "  (old constants)"))
        print("  summary over the %d stations compared:" % len(CMP))
        for c in mi.SPEED:
            if c in res[case][0][1]:
                r = [res[case][k][1][c][0] / ST[k]["tide"][c][0] for k in CMP]
                dt = [lag(res[case][k][1][c], ST[k]["tide"][c], c) for k in CMP]
                e = [verr(res[case][k][1][c], ST[k]["tide"][c]) for k in CMP]
                print("    %s ratio %.2f-%.2f (mean %.2f), lag %+.0f to %+.0f min (mean %+.0f), vector error rms %.3f m"
                      % (c, min(r), max(r), np.mean(r), min(dt), max(dt), np.mean(dt), np.sqrt(np.mean(np.square(e)))))


# ---------------------------------------------------------------- 図
def axes(ax, ylabel, title, km):
    ax.set_title(title, fontsize=9, loc="left")
    ax.set_ylabel(ylabel)
    ax.grid(color=F.GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.set_xlim(-4, km.max() + 5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def observed(ax, km, val, label=True):
    ax.plot(km[[0]], [val[0]], "s", ms=6, mfc="white", mec=F.TEXT, clip_on=False, label=T("観測(境界に与えた)", "observed (given at the boundary)") if label else None, zorder=5)
    ax.plot(km[CMP], val[CMP], "o", ms=6, color=F.TEXT, mec="white", mew=0.8, label=T("観測", "observed") if label else None, zorder=5)
    ax.plot(km[OLD], val[OLD], "x", ms=6, color=F.TEXT2, label=T("観測(古いか短期の定数)", "observed (old or short record)") if label else None, zorder=5)


def fig_setup(g, km):
    fig, ax = plt.subplots(1, 2, figsize=(11.0, 6.4), gridspec_kw={"width_ratios": [1.15, 1]})
    x1, y1 = g.x0 + g.nx * g.dx, g.y0 - g.ny * g.dx
    z = np.where(g.wet, g.z, np.nan)
    cm = plt.matplotlib.colors.LinearSegmentedColormap.from_list("bed", ["#0b2f63", "#257de0", "#9cc7f5", "#e4f0fc"])
    im = ax[0].imshow(z, extent=[g.x0 / 1e3, x1 / 1e3, y1 / 1e3, g.y0 / 1e3], cmap=cm, vmin=-14, vmax=0, interpolation="nearest")
    ax[0].imshow(np.where(g.wet & (g.z >= 0.0), 1.0, np.nan), extent=im.get_extent(), cmap=plt.matplotlib.colors.ListedColormap(["#c9b98f"]), interpolation="nearest")
    ax[0].set_facecolor("#f4f2ec")
    halo = [path_effects.withStroke(linewidth=2.2, foreground="#f4f2ec")]      # 濃い色の川の上でも読めるように、文字に淡い縁を付ける
    side = {"Ship John Shoal": (-64, 7), "Reedy Point": (8, -4), "Delaware City": (8, 2), "Marcus Hook": (-58, 7), "Philadelphia": (9, -8), "Bridesburg": (7, -9),
            "Tacony-Palmyra": (8, -7), "Burlington": (6, -11), "Newbold": (-50, 6), "Trenton": (-46, -3), "Paulsboro": (3, -12), "Pier 11": (-40, 5), "Fieldsboro": (8, -9)}
    for (i, j, _), s in zip(mi.probes(g), ST):
        x, y = (g.x0 + (i + 0.5) * g.dx) / 1e3, (g.y0 - (j + 0.5) * g.dx) / 1e3
        old = s["role"] == "old"
        ax[0].plot(x, y, "x" if old else "o", ms=6, color="#d1495b" if not old else F.TEXT2, mec="white" if not old else None, mew=0.8 if not old else 1.4)
        ax[0].annotate(SHORTNAME[s["station"]], (x, y), xytext=side[SHORTNAME[s["station"]]], textcoords="offset points", fontsize=7.5, color=F.TEXT, path_effects=halo)
    for p, name, off in ((mi.TRENTON, T("デラウェア川の流量", "Delaware River inflow"), (-118, -3)), (mi.SCHUYLKILL, T("スクールキル川の流量", "Schuylkill inflow"), (-74, 17))):
        i, j, _ = g.nearest(*p, 1.0)
        x, y = (g.x0 + (i + 0.5) * g.dx) / 1e3, (g.y0 - (j + 0.5) * g.dx) / 1e3
        ax[0].plot(x, y, "v", ms=7, color=F.FLOW, mec="white")
        ax[0].annotate(name, (x, y), xytext=off, textcoords="offset points", fontsize=7.5, color=F.TEXT, path_effects=halo)
    ax[0].annotate(T("下流の境界(潮位を与える)", "downstream boundary (tide given)"), (470.5, y1 / 1e3 + 0.5), xytext=(30, 26), textcoords="offset points", fontsize=7.5,
                   color=F.TEXT, path_effects=halo, arrowprops=dict(arrowstyle="-", color=F.TEXT2, lw=0.8))
    ax[0].annotate(T("運河(西の端は閉じる)", "canal (closed at its west end)"), (447.2, 4378.6), xytext=(6, -34), textcoords="offset points", fontsize=7.5, color=F.TEXT,
                   path_effects=halo, arrowprops=dict(arrowstyle="-", color=F.TEXT2, lw=0.8))
    ax[0].set_xlabel(T("UTM 18N の東西 (km)", "UTM 18N easting (km)"))
    ax[0].set_ylabel(T("南北 (km)", "northing (km)"))
    ax[0].set_title(T("(a) 計算する範囲(格子 200 m)。茶色は標高 0〜2 m の干潟・湿地", "(a) The computed area (200 m grid). Brown: flats and marshes at 0 to 2 m"), fontsize=9, loc="left")
    fig.colorbar(im, ax=ax[0], shrink=0.6, label=T("河床の標高 (m。NAVD88)", "bed elevation (m, NAVD88)"))
    # (b)(c) 道のり 4 km ごとの幅と深さ
    d, ok = channel_profile(g)
    b = np.arange(0.0, km.max() + 4.0, 4.0)
    mid, wid, dep, low = [], [], [], []
    for a in b[:-1]:
        s = ok & (d >= a) & (d < a + 4.0)
        if s.any():
            mid.append(a + 2.0)
            wid.append(s.sum() * g.dx ** 2 / 4000.0 / 1000.0)
            dep.append(-g.z[s].mean())
            low.append(-g.z[s].min())
    ax[1].remove()
    gs = fig.add_gridspec(2, 2, width_ratios=[1.15, 1], hspace=0.32, wspace=0.28)
    p, q = fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, 1])
    p.semilogy(mid, wid, color=F.SERIES[0], lw=2)
    axes(p, T("水面の幅 (km)", "width (km)"), T("(b) 標高 0 m より低い所の幅(4 km ごとの平均)", "(b) Width below elevation 0 m (4 km means)"), km)
    q.plot(mid, dep, color=F.SERIES[0], lw=2, label=T("平均", "mean"))
    q.plot(mid, low, color=F.TEXT2, lw=1.5, ls="--", label=T("最も深いセル", "deepest cell"))
    q.invert_yaxis()
    axes(q, T("深さ (m。標高 0 m から)", "depth (m below 0 m)"), T("(c) 深さ", "(c) Depth"), km)
    q.legend(fontsize=8, frameon=False)
    q.set_xlabel(T("下流の境界からの距離 (km)", "distance from the downstream boundary (km)"))
    save(fig, "setup.webp")


def channel_profile(g):
    """各セルに、最も近い川筋(境界から上流端までの最短の道)の点の距離を割り当てる。(距離 km, 標高 0 m より低い川のセル)"""
    ok = g.wet & (g.z < -3.0)
    pr = mi.probes(g)
    i, j, _ = pr[0]
    d = np.full(ok.shape, np.inf)
    d[j, i] = 0.0
    back, heap = {}, [(0.0, j, i)]
    while heap:
        c, j, i = heapq.heappop(heap)
        if c > d[j, i]:
            continue
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                u, v = j + a, i + b
                if (a or b) and 0 <= u < g.ny and 0 <= v < g.nx and ok[u, v] and c + np.hypot(a, b) < d[u, v]:
                    d[u, v] = c + np.hypot(a, b)
                    back[u, v] = (j, i)
                    heapq.heappush(heap, (d[u, v], u, v))
    jj, ii = np.nonzero(np.isfinite(d))
    m = np.argmin(np.hypot(jj - pr[-1][1], ii - pr[-1][0]))
    path = [(jj[m], ii[m])]
    while path[-1] in back:
        path.append(back[path[-1]])
    p = np.array(path)
    low = np.array(np.nonzero(g.wet & (g.z < 0.0))).T
    r = np.hypot(low[:, None, 0] - p[None, :, 0], low[:, None, 1] - p[None, :, 1])
    n = r.argmin(axis=1)
    out, keep = np.full(ok.shape, np.nan), np.zeros(ok.shape, bool)
    out[low[:, 0], low[:, 1]] = np.array([d[a, b] for a, b in path])[n] * g.dx / 1000.0
    near = r.min(axis=1) * g.dx < 9000.0
    keep[low[near, 0], low[near, 1]] = True
    return out, keep


def levels(res):
    print("\nMean level: rise from Reedy Point (m)")
    known = [k for k in range(len(ST)) if np.isfinite(MSL[k])]
    print("%-16s" % "" + "".join("%16s" % SHORTNAME[ST[k]["station"]] for k in known))
    print("%-16s" % "observed" + "".join("%16.3f" % (MSL[k] - MSL[REEDY]) for k in known))
    for case, r in res.items():
        print("%-16s" % case + "".join("%16.3f" % rise(r)[k] for k in known))


def summary(res):
    """ケースごとの 1 行: 比べる 9 か所の、振幅の比の平均(最小〜最大)と遅れの差の平均、平均の水位の上がり方"""
    print("\nSummary: amplitude ratio, mean (min-max) of the %d stations; mean lag difference (min); rise of the mean level from Reedy Point to Trenton (m; observed %.2f)"
          % (len(CMP), MSL[CMP[-1]] - MSL[REEDY]))
    for case, r in res.items():
        row = ""
        for c in ("M2", "M4", "M6"):
            v = [r[k][1][c][0] / ST[k]["tide"][c][0] for k in CMP]
            row += "%s %.2f (%.2f-%.2f) %+4.0f min   " % (c, np.mean(v), min(v), max(v), np.mean([lag(r[k][1][c], ST[k]["tide"][c], c) for k in CMP]))
        print("%-16s%s rise %.2f" % (case, row, rise(r)[CMP[-1]]))


def errors(res):
    """振幅と遅れを合わせた誤差 (cm)。比べる 9 か所の二乗平均の平方根"""
    print("\nError of amplitude and lag together (cm): rms over the %d stations" % len(CMP))
    print("%-16s" % "" + "".join("%7s" % c for c in mi.SPEED))
    for case, r in res.items():
        e = {c: 100.0 * np.sqrt(np.mean([verr(r[k][1][c], ST[k]["tide"][c]) ** 2 for k in CMP])) for c in mi.SPEED if c in r[0][1]}
        print("%-16s" % case + "".join("%7.1f" % e[c] if c in e else "%7s" % "-" for c in mi.SPEED))


def rising(res):
    """潮の満ちる時間 (h) と、観測との差のうち M4・M6 による分。M2 に対する大きさと位相を観測のものに置き換えたときの変化で、
    置き換える順番(M4 が先か、M6 が先か)の 2 通りの平均"""
    n = {"M2": 1, "M4": 2, "M6": 3}
    x = np.linspace(0.0, 2.0 * np.pi, 20000, endpoint=False)                    # M2 の位相

    def up(h):
        e = sum(h[c][0] * np.cos(m * x - np.radians(h[c][1] - m * h["M2"][1])) for c, m in n.items())
        return (np.argmax(e) - np.argmin(e)) % len(x) / len(x) * 360.0 / mi.SPEED["M2"]

    def swap(h, o, c):
        return {**h, c: (h["M2"][0] * o[c][0] / o["M2"][0], n[c] * (h["M2"][1] - o["M2"][1]) + o[c][1])}
    cases = [c for c in ("base", "hcap") if c in res]
    print("\nTime of rise, low to high water of M2 + M4 + M6 (h); in brackets the parts of the difference due to M4 and M6")
    print("%-16s%9s" % ("station", "observed") + "".join("%22s" % c for c in cases))
    for k in CMP:
        o, row = ST[k]["tide"], ""
        for c in cases:
            h = res[c][k][1]
            a, m4, m6, z = up(h), up(swap(h, o, "M4")), up(swap(h, o, "M6")), up(o)
            row += "%10.2f (%+.2f %+.2f)" % (a, 0.5 * (a - m4 + m6 - z), 0.5 * (a - m6 + m4 - z))
        print("%-16s%9.2f" % (SHORTNAME[ST[k]["station"]], up(o)) + row)


def lines(ax, res, km, val, label):
    """粗度 0.020〜0.030 の幅(帯)と、既定・エッジ水深をそろえる設定の線。val = 観測所ごとの分潮から描く値を取り出す関数"""
    get = {c: np.array([val(h) for _, h in res[c]]) for c in ("base", "n020", "n030", "hcap") if c in res}
    if "n020" in get and "n030" in get:
        ax.fill_between(km, get["n020"], get["n030"], color=F.SERIES[0], alpha=0.18, lw=0, zorder=2,
                        label=T("既定の設定で粗度 0.020〜0.030", "default setting, roughness 0.020 to 0.030") if label else None)
    for case, col, name in (("base", F.SERIES[0], T("既定の設定、粗度 0.025", "default setting, roughness 0.025")),
                            ("hcap", F.SERIES[1], T("エッジ水深をそろえる設定、粗度 0.025", "edge depths matched, roughness 0.025"))):
        if case in get:
            ax.plot(km, get[case], "-", lw=2, color=col, label=name if label else None, zorder=3)


def hours(c, h, back=20.0):
    """境界の観測所からの遅れ (時間)。back = 境界より早い側に許す角度"""
    return ((h[c][1] - ST[0]["tide"][c][1] + back) % 360.0 - back) / mi.SPEED[c]


def fig_along(res, km):
    fig, ax = plt.subplots(2, 2, figsize=(11.0, 7.0))
    ax = ax.ravel()
    for p, (c, late) in enumerate((("M2", False), ("M2", True), ("M4", False), ("M6", False))):
        def val(h, c=c, late=late):
            return hours(c, h) if late else h[c][0]
        observed(ax[p], km, np.array([val(s["tide"]) for s in ST]), p == 0)
        lines(ax[p], res, km, val, p == 0)
        axes(ax[p], T("遅れ (時間)", "lag (h)") if late else T("振幅 (m)", "amplitude (m)"),
             T("(%s) %s の%s", "(%s) %s %s") % ("abcd"[p], c, T("境界からの遅れ", "lag behind the boundary") if late else T("振幅", "amplitude")), km)
        ax[p].set_ylim(0, None)
    for p in (2, 3):
        ax[p].set_xlabel(T("下流の境界からの距離 (km)", "distance from the downstream boundary (km)"))
    fig.legend(*ax[0].get_legend_handles_labels(), loc="lower center", ncol=3, fontsize=8.5, frameon=False)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    save(fig, "along.svg")


def fig_others(res, km):
    fig, ax = plt.subplots(2, 4, figsize=(12.0, 5.8))
    for p, c in enumerate(("S2", "N2", "K1", "O1")):
        for w in (0, 1):
            def val(h, c=c, w=w):
                return hours(c, h) if w else h[c][0]
            observed(ax[w, p], km, np.array([val(s["tide"]) for s in ST]), p == 0 and w == 0)
            lines(ax[w, p], res, km, val, p == 0 and w == 0)
            axes(ax[w, p], (T("遅れ (時間)", "lag (h)") if w else T("振幅 (m)", "amplitude (m)")) if p == 0 else "", c + (T(" の遅れ", " lag") if w else T(" の振幅", " amplitude")), km)
            ax[w, p].set_ylim(0, (7.5 if w else (0.2 if p < 2 else 0.15)))
        ax[1, p].set_xlabel(T("距離 (km)", "distance (km)"))
    fig.legend(*ax[0, 0].get_legend_handles_labels(), loc="lower center", ncol=3, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    save(fig, "others.svg")


def rise(r):
    """平均の水位の、Reedy Point からの上がり方 (m)。境界の平均の水位(0 m と仮定)によらない"""
    return np.array([v[0] for v in r]) - r[REEDY][0]


def fig_level(res, km):
    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    k = np.isfinite(MSL)
    ax.plot(km[k], (MSL - MSL[REEDY])[k], "o", ms=6, color=F.TEXT, mec="white", label=T("観測所の平均海面(1983〜2001 年)", "mean sea level at the stations (1983-2001)"), zorder=5)
    up = {c: [(m - r[REEDY][0], h) for m, h in r] for c, r in res.items()}
    for case, col, name in (("base", F.SERIES[0], T("既定の設定、粗度 0.025", "default setting, roughness 0.025")),
                            ("hcap", F.SERIES[1], T("エッジ水深をそろえる設定、粗度 0.025", "edge depths matched, roughness 0.025"))):
        if case in up:
            ax.plot(km, [m for m, _ in up[case]], lw=2, color=col, label=name)
    if "n020" in up and "n030" in up:
        ax.fill_between(km, [m for m, _ in up["n020"]], [m for m, _ in up["n030"]], color=F.SERIES[0], alpha=0.18, lw=0,
                        label=T("既定の設定で粗度 0.020〜0.030", "default setting, roughness 0.020 to 0.030"))
    axes(ax, T("Reedy Point からの上がり方 (m)", "rise from Reedy Point (m)"), "", km)
    ax.set_xlabel(T("下流の境界からの距離 (km)", "distance from the downstream boundary (km)"))
    ax.legend(fontsize=8, frameon=False)
    save(fig, "level.svg")


def fig_shape(res, km):
    t = np.linspace(0.0, 12.4206, 300)
    fig, ax = plt.subplots(1, 3, figsize=(11.5, 3.6), sharey=True)
    for p, sid in enumerate(("8551910", "8545240", "8539993")):
        k = [s["station"] for s in ST].index(sid)
        t0 = ST[k]["tide"]["M2"][1] / mi.SPEED["M2"] - 6.2103        # 観測の M2 の満潮を中央に置く

        def wave(h):
            return sum(h[c][0] * np.cos(np.radians(mi.SPEED[c] * (t + t0) - h[c][1])) for c in ("M2", "M4", "M6"))
        ax[p].plot(t, wave(ST[k]["tide"]), color=F.TEXT, lw=2, ls="--", label=T("観測の調和定数から", "from the observed constants"))
        for case, col, name in (("base", F.SERIES[0], T("既定の設定", "default setting")), ("hcap", F.SERIES[1], T("エッジ水深をそろえる設定", "edge depths matched"))):
            if case in res:
                ax[p].plot(t, wave(res[case][k][1]), color=col, lw=2, label=name)
        axes(ax[p], T("平均からの水位 (m)", "level above the mean (m)") if p == 0 else "", "(%s) %s" % ("abc"[p], SHORTNAME[sid]), km)
        ax[p].set_xlim(0, 12.42)
        ax[p].set_xlabel(T("時間 (h)", "time (h)"))
    fig.legend(*ax[0].get_legend_handles_labels(), loc="lower center", ncol=3, fontsize=8.5, frameon=False)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    save(fig, "shape.svg")


def one_dimensional(g):
    """1 次元の計算(model_1d.py。m2 と同じ潮位・粗度・流量)の、観測所ごとの (平均, 分潮)"""
    import model_1d as M
    sec = M.sections(g)
    return M.at_stations(g, sec, *M.run(sec, mi.BASE["n"], ("M2", "M4", "M6"), 6), harmonics, 96.0, 144.0, SHORT)


def fig_cause(res, one, km):
    """上の段: 計算方法の違い(6 日の計算の M2・M4・M6 の振幅)。下の段: 干潟と湿地の有無(32 日の計算の M4・M6 の振幅と K1 の遅れ)"""
    def amp(c):
        return lambda h: h[c][0]
    rows = (((res["m2"], F.SERIES[0], "-", T("ENCflow(既定)", "ENCflow (default)")),
             (res["m2_hcap"], F.SERIES[1], "-", T("ENCflow(エッジ水深をそろえる)", "ENCflow (edge depths matched)")), (one, F.SERIES[2], "--", T("1 次元の計算", "1D model"))),
            ((res["hcap"], F.SERIES[1], "-", T("干潟と湿地を含める(エッジ水深をそろえる)", "with flats and marshes (edge depths matched)")),
             (res["hcap_noflat"], F.SERIES[4], "-", T("干潟と湿地を外す(同じ設定)", "without flats and marshes (same setting)"))))
    what = ((("M2", amp("M2"), 1.25), ("M4", amp("M4"), 0.26), ("M6", amp("M6"), 0.16)), (("M4", amp("M4"), 0.26), ("M6", amp("M6"), 0.16), ("K1", lambda h: hours("K1", h), 7.5)))
    fig, ax = plt.subplots(2, 3, figsize=(11.5, 7.4))
    for w, row in enumerate(rows):
        for p, (c, val, top) in enumerate(what[w]):
            observed(ax[w, p], km, np.array([val(s["tide"]) for s in ST]), w == p == 0)
            line = [ax[w, p].plot(km, [val(h) for _, h in r], ls, lw=2, color=col, zorder=3)[0] for r, col, ls, _ in row]
            late = c == "K1"
            axes(ax[w, p], T("遅れ (時間)", "lag (h)") if late else T("振幅 (m)", "amplitude (m)"), T("(%s) %s の%s", "(%s) %s %s")
                 % ("abcdef"[3 * w + p], c, T("境界からの遅れ", "lag behind the boundary") if late else T("振幅", "amplitude")), km)
            ax[w, p].set_ylim(0, top)
            if w:
                ax[w, p].set_xlabel(T("下流の境界からの距離 (km)", "distance from the downstream boundary (km)"))
        fig.legend(line, [r[3] for r in row], loc="center", ncol=3, fontsize=8.5, frameon=False, bbox_to_anchor=(0.5, (0.525, 0.045)[w]))
    fig.legend(*ax[0, 0].get_legend_handles_labels(), loc="center", ncol=3, fontsize=8.5, frameon=False, bbox_to_anchor=(0.5, 0.015))
    fig.tight_layout(rect=(0, 0.06, 1, 1), h_pad=4.0)
    save(fig, "cause.svg")


def fig_balance(g, km):
    """観測の潮から求めた (a) 1957-08-21 に記念橋を通った流量と、USGS の実測、(b) 区間ごとの粗度。干潟と湿地にためる水の有無で 2 通り"""
    import model_1d as M
    fig, ax = plt.subplots(1, 2, figsize=(11.0, 3.9))
    what = ((M.sections(g), F.SERIES[1], T("干潟と湿地に水がたまる", "water stored on flats and marshes")), (M.sections(g, marsh=0.0), F.SERIES[4], T("ためない", "none stored there")))
    ax[0].axhline(0.0, color=F.TEXT2, lw=0.8)
    ax[1].axhline(mi.BASE["n"], color=F.TEXT2, lw=1.2, ls="--", label=T("この例題の値(0.025)", "value used in this example (0.025)"))
    ax[1].fill_between([23, 55], 0.0188, 0.0217, color=F.TEXT2, alpha=0.22, lw=0, label=T("泥の底の文献値", "literature values for a mud bed"))
    for sec, col, name in what:
        t, q = M.at_bridge(sec)
        k = (t > 5.5) & (t < 23.0)
        ax[0].plot(t[k], q[k] / 1000.0, lw=2, color=col, label=name)
        fit = M.roughness(sec)
        ax[1].plot([x for a, b, _ in fit for x in (a, b)], [n for _, _, n in fit for _ in "ab"], lw=2, color=col)
    t, q = M.measured()
    ax[0].plot(t, q / 1000.0, "o", ms=6, color=F.TEXT, mec="white", mew=0.8, label=T("USGS の実測", "measured by the USGS"), zorder=5)
    axes(ax[0], T("流量 (1000 m³/s。正は上流向き)", "flow (1000 m³/s, positive = upstream)"), T("(a) 記念橋(51 km)を通る流量、1957 年 8 月 21 日", "(a) Flow through the Memorial Bridge (51 km), 21 August 1957"), km)
    ax[0].set_xlim(5.5, 23.0)
    ax[0].set_xlabel(T("東部標準時 (時)", "Eastern Standard Time (h)"))
    axes(ax[1], T("粗度", "roughness"), T("(b) 観測の M2 の潮に合う粗度", "(b) Roughness that fits the observed M2 tide"), km)
    ax[1].set_ylim(0.0, 0.045)
    ax[1].set_xlabel(T("下流の境界からの距離 (km)", "distance from the downstream boundary (km)"))
    h = [a.get_legend_handles_labels() for a in ax]
    fig.legend(h[0][0] + h[1][0], h[0][1] + h[1][1], loc="lower center", ncol=5, fontsize=8.5, frameon=False, columnspacing=1.4)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    save(fig, "balance.svg")


def fig_sens(res, one, km):
    """全ケースの、計算 ÷ 観測(比べる 9 か所の平均と、最小〜最大)"""
    rows = [(n, res[c]) for c, n in FULL if c in res] + [None] + [(n, res[c]) for c, n in SENS if c in res] + [(T("1 次元の計算", "1D model"), one)]
    y = np.arange(len(rows))[::-1]
    fig, ax = plt.subplots(1, 3, figsize=(11.5, 0.3 * len(rows) + 1.3), sharey=True)
    for p, c in enumerate(("M2", "M4", "M6")):
        ax[p].axvline(1.0, color=F.TEXT, lw=1.2, ls="--")
        for v, row in zip(y, rows):
            if row:
                q = [row[1][k][1][c][0] / ST[k]["tide"][c][0] for k in CMP]
                col = F.SERIES[2] if row[1] is one else F.SERIES[0]
                ax[p].plot([min(q), max(q)], [v, v], "-", lw=2, color=col, alpha=0.45, solid_capstyle="round")
                ax[p].plot(np.mean(q), v, "o", ms=7, color=col, mec="white", mew=0.8, zorder=4)
        ax[p].set_yticks([v for v, r in zip(y, rows) if r], [r[0] for r in rows if r], fontsize=8)
        ax[p].grid(color=F.GRID, lw=0.6, axis="x")
        ax[p].set_axisbelow(True)
        ax[p].tick_params(axis="y", length=0)
        ax[p].set_title("(%s) %s" % ("abc"[p], c), fontsize=9, loc="left")
        ax[p].set_xlabel(T("振幅の比(計算 ÷ 観測)", "amplitude ratio (computed / observed)"))
        ax[p].set_xlim(0, None)
        ax[p].set_ylim(-0.7, len(rows) - 0.3)
        for s in ("top", "right"):
            ax[p].spines[s].set_visible(False)
    gap = y[rows.index(None)]
    ax[0].text(0.02, len(rows) - 0.45, T("7 分潮、32 日", "7 constituents, 32 days"), fontsize=8, color=F.TEXT2, transform=ax[0].get_yaxis_transform(), va="center")
    ax[0].text(0.02, gap, T("M2・M4・M6 だけ、6 日", "M2, M4 and M6 only, 6 days"), fontsize=8, color=F.TEXT2, transform=ax[0].get_yaxis_transform(), va="center")
    fig.tight_layout()
    save(fig, "sens.svg")


def main():
    g = mi.Grid(mi.BASE)
    km = distance(g)
    fig_setup(g, km)
    fig_balance(g, km)
    res = {c: analyse(c) for c in mi.CASES if finished(c)}
    if "base" not in res:
        sys.exit("result_base is missing (make run)")
    tables(res, km)
    levels(res)
    errors(res)
    rising(res)
    summary(res)
    fig_along(res, km)
    fig_others(res, km)
    fig_level(res, km)
    fig_shape(res, km)
    if all(c in res for c in ("m2", "m2_hcap", "hcap", "hcap_noflat")):
        one = one_dimensional(g)
        tables({"1D model": one}, km)
        summary({"1D model": one})
        fig_cause(res, one, km)
        fig_sens(res, one, km)


if __name__ == "__main__":
    main()
