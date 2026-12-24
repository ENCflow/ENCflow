#!/usr/bin/env python3
"""first_flush: 計算結果のまとめ(図と数表)

  python3 plot_results.py          日本語の図(figs/)
  python3 plot_results.py en       英語の図(en/figs/)
  python3 plot_results.py tables   数表(標準出力。英語。README の表はこれを写したもの)

  setup.webp   町の配置: 土地利用と側溝・貯留槽の場所、雨の前の汚れの分布、4 つの雨
  maps.webp    汚れの濃度の分布の時間変化(夕立、汚れの多い街区が上流、貯留槽なし)
  arrival.svg  出口の流量と、汚れの多い街区・ほかの街区から来る汚れの時間変化(上流の町・下流の町)
  depth.svg    貯留槽の容量と、止まる汚れの割合: 出口の貯留槽(3 つの町と簡単な式)、置き場所の比べ
  ratio.svg    街区の汚れの差と、2.5 mm 分の貯留槽で止まる割合(計算の重ね合わせ)
  river.svg    川へ出る水の濃度と負荷の時間変化(貯留槽なしと、3 つの置き場所)
  storms.svg   雨と洗い出しの係数を変えたときの、2.5 mm 分の貯留槽で止まる割合

量の定義(数表と README):
  川へ出る汚れ    台帳 wq.csv の out_edge_g(東の辺から出た積算)の終わりの値
  貯留槽の容量    町の面積(60.5 ha)で割った深さ (mm)。1 mm が 605 m3
  止まる割合      貯留槽に入る汚れ / 貯留槽なしの計算で川へ出る汚れ。容量は計算し直さずに読む(下の 2 つ)
    出口          貯留槽なしの計算の、出口の測線の流量と負荷の積算から: 初めの容量分の水が運ぶ汚れ
    街路          満水にならない貯留槽の計算(streetsmax・dirtymax)から: たまった水(Hrs の分布の合計)が容量に
                  達した時刻までに入った汚れ(台帳の mass_rs_g)。貯留槽は満水まで来た水を全部吸い、その後は素通り
                  させるので、容量を変えても満水までに入る水は同じ
  簡単な式        到達時間を考えない見積もり(formula)
  重ね合わせ      洗い出しは初めの汚れの量に比例するので、汚れの多い街区が HOT 倍の町(up)と一様な町(even)の計算から、
                  任意の倍率の結果と、汚れの多い街区・ほかの街区から来る分を求める(parts)
終わった計算の結果だけを扱う(H9999 がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import glob
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_init as mi  # noqa: E402

EN = "en" in sys.argv[1:]
TOWN = mi.Town(1)
AREA = TOWN.area                            # 町の面積 (m2)
EVEN = float(TOWN.load("even").max() / max(mi.LOAD.values()))      # 一様な町の汚れは、倍率 1 の街区の何倍か
DEPTHS = (1.0, 2.5, 5.0, 10.0)              # 表に載せる容量 (mm)
Q_MIN = 0.05                                # 濃度を読む流量の下限 (m3/s)
RATIO_SS, RATIO_ZN = 66.0 / 42.5, 0.37 / 0.09       # 国総研(2013)の A 排水区と C 排水区の平均水質の比(SS・亜鉛)
CACHE = {}


def L(ja, en):
    return en if EN else ja


# ---------------------------------------------------------------- 計算結果の読み取り
def rdir(case):
    return os.path.join(HERE, "result_" + case)


def finished(*cases):
    return all(os.path.isfile(os.path.join(rdir(c), "H9999.bil")) for c in cases)


def ledger(case):
    """台帳 wq.csv: 列名 → 値の並び"""
    if ("led", case) not in CACHE:
        with open(os.path.join(rdir(case), "wq.csv"), encoding="utf-8") as f:
            rows = [ln.strip().rstrip(",").split(",") for ln in f if ln.strip()]
        a = np.array([[float(v) for v in r] for r in rows[1:]])
        CACHE["led", case] = {c.strip(): a[:, k] for k, c in enumerate(rows[0][:a.shape[1]])}
    return CACHE["led", case]


def section(case, n):
    """測線 n(1 = 汚れの多い街区の下流、2 = 出口の貯留槽の上流、3 = 川への出口)の、時刻 (s)・流量 (m3/s)・負荷 (g/s)・
    流量の積算 (m3)・負荷の積算 (kg)"""
    a = np.loadtxt(os.path.join(rdir(case), "fluxes", f"flux{n:04d}.csv"), comments="#", delimiter=",")
    t, q, w = a[:, 1] * 60.0, a[:, 2], a[:, 6]
    dt = np.diff(t)
    return (t, q, w, np.concatenate([[0.0], np.cumsum(0.5 * (q[1:] + q[:-1]) * dt)]),
            np.concatenate([[0.0], np.cumsum(0.5 * (w[1:] + w[:-1]) * dt)]) / 1000.0)


def field(case, var, k):
    """分布(行 0 が北)"""
    g = mi.Town(3 if "dx333" in case else 1)
    return np.fromfile(os.path.join(rdir(case), f"{var}{k:04d}.bil"), dtype=np.float32).reshape(g.ny, g.nx).astype(float)


def stored(case):
    """貯留槽にたまった水 (m3) と汚れ (kg) の積算の並び。水は分布 Hrs の合計、汚れは同じ時刻の台帳の mass_rs_g"""
    if ("rs", case) not in CACHE:
        files = sorted(glob.glob(os.path.join(rdir(case), "Hrs[0-9]*.bil")))
        num = [int(os.path.basename(f)[3:-4]) for f in files]
        t = np.loadtxt(os.path.join(rdir(case), "FILENUMBER.csv"), comments="#", delimiter=",", usecols=(0, 2))
        cell = mi.Town(3 if "dx333" in case else 1).dx ** 2
        v = np.array([np.maximum(field(case, "Hrs", k), 0.0).sum() * cell for k in num])
        w = ledger(case)
        CACHE["rs", case] = v, np.interp(np.interp(num, t[:, 0], t[:, 1]), w["time_s"], w["mass_rs_g"]) / 1000.0
    return CACHE["rs", case]


def river(case):
    """川へ出た汚れ (kg)"""
    return ledger(case)["out_edge_g"][-1] / 1000.0


# ---------------------------------------------------------------- 止まる割合
def split(name):
    """ケース名を、(雨と町, 変更) に分ける"""
    rain, town, _, change = mi.parse_case(name)
    return f"{rain}_{town}", "_" + change if change else ""


def caught(where, case, depth):
    """置き場所 where(outlet・streets・dirty)の、容量 depth (mm) の貯留槽に入る汚れ (kg)。case = 貯留槽なしのケース"""
    vol = np.asarray(depth, float) / 1000.0 * AREA
    if where == "outlet":
        _, _, _, v, m = section(case, 2)
        return np.interp(vol, v, m)
    v, m = stored(where_case(where, case))
    return np.interp(vol, v, m)


def where_case(where, case):
    """貯留槽なしのケースに対応する、満水にならない貯留槽のケース"""
    base, change = split(case)
    return f"{base}_{where}max{change}"


def share(where, case, depth):
    """止まる割合 (%)"""
    return 100.0 * caught(where, case, depth) / river(case)


def washed(x, frac=mi.FRAC, kr=mi.KR):
    """流出 x (m) までに洗い出される割合(雨滴型。成分の割合 frac、係数 kr 1/m)"""
    return sum(a * (1.0 - np.exp(-k * np.asarray(x, float))) for a, k in zip(frac, kr))


def runoff_fraction():
    """雨の流れ出る面積(庭を除いた面積)の、町の面積に対する割合"""
    return float(np.count_nonzero(TOWN.town & (TOWN.use != "garden")) / np.count_nonzero(TOWN.town))


def formula(depth, total=20.0, frac=mi.FRAC, kr=mi.KR):
    """簡単な式: 到達時間を考えないときの、容量 depth (mm) で止まる割合 (%)。流出する面積(庭を除く)の割合 f で割った
    深さまでの洗い出しを、1 雨の洗い出しで割る。total = 総雨量 (mm)"""
    pe = (total - 1.0) / 1000.0                                      # 初期損失 1 mm を引いた雨
    return 100.0 * washed(np.minimum(np.asarray(depth, float) / 1000.0 / runoff_fraction(), pe), frac, kr) / washed(pe, frac, kr)


def parts(fn, h):
    """汚れの多い街区が h 倍の町の値を、一様な町と HOT 倍の町の値から重ね合わせる。fn(町) = 汚れの量に比例する値"""
    base = fn("even") / EVEN
    return base + (h - 1.0) * (fn("up") - base) / (mi.HOT - 1.0)


def ratio_share(where, h, depth=mi.D_TANK, rain="shower"):
    """街区の汚れの差が h 倍の町で、容量 depth の貯留槽が止める割合 (%)"""
    got = parts(lambda t: float(caught(where, f"{rain}_{t}_none", depth)), h)
    return 100.0 * got / parts(lambda t: river(f"{rain}_{t}_none"), h)


def break_even(depth, rain="shower"):
    """汚れの多い街区の街路だけに置くほうが、すべての街路に分けるより多く止まる、汚れの差(倍)の境目"""
    h = np.linspace(1.0, 20.0, 1901)
    total = parts(lambda t: river(f"{rain}_{t}_none"), h)                 # 川へ出る汚れ(h の 1 次式)
    got = [parts(lambda t: float(caught(w, f"{rain}_{t}_none", depth)), h) for w in ("dirty", "streets")]
    diff = (got[0] - got[1]) / total
    return float(h[np.argmax(diff > 0.0)]) if diff[-1] > 0.0 else None


def depth_for(fn, goal):
    """goal (%) を止めるのに要る容量 (mm)。fn(容量) = 止まる割合。届かなければ None"""
    d = np.arange(0.0, 30.01, 0.02)
    s = fn(d)
    return float(np.interp(goal, s, d)) if s[-1] >= goal else None


def sources(town):
    """出口の測線の負荷 (g/s) を、汚れの多い街区から来る分と、ほかの街区から来る分に分ける(重ね合わせ)"""
    t, _, even = section("shower_even_none", 2)[:3]
    hot = section(f"shower_{town}_none", 2)[2]
    base = even / EVEN
    unit = (hot - base) / (mi.HOT - 1.0)                             # 汚れの多い街区が 1 倍のときに出す分
    return t, mi.HOT * unit, base - unit


def fill_time(case, depth):
    """出口の流量の積算が、容量 depth (mm) に達する時刻 (min)"""
    t, _, _, v, _ = section(case, 2)
    return float(np.interp(depth / 1000.0 * AREA, v, t)) / 60.0


# ---------------------------------------------------------------- 数表
def tables():
    print(f"== Town: {AREA / 1e4:.1f} ha, 1 mm = {AREA / 1000:.0f} m3, share of the area that drains {runoff_fraction():.3f}, "
          f"load before the storm {TOWN.load('up').sum() * 0.01:.1f} kg")
    print("== Without storage: runoff (mm, share of the rain), load to the river (kg, kg/ha), mean / maximum concentration "
          "(mg/L), peak discharge (m3/s) and its time (min), left on the surface (kg), washed off (kg)")
    for c in mi.CASES + mi.SENS + mi.FINE:
        if mi.parse_case(c)[2] != "none" or not finished(c):
            continue
        t, q, w, v, m = section(c, 3)
        total = mi.STORMS[mi.parse_case(c)[0]][0]
        d, led = v[-1] / AREA * 1000.0, ledger(c)
        conc = np.where(q > Q_MIN, w / np.maximum(q, 1e-9), 0.0)
        print(f"  {c}: {d:.1f} ({d / total:.2f}), {river(c):.0f} ({river(c) / AREA * 1e4:.2f}), {river(c) / v[-1] * 1e3:.0f} / "
              f"{conc.max():.0f} at {t[conc.argmax()] / 60:.0f} min, {q.max():.2f} at {t[q.argmax()] / 60:.0f}, "
              f"{led['mass_surface_g'][-1] / 1e3:.1f}, {led['wash_g'][-1] / 1e3:.0f} | transect / ledger {m[-1] / river(c):.3f}")
    print("== First flush: share of the load (%) in the first 30 % of the runoff, and share of the runoff that carries 80 % "
          "of the load")
    curves = [("street outlets", stored("shower_even_streetsmax"))] if finished("shower_even_streetsmax") else []
    curves += [(f"town outlet, {t}", section(f"shower_{t}_none", 2)[3:]) for t in ("even", "up", "down")
               if finished(f"shower_{t}_none")]
    for name, (v, m) in curves:
        print(f"  {name}: {100 * np.interp(0.3 * v[-1], v, m) / m[-1]:.0f}, {100 * np.interp(0.8 * m[-1], m, v) / v[-1]:.0f}")
    print("== Share of the load caught (%) by a tank of " + ", ".join(f"{d:g}" for d in DEPTHS) + " mm; depth (mm) that "
          "catches 30, 40, 50 %")

    def line(name, fn):
        need = [depth_for(fn, g) for g in (30.0, 40.0, 50.0)]
        print(f"  {name}: " + ", ".join(f"{fn(d):.1f}" for d in DEPTHS) + " | "
              + ", ".join("-" if n is None else f"{n:.1f}" for n in need))

    line("formula (even town, no travel time)", formula)
    rows = [("outlet", f"shower_{t}_none") for t in ("even", "up", "down")] + [
        ("streets", "shower_even_none"), ("streets", "shower_up_none"), ("dirty", "shower_even_none"),
        ("dirty", "shower_up_none"), ("dirty", "shower_down_none"), ("outlet", "shower_up_none_roof"),
        ("dirty", "shower_up_none_roof")]
    for where, c in rows:
        if finished(c) and (where == "outlet" or finished(where_case(where, c))):
            line(f"{where:7s} {c}", lambda d: share(where, c, d))
    direct_table()
    if finished("shower_up_none", "shower_even_none", "shower_down_none"):
        print("== Time (min) when the first 2.5 mm have passed the outlet, and share of the load of each source that came "
              "before (%)")
        for town in ("up", "down"):
            t, hot, rest = sources(town)
            f = fill_time(f"shower_{town}_none", mi.D_TANK)
            cut = [np.interp(f * 60.0, t, np.cumsum(w)) / w.sum() * 100.0 for w in (hot, rest)]
            print(f"  {town}: {f:.1f} min; dirty blocks {cut[0]:.1f}, other blocks {cut[1]:.1f}; share of the dirty blocks in "
                  f"the load {hot.sum() / (hot.sum() + rest.sum()) * 100:.0f} %")
        print("== Share caught (%) by 2.5 mm (and 1 mm) against the ratio of the load per area: outlet, all streets, dirty "
              "streets")
        for h in (1.0, 1.6, 2.0, 3.0, 4.0, 6.0, 8.0):
            print(f"  {h:g}: " + " | ".join(", ".join(f"{ratio_share(w, h, d):.1f}" for w in ("outlet", "streets", "dirty"))
                                            for d in (mi.D_TANK, 1.0)))
        print("  the dirty streets catch more than all streets above a ratio of " + ", ".join(
            f"{break_even(d):.1f} ({d:g} mm)" for d in (1.0, 2.0, mi.D_TANK)))
    print("== Storms, coefficients, numerics (town: dirty blocks upstream): share caught (%) by 2.5 mm at the outlet, in the "
          "dirty streets | formula for an even town")
    for c in ["shower_up_none"] + [k for k in mi.SENS + mi.FINE if "_none" in k]:
        if finished(c, where_case("dirty", c)):
            rain, _, _, ch = mi.parse_case(c)
            f = {"k200": ((1.0,), (200.0,)), "k37": ((1.0,), (37.0,))}.get(ch, (mi.FRAC, mi.KR))
            print(f"  {c}: {share('outlet', c, mi.D_TANK):.1f}, {share('dirty', c, mi.D_TANK):.1f} | "
                  f"{formula(mi.D_TANK, mi.STORMS[rain][0], *f):.1f}, 1 mm: {share('outlet', c, 1.0):.1f}, "
                  f"{share('dirty', c, 1.0):.1f} | {formula(1.0, mi.STORMS[rain][0], *f):.1f}")
    depth = (1.0, 2.0, 3.0, 5.0, 10.0)
    print("== Simple formula: share caught (%) by " + ", ".join(f"{d:g}" for d in depth) + " mm over the area that drains, "
          "against the total rain (mm)")
    for total in (5.0, 10.0, 20.0, 30.0, 50.0):
        print(f"  {total:g}: " + ", ".join(f"{formula(d * runoff_fraction(), total):.0f}" for d in depth))


def direct_table():
    """2.5 mm 分の貯留槽を置いた計算と、貯留槽なしの計算から読んだ値の比べ。川へ出る水の濃度と負荷"""
    base = "shower_up_none"
    if not finished(base):
        return
    print("== Runs with tanks of 2.5 mm (dirty blocks upstream): load to the river (kg), reduction (%), share read without "
          "a tank (%), in the tanks (kg), river: mean / maximum concentration (mg/L, min), maximum load (g/s, min)")
    for tank in ("none", "outlet", "streets", "dirty"):
        c = f"shower_up_{tank}"
        if not finished(c):
            continue
        t, q, w, v, _ = section(c, 3)
        conc = np.where(q > Q_MIN, w / np.maximum(q, 1e-9), 0.0)
        read = f"{share(tank, base, mi.D_TANK):.1f}" if tank != "none" and (
            tank == "outlet" or finished(where_case(tank, base))) else "-"
        print(f"  {tank}: {river(c):.0f}, {100 * (1 - river(c) / river(base)):.1f}, {read}, "
              f"{ledger(c)['mass_rs_g'][-1] / 1e3:.0f} | {river(c) / v[-1] * 1e3:.0f} / {conc.max():.0f} at "
              f"{t[conc.argmax()] / 60:.0f}, {w.max():.0f} at {t[w.argmax()] / 60:.0f}")


# ---------------------------------------------------------------- 図
# 色: 貯留槽の場所 = 青(出口)・橙(汚れの多い街区の街路)・緑(すべての街路)、貯留槽なし = 灰。
# 出口の貯留槽の、町の違い(汚れの多い街区が出口から遠い → 近い)= 青の濃淡
C_INK, C_NOTE, C_GRID, C_BAND = "#191919", "#666666", "#e4e4e4", "#e6f0fc"
C_WHERE = {"none": "#c4c4c4", "outlet": "#257de0", "dirty": "#f47230", "streets": "#00b894"}
C_TOWN = {"up": "#0f4a96", "even": "#338ced", "down": "#84b9f3"}
USES = (("roof", "#c9b79c"), ("yard", "#e8e2d6"), ("garden", "#cfe3c4"), ("road", "#8f8f8f"), ("outlet", "#7fb2ee"))
OCHRES = ["#fff8f2", "#fdd9c2", "#f8a878", "#f47230", "#a83f0c", "#5e2003"]


def figure_tools():
    """matplotlib と test/Scripts/figsave.py(見つからなければ None)を読み込む"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"], "font.size": 8.5,
                         "axes.unicode_minus": False, "axes.edgecolor": "#9c9c9c", "axes.linewidth": 0.7,
                         "xtick.color": C_NOTE, "ytick.color": C_NOTE, "axes.titlesize": 9, "axes.titlelocation": "left"})
    d = HERE
    while d != os.path.dirname(d):
        if os.path.isfile(os.path.join(d, "test", "Scripts", "figsave.py")):
            sys.path.insert(0, os.path.join(d, "test", "Scripts"))
            import figsave
            return plt, figsave
        d = os.path.dirname(d)
    return plt, None


