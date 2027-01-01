#!/usr/bin/env python3
"""spill_intake: 計算結果のまとめ(図と数表)

  python3 plot_results.py          日本語の図(figs/)
  python3 plot_results.py en       英語の図(en/figs/)
  python3 plot_results.py tables   数表(標準出力。英語。README の表はこれを写したもの)

  setup.webp    川の水深と、工場・取水口・測る断面の場所、淵と瀬の断面と流速
  maps.webp     1 時間の流れ込みの濃度の分布の時間変化(流量 100 m3/s)
  arrival.svg   取水口の濃度の時間変化: 右岸・左岸と簡単な見積もり、流量による違い
  banks.svg     距離と、岸の濃度 / 川幅いっぱいに混ざったときの濃度。計算と横断の混合の理論、格子幅による違い
  mass.svg      流れ込んだ量と、水質基準を超える時間(取水を止める時間)
  release.svg   ダムの放流の有無による、右岸の取水口の濃度の違い(1 時間と 3 時間の流れ込み)
  wando.svg     ワンドの有無による違い: 断面の平均の濃度と実測の経験式、右岸の取水口の濃度

量の定義(数表と README):
  時刻          流れ込みの始まりからの分
  右岸・左岸    取水口のある断面で、岸から最も近い、水深 1.5 m 以上のセル(make_init.py の bank)
  混ざった濃度  物質が川幅いっぱいに混ざったときの濃度 = 流れ込む速さ / 川の流量
  岸の比        濃度の時間積分 / 混ざった濃度の時間積分(= 流し続けたときの濃度の比)
  重ね合わせ    川の流れが変わらないとき、濃度は流れ込む量に比例し、時刻をずらして足せる(superpose)。3 時間の流れ込みの濃度は、
                1 時間の計算を 1 時間ずつずらして足す。感度の計算(10 分間)は、10 分ずつずらして足して 1 時間の流れ込みにする
  基準を超える時間  濃度が LIMIT を超え始めてから、最後に下回るまで
  水の量        工場から断面までの、川の水の体積(終わりの時刻の水深から)
  横断の混合    断面の濃度の時間積分の、流量で測った位置 η(流れ込んだ岸で 0、対岸で 1)の平均から、理論解の無次元の距離 X を
                逆算する(mixing)
終わった計算の結果だけを扱う(H9999 がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_init as mi  # noqa: E402

EN = "en" in sys.argv[1:]
GRAV = 9.81
LIMIT = 0.02                                # 六価クロムの水道水質基準 (mg/L)
FLOWS = ("low", "normal", "high")
CACHE = {}


def L(ja, en):
    return en if EN else ja


# ---------------------------------------------------------------- 計算結果の読み取り
def rdir(case):
    return os.path.join(HERE, "result_" + case)


def finished(*cases):
    return all(os.path.isfile(os.path.join(rdir(c), "H9999.bil")) for c in cases)


def river(case):
    opt = mi.ALL[case]
    key = ("river", opt["dx"], opt["wando"])
    if key not in CACHE:
        CACHE[key] = mi.River(opt["dx"], opt["wando"])
    return CACHE[key]


def field(case, var, k):
    """分布(行 0 が上流 = 北)"""
    r = river(case)
    return np.fromfile(os.path.join(rdir(case), f"{var}{k:04d}.bil"), dtype=np.float32).reshape(r.ny, r.nx).astype(float)


def outputs(case):
    """分布の出力の番号と時刻 (min。流れ込みの始まりから)"""
    a = np.loadtxt(os.path.join(rdir(case), "FILENUMBER.csv"), comments="#", delimiter=",", usecols=(0, 2))
    a = a[a[:, 0] < 9000]
    return a[:, 0].astype(int), (a[:, 1] - mi.ALL[case]["spin"]) / 60.0


def csv(case, *path):
    return np.genfromtxt(os.path.join(rdir(case), *path), comments="#", delimiter=",")


def probes(case, s):
    """断面 s のセル(右岸から左岸へ)の (i, j)、時刻 (min)、濃度 (mg/L) [セル, 時刻]"""
    key = ("probes", case, s)
    if key not in CACHE:
        r, k = river(case), 0
        for q in mi.SECTIONS:
            cells = r.across(q)
            if q == s:
                break
            k += len(cells)
        a = [csv(case, "probes", f"probe{k + n + 1:04d}.csv") for n in range(len(cells))]
        CACHE[key] = np.array(cells), a[0][:, 1] - mi.ALL[case]["spin"] / 60.0, np.array([p[:, 11] for p in a])
    return CACHE[key]


def transect(case, s):
    """断面 s の測線の時刻 (min)、流量 (m3/s)、負荷 (g/s)"""
    a = csv(case, "fluxes", f"flux{mi.SECTIONS.index(s) + 1:04d}.csv")
    a = a[a[:, 2] > 1.0]                                         # 水がまだ流れていない初めの行を除く
    return a[:, 1] - mi.ALL[case]["spin"] / 60.0, a[:, 2], a[:, 6]


def bank(case, side, s=mi.S_INTAKE):
    """断面 s の右岸(R)か左岸(L)の時刻 (min) と濃度 (mg/L)"""
    cells, t, c = probes(case, s)
    n = [tuple(x) for x in cells.tolist()].index(river(case).bank(s, side))
    return t, c[n]


# ---------------------------------------------------------------- 読み取った値の計算
def superpose(t, c, dur, hours):
    """dur 秒間の流れ込みの濃度 c(t) を dur ずつずらして足し、hours 時間の流れ込みの濃度にする"""
    n, m = int(round(hours * 3600.0 / dur)), int(round(dur / 60.0 / (t[1] - t[0])))
    out = np.zeros(len(c) + (n - 1) * m)
    for k in range(n):
        out[k * m:k * m + len(c)] += c
    return t[0] + (t[1] - t[0]) * np.arange(len(out)), out


def over(t, c, limit=LIMIT):
    """濃度が limit を超え始める時刻と、最後に下回る時刻 (min)。超えなければ None"""
    k = np.nonzero(c > limit)[0]
    if not k.size:
        return None
    a, b = k[0], k[-1]
    t0 = float(np.interp(limit, [c[a - 1], c[a]], [t[a - 1], t[a]])) if a else float(t[0])
    if b + 1 == len(c):
        return t0, float("nan")
    return t0, float(np.interp(-limit, [-c[b], -c[b + 1]], [t[b], t[b + 1]]))


def length(t, c, limit=LIMIT):
    """基準を超える時間 (min)"""
    o = over(t, c, limit)
    return 0.0 if o is None else o[1] - o[0]


def dose(t, c):
    """濃度の時間積分 (mg/L·s)"""
    return float((c * np.gradient(t)).sum() * 60.0)


def flow(case):
    """物質が流れ込む間の川の流量 (m3/s)"""
    return mi.ALL[case]["q"]


def spilled(case):
    """流れ込んだ量 (g)"""
    return mi.RATE * mi.ALL[case]["dur"]


def volume(case, s):
    """工場から断面 s までの川(ワンドを除く)の水の量 (m3)"""
    r, h = river(case), field(case, "H", outputs(case)[0][-1])
    return float(h[r.wet & (np.abs(r.ng) <= 0.5 * mi.WIDTH) & (r.sg >= 0.0) & (r.sg <= s)].sum()) * r.dx ** 2


def pool_volume(case="wando"):
    """工場から取水口までのワンドの水の量 (m3)"""
    r, h = river(case), field(case, "H", outputs(case)[0][-1])
    return float(h[r.wet & (np.abs(r.ng) > 0.5 * mi.WIDTH) & (r.sg >= 0.0) & (r.sg <= mi.S_INTAKE)].sum()) * r.dx ** 2


def travel(case, t0, s=mi.S_INTAKE):
    """工場を時刻 t0 (min) に出た水が断面 s に届く時刻 (min) の見積もり: 川の流量の合計が、工場から断面までの水の量に達する時刻。
    水の量は、放流のない川(normal)の値を使う"""
    q = np.array(mi.flow(mi.ALL[case]), float)
    t = np.arange(t0, t0 + 600.0, 0.1)
    v = np.concatenate([[0.0], np.cumsum(np.interp(t, q[:, 0] - mi.ALL[case]["spin"] / 60.0, q[:, 1]))[:-1] * 6.0])
    return float(np.interp(volume("normal", s), v, t))


def centroid(t, x):
    """x(t) で重みをつけた時刻の平均 (min)"""
    return float((x * t).sum() / x.sum())


def ratio(case, s):
    """断面 s の、流量で測った位置 η(流れ込んだ岸から)と、岸の比(混ざった濃度に対する、濃度の時間積分の比)"""
    cells, t, c = probes(case, s)
    r, k = river(case), outputs(case)[0][-1]
    i, j = cells.T
    a = np.interp(s, r.s, r.ang)
    along = field(case, "u", k)[j, i] * np.sin(a) + field(case, "v", k)[j, i] * np.cos(a)            # 下流向きの流速(v は南が正)
    q = field(case, "H", k)[j, i] * np.maximum(along, 0.0)
    x = np.array([dose(t, v) for v in c]) * flow(case) / spilled(case)
    if mi.ALL[case]["side"] == "L":
        q, x = q[::-1], x[::-1]
    w = q / q.sum()
    return np.cumsum(w) - 0.5 * w, x, w


def theory(eta, x):
    """岸(η = 0)から流し続けたときの、混ざった濃度に対する比。x = ∫ ε h2 u ds / Q2(両岸で反射する拡散の級数)"""
    n = np.arange(-30, 31)[:, None]
    return np.exp(-(np.atleast_1d(eta)[None, :] - 2 * n) ** 2 / (4 * x)).sum(axis=0) / np.sqrt(np.pi * x)


def uniform(case):
    """一様な水路とみた簡単な見積もり: 平均の水深 (m)・流速 (m/s)・混合係数 0.6 h u* (m2/s)・取水口での同じ岸の比・川幅いっぱいに
    混ざるまでの距離 (km)"""
    r, h = river(case), field(case, "H", outputs(case)[0][-1])
    m = r.wet & (np.abs(r.ng) <= 0.5 * mi.WIDTH) & (r.sg >= 0.0) & (r.sg <= mi.S_INTAKE)
    d, u = float(h[m].mean()), flow(case) * mi.S_INTAKE / volume(case, mi.S_INTAKE)
    e = 0.6 * d * np.sqrt(GRAV) * mi.ALL[case]["rn"] * u / d ** (1.0 / 6.0)
    return d, u, e, float(np.sqrt(u * mi.WIDTH ** 2 / (np.pi * e * mi.S_INTAKE))), 0.4 * u * mi.WIDTH ** 2 / e / 1000.0


def mixing(case):
    """横断の混合: 断面ごとの (s, 計算から逆算した X, 混合係数を h u* としたときの X1, h u* の平均)。X / X1 = ε / (h u*)"""
    grid = np.logspace(-4, 1, 300)
    e = (np.arange(1000) + 0.5) / 1000
    mean = np.array([(theory(e, x) * e).mean() for x in grid])
    opt, r, k = mi.ALL[case], river(case), outputs(case)[0][-1]
    h, u, v = (field(case, n, k) for n in ("H", "u", "v"))
    speed = np.hypot(u, v)
    hus = h * speed * np.sqrt(GRAV) * opt["rn"] / np.maximum(h, 0.05) ** (1.0 / 6.0)              # h u*
    ds, x1, xh, out = 10.0, 0.0, 0.0, []
    for s in np.arange(ds, mi.S_INTAKE + 1.0, ds):
        m = r.wet & (np.abs(r.ng) <= 0.5 * mi.WIDTH) & (np.abs(r.sg - s + 0.5 * ds) <= max(0.5 * ds, 0.75 * r.dx))
        q = (h * speed)[m] / (h * speed)[m].sum()                          # 流量で平均する
        x1 += (q * (h ** 2 * speed * hus)[m]).sum() / flow(case) ** 2 * ds
        xh += (q * (h ** 2 * speed)[m]).sum() / flow(case) ** 2 * ds
        if s in mi.SECTIONS:
            eta, x, w = ratio(case, s)
            em = float((x * w * eta).sum() / (x * w).sum())
            out.append((s, float(np.interp(em, mean, grid)), x1, x1 / xh))
    return np.array(out)


def pools(case):
    """ワンド 1 つずつの (岸, 中心の s, 中のセル, 開口に接する本流のセル)"""
    r, w, out = river(case), mi.WANDO, []
    half = 0.5 * mi.WIDTH
    span = w["pitch"] - w["gap"]
    for sg, side in ((-1.0, "R"), (1.0, "L")):
        for a in np.arange(w["s0"], w["s1"] - w["pitch"] + 1.0, w["pitch"]):
            along = r.wet & (r.sg >= a) & (r.sg < a + span)
            inside = along & (sg * r.ng > half) & (sg * r.ng <= half + w["width"])
            front = along & (sg * r.ng <= half) & (sg * r.ng > half - 2.0 * r.dx)
            out.append((side, a + 0.5 * span, inside, front))
    return out


def exchange(case="wando"):
    """ワンドの平均の濃度 cd が dcd/dt = (cm - cd) / T に従うとみたときの滞留時間 T (min) と、k = 幅 / (T × 本流の平均の流速)。
    cm = 開口に接する本流のセルの濃度。分布の出力(10 分おき)の間を台形で積分し、最小二乗で決める。汚染の流れる右岸のワンドだけを使う"""
    r, (num, tm) = river(case), outputs(case)
    use = [(k, x) for k, x in zip(num, tm) if x >= 0.0]
    h = field(case, "H", num[-1])
    c = np.array([field(case, "C", k) for k, _ in use])
    m = np.array([x for _, x in use])
    speed = {}
    out = []
    for side, s, inside, front in pools(case):
        if side != "R":
            continue
        w = h[inside] / h[inside].sum()
        cd = (c[:, inside] * w).sum(axis=1)
        cm = (c[:, front] * h[front]).sum(axis=1) / h[front].sum()
        gap = 0.5 * ((cm - cd)[1:] + (cm - cd)[:-1]) * np.diff(m)
        k = (np.diff(cd) * gap).sum() / (gap ** 2).sum()                 # 1/T (1/min)
        main = r.wet & (np.abs(r.ng) <= 0.5 * mi.WIDTH) & (np.abs(r.sg - s) <= 0.5 * mi.WANDO["pitch"])
        u = flow(case) / (h[main].sum() * r.dx ** 2 / mi.WANDO["pitch"])
        out.append((side, s, 1.0 / k, mi.WANDO["width"] * k / 60.0 / u, h[inside].mean(), u))
    return out


def emptying(case="wando"):
    """右岸のワンドの、中心の s (m) と、平均の濃度が最大から 1/10 に下がるまでの時間 (min)。計算の間に下がらなければ nan"""
    num, tm = outputs(case)
    h, c = field(case, "H", num[-1]), np.array([field(case, "C", k) for k in num])
    out = []
    for side, s, inside, _ in pools(case):
        if side == "R":
            cd = (c[:, inside] * h[inside]).sum(axis=1) / h[inside].sum()
            n = int(cd.argmax())
            low = np.nonzero(cd[n:] < 0.1 * cd[n])[0]
            k = n + low[0] if low.size else 0
            out.append((s, np.interp(-0.1 * cd[n], -cd[k - 1:k + 1], tm[k - 1:k + 1]) - tm[n] if k else np.nan))
    return np.array(out)


def jobson(tp, rq=1.0):
    """60 余りの川のトレーサ試験から求めた経験式(Jobson 1996)。一瞬の流れ込みのピークが tp (min) で届くときの、先端の到達 (min)・
    単位ピーク濃度 (1/s。濃度 = これ × 量 / 流量)・先端からピークの 1/10 に下がるまでの時間 (min)。rq = 流量 / 年平均流量"""
    cup = 857.0e-6 * (tp / 60.0) ** (-0.760 * rq ** -0.079)
    return 0.890 * tp, cup, 2.0 / cup / 60.0


def empirical(tp, hours):
    """Jobson の経験式による、hours 時間の流れ込みの断面平均の濃度 ÷ 混ざった濃度の時刻 (min) と値。一瞬の流れ込みの濃度を、先端・
    ピーク・ピークの 1/10 に下がる時刻を直線で結ぶ三角形(面積 1。Kilpatrick・Taylor 1986 の近似)とみて、時間をずらして足す"""
    tl, cup, td = jobson(tp)
    t = np.arange(0.0, tl + td + 60.0 * hours + 30.0, 0.1)
    unit = np.interp(t, [tl, tp, tl + td], [0.0, 1.0, 0.0])
    unit /= unit.sum()
    n = int(round(600.0 * hours))
    s = np.concatenate([np.zeros(n), np.cumsum(unit)])
    return t, s[n:] - s[:-n]


# ---------------------------------------------------------------- 数表
def spill(case, side, hours):
    """hours 時間の流れ込み(1 時間に 100 kg)での、岸の濃度の時刻 (min) と濃度 (mg/L)。短い流れ込みの計算を重ね合わせる"""
    return superpose(*bank(case, side), mi.ALL[case]["dur"], hours)


def threshold(case, side, s=mi.S_INTAKE):
    """岸の濃度が基準に達する、流れ込みの速さ (kg/h)"""
    return 3.6 * flow(case) * LIMIT / against(case, side)[mi.SECTIONS.index(s)]


def row(t, c):
    """濃度の時系列の要約: 最大 (mg/L)・その時刻・基準を超え始める時刻・下回る時刻・その間 (min。丸めた 2 つの時刻の差)"""
    o = over(t, c)
    if o is None:
        return f"{c.max():.4f} at {t[c.argmax()]:.0f} min, never above the standard"
    return f"{c.max():.3f} at {t[c.argmax()]:.0f} min, above the standard {o[0]:.0f} - {o[1]:.0f} min ({round(o[1]) - round(o[0])} min)"


def tables():
    steady = [c for c in mi.ALL if finished(c) and not mi.ALL[c]["release"]]
    print("== Flow and mass balance: volume of water from the factory to the intake (m3), volume / flow (min), mean velocity (m/s), "
          "discharge at the intake section (m3/s), load that passed it / spilled mass, mean time of the load there (min)")
    for c in [k for k in mi.ALL if finished(k)]:
        v, q = volume(c, mi.S_INTAKE), flow(c)
        t, qq, w = transect(c, mi.S_INTAKE)
        print(f"  {c}: {v:.0f}, {v / q / 60:.1f}, {q * mi.S_INTAKE / v:.2f}, {qq[t < 0][-1]:.1f} -> {qq[-1]:.1f}, "
              f"{(w * np.gradient(t)).sum() * 60 / spilled(c):.3f}, {centroid(t, w) - mi.ALL[c]['dur'] / 120:.1f}")
    print("== Banks: concentration / fully mixed at the right and left bank (in brackets: theory with the mixing of the run), "
          "by the distance (km); mixing coefficient / (h u*) from the factory to the section, its value from the slope, the mean of h u* (m2/s), "
          "and the mixing coefficient / (mean velocity x grid spacing) down to the intake")
    for c in steady:
        m, out = mixing(c), []
        for s, x, x1, _ in m:
            eta, r, w = ratio(c, s)
            cells = [tuple(k) for k in probes(c, s)[0].tolist()]
            k = [cells.index(river(c).bank(s, b)) for b in "RL"]
            if mi.ALL[c]["side"] == "L":
                k = [len(cells) - 1 - n for n in k]
            th = theory(eta[k], x)
            out.append(f"{s / 1000:g}: {r[k[0]]:.2f} ({th[0]:.2f}) / {r[k[1]]:.3f} ({th[1]:.3f}) [{x / x1:.2f}]")
        u = flow(c) * mi.S_INTAKE / volume(c, mi.S_INTAKE)
        print(f"  {c}: " + ", ".join(out) + f"; slope {np.polyfit(m[:, 2], m[:, 1], 1)[0]:.2f}; {m[-1, 3]:.3f}; "
              f"{m[-1, 1] / m[-1, 2] * m[-1, 3] / (u * mi.ALL[c]['dx']):.3f}")
    print("== Simple estimate of the bank ratio at the intake (mixing 0.6 h u*): mean depth (m), mean velocity (m/s), mixing coefficient (m2/s); "
          "uniform channel: ratio at the same bank, distance of full mixing (km); with the shape of the river: ratio at the same and the far "
          "bank, shape factor (mixing of the river / uniform channel)")
    for c in [k for k in FLOWS if finished(k)]:
        d, u, e, a, far = uniform(c)
        x = 0.6 * mixing(c)[-1, 2]
        print(f"  {c}: {d:.2f}, {u:.2f}, {e:.3f}; {a:.2f}, {far:.1f}; {theory(0.0, x)[0]:.2f}, {theory(1.0, x)[0]:.2f}, "
              f"{x * u * mi.WIDTH ** 2 / (e * mi.S_INTAKE):.2f}")
    print("== Intakes, spill of 1 h (100 kg): fully mixed concentration (mg/L); bank / fully mixed; concentration while the spill lasts (mg/L); "
          "time above the standard (min); mass spilled in 1 h that reaches the standard (kg)")
    for c in steady:
        cm = mi.RATE / flow(c)
        for side in "RL":
            r = against(c, side)[-1]
            print(f"  {c} {side}: {cm:.3f}; {r:.3f}; {r * cm:.4f}; {row(*spill(c, side, 1.0))}; {threshold(c, side):.2f} kg")
    print("== Release from the dam, right and left intake")
    for c in ("release", "leak"):
        if finished(c):
            for side in "RL":
                print(f"  {c} {side}: {row(*bank(c, side))}; {dose(*bank(c, side)):.0f} mg/L s")
    if finished("normal"):
        print("  estimate by hand (the discharge added up to the volume of water in the reach), the end of the spill reaches the intakes: "
              + "; ".join(f"{h} h: {travel('normal', 60.0 * h):.0f} min, with the release {travel(c, 60.0 * h):.0f} min"
                          for h, c in ((1, "release"), (3, "leak"))))
        for side in "RL":
            for hours in (1.0, 3.0):
                print(f"  no release, {hours:g} h {side}: {row(*spill('normal', side, hours))}; {dose(*spill('normal', side, hours)):.0f} mg/L s")
    if finished("normal", "short"):
        for side in "RL":
            t, c = spill("short", side, 1.0)
            t2, c2 = bank("normal", side)
            k = (t2 > over(t2, c2)[0] + 15.0) & (t2 < over(t2, c2)[1] - 15.0)
            d = np.interp(t2[k], t, c) / c2[k] - 1.0
            print(f"  superposition of 10-min spills against the direct run, {side}: {100 * d.min():+.1f} to {100 * d.max():+.1f} % on the plateau, "
                  f"time above the standard {length(t, c) - length(t2, c2):+.2f} min, dose {dose(t, c) / dose(t2, c2):.4f} times")
    if finished("normal"):
        print("== Mass spilled in 1 h (kg) and the time above the standard (min): right bank, left bank | with side pools")
        for m in (5.0, 10.0, 20.0, 50.0, 100.0, 200.0, 500.0, 1000.0):
            print(f"  {m:g}: " + " | ".join(", ".join(f"{stop_time(c, b, 1.0, m)[0]:.0f}" for b in "RL")
                                           for c in ("normal", "wando") if finished(c)))
        print("== Monitoring stations: concentration (mg/L) while 100 kg/h flows in at 100 m3/s: right, left bank; spill (kg/h) that reaches the "
              "standard: right, left bank")
        for n, s in enumerate(mi.SECTIONS):
            r = [against("normal", b)[n] * mi.RATE / flow("normal") for b in "RL"]
            print(f"  {s / 1000:g} km: {r[0]:.3f}, {r[1]:.2g}; {threshold('normal', 'R', s):.2g}, {threshold('normal', 'L', s):.3g}")
        r = river("normal")
        cells, x = probes("normal", mi.S_INTAKE)[0], ratio("normal", mi.S_INTAKE)[1]
        print("== Across the section of the intakes, 100 m3/s: distance from the right bank (m): concentration / fully mixed")
        print("  " + ", ".join(f"{r.ng[j, i] + 0.5 * mi.WIDTH:.0f}: {v:.2f}" for (i, j), v in zip(cells, x)))
    if finished("wando"):
        e = exchange()
        print(f"== Side pools: water in the pools / in the river between the factory and the intake "
              f"{pool_volume() / volume('wando', mi.S_INTAKE):.2f}; residence time (min) median {np.median([x[2] for x in e]):.0f}, "
              f"range {min(x[2] for x in e):.0f} - {max(x[2] for x in e):.0f}; exchange coefficient k median {np.median([x[3] for x in e]):.3f}, "
              f"range {min(x[3] for x in e):.3f} - {max(x[3] for x in e):.3f}")
        e = emptying()
        print("  right-bank pools, distance from the factory (m): time from the highest concentration to 1/10 of it (min): "
              + ", ".join(f"{s:.0f}: {t:.0f}" for s, t in np.vstack([e[::6], e[-1:]])))
    print("== Section-mean concentration at the intake section: length of the spill (min), peak (mg/L), time above 1/10 of the peak (min)")
    for c in steady:
        t, q, w = transect(c, mi.S_INTAKE)
        print(f"  {c}: {mi.ALL[c]['dur'] / 60:.0f}, {(w / q).max():.4f}, {length(t, w / q, 0.1 * (w / q).max()):.0f}")
    print("== Formulas of Jobson (1996) with the volume / flow as the time of the peak: slug, first arrival (min), unit peak (1e-6 1/s), time "
          "from the first arrival to 1/10 of the peak (min); section mean of a spill of 10 min and of 1 h (triangle)")
    for c in [k for k in FLOWS if finished(k)]:
        tp = volume(c, mi.S_INTAKE) / flow(c) / 60.0
        tl, cup, td = jobson(tp)
        cm = mi.RATE / flow(c)
        t1, c1 = empirical(tp, 1.0 / 6.0)
        t2, c2 = empirical(tp, 1.0)
        print(f"  {c}: peak at {tp:.0f}; {tl:.0f}, {1e6 * cup:.0f}, {td:.0f}; 10 min: {cm * c1.max():.3f} mg/L, {length(t1, c1, 0.1 * c1.max()):.0f} min "
              f"above 1/10 of the peak; 1 h: {row(t2, cm * c2)}")


# ---------------------------------------------------------------- 図
# 色: 岸 = 橙(右岸。工場と同じ岸)・青(左岸。対岸)、簡単な見積もり・比べる相手 = 灰。流量の違いは、同じ色の濃淡と線の形
C_INK, C_NOTE, C_GRID, C_EST = "#191919", "#666666", "#e4e4e4", "#8f8f8f"
C_BANK = {"R": "#d9541a", "L": "#257de0"}
SHADE = {"R": {"low": "#7d2c06", "normal": "#d9541a", "high": "#f39a63"}, "L": {"low": "#0f4a96", "normal": "#257de0", "high": "#84b9f3"}}
WATER = ["#eef5fd", "#bcd9f8", "#7fb2ee", "#3f83d3", "#1757ac", "#0b2f63"]
OCHRES = ["#fff3e8", "#fdd9c2", "#f8a878", "#f47230", "#a83f0c", "#5e2003"]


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


def minutes(ax, end):
    """横軸を 0〜end 分にし、目盛を 1 時間ごとに打つ"""
    ax.set_xlim(0, end)
    ax.set_xticks(np.arange(0, end + 1, 60))


def plan(ax, r, a, **kw):
    """格子の分布を、流れが右へ向くように 90° 回して描く(横軸 = 北の端からの距離、縦軸 = 西の端からの距離。左岸が上)"""
    im = ax.imshow(a.T[::-1], extent=(0, r.ny * r.dx, 0, r.nx * r.dx), interpolation="nearest", aspect="equal", **kw)
    for k in ("top", "right", "left", "bottom"):
        ax.spines[k].set_visible(False)
    ax.set_yticks([])
    ax.set_xticks([])
    return im


def turned(r, s, n):
    """(s, n) の点の、plan の図の座標"""
    x, y = r.at(s, n)
    return r.ny * r.dx - y, x


def marks(ax, r, labels=True):
    """工場・取水口・測る断面を書き込む"""
    half = 0.5 * mi.WIDTH
    for s in mi.SECTIONS:
        a, b = turned(r, s, -half - 6), turned(r, s, half + 6)
        ax.plot([a[0], b[0]], [a[1], b[1]], color=C_NOTE, lw=0.7, ls=(0, (3, 2)))
        if labels and s < mi.S_INTAKE:
            c = turned(r, s, half + 12)
            lean = (c[0] - a[0]) / np.hypot(c[0] - a[0], c[1] - a[1])
            ax.text(c[0], c[1], f"{s / 1000:g} km", ha="left" if lean > 0.3 else "right" if lean < -0.3 else "center", va="bottom", fontsize=7.5,
                    color=C_NOTE)
    x, y = turned(r, 0.0, -half - 3)
    ax.plot([x], [y], "s", ms=8, color=C_INK, clip_on=False, zorder=5)
    for side, sg in (("R", -1), ("L", 1)):
        x, y = turned(r, mi.S_INTAKE, sg * (half + 3))
        ax.plot([x], [y], "^" if sg < 0 else "v", ms=8, color=C_BANK[side], mec="white", mew=0.8, clip_on=False, zorder=5)


def draw_setup():
    from matplotlib.colors import LinearSegmentedColormap
    r = river("normal")
    done = finished("normal")
    h = field("normal", "H", outputs("normal")[0][-1]) if done else np.maximum(mi.surface(r, 100.0) - r.z, 0.0)
    fig = plt.figure(figsize=(10.4, 5.0))
    gs = fig.add_gridspec(2, 3, height_ratios=(1.0, 1.75), hspace=0.42, wspace=0.28)
    ax = fig.add_subplot(gs[0, :])
    im = plan(ax, r, np.where(r.wet, h, np.nan), cmap=LinearSegmentedColormap.from_list("water", WATER), vmin=0, vmax=5.5)
    marks(ax, r)
    x, y = turned(r, 0.0, -0.5 * mi.WIDTH - 3)
    ax.text(x, y - 18, L("工場", "Factory"), ha="center", va="top", color=C_INK, fontsize=8.5)
    for side, sg, txt in (("R", -1, L("右岸の取水口(2 km 下流、工場と同じ岸)", "Right-bank intake (2 km, factory side)")),
                          ("L", 1, L("左岸の取水口(2 km 下流、対岸)", "Left-bank intake (2 km, far side)"))):
        x, y = turned(r, mi.S_INTAKE, sg * (0.5 * mi.WIDTH + 12))
        ytxt = r.nx * r.dx + 32 if sg > 0 else -28
        ax.annotate(txt, (x, y), xytext=(x, ytxt), ha="center", va="bottom" if sg > 0 else "top", color=C_INK, fontsize=8.5,
                    arrowprops=dict(arrowstyle="-", color=C_NOTE, lw=0.7, shrinkA=1, shrinkB=0))
    a, b = turned(r, mi.S_WEIR, -0.5 * mi.WIDTH), turned(r, mi.S_WEIR, 0.5 * mi.WIDTH)
    ax.plot([a[0], b[0]], [a[1], b[1]], color=C_INK, lw=3, solid_capstyle="butt", clip_on=False)
    ax.text(b[0] + 6, b[1] + 8, L("取水堰", "Weir"), ha="right", va="bottom", color=C_INK, fontsize=8.5)
    a, b = turned(r, mi.S_UP + 20, 0.0), turned(r, mi.S_UP + 190, 0.0)
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=C_INK, lw=1.4))
    x0 = 40.0
    ax.plot([x0, x0 + 200], [6, 6], color=C_INK, lw=2, clip_on=False)
    ax.text(x0 + 100, 12, "200 m", ha="center", va="bottom", fontsize=7.5, color=C_INK)
    ax.set_ylim(-60, r.nx * r.dx + 62)
    cb = fig.colorbar(im, ax=ax, orientation="vertical", shrink=0.75, pad=0.015, fraction=0.012)
    cb.set_label(L("水深 (m)", "Depth (m)"))
    ax.set_title(L("(a) 川の水深と、工場・取水口・測る断面(流れは左から右。流量 100 m³/s)",
                   "(a) Depth of the river, the factory, the intakes and the measured sections (flow from left to right, 100 m³/s)"), pad=8)
    for n, (s, name) in enumerate(((3.0 * mi.WAVE, L("(b) 淵(曲がりの頂点)の断面", "(b) Section at a pool (bend apex)")),
                                   (mi.S_INTAKE, L("(c) 瀬(取水口)の断面", "(c) Section at a riffle (intakes)")))):
        ax = fig.add_subplot(gs[1, n])
        nn = np.linspace(-0.5 * mi.WIDTH, 0.5 * mi.WIDTH, 200)
        ax.fill_between(nn + 0.5 * mi.WIDTH, -r.depth(np.full(200, s), nn) + mi.SLOPE * (mi.S_WEIR - s), 0.12, color="#d6e7fa", lw=0)
        ax.plot(nn + 0.5 * mi.WIDTH, -r.depth(np.full(200, s), nn) + mi.SLOPE * (mi.S_WEIR - s), color=C_INK, lw=1.6)
        grid(ax)
        ax.set_xlim(0, mi.WIDTH)
        ax.set_ylim(-5.6, 0.6)
        ax.set_xlabel(L("右岸からの距離 (m)", "Distance from the right bank (m)"))
        ax.set_title(name)
        if n == 0:
            ax.set_ylabel(L("堰の水位からの高さ (m)", "Height from the weir level (m)"))
    ax = fig.add_subplot(gs[1, 2])
    if done:
        for s, ls, name in ((3.0 * mi.WAVE, "-", L("淵", "Pool")), (mi.S_INTAKE, (0, (4, 2)), L("瀬", "Riffle"))):
            k = outputs("normal")[0][-1]
            sp, n = np.hypot(field("normal", "u", k), field("normal", "v", k)), np.arange(-30.0, 31.0, 4.0)      # 前後 30 m の、幅 4 m ごとの平均
            near = r.wet & (np.abs(r.sg - s) <= 30.0)
            ax.plot(n + 0.5 * mi.WIDTH, [sp[near & (np.abs(r.ng - x) <= 2.0)].mean() for x in n], color="#257de0", ls=ls, lw=2, label=name)
        ax.legend(frameon=False, fontsize=8, loc="lower center")
    grid(ax)
    ax.set_xlim(0, mi.WIDTH)
    ax.set_ylim(0, 0.95)
    ax.set_xlabel(L("右岸からの距離 (m)", "Distance from the right bank (m)"))
    ax.set_ylabel(L("流速 (m/s)", "Velocity (m/s)"))
    ax.set_title(L("(d) 水深平均の流速(100 m³/s)", "(d) Depth-averaged velocity (100 m³/s)"))
    savefig(fig, "setup.webp")


def legend_limit(ax, label=True):
    ax.axhline(LIMIT, color=C_INK, lw=0.9, ls=(0, (4, 3)), zorder=1)
    if label:
        ax.text(0.99, LIMIT * 1.12, L(f"水質基準 {LIMIT:g} mg/L", f"Standard, {LIMIT:g} mg/L"), transform=ax.get_yaxis_transform(), ha="right",
                va="bottom", fontsize=8, color=C_INK)


def draw_maps(case="normal", times=(20, 40, 60, 90, 120)):
    from matplotlib.colors import LinearSegmentedColormap, LogNorm
    if not finished(case):
        return
    r = river(case)
    num, tm = outputs(case)
    fig, axs = plt.subplots(len(times), 1, figsize=(10.4, 1.16 * len(times)))
    fig.subplots_adjust(hspace=0.26, right=0.9, left=0.02, top=0.94, bottom=0.02)
    x0, x1 = turned(r, -70.0, 0.0)[0], turned(r, mi.S_INTAKE + 70.0, 0.0)[0]
    for ax, t0 in zip(axs, times):
        k = int(num[np.argmin(np.abs(tm - t0))])
        c = field(case, "C", k)
        plan(ax, r, np.where(r.wet, 0.0, np.nan), cmap="Greys", vmin=-0.10, vmax=1.0)
        im = plan(ax, r, np.where(r.wet & (c > 0.002), c, np.nan), cmap=LinearSegmentedColormap.from_list("ochres", OCHRES),
                  norm=LogNorm(0.002, 2.0))
        marks(ax, r, labels=ax is axs[0])
        ax.set_xlim(x0, x1)
        ax.set_title(L(f"流れ込みの始まりから {t0} 分", f"{t0} min after the start of the spill"), fontsize=8.5, pad=12 if ax is axs[0] else 3)
    cb = fig.colorbar(im, cax=fig.add_axes((0.915, 0.2, 0.013, 0.6)), ticks=[0.002, 0.005, 0.02, 0.05, 0.2, 0.5, 2])
    cb.ax.set_yticklabels(["0.002", "0.005", L("0.02(基準)", "0.02 (standard)"), "0.05", "0.2", "0.5", "2"])
    cb.set_label(L("濃度 (mg/L)", "Concentration (mg/L)"))
    savefig(fig, "maps.webp")


def draw_arrival():
    have = [f for f in FLOWS if finished(f)]
    if "normal" not in have:
        return
    fig, axs = plt.subplots(1, 3, figsize=(10.4, 3.5), sharey=True)
    fig.subplots_adjust(wspace=0.08)
    for ax in axs:
        grid(ax)
        ax.set_yscale("log")
        ax.set_ylim(0.002, 2.0)
        legend_limit(ax, label=ax is axs[0])
        ax.set_xlabel(L("流れ込みの始まりからの時間 (分)", "Time from the start of the spill (min)"))
    names = {"R": L("右岸(工場と同じ岸)", "Right bank (factory side)"), "L": L("左岸(対岸)", "Left bank (far side)")}
    t0, q = volume("normal", mi.S_INTAKE) / flow("normal") / 60.0, mi.RATE / flow("normal")
    axs[0].plot([t0, t0, t0 + 60, t0 + 60], [1e-4, q, q, 1e-4], color=C_EST, lw=2, label=L("簡単な見積もり", "Simple estimate"))
    for side in "RL":
        t, c = bank("normal", side)
        axs[0].plot(t, np.maximum(c, 1e-5), color=C_BANK[side], lw=2, label=names[side])
    minutes(axs[0], 300)
    axs[0].legend(frameon=False, fontsize=8, loc="upper right")
    axs[0].set_title(L("(a) 流量 100 m³/s", "(a) 100 m³/s"))
    axs[0].set_ylabel(L("取水口の濃度 (mg/L)", "Concentration at the intake (mg/L)"))
    for ax, side, title in ((axs[1], "R", L("(b) 右岸の取水口、3 つの流量", "(b) Right-bank intake, three discharges")),
                            (axs[2], "L", L("(c) 左岸の取水口、3 つの流量", "(c) Left-bank intake, three discharges"))):
        for f in have:
            t, c = bank(f, side)
            ax.plot(t, np.maximum(c, 1e-5), color=SHADE[side][f], lw=2, label=f"{flow(f):g} m³/s")
        ax.legend(frameon=False, fontsize=8, loc="upper right")
        minutes(ax, 360)
        ax.set_title(title)
    savefig(fig, "arrival.svg")


def against(case, side):
    """断面ごとの岸の比(岸の濃度の時間積分 / 混ざった濃度の時間積分)"""
    return np.array([dose(*bank(case, side, s)) for s in mi.SECTIONS]) * flow(case) / spilled(case)


def draw_banks():
    if not finished("normal"):
        return
    fig, axs = plt.subplots(1, 2, figsize=(10.4, 4.0), sharey=True)
    fig.subplots_adjust(wspace=0.08)
    ax, m = axs[0], mixing("normal")
    grid(ax)
    s = np.linspace(100.0, 2200.0, 60)
    x1 = np.interp(s, np.concatenate([[0.0], m[:, 0], [2500.0]]), np.concatenate([[0.0], m[:, 2], [m[-1, 2] * 1.25]]))
    for eta, side in ((0.02, "R"), (0.98, "L")):
        lo, mid, hi = (np.array([theory(eta, a * x)[0] for x in x1]) for a in (0.3, 0.6, 1.0))
        ax.fill_between(s / 1000, lo, hi, color=C_BANK[side], alpha=0.16, lw=0)
        ax.plot(s / 1000, mid, color=C_BANK[side], lw=1.2, ls=(0, (4, 2)))
        ax.plot(np.array(mi.SECTIONS) / 1000, against("normal", side), "o", ms=8, color=C_BANK[side], mec="white", mew=1.0)
    ax.text(0.98, against("normal", "R")[-1] * 1.45, L("右岸(工場と同じ岸)", "Right bank (factory side)"), transform=ax.get_yaxis_transform(),
            ha="right", va="bottom", color=C_INK, fontsize=8.5)
    ax.text(0.98, against("normal", "L")[-1] / 2.6, L("左岸(対岸)", "Left bank (far side)"), transform=ax.get_yaxis_transform(), ha="right",
            va="top", color=C_INK, fontsize=8.5)
    ax.plot([], [], "o", ms=8, color=C_NOTE, mec="white", mew=1.0, label=L("計算", "Computed"))
    ax.plot([], [], color=C_NOTE, lw=1.2, ls=(0, (4, 2)), label=L("理論(混合係数 0.6 h u*)", "Theory (mixing coefficient 0.6 h u*)"))
    ax.fill_between([], [], color=C_NOTE, alpha=0.16, lw=0, label=L("理論(蛇行する川の範囲 0.3〜1.0 h u*)", "Theory (meandering rivers, 0.3 to 1.0 h u*)"))
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.set_title(L("(a) 計算と理論", "(a) Computed and theory"))
    ax.set_ylabel(L("岸の濃度 / 混ざった濃度", "Concentration at the bank / fully mixed"))
    ax = axs[1]
    grid(ax)
    for c, color, mark, ls in (("fine", "#0b2f63", "o", "-"), ("short", "#1757ac", "^", "-"), ("coarse8", "#3f83d3", "s", "-"), ("coarse16", "#7fb2ee", "D", "-"),
                               ("coarse8_flux0", C_NOTE, "s", (0, (4, 2)))):
        if finished(c):
            name = L(f"格子 {mi.ALL[c]['dx']:g} m", f"Grid {mi.ALL[c]['dx']:g} m") + ("" if mi.ALL[c]["flux"] else L("、f_scalar_flux = 0", ", f_scalar_flux = 0"))
            for side in "RL":
                ax.plot(np.array(mi.SECTIONS) / 1000, np.maximum(against(c, side), 1e-6), marker=mark, ms=7, color=color, mec="white", mew=1.0, lw=1.6, ls=ls,
                        label=name if side == "R" else None)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.set_title(L("(b) 格子幅による違い", "(b) Effect of the grid spacing"))
    for ax in axs:
        ax.axhline(1.0, color=C_EST, lw=1.2, zorder=1)
        ax.set_yscale("log")
        ax.set_ylim(1e-3, 20)
        ax.set_xlim(0, 2.2)
        ax.set_xticks([0, 0.5, 1, 1.5, 2])
        ax.set_xticklabels(["0", "0.5", "1", "1.5", "2"])
        ax.set_xlabel(L("工場からの距離 (km)", "Distance from the factory (km)"))
    savefig(fig, "banks.svg")


def stop_time(case, side, hours, mass):
    """mass (kg) が hours 時間で流れ込んだときの、基準を超える時間 (min)"""
    t, c = spill(case, side, hours)
    return np.array([length(t, c * m / (hours * mi.RATE * 3.6)) for m in np.atleast_1d(mass)])


def draw_mass():
    have = [c for c in ("normal", "wando") if finished(c)]
    if "normal" not in have:
        return
    fig, ax = plt.subplots(figsize=(6.6, 4.0))
    grid(ax)
    for case, ls in (("normal", "-"), ("wando", (0, (5, 2)))):
        if case not in have:
            continue
        for side in "RL":
            name = {"R": L("右岸", "Right bank"), "L": L("左岸", "Left bank")}[side] + (L("、ワンドのある川", ", river with side pools") if case == "wando" else "")
            m0 = 3.6 * mi.RATE * LIMIT / spill(case, side, 1.0)[1].max()          # 最大の濃度が基準に達する量 (kg)
            m = np.concatenate([m0 * (1.0 + np.logspace(-5, -1, 40)), np.geomspace(1.1 * m0, 1000.0, 200)])
            ax.plot(np.append(m0, m), np.append(0.0, stop_time(case, side, 1.0, m)), color=C_BANK[side], ls=ls, lw=2, label=name)
    ax.set_xscale("log")
    ax.set_xlim(1, 1000)
    ax.set_ylim(0, None)
    ax.yaxis.set_major_locator(plt.MultipleLocator(60 if "wando" in have else 10))
    ax.set_xlabel(L("1 時間に流れ込んだ量 (kg)", "Mass spilled in 1 h (kg)"))
    ax.set_ylabel(L("基準を超える時間 (分)", "Time above the standard (min)"))
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    savefig(fig, "mass.svg")


def draw_release():
    if not finished("normal", "release", "leak"):
        return
    fig, axs = plt.subplots(1, 2, figsize=(10.4, 3.5), sharey=True)
    fig.subplots_adjust(wspace=0.08)
    for ax, base, rel, title in (
            (axs[0], bank("normal", "R"), bank("release", "R"), L("(a) 流れ込み 1 時間(放流の前に止まる)", "(a) Spill of 1 h (ends before the release)")),
            (axs[1], spill("normal", "R", 3.0), bank("leak", "R"), L("(b) 流れ込み 3 時間(放流の間も続く)", "(b) Spill of 3 h (goes on during the release)"))):
        grid(ax)
        ax.set_yscale("log")
        ax.set_ylim(0.002, 2.0)
        minutes(ax, 300)
        ax.axvline(60.0, color=C_NOTE, lw=1.0, ls=(0, (1, 2)))
        ax.text(57.0, 1.6, L("放流の始まり", "Start of\nthe release"), ha="right", va="top", fontsize=8, color=C_INK)
        legend_limit(ax, label=ax is axs[0])
        ax.plot(base[0], np.maximum(base[1], 1e-5), color=C_EST, lw=2, label=L("放流なし(100 m³/s)", "No release (100 m³/s)"))
        ax.plot(rel[0], np.maximum(rel[1], 1e-5), color=C_BANK["R"], lw=2, label=L("放流あり(100 → 200 m³/s)", "Release (100 → 200 m³/s)"))
        ax.set_title(title)
        ax.set_xlabel(L("流れ込みの始まりからの時間 (分)", "Time from the start of the spill (min)"))
    axs[0].set_ylabel(L("右岸の取水口の濃度 (mg/L)", "Concentration at the right-bank intake (mg/L)"))
    axs[0].legend(frameon=False, fontsize=8, loc="upper right")
    savefig(fig, "release.svg")


def draw_wando():
    if not finished("normal", "wando"):
        return
    fig, axs = plt.subplots(1, 2, figsize=(10.4, 3.6), sharey=True)
    fig.subplots_adjust(wspace=0.08)
    for ax in axs:
        grid(ax)
        ax.set_yscale("log")
        ax.set_ylim(0.002, 2)
        minutes(ax, 480)
        legend_limit(ax)
        ax.set_xlabel(L("流れ込みの始まりからの時間 (分)", "Time from the start of the spill (min)"))
    t, c = empirical(volume("normal", mi.S_INTAKE) / flow("normal") / 60.0, 1.0)
    axs[0].plot(t, np.maximum(c * mi.RATE / flow("normal"), 1e-6), color=C_INK, lw=1.4, ls=(0, (4, 2)),
                label=L("川の実測の経験式(Jobson 1996)", "Formulas from river tests (Jobson 1996)"))
    for case, color, name in (("normal", C_EST, L("ワンドのない川", "River without side pools")), ("wando", C_BANK["R"], L("ワンドのある川", "River with side pools"))):
        t, q, w = transect(case, mi.S_INTAKE)
        axs[0].plot(t, np.maximum(w / q, 1e-6), color=color, lw=2, label=name)
        t, c = bank(case, "R")
        axs[1].plot(t, np.maximum(c, 1e-6), color=color, lw=2, label=name)
    axs[0].set_ylabel(L("濃度 (mg/L)", "Concentration (mg/L)"))
    axs[0].set_title(L("(a) 取水口の断面の平均の濃度", "(a) Mean concentration in the section of the intakes"))
    axs[0].legend(frameon=False, fontsize=8, loc="upper right")
    axs[1].set_title(L("(b) 右岸の取水口の濃度", "(b) Concentration at the right-bank intake"))
    savefig(fig, "wando.svg")


def main():
    global plt, FIGSAVE
    plt, FIGSAVE = figure_tools()
    draw_setup()
    draw_maps()
    draw_arrival()
    draw_banks()
    draw_mass()
    draw_release()
    draw_wando()


if __name__ == "__main__":
    if "tables" in sys.argv[1:]:
        tables()
    else:
        main()
