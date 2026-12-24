#!/usr/bin/env python3
"""tsunami_dune: 計算と計測の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。英語版の README の表はこれを写したもの、
                                 日本語の README の表はその訳)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg          水路の縦断(陸の勾配 3 通り)、砂丘のまわり、沖の境界に与える水位
  hydro.svg          固定床の水路の水位(陸では水深)と流速(計測と _fix。C2・C8・C13)
  evolution.webp     C8 の水面・河床と、浮遊砂の濃度の移り変わり
  bedchange.svg      砂丘のまわり(x 30〜50 m)の地形の変化(計測、既定、_beta、_vr)
  deposits.svg       砂のない陸(x > 50 m)に積もった砂の質量(採取試料、既定、_beta、_vr)
  amounts.svg        砂丘の侵食・50 m より奥へ運ばれた砂・端からあふれた砂・陸の堆積の重心
  concentration.svg  x = 44 m の浮遊砂の濃度(計測は床から 5 cm、計算は水深平均)
  sensitivity.svg    感度: 一定の沈降の係数 3、砂粒の粗度、格子 5 cm(C7・C8・C13)

指標の定義(数表と README):
  地形の変化   計算の終わり(100 秒)の地盤高 − 初めの地盤高に、まだ浮いている砂 Hs / (1 − λ) をその場に沈めて足す。
               計測は 0.05 m ごとの平均。体積はかさの体積(空隙を含む)で、幅 1 m あたり
  砂丘の侵食   x 40.35〜41.25 m の地形の変化の合計(符号を変える)
  陸の堆積     x > 50 m(砂のない固定床)に積もった砂の質量(幅 1 m あたり)。計算は (1 − λ) ρs × 厚さ、計測は採取試料
               (0.25 m ごと)× 0.25 m
  あふれた砂   水路の端を越えて出た砂の質量。計算は水路の中の砂の減り。計測は論文の値(C8・C12・C13 は 2018 年の図 5 の
               説明、C3 は 2017 年の補足資料の図 B.21 から読んだ値。ほかの実験はない)
  奥への輸送   陸の堆積 + あふれた砂
  背後の洗掘   砂丘の背後(x 41.25〜50 m)で、初めの地盤高 − 計算中(1 秒ごと)の最も低い地盤高の合計の質量。計測は 2018 年の
               論文の 3.2.1 節の値(とがった波の 3 実験)。のちに埋め戻された分を含む
  重心         陸の堆積の質量で重みをつけた x の平均
  区間の比     陸を 5 m ごとに分け、計測の平均が 0.1 kg/m² 以上の区間で、計算 / 計測 の比(幾何平均と、常用対数の
               二乗平均平方根)
  水位と流速   固定床の水路の計測点で、20〜100 秒の二乗平均平方根の差。到達は水位(水深)が初めて 1 cm を超える時刻
終わった計算(result_<ケース>/H9999.bil がある)だけを扱う。
依存: numpy, matplotlib(図の保存は test/Scripts/figsave.py)
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_init as mi  # noqa: E402


def find_figsave():
    """test/Scripts/figsave.py を親のディレクトリからたどって読み込む。見つからなければ(スクリプトをリポジトリの外に
    写したとき)None"""
    d = HERE
    while True:
        cand = os.path.join(d, "test", "Scripts")
        if os.path.isfile(os.path.join(cand, "figsave.py")):
            sys.path.insert(0, cand)
            import figsave
            return figsave
        up = os.path.dirname(d)
        if up == d:
            return None
        d = up


FIGSAVE = find_figsave()
EN = len(sys.argv) > 1 and sys.argv[1] == "en"
FIGS = os.path.join(HERE, "en", "figs") if EN else os.path.join(HERE, "figs")
plt.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 8.5
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False
plt.rcParams["path.simplify_threshold"] = 0.4     # 図の点を減らす(SVG の大きさ)


def L(ja, en):
    return en if EN else ja


# 色: 計測 = 黒、既定 = 青、沈降の係数を濃度の分布から = 橙、van Rijn の巻き上げ関数 = 緑、感度 = 黄土・紫・紅
C_MEAS, C_WATER, C_SAND, C_BED = "#191919", "#9cc4f0", "#e6cf9c", "#7a6a4f"
COL = {"": "#257de0", "_beta": "#e0591a", "_vr": "#00906f", "_b3": "#a07400", "_rn": "#8a4fd0", "_dx5": "#d0416f", "_fix": "#257de0"}
NAME = {"": L("既定(沈降の係数 1)", "default (settling coefficient 1)"),
        "_beta": L("沈降の係数を濃度分布から(f_suspbeta)", "settling coefficient from the profile (f_suspbeta)"),
        "_vr": L("さらに van Rijn の巻き上げ関数(f_esform = 3)", "the same with the van Rijn pickup function (f_esform = 3)"),
        "_b3": L("沈降の係数 3", "settling coefficient 3"), "_rn": L("砂粒の粗度(sed_rn)", "grain roughness (sed_rn)"),
        "_dx5": L("格子 5 cm", "5 cm grid"), "_fix": L("計算(固定床)", "computed (fixed bed)")}
MEAS = L("計測", "measured")
MAIN = ("", "_beta", "_vr")    # 9 つの実験すべてで比べる設定
CASES = list(mi.EXPS)
GRID9 = [["C1", "C6", "C11"], ["C2", "C7", "C12"], ["C3", "C8", "C13"]]    # 行 = 波と砂丘、列 = 陸の勾配
SENS5 = ["C2", "C3", "C7", "C8", "C13"]
OVERFLOW = {"C3": 24.4, "C8": 1.0, "C12": 9.4, "C13": 48.0}    # 水路の端からあふれた砂 (kg/m。計測)
RHOS, LAM = 2840.0, 0.4        # 砂の密度 (kg/m³。論文)、空隙率(param.txt の fluv_porosity)
WS, RN = 0.0275, 0.012         # 沈降速度 (m/s) と粗度(param.txt と同じ)
T_END = 100
DUNE_X = (40.35, 41.25)
SCOUR = {"C3": 250.0, "C8": 280.0, "C13": 350.0}               # 砂丘の背後の侵食 (kg/m。計測)
X_LAND = 50.05                 # ここから先は砂のない固定床


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:
        fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 読み込み
def result_dir(case):
    return os.path.join(HERE, f"result_{case}")


def finished(case):
    return os.path.isfile(os.path.join(result_dir(case), "H9999.bil"))


def bil(case, name, t):
    return np.fromfile(os.path.join(result_dir(case), f"{name}{t:04d}.bil"), dtype="<f4").astype(float)


def bed(case):
    """(x, 地形の変化 m(浮いている砂を沈めて足す), Δx, 水路のセル数)"""
    exp, dx, _ = mi.parse_case(case)
    x, _, _, n = mi.section(exp, dx)
    return x, bil(case, "Z", T_END) - bil(case, "Z", 0) + bil(case, "Hs", T_END) / (1 - LAM), dx, n


def probe(case, k):
    """k 番目(1 から)のプローブの (時刻 s, 水位か水深 m, 流速 m/s)"""
    p = np.loadtxt(os.path.join(result_dir(case), "probes", f"probe{k:04d}.csv"), delimiter=",", comments="#")
    x = mi.GAUGES[k - 1]
    h = p[:, 3]
    return p[:, 1] * 60, h if x >= mi.X_SHORE else p[:, 2] + h, np.where(h > 0.003, p[:, 4], 0.0)


def gauges(exp):
    return mi.read_csv(os.path.join(mi.DATA, f"gauges_{exp}.csv.gz"))


def bed_meas(exp):
    d = mi.read_csv(os.path.join(mi.DATA, f"bed_{exp}.csv.gz"))
    return d["x_m"], d["dz_mm"] / 1000


_DEP = mi.read_csv(os.path.join(mi.DATA, "deposits.csv"))


def deposit_meas(exp):
    """採取試料の (x, 質量 kg/m²)"""
    ok = ~np.isnan(_DEP[exp])
    return _DEP["x_m"][ok], _DEP[exp][ok] * 10


def conc_meas(exp):
    """x = 44 m の濃度(体積 %)。質量の濃度 (g/L) / 砂の密度"""
    d = mi.read_csv(os.path.join(mi.DATA, "conc_x44.csv"))
    return d["t_s"], d[exp] * 10 / RHOS * 100


def conc(case, t):
    hs, h = bil(case, "Hs", t), bil(case, "H", t)
    return np.where(h > 0.005, hs / np.maximum(h + hs, 1e-9), np.nan) * 100


# ---------------------------------------------------------------- 指標
def metrics(case):
    exp = mi.parse_case(case)[0]
    x, d, dx, n = bed(case)
    flume = np.arange(len(x)) < n
    m = d * RHOS * (1 - LAM)
    w = (x > X_LAND) & flume
    out = {"dune": -d[(x > DUNE_X[0]) & (x < DUNE_X[1])].sum() * dx * 1e3, "land": m[w].sum() * dx,
           "over": -m[flume].sum() * dx, "xc": (x[w] * m[w].clip(0)).sum() / m[w].clip(0).sum()}
    out["far"] = out["land"] + out["over"]
    xm, a = deposit_meas(exp)
    lr = []
    for lo in np.arange(50.0, mi.EXPS[exp][1], 5.0):
        p, q = a[(xm >= lo) & (xm < lo + 5)], m[w & (x >= lo) & (x < lo + 5)]
        if len(p) and p.mean() > 0.1:
            lr.append(np.log10(max(q.mean(), 0.01) / p.mean()))
    out["bins"] = np.array(lr)
    return out


def metrics_meas(exp):
    x, d = bed_meas(exp)
    xm, a = deposit_meas(exp)
    out = {"dune": -d[(x > DUNE_X[0]) & (x < DUNE_X[1])].sum() * 0.05 * 1e3, "land": a.sum() * 0.25,
           "over": OVERFLOW.get(exp, 0.0), "xc": (xm * a).sum() / a.sum()}
    out["far"] = out["land"] + out["over"]
    return out


def tables():
    tags = [t for t in ("", "_beta", "_vr", "_vrh", "_b3", "_rn", "_dx5") if any(finished(c + t) for c in CASES)]
    print("# sand: dune erosion (L/m, bulk volume), sand carried beyond x = 50 m = land deposit + overflow (kg/m), "
          "overflow (kg/m), centroid of the land deposit (m)")
    print("case      dune  meas  calc | beyond 50 m  meas   calc  ratio | overflow  meas  calc | centroid  meas  calc | "
          "x 41-50 m bed change (L/m) meas calc")
    summ = {}
    for t in tags:
        rows = []
        for c in CASES:
            if not finished(c + t):
                continue
            a, q = metrics_meas(c), metrics(c + t)
            x, d, dx, _ = bed(c + t)
            xm, dm = bed_meas(c)
            near = dm[(xm > DUNE_X[1]) & (xm < 50)].sum() * 50, d[(x > DUNE_X[1]) & (x < 50)].sum() * dx * 1e3
            ov = f"{OVERFLOW[c]:5.1f}" if c in OVERFLOW else "    -"
            du = f"{a['dune']:5.1f} {q['dune']:5.1f}" if mi.EXPS[c][2] else "    -     -"
            print(f"{c + t:9s}      {du} |             {a['far']:5.1f}  {q['far']:5.1f}  {q['far'] / a['far']:5.2f} |          "
                  f"{ov} {q['over']:5.1f} |          {a['xc']:5.1f} {q['xc']:5.1f} | {near[0]:6.1f} {near[1]:6.1f}")
            rows.append((c, a, q))
        k = np.concatenate([q["bins"] for _, _, q in rows])
        dune = [q["dune"] / a["dune"] for c, a, q in rows if mi.EXPS[c][2]]
        summ[t] = (len(rows), min(dune), max(dune), min(q["far"] / a["far"] for _, a, q in rows),
                   max(q["far"] / a["far"] for _, a, q in rows), np.mean([abs(q["xc"] - a["xc"]) for _, a, q in rows]),
                   10 ** k.mean(), np.sqrt((k ** 2).mean()))
        print()
    print("# summary: ratios computed / measured")
    print("setting   cases  dune erosion  beyond 50 m   |centroid error| (m)  5-m bins: geometric mean ratio, rms log10")
    for t, s in summ.items():
        print(f"{t or 'default':9s} {s[0]:3d}    {s[1]:4.2f}-{s[2]:4.2f}     {s[3]:4.2f}-{s[4]:4.2f}         {s[5]:4.1f}                "
              f"  {s[6]:4.2f}              {s[7]:4.2f}")
    # 5 ケースだけの同じ表(感度の比べ)
    print("\n# the same for the five experiments of the sensitivity runs (" + ", ".join(SENS5) + ")")
    for t in tags:
        q = [(c, metrics_meas(c), metrics(c + t)) for c in SENS5 if finished(c + t)]
        if len(q) < len(SENS5):
            continue
        k = np.concatenate([b["bins"] for _, _, b in q])
        print(f"{t or 'default':9s} dune {np.mean([b['dune'] / a['dune'] for _, a, b in q]):4.2f}  beyond 50 m "
              + " ".join(f"{b['far'] / a['far']:4.2f}" for _, a, b in q)
              + f"  |centroid error| {np.mean([abs(b['xc'] - a['xc']) for _, a, b in q]):4.1f} m  bins {10 ** k.mean():4.2f}, "
              f"{np.sqrt((k ** 2).mean()):4.2f}  overflow " + " ".join(f"{b['over']:5.1f}" for c, _, b in q if c in OVERFLOW))


def table_scour():
    print("\n# largest scour behind the dune (kg/m): computed (x 41.25-50 m, lowest bed of every second) | paper")
    for c in SCOUR:
        for t in ("", "_beta", "_vr", "_vrh", "_dx5"):
            if finished(c + t):
                x, _, dx, _ = bed(c + t)
                w = (x > DUNE_X[1]) & (x < 50)
                z = np.array([bil(c + t, "Z", k)[w] for k in range(T_END + 1)])
                print(f"{c + t:9s} {(z[0] - z.min(0)).sum() * dx * RHOS * (1 - LAM):6.1f} | {SCOUR[c]:5.0f}")


def table_more():
    print("\n# bed change offshore, x 20-40 m (L/m) | mean deposit at x 50-60 m (kg/m2) | concentration at x = 44 m, mean of "
          "38-46 s (volume %): measured, default, _beta, _vr")
    for c in CASES:
        if not all(finished(c + t) for t in MAIN):
            continue
        xm, dm = bed_meas(c)
        xd, a = deposit_meas(c)
        off, near, con = [dm[(xm > 20) & (xm < 40)].sum() * 50], [a[xd < 60].mean()], []
        if c in ("C2", "C3", "C8", "C13"):
            t, v = conc_meas(c)
            con = [np.nanmean(v[(t >= 38) & (t <= 46)])]
        for tag in MAIN:
            x, d, dx, _ = bed(c + tag)
            off.append(d[(x > 20) & (x < 40)].sum() * dx * 1e3)
            near.append((d[(x > X_LAND) & (x < 60)] * RHOS * (1 - LAM)).mean())
            if con:
                con.append(np.mean([conc(c + tag, k)[int(np.argmin(np.abs(x - 44.0)))] for k in range(38, 47)]))
        print(f"{c:4s}" + " ".join(f"{v:7.1f}" for v in off) + "  | " + " ".join(f"{v:6.2f}" for v in near) + "  | "
              + " ".join(f"{v:5.2f}" for v in con))
    print("# settling coefficient of the _beta runs on land (gauges x 44-80 m, every second, weighted by the suspended sand): "
          "10 %, median, 90 %")
    for c in SENS5:
        if not finished(c + "_beta"):
            continue
        x, _, _, _ = bed(c + "_beta")
        v, w = [], []
        for k, gx in enumerate([q for q in mi.GAUGES if q < mi.EXPS[c][1]], 1):
            if gx < 44:
                continue
            t, h, u = probe(c + "_beta", k)
            j = int(np.argmin(np.abs(x - gx)))
            for sec in range(30, T_END + 1):
                i = int(np.argmin(np.abs(t - sec)))
                if h[i] > 0.01:
                    a = WS / (0.2 * 0.4 * max(np.sqrt(9.8) * RN * abs(u[i]) / h[i] ** (1 / 6), 1e-6))
                    v.append(a / (1 - np.exp(-min(a, 700.0))))
                    w.append(bil(c + "_beta", "Hs", sec)[j])
        o = np.argsort(v)
        print(f"{c:4s}" + " ".join(f"{q:5.2f}" for q in np.interp([0.1, 0.5, 0.9], np.cumsum(np.array(w)[o]) / sum(w), np.array(v)[o])))


def table_hydro():
    fx = [c for c in SENS5 if finished(c + "_fix")]
    if not fx:
        return
    print("\n# fixed bed: rms difference of level or depth (cm) and velocity (m/s) at 20-100 s; maximum level/depth (m) "
          "meas|calc; arrival (s) meas|calc")
    for c in fx:
        g = gauges(c)
        t = g["t_s"]
        w = (t >= 20) & (t <= 100)
        for k, x in enumerate([v for v in mi.GAUGES if v < mi.EXPS[c][1]], 1):
            if f"eta_{x:g}" not in g:
                continue
            tc, e, u = probe(c + "_fix", k)
            e, me = np.interp(t, tc, e), g[f"eta_{x:g}"]
            hit = [t[np.argmax((v > 0.01) & (t > 15))] if ((v > 0.01) & (t > 15)).any() else np.nan for v in (me, e)]
            s = f"{c:4s} x={x:4.0f}  level {100 * np.sqrt(np.mean((e - me)[w] ** 2)):4.1f} cm  max {me[w].max():5.3f}|{e[w].max():5.3f}"
            s += f"  arrival {hit[0]:5.1f}|{hit[1]:5.1f}"
            if f"u_{x:g}" in g:
                u, mu = np.interp(t, tc, u), g[f"u_{x:g}"]
                s += f"  velocity {np.sqrt(np.mean((u - mu)[w] ** 2)):4.2f} m/s  max {mu[w].max():4.2f}|{u[w].max():4.2f}  min {mu[w].min():5.2f}|{u[w].min():5.2f}"
            print(s)


# ---------------------------------------------------------------- 図
def panel_title(ax, exp):
    slope, _, dune, wave = mi.EXPS[exp]
    w = L(wave, {"段波": "bore", "とがった波": "peaked wave"}[wave])
    ax.set_title(f"{exp}: " + L(f"{w}{'・砂丘なし' if not dune else ''}", f"{w}{', no dune' if not dune else ''}"),
                 fontsize=8.5, loc="left")


def corners(exp):
    """縦断を折れ点だけにした (x, 地盤高, 砂の底の高さ, 水路の端の番号)"""
    x, z, sd, n = mi.section(exp, 0.05)
    x, z, b = x[:n], z[:n], (z - sd)[:n]
    keep = np.r_[True, (np.abs(np.diff(z, 2)) > 1e-7) | (np.abs(np.diff(b, 2)) > 1e-7), True]
    return x[keep], z[keep], b[keep]


def fig_setup():
    fig = plt.figure(figsize=(9.2, 6.3), constrained_layout=True)
    gs = fig.add_gridspec(3, 2, height_ratios=[1.25, 1, 1.1])
    ax = fig.add_subplot(gs[0, :])
    ls = {0.02: "-", 0.01: "--", 0.0: ":"}
    for exp in ("C13", "C8", "C3"):
        x, z, _ = corners(exp)
        ax.plot(x, z, color=C_BED, lw=1.2, ls=ls[mi.EXPS[exp][0]])
        ax.annotate(L(f"陸の勾配 {mi.EXPS[exp][0]:g}({'・'.join(c for c in CASES if mi.EXPS[c][0] == mi.EXPS[exp][0])})",
                      f"land slope {mi.EXPS[exp][0]:g} ({', '.join(c for c in CASES if mi.EXPS[c][0] == mi.EXPS[exp][0])})"),
                    (x[-1], z[-1]), xytext=(4, 7 if exp == "C3" else 0), textcoords="offset points", va="center", fontsize=7.5)
    x, z, b = corners("C8")
    w = x <= 50.01
    ax.fill_between(x[w], b[w], z[w], color=C_SAND, lw=0, label=L("砂", "sand"))
    ax.fill([2, 40, 2], [-0.76, 0, 0], color=C_WATER, alpha=0.6, lw=0, label=L("静水", "still water"))
    ax.plot(mi.GAUGES, [0.86] * len(mi.GAUGES), "v", color=C_MEAS, ms=4, clip_on=False)
    ax.text(mi.GAUGES[0] - 1, 0.86, L("計測点", "gauges"), ha="right", va="center", fontsize=7.5)
    ax.annotate(L("x = 2.0 m の水位を与える", "level at x = 2.0 m prescribed"), (2, 0), xytext=(4, 0.33), fontsize=7.5,
                arrowprops=dict(arrowstyle="->", lw=0.7, color="#444"))
    ax.set_xlim(0, 112)
    ax.set_ylim(-1.15, 0.96)
    ax.set_xticks(range(0, 91, 10))
    ax.set_ylabel(L("標高 (m)", "elevation (m)"))
    ax.set_xlabel(L("水路の入口からの距離 x (m)", "distance from the flume entrance x (m)"))
    ax.set_title(L("(a) 水路の縦断(縦を拡大)", "(a) longitudinal section (vertical exaggeration)"), loc="left", fontsize=9)
    ax.legend(loc="lower right", fontsize=7.5, frameon=False, ncol=2)
    ax = fig.add_subplot(gs[1, :])
    for exp in ("C3", "C8", "C13"):
        x, z, _ = corners(exp)
        ax.plot(x, z, color=C_BED, lw=1.3, ls=ls[mi.EXPS[exp][0]], label=L(f"勾配 {mi.EXPS[exp][0]:g}", f"slope {mi.EXPS[exp][0]:g}"))
    x, z, b = corners("C8")
    w = x <= 50.01
    ax.fill_between(x[w], b[w], z[w], color=C_SAND, lw=0)
    ax.axhline(0, color="#3f88d8", lw=0.8)
    ax.set_xlim(36, 54)
    ax.set_ylim(-0.42, 0.34)
    ax.annotate(L("砂丘(高さ 0.2 m、天端 0.2 m、裾の幅 0.8 m)", "dune (0.2 m high, crest 0.2 m, base 0.8 m)"), (40.9, 0.21),
                xytext=(42.2, 0.25), fontsize=7.5, arrowprops=dict(arrowstyle="->", lw=0.7, color="#444"))
    ax.annotate(L("砂の終わり(x = 50 m)", "end of the sand (x = 50 m)"), (50, 0.09), xytext=(50.4, -0.2), fontsize=7.5,
                arrowprops=dict(arrowstyle="->", lw=0.7, color="#444"))
    ax.set_ylabel(L("標高 (m)", "elevation (m)"))
    ax.set_xlabel("x (m)")
    ax.legend(loc="upper left", fontsize=7.5, frameon=False)
    ax.set_title(L("(b) 汀線と砂丘のまわり", "(b) around the shoreline and the dune"), loc="left", fontsize=9)
    sl = {0.02: "#257de0", 0.01: "#e0591a", 0.0: "#00906f"}
    for k, (wave, ttl) in enumerate((("段波", L("(c) 沖の境界の水位: 段波", "(c) level at the offshore boundary: bores")),
                                     ("とがった波", L("(d) 同: とがった波", "(d) the same: peaked waves")))):
        ax = fig.add_subplot(gs[2, k])
        for exp in CASES:
            slope, _, dune, wv = mi.EXPS[exp]
            if wv != wave:
                continue
            d = np.loadtxt(os.path.join(HERE, mi.input_dir(exp, 0.1), "stage.txt"))
            d = d[(d[:, 0] > 19 / 60) & (d[:, 0] < 101 / 60)][::6]
            ax.plot(d[:, 0] * 60, d[:, 1], color=sl[slope], lw=1.0, ls=":" if exp == "C11" else "-" if dune else "--",
                    label=exp + ("" if dune else L("(砂丘なし)", " (no dune)")))
        ax.set_xlim(20, 100)
        ax.set_ylim(-0.25, 0.56)
        ax.axhline(0, color="#999", lw=0.5)
        ax.set_xlabel(L("時刻 (s)", "time (s)"))
        ax.set_ylabel(L("水位 (m)", "level (m)"))
        ax.legend(fontsize=7, frameon=False, ncol=3 if k == 0 else 1, loc="upper right")
        ax.set_title(ttl, loc="left", fontsize=9)
    savefig(fig, "setup.svg")


def fig_hydro():
    cs = [c for c in ("C2", "C8", "C13") if finished(c + "_fix")]
    if not cs:
        return
    gx = [30.0, 44.0, 56.0]
    fig, axs = plt.subplots(6, len(cs), figsize=(9.2, 8.6), sharex=True, constrained_layout=True, squeeze=False)
    for j, c in enumerate(cs):
        g = gauges(c)
        w = (g["t_s"] >= 20) & (g["t_s"] <= 100)
        for i, x in enumerate(gx):
            tc, e, u = probe(c + "_fix", mi.GAUGES.index(x) + 1)
            q = (tc >= 20) & (tc <= 100)
            a, b = axs[i, j], axs[i + 3, j]
            a.plot(g["t_s"][w][::4], g[f"eta_{x:g}"][w][::4], color=C_MEAS, lw=1.0, label=MEAS)
            a.plot(tc[q][::4], e[q][::4], color=COL["_fix"], lw=1.2, label=NAME["_fix"])
            b.plot(g["t_s"][w][::4], g[f"u_{x:g}"][w][::4], color=C_MEAS, lw=1.0)
            b.plot(tc[q][::4], u[q][::4], color=COL["_fix"], lw=1.2)
            a.set_ylim(-0.3, 0.62) if x < 40 else a.set_ylim(-0.02, 0.42)
            b.set_ylim(-2.6, 5.4)
            for v in (a, b):
                v.grid(alpha=0.25, lw=0.5)
            if j == 0:
                a.set_ylabel(L(f"x = {x:g} m\n" + ("水位 (m)" if x < 40 else "水深 (m)"),
                               f"x = {x:g} m\n" + ("level (m)" if x < 40 else "depth (m)")))
                b.set_ylabel(L(f"x = {x:g} m\n流速 (m/s)", f"x = {x:g} m\nvelocity (m/s)"))
        panel_title(axs[0, j], c)
        axs[-1, j].set_xlabel(L("時刻 (s)", "time (s)"))
    axs[0, 0].legend(fontsize=7.5, frameon=False, loc="upper right")
    savefig(fig, "hydro.svg")


def fig_evolution(case="C8", times=(33, 35, 38, 45, 60, 100)):
    if not finished(case):
        return
    x, z0, sd, n = mi.section(mi.parse_case(case)[0], mi.parse_case(case)[1])
    w = (x >= 34) & (np.arange(len(x)) < n)
    fig, axs = plt.subplots(len(times), 2, figsize=(9.2, 8.8), sharex=True, constrained_layout=True)
    for i, t in enumerate(times):
        z, h = bil(case, "Z", t), bil(case, "H", t)
        a, b = axs[i]
        a.fill_between(x[w], z[w], (z + h)[w], color=C_WATER, lw=0)
        a.fill_between(x[w], (z0 - sd)[w], z[w], color=C_SAND, lw=0)
        a.plot(x[w], z0[w], color=C_BED, lw=0.8, ls="--")
        a.plot(x[w], z[w], color=C_BED, lw=1.1)
        a.set_ylim(-0.42, 0.82)
        a.set_ylabel(L(f"{t} 秒\n標高 (m)", f"{t} s\nelevation (m)"))
        for tag in MAIN:
            if finished(case + tag):
                b.plot(x[w], conc(case + tag, t)[w], color=COL[tag], lw=1.2, label=NAME[tag])
        b.set_ylim(0, 6)
        b.set_ylabel(L("濃度 (体積 %)", "concentration\n(volume %)"))
        for v in (a, b):
            v.grid(alpha=0.25, lw=0.5)
            v.set_xlim(34, 90)
    axs[0, 0].set_title(L(f"(a) {case}(既定)の水面と河床(破線は初めの河床)",
                          f"(a) {case} (default): water and bed (dashed: initial bed)"), loc="left", fontsize=9)
    axs[0, 1].set_title(L("(b) 浮遊砂の水深平均の濃度", "(b) depth-averaged concentration of suspended sand"), loc="left", fontsize=9)
    axs[0, 1].legend(fontsize=7.5, frameon=False)
    for v in axs[-1]:
        v.set_xlabel("x (m)")
    savefig(fig, "evolution.webp")


def block(x, d, w):
    """描く点を減らすための幅 w (m) の平均"""
    k = np.floor(x / w + 1e-6).astype(int)
    u = np.unique(k)
    return (u + 0.5) * w, np.array([np.mean(d[k == q]) for q in u])


def fig_bedchange():
    fig, axs = plt.subplots(3, 3, figsize=(9.2, 6.6), sharex=True, sharey=True, constrained_layout=True)
    for i in range(3):
        for j in range(3):
            c, ax = GRID9[i][j], axs[i, j]
            x, d = bed_meas(c)
            w = (x > 30) & (x < 50)
            ax.fill_between(x[w][::2], 0, 100 * d[w][::2], color="#c9c9c9", lw=0)
            ax.plot(x[w][::2], 100 * d[w][::2], color=C_MEAS, lw=0.9, label=MEAS)
            for tag in MAIN:
                if finished(c + tag):
                    xc, dc, _, _ = bed(c + tag)
                    q = (xc > 30) & (xc < 50)
                    ax.plot(xc[q], 100 * dc[q], color=COL[tag], lw=1.2, label=NAME[tag])
            ax.axhline(0, color="#777", lw=0.5)
            ax.grid(alpha=0.25, lw=0.5)
            ax.set_ylim(-11, 4.5)
            ax.set_xlim(30, 50)
            panel_title(ax, c)
            if j == 0:
                ax.set_ylabel(L("地形の変化 (cm)", "bed change (cm)"))
            if i == 2:
                ax.set_xlabel("x (m)")
            if mi.EXPS[c][2]:
                ax.axvspan(mi.DUNE[0], mi.DUNE[3], color="#f0e3c4", lw=0, zorder=0)
                ax.text(40.8, 4.4, L("砂丘", "dune"), ha="center", va="top", fontsize=7, color="#555")
    for j, s in enumerate((0.02, 0.01, 0.0)):
        axs[0, j].text(0.5, 1.2, L(f"陸の勾配 {s:g}", f"land slope {s:g}"), transform=axs[0, j].transAxes, ha="center", fontsize=9.5)
    h, lb = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, lb, loc="outside lower center", ncol=2, fontsize=8, frameon=False)
    savefig(fig, "bedchange.svg")


def fig_deposits():
    fig, axs = plt.subplots(3, 3, figsize=(9.2, 6.6), sharex="col", sharey=True, constrained_layout=True,
                            gridspec_kw={"width_ratios": [0.55, 1, 1]})
    for i in range(3):
        for j in range(3):
            c, ax = GRID9[i][j], axs[i, j]
            x, a = deposit_meas(c)
            ax.plot(x, np.maximum(a, 1e-9), ".", color=C_MEAS, ms=2.6, label=L("計測(採取試料)", "measured (samples)"))
            for tag in MAIN:
                if finished(c + tag):
                    xc, dc, _, n = bed(c + tag)
                    q = (xc > X_LAND) & (np.arange(len(xc)) < n)
                    ax.plot(xc[q], np.maximum(dc[q] * RHOS * (1 - LAM), 1e-9), color=COL[tag], lw=1.2, label=NAME[tag])
            ax.set_yscale("log")
            ax.set_ylim(0.02, 50)
            ax.set_xlim(50, mi.EXPS[c][1])
            ax.grid(alpha=0.25, lw=0.5)
            panel_title(ax, c)
            if j == 0:
                ax.set_ylabel(L("堆積量 (kg/m²)", "deposit (kg/m²)"))
            if i == 2:
                ax.set_xlabel("x (m)")
    for j, s in enumerate((0.02, 0.01, 0.0)):
        axs[0, j].text(0.5, 1.2, L(f"陸の勾配 {s:g}", f"land slope {s:g}"), transform=axs[0, j].transAxes, ha="center", fontsize=9.5)
    h, lb = axs[0, 2].get_legend_handles_labels()
    fig.legend(h, lb, loc="outside lower center", ncol=2, fontsize=8, frameon=False)
    savefig(fig, "deposits.svg")


def fig_amounts():
    keys = [("dune", L("(a) 砂丘の侵食 (L/m)", "(a) dune erosion (L/m)")),
            ("far", L("(b) 50 m より奥へ運ばれた砂 (kg/m)", "(b) carried beyond 50 m (kg/m)")),
            ("over", L("(c) 水路の端からあふれた砂 (kg/m)", "(c) overflow at the end (kg/m)")),
            ("xc", L("(d) 陸の堆積の重心 x (m)", "(d) centroid of the deposit x (m)"))]
    fig, axs = plt.subplots(1, 4, figsize=(9.6, 3.9), sharey=True, constrained_layout=True)
    y = np.arange(len(CASES))[::-1]
    for ax, (k, ttl) in zip(axs, keys):
        for c, yy in zip(CASES, y):
            a = metrics_meas(c)
            if k == "dune" and not mi.EXPS[c][2]:
                continue
            if not (k == "over" and c not in OVERFLOW):
                ax.plot(a[k], yy, "o", color=C_MEAS, ms=6, label=MEAS if c == "C3" else None, zorder=3)
            for tag, mk, dy in (("", "s", 0.24), ("_beta", "D", 0.0), ("_vr", "^", -0.24)):
                if finished(c + tag):
                    ax.plot(metrics(c + tag)[k], yy + dy, mk, color=COL[tag], ms=5, label=NAME[tag] if c == "C3" else None, zorder=2)
        ax.set_title(ttl, loc="left", fontsize=8.5)
        ax.grid(axis="x", alpha=0.3, lw=0.5)
        ax.set_ylim(-0.6, len(CASES) - 0.4)
        for v in (2.5, 5.5):
            ax.axhline(v, color="#bbb", lw=0.6)
        ax.set_xlim(left=50 if k == "xc" else -0.03 * ax.get_xlim()[1])
    axs[0].set_yticks(y, [c + (L("(勾配 0.02)", " (slope 0.02)") if c == "C1" else L("(勾配 0.01)", " (slope 0.01)") if c == "C6"
                               else L("(勾配 0)", " (slope 0)") if c == "C11" else "") for c in CASES])
    h, lb = axs[1].get_legend_handles_labels()
    fig.legend(h, lb, loc="outside lower center", ncol=3, fontsize=8, frameon=False)
    savefig(fig, "amounts.svg")


def fig_concentration():
    cs = [c for c in ("C1", "C2", "C3", "C8", "C13") if finished(c)]
    fig, axs = plt.subplots(1, len(cs), figsize=(9.6, 2.7), sharey=True, constrained_layout=True, squeeze=False)
    for ax, c in zip(axs[0], cs):
        t, a = conc_meas(c)
        ax.plot(t, a, color=C_MEAS, lw=1.0, label=MEAS)
        tt = np.arange(25, T_END + 1)
        for tag in MAIN:
            if finished(c + tag):
                x = bed(c + tag)[0]
                k = int(np.argmin(np.abs(x - 44.0)))
                ax.plot(tt, [conc(c + tag, s)[k] for s in tt], color=COL[tag], lw=1.2, label=NAME[tag])
        ax.set_xlim(25, 100)
        ax.set_ylim(0, 5)
        ax.grid(alpha=0.25, lw=0.5)
        ax.set_xlabel(L("時刻 (s)", "time (s)"))
        panel_title(ax, c)
    axs[0, 0].set_ylabel(L("x = 44 m の濃度 (体積 %)", "concentration at x = 44 m\n(volume %)"))
    h, lb = axs[0, 1].get_legend_handles_labels()
    fig.legend(h, lb, loc="outside lower center", ncol=2, fontsize=8, frameon=False)
    savefig(fig, "concentration.svg")


def fig_sensitivity():
    cs = ["C7", "C8", "C13"]
    tags = [t for t in ("", "_b3", "_rn", "_dx5") if all(finished(c + t) for c in cs)]
    if len(tags) < 2:
        return
    fig, axs = plt.subplots(2, 3, figsize=(9.2, 5.0), constrained_layout=True, sharey="row")
    for j, c in enumerate(cs):
        a, b = axs[:, j]
        x, d = bed_meas(c)
        w = (x > 36) & (x < 50)
        a.plot(x[w], 100 * d[w], color=C_MEAS, lw=1.0, label=MEAS)
        x, m = deposit_meas(c)
        b.plot(x, np.maximum(m, 1e-9), ".", color=C_MEAS, ms=2.6)
        for t in tags:
            xc, dc, _, n = bed(c + t)
            q = (xc > 36) & (xc < 50)
            a.plot(xc[q], 100 * dc[q], color=COL[t], lw=1.1, label=NAME[t])
            q = (xc > X_LAND) & (np.arange(len(xc)) < n)
            xb, mb = block(xc[q], dc[q] * RHOS * (1 - LAM), 0.1)
            b.plot(xb, np.maximum(mb, 1e-9), color=COL[t], lw=1.1)
        a.axhline(0, color="#777", lw=0.5)
        a.set_xlim(36, 50)
        a.set_ylim(-11, 4.5)
        b.set_yscale("log")
        b.set_ylim(0.02, 50)
        b.set_xlim(50, 90)
        b.set_xlabel("x (m)")
        for v in (a, b):
            v.grid(alpha=0.25, lw=0.5)
        panel_title(a, c)
    axs[0, 0].set_ylabel(L("地形の変化 (cm)", "bed change (cm)"))
    axs[1, 0].set_ylabel(L("堆積量 (kg/m²)", "deposit (kg/m²)"))
    h, lb = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, lb, loc="outside lower center", ncol=5, fontsize=8, frameon=False)
    savefig(fig, "sensitivity.svg")


def main():
    tables()
    table_scour()
    table_more()
    table_hydro()
    fig_setup()
    fig_hydro()
    fig_evolution()
    fig_bedchange()
    fig_deposits()
    fig_amounts()
    fig_concentration()
    fig_sensitivity()


if __name__ == "__main__":
    main()