def savefig(fig, name):
    path = os.path.join(HERE, "en", "figs", name) if EN else os.path.join(HERE, "figs", name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {os.path.relpath(path, HERE)}")


def grid(ax):
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)


def town_axes(ax):
    ax.set_xlim(0, TOWN.nx * TOWN.dx + 30)
    ax.set_ylim(0, TOWN.ny * TOWN.dx)
    ax.set_aspect("equal")
    ax.set_xlabel(L("西の端からの距離 (m)", "Distance from the west edge (m)"))
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)


EXTENT = (0, TOWN.nx * TOWN.dx, 0, TOWN.ny * TOWN.dx)


def draw_setup():
    from matplotlib.colors import LinearSegmentedColormap, ListedColormap
    from matplotlib.patches import Patch, Rectangle
    fig = plt.figure(figsize=(10.4, 9.2))
    gs = fig.add_gridspec(2, 2, height_ratios=(1.9, 1.0), width_ratios=(1.45, 1.0), hspace=0.40, wspace=0.16)
    ax = fig.add_subplot(gs[0, :])
    code = np.full(TOWN.use.shape, np.nan)
    for k, (u, _) in enumerate(USES):
        code[np.isin(TOWN.use, mi.ROADS) if u == "road" else TOWN.use == u] = k
    ax.imshow(code, extent=EXTENT, cmap=ListedColormap([c for _, c in USES]), vmin=-0.5, vmax=len(USES) - 0.5,
              interpolation="nearest")
    yc, yr = (mi.N_HALF + 0.5) * 10.0, TOWN.ny * TOWN.dx
    for c in TOWN.streets:
        ax.plot([c * 10 + 5] * 2, [0, yr], color="#bcd9f8", lw=1.0)
    for d in mi.BACKS:
        for sg in (-1, 1):
            ax.plot([0, 1100], [yc + sg * d * 10.0] * 2, color="#bcd9f8", lw=0.8)
    ax.plot([0, 1150], [yc, yc], color="#1757ac", lw=2.2)
    ax.annotate("", xy=(1178, yc), xytext=(1146, yc), arrowprops=dict(arrowstyle="-|>", color="#1757ac", lw=1.6),
                annotation_clip=False)
    ax.text(1150, yc + 14, L("川へ", "To the river"), color=C_INK, ha="center", fontsize=8.5)
    for x0, txt in ((0, L("汚れの多い街区(上流の町)", "Dirty blocks (town \"up\")")),
                    (880, L("汚れの多い街区(下流の町)", "Dirty blocks (town \"down\")"))):
        ax.add_patch(Rectangle((x0 + 2, 2), 216, yr - 4, fill=False, ec=C_WHERE["dirty"], lw=1.6, ls=(0, (5, 3))))
        ax.text(x0 + 110, yr + 8, txt, ha="center", va="bottom", color=C_INK, fontsize=8.5)
    handles = []
    marks = (("streets", "o", 5.0, L("すべての街路の出口(20 か所)", "All street outlets (20)")),
             ("dirty", "D", 6.0, L("汚れの多い街区の街路の出口(4 か所。上流の町)", "Outlets of the dirty streets (4, town \"up\")")),
             ("outlet", "s", 9.0, L("町の出口(1 か所)", "Town outlet (1)")))
    for where, mk, size, txt in marks:
        cells = TOWN.tank_cells(where, "up")
        handles += ax.plot([i * 10 + 5 for _, i in cells], [yr - j * 10 - 5 for j, _ in cells], mk, ms=size, mew=0.9,
                           mfc=C_WHERE[where], mec="white", ls="none", label=txt, zorder=5)
    names = {"roof": L("屋根", "Roof"), "yard": L("舗装した庭先", "Paved yard"), "garden": L("庭", "Garden"),
             "road": L("道路(青い線 = 側溝)", "Road (blue line = ditch)"), "outlet": L("出口の水路", "Outlet channel")}
    first = ax.legend(handles=[Patch(fc=c, label=names[u]) for u, c in USES], loc="upper left", bbox_to_anchor=(-0.01, -0.055),
                      ncol=5, frameon=False, fontsize=8)
    ax.add_artist(first)
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(-0.01, -0.105), ncol=3, frameon=False, fontsize=8,
              title=L("貯留槽を置く場所(それぞれ別の計算)", "Places of the storage tanks (separate runs)"), title_fontsize=8,
              alignment="left")
    town_axes(ax)
    ax.set_xlabel("")
    ax.set_title(L("(a) 土地利用と、側溝・幹線の水路・貯留槽の場所", "(a) Land use, ditches, trunk channel, and places of the tanks"),
                 pad=20)
    ax.set_ylabel(L("南の端からの距離 (m)", "Distance from the south edge (m)"))
    ax = fig.add_subplot(gs[1, 0])
    b = np.where(TOWN.town, TOWN.load("up"), np.nan)
    im = ax.imshow(b, extent=EXTENT, cmap=LinearSegmentedColormap.from_list("ochres", OCHRES), vmin=0, vmax=60,
                   interpolation="nearest")
    fig.colorbar(im, ax=ax, shrink=0.72, pad=0.02).set_label(L("雨の前の汚れ (kg/ha)", "Load before the storm (kg/ha)"))
    town_axes(ax)
    ax.set_title(L("(b) 雨の前にたまっている汚れ(上流の町)", "(b) Load before the storm (town \"up\")"))
    ax = fig.add_subplot(gs[1, 1])
    style = {"shower": (C_INK, "-", 2.0), "small": (C_INK, "--", 1.5), "gentle": ("#257de0", "-", 2.0), "large": ("#257de0", "--", 1.5)}
    names = {"shower": L("夕立 20 mm", "Shower, 20 mm"), "small": L("小さい雨 10 mm", "Small, 10 mm"),
             "gentle": L("ゆるい雨 20 mm", "Gentle, 20 mm"), "large": L("大きい雨 50 mm", "Large, 50 mm")}
    for r, (total, dur, _, _) in mi.STORMS.items():
        c, ls, lw = style[r]
        ax.plot([0, dur / 120, dur / 60], [0, 120.0 * total / dur, 0], color=c, ls=ls, lw=lw, label=names[r])
    grid(ax)
    ax.set_xlim(0, 3.05)
    ax.set_ylim(0, 43)
    ax.set_xlabel(L("時刻 (h)", "Time (h)"))
    ax.set_ylabel(L("雨の強さ (mm/h)", "Rainfall intensity (mm/h)"))
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    ax.set_title(L("(c) 雨(ふつうは夕立を使う)", "(c) Storms (the shower is the base)"))
    savefig(fig, "setup.webp")


def draw_maps(case="shower_up_none", times=(20, 30, 40, 60)):
    from matplotlib.colors import LinearSegmentedColormap, LogNorm
    if not finished(case):
        return
    num = np.loadtxt(os.path.join(rdir(case), "FILENUMBER.csv"), comments="#", delimiter=",", usecols=(0, 2))
    fig, axs = plt.subplots(2, 2, figsize=(10.4, 5.9), sharex=True, sharey=True)
    fig.subplots_adjust(hspace=0.16, wspace=0.05, right=0.9)
    t, q, w, v, _ = section(case, 2)
    for ax, tm in zip(axs.flat, times):
        k = int(num[np.argmin(np.abs(num[:, 1] - tm * 60.0)), 0])
        c, h = field(case, "C", k), field(case, "H", k)
        ax.imshow(np.where(TOWN.use != "", 0.0, np.nan), extent=EXTENT, cmap="Greys", vmin=-0.08, vmax=1, interpolation="nearest")
        im = ax.imshow(np.where((h > 1.5e-4) & (c > 0) & (TOWN.use != ""), c, np.nan), extent=EXTENT, interpolation="nearest",
                       cmap=LinearSegmentedColormap.from_list("ochres", OCHRES), norm=LogNorm(5, 400))
        town_axes(ax)
        mm = np.interp(tm * 60.0, t, v) / AREA * 1000.0
        ax.set_title(L(f"{tm} 分(出口を通った水 {mm:.1f} mm)", f"{tm} min ({mm:.1f} mm of water has passed the outlet)"))
        if ax not in axs[1]:
            ax.set_xlabel("")
    for ax in axs[:, 0]:
        ax.set_ylabel(L("南の端からの距離 (m)", "Distance from the south edge (m)"))
    cb = fig.colorbar(im, cax=fig.add_axes((0.915, 0.2, 0.014, 0.6)), ticks=[5, 10, 20, 50, 100, 200, 400])
    cb.ax.set_yticklabels(["5", "10", "20", "50", "100", "200", "400"])
    cb.set_label(L("汚れの濃度 (mg/L)", "Concentration (mg/L)"))
    savefig(fig, "maps.webp")


def draw_arrival():
    if not finished("shower_up_none", "shower_even_none", "shower_down_none"):
        return
    fig, axs = plt.subplots(1, 3, figsize=(10.4, 3.2))
    fig.subplots_adjust(wspace=0.27)
    t, q, _, v, _ = section("shower_up_none", 2)
    f = fill_time("shower_up_none", mi.D_TANK)
    for ax in axs:
        ax.axvspan(0, f, color=C_BAND, lw=0)
        grid(ax)
        ax.set_xlim(0, 100)
        ax.set_xlabel(L("時刻 (分)", "Time (min)"))
    axs[0].plot(t / 60, q, color=C_WHERE["outlet"], lw=2)
    axs[0].set_ylim(0, 4.4)
    axs[0].text(f - 2, 4.25, L("初めの\n2.5 mm", "First\n2.5 mm"), ha="right", va="top", color=C_NOTE, fontsize=8)
    axs[0].set_ylabel(L("流量 (m³/s)", "Discharge (m³/s)"))
    axs[0].set_title(L("(a) 出口の流量(どの町も同じ)", "(a) Discharge at the outlet (all towns)"))
    top = 0.0
    for ax, town, txt in ((axs[1], "up", L("(b) 汚れの多い街区が上流", "(b) Dirty blocks upstream")),
                          (axs[2], "down", L("(c) 汚れの多い街区が下流", "(c) Dirty blocks downstream"))):
        tm, hot, rest = sources(town)
        ax.plot(tm / 60, hot, color=C_WHERE["dirty"], lw=2, label=L("汚れの多い街区から", "From the dirty blocks"))
        ax.plot(tm / 60, rest, color=C_NOTE, lw=2, label=L("ほかの街区から", "From the other blocks"))
        ax.set_title(txt)
        top = max(top, hot.max(), rest.max())
    axs[1].legend(frameon=False, fontsize=8, loc="upper right")
    for ax in axs[1:]:
        ax.set_ylim(0, top * 1.08)
    axs[1].set_ylabel(L("出口を通る汚れ (g/s)", "Load passing the outlet (g/s)"))
    savefig(fig, "arrival.svg")


def draw_depth():
    base = "shower_up_none"
    if not finished(base, "shower_even_none", "shower_down_none", *(where_case(w, base) for w in ("streets", "dirty"))):
        return
    d = np.linspace(0, 10, 201)
    fig, axs = plt.subplots(1, 2, figsize=(10.4, 4.0), sharey=True)
    fig.subplots_adjust(wspace=0.08)
    ax = axs[0]
    ax.plot(d, formula(d), color=C_INK, lw=1.4, ls=(0, (4, 2)), label=L("簡単な式(汚れが一様)", "Simple formula (even load)"))
    for town, txt in (("down", L("汚れの多い街区が下流", "Dirty blocks downstream")), ("even", L("汚れが一様", "Even load")),
                      ("up", L("汚れの多い街区が上流", "Dirty blocks upstream"))):
        ax.plot(d, share("outlet", f"shower_{town}_none", d), color=C_TOWN[town], lw=2, label=txt)
    ax.plot([1, 1], [37, 45], color="#ec4647", lw=5, solid_capstyle="butt", alpha=0.85,
            label=L("環境省の資料の目安", "Guide of the Ministry"))
    ax.set_title(L("(a) 出口に 1 つ置くとき", "(a) One tank at the outlet"))
    ax.set_ylabel(L("止まる汚れの割合 (%)", "Share of the load caught (%)"))
    ax = axs[1]
    names = {"outlet": L("町の出口(1 か所)", "Town outlet (1)"), "streets": L("すべての街路(20 か所)", "All streets (20)"),
             "dirty": L("汚れの多い街区の街路(4 か所)", "Dirty streets (4)")}
    for w in ("dirty", "streets", "outlet"):
        ax.plot(d, share(w, base, d), color=C_WHERE[w], lw=2, label=names[w])
        c = f"shower_up_{w}"
        if finished(c):
            ax.plot([mi.D_TANK], [100 * (1 - river(c) / river(base))], "o", ms=8, mfc=C_WHERE[w], mec="white", mew=1.5, zorder=5)
    ax.plot([], [], "o", ms=7, mfc=C_NOTE, mec="white", label=L("2.5 mm の貯留槽を置いた計算", "Runs with tanks of 2.5 mm"))
    ax.set_title(L("(b) 置き場所の比べ(汚れの多い街区が上流)", "(b) Places compared (dirty blocks upstream)"))
    for ax in axs:
        grid(ax)
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 100)
        ax.set_xlabel(L("貯留槽の容量(町全体の平均の深さ mm)", "Tank volume (mean depth over the town, mm)"))
        ax.legend(frameon=False, fontsize=8, loc="upper left" if ax is axs[1] else "lower right")
    savefig(fig, "depth.svg")


def draw_ratio():
    need = [f"shower_{t}_{k}" for t in ("up", "even") for k in ("none", "streetsmax", "dirtymax")]
    if not finished(*need):
        return
    h = np.linspace(1, 8, 57)
    fig, axs = plt.subplots(1, 2, figsize=(10.4, 3.6), sharey=True)
    fig.subplots_adjust(wspace=0.08)
    names = {"outlet": L("町の出口(1 か所)", "Town outlet (1)"), "streets": L("すべての街路(20 か所)", "All streets (20)"),
             "dirty": L("汚れの多い街区の街路(4 か所)", "Dirty streets (4)")}
    for ax, dep, tag in ((axs[0], mi.D_TANK, "(a)"), (axs[1], 1.0, "(b)")):
        for w in ("dirty", "streets", "outlet"):
            ax.plot(h, [ratio_share(w, k, dep) for k in h], color=C_WHERE[w], lw=2, label=names[w])
        for x, txt in ((RATIO_SS, L("SS", "SS")), (RATIO_ZN, L("亜鉛", "Zinc"))):
            ax.axvline(x, color=C_NOTE, lw=0.9, ls=(0, (2, 2)))
            ax.text(x - 0.08, 57, txt, color=C_NOTE, fontsize=8, ha="right", va="top")
        grid(ax)
        ax.set_xlim(1, 8)
        ax.set_ylim(0, 60)
        ax.set_xlabel(L("汚れの多い街区の、単位面積の汚れ(ほかの街区との比)", "Load per area of the dirty blocks (ratio to the others)"))
        ax.set_title(f"{tag} " + L(f"{dep:g} mm 分の貯留槽", f"Tank volume of {dep:g} mm"))
    axs[0].set_ylabel(L("止まる汚れの割合 (%)", "Share of the load caught (%)"))
    axs[1].legend(frameon=False, fontsize=8, loc="upper right")
    savefig(fig, "ratio.svg")


def draw_river():
    cases = [("none", L("貯留槽なし", "No tank")), ("outlet", L("町の出口", "Town outlet")),
             ("streets", L("すべての街路", "All streets")), ("dirty", L("汚れの多い街区の街路", "Dirty streets"))]
    if not finished(*(f"shower_up_{k}" for k, _ in cases)):
        return
    fig, axs = plt.subplots(1, 2, figsize=(10.4, 3.6))
    fig.subplots_adjust(wspace=0.17)
    for k, txt in cases:                                  # 貯留槽なしは、ほかの線と重なるので太い灰色で下に敷く
        t, q, w, _, _ = section(f"shower_up_{k}", 3)
        lw = 6 if k == "none" else 2
        axs[0].plot(t / 60, np.where(q > Q_MIN, w / np.maximum(q, 1e-9), np.nan), color=C_WHERE[k], lw=lw, label=txt)
        axs[1].plot(t / 60, w, color=C_WHERE[k], lw=lw, label=txt)
    for ax in axs:
        grid(ax)
        ax.set_xlim(10, 100)
        ax.set_ylim(0, None)
        ax.set_xlabel(L("時刻 (分)", "Time (min)"))
    axs[0].set_ylabel(L("川へ出る水の濃度 (mg/L)", "Concentration at the river (mg/L)"))
    axs[1].set_ylabel(L("川へ出る汚れ (g/s)", "Load to the river (g/s)"))
    axs[0].set_title(L("(a) 濃度", "(a) Concentration"))
    axs[1].set_title(L("(b) 1 秒あたりに出る汚れ", "(b) Load per second"))
    axs[1].legend(frameon=False, fontsize=8, loc="upper right")
    savefig(fig, "river.svg")


def draw_storms():
    rows = [("shower_up_none", L("夕立 20 mm / 1 時間(基準)", "Shower, 20 mm in 1 h (base)")),
            ("small_up_none", L("小さい雨 10 mm / 1 時間", "Small, 10 mm in 1 h")),
            ("gentle_up_none", L("ゆるい雨 20 mm / 3 時間", "Gentle, 20 mm in 3 h")),
            ("large_up_none", L("大きい雨 50 mm / 3 時間", "Large, 50 mm in 3 h")),
            ("shower_up_none_k200", L("係数 200 /m(細かい土砂)", "Coefficient 200 /m (fine sediment)")),
            ("shower_up_none_k37", L("係数 37 /m(観測の平均的な濃さ)", "Coefficient 37 /m (field average)"))]
    rows = [r for r in rows if finished(r[0], where_case("dirty", r[0]))]
    if len(rows) < 2:
        return
    fig, ax = plt.subplots(figsize=(8.0, 0.42 * len(rows) + 1.2))
    names = {"outlet": L("町の出口(1 か所)", "Town outlet (1)"), "dirty": L("汚れの多い街区の街路(4 か所)", "Dirty streets (4)")}
    for y, (c, _) in enumerate(rows):
        x = {w: float(share(w, c, mi.D_TANK)) for w in names}
        ax.plot(list(x.values()), [y, y], color="#c9c9c9", lw=2, zorder=1)
        for w, mk in (("outlet", "s"), ("dirty", "D")):
            ax.plot(x[w], y, mk, ms=8, mfc=C_WHERE[w], mec="white", mew=1.2, zorder=3, label=names[w] if y == 0 else None)
            left = x[w] == min(x.values())
            ax.text(x[w] + (-1.4 if left else 1.4), y, f"{x[w]:.0f}", ha="right" if left else "left", va="center", color=C_INK, fontsize=8)
    ax.set_yticks(range(len(rows)), [r[1] for r in rows])
    ax.tick_params(axis="y", length=0, labelcolor=C_INK)
    ax.set_ylim(len(rows) - 0.5, -0.6)
    ax.set_xlim(0, 80)
    grid(ax)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(L("2.5 mm 分の貯留槽で止まる汚れの割合 (%)", "Share of the load caught by tanks of 2.5 mm (%)"))
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    savefig(fig, "storms.svg")


def main():
    if "tables" in sys.argv[1:]:
        tables()
        return
    global plt, FIGSAVE
    plt, FIGSAVE = figure_tools()
    for f in (draw_setup, draw_maps, draw_arrival, draw_depth, draw_ratio, draw_river, draw_storms):
        f()


if __name__ == "__main__":
    main()
