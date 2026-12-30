#!/usr/bin/env python3
"""debris_dam の図と数表(事前に make run で全ケースを計算しておく。計算結果のないケースは飛ばす)。

入口(README.md。ほかに sequence.webp と hydro.svg も載せる):
  figs/setup.webp       地形(本川・盆地・支流・崩壊斜面・集落)と縦断(入力だけ。計算結果を使わない)
前半(天然ダムの形成と湛水。formation.md):
  figs/sequence.webp    基本ケースの経過(崩壊の前 → 土石流 → せき止め → 湛水)
  figs/series.svg       基本ケースの時系列(雨と崩壊、土砂の行き先、湖の水位と堤体の高さ、流量)
  figs/formation.webp   堤体のできかたの比較(間隙水の扱い・斜面安定判定の選択子・判定する深さ・格子間隔)
  figs/fill.svg         湛水の比較(盆地の幅・粒径・仮排水路): 湖の水位、堤体の縦断、集落の流量
後半(越流・決壊・下流の洪水。breach.md。前半の保存から続けた計算):
  figs/breach_seq.webp  基本ケースの決壊の経過(越流の前 → 越流 → ピーク → 計算の終わり)
  figs/hydro.svg        基本ケースの決壊の時系列(湖の水位と天端、流量)
  figs/profile.svg      基本ケースの本川の縦断(堤体と水面の変化)
  figs/village.webp     集落の最大流動深と家屋の破壊率
  figs/spread.svg       流入量を少し変えた計算(結果の幅)と、決壊口の横断形
  figs/conditions.svg   条件を変えた決壊の流量(湛水量・流入量・粒径と侵食係数・土砂を運ぶ式)
  figs/breach_sum.svg   ピーク流量と立ち上がりの時間、経験式との比較
  figs/mixed.webp       粒度の幅を持つ堤体の決壊と、決壊のあとの 3 時間
数表(標準出力): 各ケースの指標。formation.md・breach.md の表と、README.md の要約の値はここから写す。
引数 en で英語ラベル版を en/figs/ に描く(データと描画処理は共通)。
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patheffects
from matplotlib.colors import LightSource, ListedColormap

import make_init as M

EN = "en" in sys.argv[1:]


def T(ja, en):
    return en if EN else ja


FIGDIR = "en/figs" if EN else "figs"
matplotlib.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False
os.makedirs(FIGDIR, exist_ok=True)


def _find_figsave():
    """test/Scripts/figsave.py を親のディレクトリからたどって import する(見つからなければ None)。"""
    d = os.path.dirname(os.path.abspath(__file__))
    while True:
        p = os.path.join(d, "test", "Scripts")
        if os.path.isfile(os.path.join(p, "figsave.py")):
            sys.path.insert(0, p)
            import figsave
            return figsave
        if os.path.dirname(d) == d:
            return None
        d = os.path.dirname(d)


FIGSAVE = _find_figsave()


def save(fig, name, dpi=130):
    """図を保存して閉じる(.svg か可逆の .webp。figsave.py が見つからなければ .png)。"""
    path = os.path.join(FIGDIR, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=dpi, bbox_inches="tight")
    else:
        path = os.path.splitext(path)[0] + ".png"
        fig.savefig(path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    print("wrote", os.path.relpath(path))


CSTAR = 1.0 - M.LAMBDA
GRAV = 9.8
TERRAIN = ListedColormap(plt.get_cmap("gist_earth")(np.linspace(0.35, 0.95, 256)))
COL = {"water": "#1f5f8b", "dep": "#8b4a10", "mix": "#c0392b", "rain": "#4a7fb5", "crest": "#5b3a1a"}
T_CMP = 28.0         # 堤体のできかたを比べる時刻(分。崩壊の 17 分半後)
T_LATE = 50.0        # 越流の開始から、残った堤体の高さと湖の水位を比べるまでの時間(分)
FORM = ("base", "wet0", "wet2", "slide0", "noflow0", "dmax15", "g5")
FILL = ("fill_small", "base", "fill_large", "fill_d10", "fill_mix10")
NEXT = {"base": "breach", "fill_small": "breach_small", "fill_large": "breach_large", "fill_d10": "breach_d10cm",
        "fill_mix10": "breach_mix10"}       # 前半のケース → 続けて決壊まで計算した後半のケース
SPREAD = ("breach_m1", "breach_eps", "breach_p1")
CONDS = ("breach", "breach_small", "breach_large", "breach_q20", "breach_q80", "breach_d10cm", "breach_mix10",
         "breach_mix10_sel2", "breach_delte", "breach_nofluv", "breach_imm0")
LAB = {   # ケースの呼び名
    "base": ("基本", "base"), "drain": ("仮排水路", "drain pipe"),
    "wet0": ("間隙水を連行しない(f_dbwet = 0)", "no pore-water entrainment (f_dbwet = 0)"),
    "wet2": ("保持水を授受しない(f_dbwet = 2)", "no retained water (f_dbwet = 2)"),
    "slide0": ("安定判定の選択子なし", "no stability options"),
    "noflow0": ("濃い混合体の下も判定", "judged under a dense mixture"),
    "dmax15": ("slide_dmax = 1.5 m", "slide_dmax = 1.5 m"), "g5": ("5 m 格子", "5 m grid"),
    "fill_small": ("盆地なし(峡谷だけ)", "no basin (gorge only)"), "fill_large": ("盆地 300 m", "basin 300 m"),
    "fill_d10": ("粒径 10 cm", "grain 10 cm"), "fill_mix10": ("粒度の幅(1・5・40 cm)", "graded (1, 5, 40 cm)"),
    "breach": ("基本", "base"),
    "breach_small": ("湛水量 小(盆地なし)", "small lake (no basin)"),
    "breach_large": ("湛水量 大(盆地 300 m)", "large lake (basin 300 m)"),
    "breach_q20": ("流入 20 m³/s", "inflow 20 m³/s"), "breach_q80": ("流入 80 m³/s", "inflow 80 m³/s"),
    "breach_d10cm": ("粒径 10 cm", "grain 10 cm"),
    "breach_mix10": ("粒度の幅(1・5・40 cm)", "graded (1, 5, 40 cm)"),
    "breach_mix10_sel2": ("粒度の幅、f_dbsel = 2", "graded, f_dbsel = 2"),
    "breach_delte": ("侵食係数 δe = 0.0001", "erosion coefficient δe = 0.0001"),
    "breach_nofluv": ("掃流砂なし", "no bed load"),
    "breach_imm0": ("緩勾配の式なし(f_dbimm = 0)", "no gentle-slope law (f_dbimm = 0)"),
    "after_one": ("粒径 10 cm、掃流砂だけ", "grain 10 cm, bed load only"),
    "after_mix": ("粒度の幅(1・5・40 cm)、掃流砂だけ", "graded (1, 5, 40 cm), bed load only"),
}


def lab(name):
    """ケースの呼び名。流入量を少し変えたケース(SPREAD)は、流入量と基本ケースからの差で呼ぶ。"""
    if name in SPREAD:
        q = M.case_inflow(name)
        pc = f"{(q / M.Q_BASE - 1.0) * 100.0:+.5f}".rstrip("0").rstrip(".").replace("-", "−")
        return T(f"流入 {q:g} m³/s({pc} %)", f"inflow {q:g} m³/s ({pc} %)")
    return T(*LAB[name])


# ---------------------------------------------------------------- 読み込み
class Case:
    """1 ケースの結果(分布は bil、時系列は計測点・流量測線の CSV)。後半のケースは、再開の元のケース(src)を
    たどって、前半から続けたフレームと時系列を返す(chain・at・full_hydro)。時刻は計算の開始(0 分)からの時刻。"""

    def __init__(self, name, src=None):
        self.name = name
        cfg = M.CASES[name]
        self.src = src
        self.t0 = float(cfg["t0"])
        self.qin = M.case_inflow(name)
        self.rdir = f"result_{name}"
        self.g, self.x, self.y, self.z0, self.sd0 = M.fields(cfg["geom"])   # z0: はじめの地盤(堤体のない地形)
        self.dx = self.g["dx"]
        self.nx, self.ny, self.xc, self.yc = M.grid(self.dx)
        self.slab = M.slab_mask(self.x, self.y)
        self.ok = os.path.exists(f"{self.rdir}/Z9998.bil")
        self.frames = []
        if self.ok:
            for ln in open(f"{self.rdir}/FILENUMBER.csv"):
                if ln.startswith("#"):
                    continue
                a = ln.split(",")
                if int(a[0]) < 9000:
                    self.frames.append((int(a[0]), float(a[2])))
        self._hyd = None
        self._full = None

    def root(self):
        """前半のケース(再開の元をたどった先)。"""
        return self if self.src is None else self.src.root()

    def bil(self, name):
        return np.fromfile(f"{self.rdir}/{name}.bil", dtype="<f4").reshape(self.ny, self.nx).astype(float)

    def frame(self, key, k):
        return self.bil(f"{key}{k:04d}")

    def has(self, key, k):
        return os.path.exists(f"{self.rdir}/{key}{k:04d}.bil")

    def nearest(self, tmin):
        """このケースのフレームのうち、時刻 tmin (分) に最も近いもの (番号, 時刻 s)。"""
        return min(self.frames, key=lambda f: abs(f[1] - 60.0 * tmin))

    def chain(self):
        """前半から続けたフレームの並び [(ケース, 番号, 時刻 s)]。元のケースのフレームは、このケースの始まりより前だけ。"""
        out = [] if self.src is None else [f for f in self.src.chain() if f[2] < self.t0 - 1.0]
        return out + [(self, k, t) for k, t in self.frames]

    def at(self, tmin):
        """前半から続けたフレームのうち、時刻 tmin (分) に最も近いもの (ケース, 番号, 時刻 s)。"""
        return min(self.chain(), key=lambda f: abs(f[2] - 60.0 * tmin))

    def csv(self, kind, n):
        rows = []
        sub = {"flux": "fluxes", "probe": "probes"}[kind]
        for ln in open(f"{self.rdir}/{sub}/{kind}{n:04d}.csv"):
            if ln.startswith("#") or not ln.strip():
                continue
            try:
                rows.append([float(v) for v in ln.replace(",", " ").split()])
            except ValueError:
                pass
        m = min(len(r) for r in rows)
        return np.array([r[:m] for r in rows])

    def hydro(self):
        """このケースの時系列 (時刻 分, 堤体の直下 x = 1100 m の流量, 集落 x = 2400 m の流量, 湖の水位 = x = 800 m の
        水位)。x = 800 m は堤体のすぐ上流で、せき止めの前は川の水位、湖が引いたあとは残った水たまりの水位になる。"""
        if self._hyd is None:
            f2, f4, p1 = self.csv("flux", 2), self.csv("flux", 4), self.csv("probe", 2)
            n = min(len(f2), len(f4), len(p1))
            self._hyd = (f2[:n, 1], f2[:n, 2], f4[:n, 2], p1[:n, 2] + p1[:n, 3])
        return self._hyd

    def full_hydro(self):
        """前半から続けた時系列(元のケースの時系列は、このケースの始まりより前だけ)。"""
        if self._full is None:
            own = self.hydro()
            if self.src is None:
                self._full = own
            else:
                prev = self.src.full_hydro()
                keep = prev[0] < own[0][0] - 1.0e-6
                self._full = tuple(np.concatenate([p[keep], o]) for p, o in zip(prev, own))
        return self._full

    def inflow(self):
        """上流端の流量測線(x = 80 m)の時系列 (時刻 分, 流量)。前半から続ける。"""
        f1 = self.csv("flux", 1)
        t, q = f1[:, 1], f1[:, 2]
        if self.src is not None:
            tp, qp = self.src.inflow()
            keep = tp < t[0] - 1.0e-6
            t, q = np.concatenate([tp[keep], t]), np.concatenate([qp[keep], q])
        return t, q

    # ---- 地形から求める量
    def band(self):
        """本川の谷底と谷壁の脚の帯(盆地は広がった谷底を含む)。"""
        return (self.y > -(M.WG / 2 + 30.0)) & (self.y < M.WG / 2 + 30.0 + M.basin_north(self.x, self.g["wb"]))

    def thalweg(self, z):
        """本川の縦断: 各 x で、谷を横切る向きの最低の地盤高(谷底と、堆積で埋まった谷壁の脚を含む)。"""
        return np.where(self.band(), z, 1.0e9).min(axis=0)

    def thalweg_cells(self, z):
        """谷筋のセル: 各 x で、本川の帯の中の最も低いセルの行番号。"""
        return np.where(self.band(), z, 1.0e9).argmin(axis=0)

    def dam(self, z):
        """堤体の天端: 縦断(各 x の最低点)の元の河床からの高さが最大の点。戻り値は (x, 天端の標高, 高さ)。"""
        prof = self.thalweg(z)
        prof0 = self.thalweg(self.z0)
        seg = (self.xc > M.XT - 150.0) & (self.xc < M.XT + 250.0)
        rise = np.where(seg, prof - prof0, -1.0)
        i = int(np.argmax(rise))
        return self.xc[i], prof[i], rise[i]

    def storage(self, z, level, xdam):
        """湛水量: 堤体の天端より上流で、水位 level の下にある谷の体積 (m³)。"""
        up = (self.x < xdam) & (self.y < M.WG / 2 + 30.0 + M.basin_north(self.x, self.g["wb"]) + 60.0)
        return float(np.clip(level - z, 0.0, None)[up].sum() * self.dx ** 2)


def load():
    """全ケースを、元のケースから順に読む。戻り値は {名前: Case}(計算結果のないケースも含む)。"""
    cases = {}
    for n in M.order():
        src = M.CASES[n]["src"]
        cases[n] = Case(n, cases.get(src))
    return cases


def series(c):
    """フレームごとの量(時刻 分、崩積土の残り、本川・支流の堆積、流動中の固体、堤体の高さ・天端・位置)。"""
    area = c.dx * c.dx
    main = c.y < M.WG / 2
    out = []
    for k, t in c.frames:
        z = c.frame("Z", k)
        sd = c.frame("Sd", k)
        hs = c.frame("Hs", k)
        dz = z - c.z0
        xd, zc, hd = c.dam(z)
        out.append((t / 60.0, sd[c.slab].sum() * area,
                    dz[main & (dz > 0)].sum() * area,
                    dz[~main & ~c.slab & (dz > 0)].sum() * area,
                    hs.sum() * area / CSTAR, hd, zc, xd))
    return np.array(out)


def metrics(c):
    """せき止め・越流・決壊の指標(前半から続けた時系列で数える)。時刻は分、流量は m³/s、標高は m。値のない項目は None。
    堤体の高さ・天端・湛水量は、前半の終わり(保存の時点)の地形で数える。"""
    t, q2, q4, lake = c.full_hydro()
    root = c.root()
    qin = c.qin
    m = dict(qin=qin, tblk=None, tov=None, tpk=None, qpk=None, qpk_v=None, rise=None, lake_max=None, drop10=None,
             hdam0=None, zc0=None, xdam=None, vlake=None, hdam1=None, lake1=None, t1=None)
    blocked = (t > 5.0) & (q2 < 0.1 * root.qin)                # せき止めで下流の流量がほぼ 0 になる
    if not blocked.any():
        return m
    i0 = int(np.argmax(blocked))
    m["tblk"] = t[i0]
    zr = root.bil("Z9998")                                      # 前半の終わり(保存の時点)の地形
    xd, zc, hd = root.dam(zr)
    m.update(hdam0=hd, zc0=zc, xdam=xd, vlake=root.storage(zr, zc, xd))
    m["lake_max"] = lake[i0:].max()
    over = (np.arange(len(t)) > i0) & (q2 > 0.25 * qin)        # 越流で下流の流量が戻る
    if not over.any():
        return m
    iov = int(np.argmax(over))
    m["tov"] = t[iov]
    ipk = iov + int(np.argmax(q2[iov:]))
    m.update(tpk=t[ipk], qpk=q2[ipk], qpk_v=q4[iov:].max())
    eq = (np.arange(len(t)) >= iov) & (q2 >= qin)              # 流出が流入を超える
    if eq.any():
        m["rise"] = t[ipk] - t[int(np.argmax(eq))]
    n10 = int(round(10.0 / (t[1] - t[0])))
    if len(t) > iov + n10:
        m["drop10"] = float((lake[iov:-n10] - lake[iov + n10:]).max())
    cc, k1, t1 = c.at(m["tov"] + T_LATE)                       # 越流の開始から T_LATE 分後(計算がそれより短ければ終わり)
    m.update(t1=t1 / 60.0, hdam1=cc.dam(cc.frame("Z", k1))[2], lake1=lake[int(np.argmin(np.abs(t - t1 / 60.0)))])
    return m


def dip_ratio(c, m):
    """決壊の途中の流量の落ち込み: 越流の開始からピークまでの間の、(流量)/(それまでの最大の流量)の最小。
    0.5 より小さければ、流量がいったん半分以下に落ちてからピークになった(決壊口がふさがれた)ことを表す。"""
    if m["tov"] is None:
        return None
    t, q2, q4, lake = c.full_hydro()
    seg = q2[(t >= m["tov"]) & (t <= m["tpk"])]
    run = np.maximum.accumulate(seg)
    ok = run >= 2.0 * c.qin                      # 流量が流入量の 2 倍を超えてから数える
    return float((seg[ok] / run[ok]).min()) if ok.any() else 1.0


def costa(v, h):
    """Costa (1988) の経験式のピーク流量 Q = 181 (V h / 10⁶)^0.43(土木研究所 2008 の引用による)。"""
    return 181.0 * (v * h / 1.0e6) ** 0.43


def tabata(h, qin, slope=M.S0, width=M.WG):
    """田畑らの式のピーク流量(土木研究所 2008 の表記のとおり。q/q_in = 0.542 [(g h³)^0.5 / (tanθ q_in 1000)]^0.565、
    q・q_in は単位幅の流量 m²/s)。谷底幅 width を掛けて m³/s で返す。"""
    q_in = qin / width
    return 0.542 * ((GRAV * h ** 3) ** 0.5 / (slope * q_in * 1000.0)) ** 0.565 * q_in * width


def ishikawa(v, h, width=M.WG):
    """石川ら (1992) の推定式(単位幅流入量 1.0 m²/s の場合。q = 0.960 (S H / 10⁴)^0.283、S は単位幅の貯水量 m²)。
    S = 貯水量 / 谷底幅 とし、谷底幅を掛けて m³/s で返す。"""
    return 0.960 * ((v / width) * h / 1.0e4) ** 0.283 * width


def houses(c):
    """家屋の被害: (家屋のセル数, 破壊率の平均, 破壊率 0.5 以上のセル数, 破壊率 0.05 以上のセル数)。"""
    hm = M.house_mask(c.x, c.y, c.dx)
    bs = c.bil("Bs9998")[hm]
    return int(hm.sum()), float(bs.mean()), int((bs >= 0.5).sum()), int((bs >= 0.05).sum())


def house_rows(c):
    """家屋の列ごとの破壊率の平均(岸に近い列から)。"""
    hm = M.house_mask(c.x, c.y, c.dx)
    bs = c.bil("Bs9998")
    d = c.y - M.channel_half(c.x)
    return [float(bs[hm & (np.abs(d - yy) < M.HOUSE_W / 2)].mean()) for yy in M.HOUSE_ROWS]


def f(v, fmt="%.0f"):
    return "—" if v is None else fmt % v


# ---------------------------------------------------------------- 図: 地形
def hillshade(z, dx):
    return LightSource(azdeg=315, altdeg=45).hillshade(z, vert_exag=1.0, dx=dx, dy=dx)


def fig_setup():
    dx = 10.0
    nx, ny, xc, yc = M.grid(dx)
    x, y = np.meshgrid(xc, yc)
    z = M.terrain(x, y)
    ext = [0, M.LX, M.Y0, M.Y1]
    fig = plt.figure(figsize=(13.0, 8.8))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1.0], hspace=0.28, wspace=0.2)
    ax = fig.add_subplot(gs[0, :])
    edge = dict(path_effects=[patheffects.withStroke(linewidth=2.2, foreground="white", alpha=0.85)])      # 地形の上の文字の白い縁
    ax.imshow(hillshade(z, dx), cmap="gray", extent=ext, vmin=0, vmax=1, alpha=0.9)
    ax.imshow(z, cmap=TERRAIN, extent=ext, alpha=0.55)
    cs = ax.contour(x, y, z, levels=np.arange(0, 330, 20), colors="k", linewidths=0.35, alpha=0.6)
    ax.clabel(cs, levels=np.arange(0, 330, 60), fontsize=7, fmt="%d m")
    slab = M.slab_mask(x, y)
    ax.contourf(x, y, slab.astype(float), levels=[0.5, 1.5], colors=["#c0392b"], alpha=0.45)
    rain = M.rain_mask(x, y)
    ax.contour(x, y, rain.astype(float), levels=[0.5], colors=[COL["rain"]], linewidths=1.2, linestyles="--")
    hm = M.house_mask(x, y, dx)
    ax.plot(x[hm], y[hm], "s", ms=2.2, color="#1f3f6b")
    for xx in M.FLUX_X:
        ax.plot([xx, xx], [-60, 60], color="k", lw=1.0)
        ax.text(xx, 70, f"Q {xx:g}", fontsize=7, ha="center", **edge)
    ax.plot([M.CULV_XIN, M.CULV_XOUT], [-8, -8], color="#7d3c98", lw=1.6, ls=":")
    ax.text(0.5 * (M.CULV_XIN + M.CULV_XOUT) - 180, -75, T("仮排水路(ケース drain)", "drain pipe (case drain)"), fontsize=8, color="#7d3c98", **edge)
    xb = np.linspace(M.XB0, M.XB1 + M.LB, 200)           # 広い盆地(ケース fill_large)の谷底の北の縁
    ax.plot(xb, M.WG / 2 + M.basin_north(xb, 300.0), color=COL["water"], lw=1.2, ls="--")
    ax.text(0.5 * (M.XB0 + M.LB + M.XB1), M.WG / 2 + 300.0 - M.WG - 32,
            T("盆地 300 m の谷底の縁(fill_large)", "edge of the 300 m basin floor (fill_large)"), fontsize=8, ha="center", color=COL["water"], **edge)
    ax.annotate(T("崩壊斜面(崩積土 3 m・15 万 m³)", "failure slope (colluvium 3 m, 150,000 m³)"),
                xy=(M.XT + 60, M.YH + M.LF + 150), xytext=(M.XT + 260, M.YH + 250), fontsize=9, color="#8b1a10", **edge,
                arrowprops=dict(arrowstyle="-", color="#8b1a10", lw=0.8))
    ax.annotate(T("雨域(破線)", "rain area (dashed)"), xy=(M.XT - 100, M.YH + 120), xytext=(M.XT - 520, M.YH + 200),
                fontsize=9, color=COL["rain"], **edge, arrowprops=dict(arrowstyle="-", color=COL["rain"], lw=0.8))
    ax.text(M.XT + 40, 170, T("支流(勾配 0.20 → 0.40)", "tributary (slope 0.20 → 0.40)"), fontsize=9, **edge)
    ax.text(420, 60, T("盆地(谷底幅 150 m)", "basin (floor 150 m wide)"), fontsize=9, ha="center", **edge)
    ax.text(1150, -105, T("本川(流量 40 m³/s、勾配 0.02、峡谷の谷底幅 40 m)→", "main river (40 m³/s, slope 0.02, gorge floor 40 m) →"), fontsize=9, **edge)
    ax.text(2500, 230, T("集落(氾濫原の家屋)", "village (houses on the floodplain)"), fontsize=9, ha="center", color="#1f3f6b", **edge)
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_title(T("地形(等高線 20 m おき。赤 = 崩積土、青の点 = 家屋、縦線 = 流量測線)",
                   "Terrain (contours every 20 m; red = colluvium, blue dots = houses, bars = discharge lines)"), fontsize=10)
    ax.set_aspect("equal")

    ax = fig.add_subplot(gs[1, 0])
    xs = np.linspace(0, M.LX, 601)
    ax.plot(xs, M.zf_axis(xs), color="k", lw=1.6, label=T("本川の河床", "main river bed"))
    ax.axvspan(M.XB0 + M.LB, M.XB1, color=COL["water"], alpha=0.08)
    ax.text(0.5 * (M.XB0 + M.LB + M.XB1), 12.0, T("盆地", "basin"), fontsize=8, ha="center", color=COL["water"])
    ax.axvline(M.XT, color="gray", lw=0.6)
    ax.text(M.XT + 15, 20.0, T("合流点", "junction"), fontsize=8)
    ax.axvspan(M.HOUSE_X[0], M.HOUSE_X[1], color="#1f3f6b", alpha=0.08)
    ax.text(0.5 * sum(M.HOUSE_X), 40.0, T("集落", "village"), fontsize=8, ha="center", color="#1f3f6b")
    ax.set_xlabel("x (m)")
    ax.set_ylabel(T("標高 (m)", "elevation (m)"))
    ax.legend(fontsize=8, loc="upper right")
    ax.set_title(T("本川の縦断", "Long profile of the main river"), fontsize=10)

    ax = fig.add_subplot(gs[1, 1])
    ys = np.linspace(M.WG / 2, M.Y1, 400)
    ax.plot(ys, M.trib_axis(ys), color="k", lw=1.6)
    y1, y2 = M.YH + M.LF, M.YH + M.LF + M.LS
    seg = (ys >= y1) & (ys <= y2)
    ax.plot(ys[seg], M.trib_axis(ys[seg]) + M.DS, color="#c0392b", lw=2.2, label=T("崩積土(厚さ 3 m)", "colluvium (3 m thick)"))
    for yy in (60.0, 250.0):
        sl = M.SA + (M.SB - M.SA) * (yy - M.WG / 2) / (M.YH - M.WG / 2)
        ax.text(yy, M.trib_axis(yy) + 14, f"{sl:.2f}", fontsize=8, ha="center")
    ax.text(500.0, M.trib_axis(500.0) + 14, f"{M.SR:.2f}", fontsize=8, ha="center")
    ax.axvline(M.YH, color="gray", lw=0.6)
    ax.text(M.YH + 5, ax.get_ylim()[0] + 6, T("谷頭", "valley head"), fontsize=8)
    ax.text(M.WG / 2 + 10, 250, T("数字 = 勾配", "numbers = slope"), fontsize=8)
    ax.set_xlabel(T("y (m)  合流点から支流を上る向き", "y (m)  up the tributary from the junction"))
    ax.set_ylabel(T("標高 (m)", "elevation (m)"))
    ax.legend(fontsize=8, loc="lower right")
    ax.set_title(T("支流と崩壊斜面の縦断", "Long profile of the tributary and the failure slope"), fontsize=10)
    save(fig, "setup.webp")


# ---------------------------------------------------------------- 平面の重ね描き
def plan(ax, c, k, ii, jj):
    """平面図の 1 コマ(陰影、崩積土、堆積、水、流動中の土砂)。戻り値は色の凡例に使う (堆積, 水, 土砂) の画像。"""
    ext = [c.xc[ii][0] - c.dx / 2, c.xc[ii][-1] + c.dx / 2, c.yc[jj][-1] - c.dx / 2, c.yc[jj][0] + c.dx / 2]
    z = c.frame("Z", k)[np.ix_(jj, ii)]
    h = c.frame("H", k)[np.ix_(jj, ii)]
    sd = c.frame("Sd", k)[np.ix_(jj, ii)]
    dz = z - c.z0[np.ix_(jj, ii)]
    ax.imshow(hillshade(z, c.dx), cmap="gray", extent=ext, vmin=0, vmax=1)
    soil = np.ma.masked_where(~(c.slab[np.ix_(jj, ii)] & (sd > 0.5)), sd)
    ax.imshow(soil, cmap=ListedColormap(["#d9a441"]), extent=ext, alpha=0.75)
    im_d = ax.imshow(np.ma.masked_less(dz, 0.3), cmap="YlOrBr", extent=ext, vmin=0, vmax=14, alpha=0.9)
    im_w = ax.imshow(np.ma.masked_less(h, 0.1), cmap="Blues", extent=ext, vmin=0, vmax=12, alpha=0.8)
    im_m = None
    if c.has("Hs", k):
        hs = c.frame("Hs", k)[np.ix_(jj, ii)]
        im_m = ax.imshow(np.ma.masked_less(hs / CSTAR, 0.2), cmap="Reds", extent=ext, vmin=0, vmax=6, alpha=0.9)
    return im_d, im_w, im_m


def plan_bars(fig, ims):
    im_d, im_w, im_m = ims
    cax = fig.add_axes([0.92, 0.66, 0.012, 0.22])
    fig.colorbar(im_d, cax=cax).set_label(T("堆積の厚さ (m)", "deposit thickness (m)"), fontsize=8)
    cax = fig.add_axes([0.92, 0.39, 0.012, 0.22])
    fig.colorbar(im_w, cax=cax).set_label(T("水深 (m)", "water depth (m)"), fontsize=8)
    if im_m is not None:
        cax = fig.add_axes([0.92, 0.12, 0.012, 0.22])
        fig.colorbar(im_m, cax=cax).set_label(T("流動中の土砂の厚さ (m)", "thickness of moving sediment (m)"), fontsize=8)


# ---------------------------------------------------------------- 前半: 基本ケースの経過
def fail_time(s):
    """崩積土が半分を切る時刻(分。分布出力の間隔の精度)。"""
    t, v = s[:, 0], s[:, 1]
    return float(t[np.argmax(v < 0.5 * v[0])]) if (v < 0.5 * v[0]).any() else None


def arrival_time(c):
    """土石流が合流点に届く時刻(分。合流点のすぐ上流の計測点 x = 880 m に土砂が現れる時刻。10 秒の精度)。"""
    p = c.csv("probe", 3)
    return float(p[np.argmax(p[:, 9] > 0.05), 1]) if (p[:, 9] > 0.05).any() else None


def fig_sequence(c, tf):
    """基本ケースの経過の 6 コマ(盆地から崩壊斜面まで)。崩壊の前から、前半の終わり(湛水が天端に近づく)まで。"""
    tend = c.frames[-1][1] / 60.0
    times = [tf - 2.0, tf, tf + 2.0, tf + 6.0, 0.5 * tend, tend]
    labels = [T("崩壊の直前(雨で地下水位が上がる)", "just before the failure (rain raises the groundwater)"),
              T("崩壊 → 土石流が支流を下る", "failure → debris flow runs down the tributary"),
              T("土石流が本川の谷を埋める", "the debris flow fills the main valley"),
              T("本川をせき止める(天然ダム)", "the main river is blocked (natural dam)"),
              T("上流の盆地に水がたまる", "water ponds in the basin upstream"),
              T("前半の終わり(湛水が天端に近づく)", "end of the first half (the lake nears the crest)")]
    ii = (c.xc >= 100.0) & (c.xc <= 1500.0)
    jj = (c.yc >= -100.0) & (c.yc <= 620.0)
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 7.4), gridspec_kw=dict(hspace=0.22, wspace=0.14))
    ims = None
    for ax, tm, lb in zip(axes.flat, times, labels):
        k, t = c.nearest(tm)
        ims = plan(ax, c, k, ii, jj)
        ax.set_title(f"{t / 60:.0f} " + T("分: ", "min: ") + lb, fontsize=10)
        ax.set_xlabel("x (m)", fontsize=8)
        ax.set_ylabel("y (m)", fontsize=8)
        ax.tick_params(labelsize=7)
    plan_bars(fig, ims)
    fig.suptitle(T("基本ケースの経過(黄 = 崩積土、赤 = 流動中の土砂、茶 = 堆積、青 = 水)",
                   "Sequence of the base case (yellow = colluvium, red = moving sediment, brown = deposit, blue = water)"),
                 fontsize=11, y=0.96)
    save(fig, "sequence.webp", dpi=120)


def fig_series(c, s, nxt, m):
    """基本ケースの時系列(前半)。(c)(d) には、続けて計算した後半(nxt)を細い線で足す。"""
    t = s[:, 0]
    th, q2, q4, lake = c.hydro()
    fig, axes = plt.subplots(4, 1, figsize=(10.5, 12.0), gridspec_kw=dict(hspace=0.32))
    ax = axes[0]
    sat, fsm = [], []
    for k, tt in c.frames:
        sd = c.frame("Sd", k)
        hg = c.frame("Hg", k)
        mk = c.slab & (sd > 0.9 * M.DS)
        many = mk.sum() > 0.2 * c.slab.sum()
        sat.append(np.mean(hg[mk] / (M.SY0 * sd[mk])) if many else np.nan)
        fs = c.frame("Fs", k)
        mm = mk & (fs > 0)
        fsm.append(np.median(fs[mm]) if many and mm.any() else np.nan)
    ax.plot(t, sat, color=COL["water"], lw=1.8, marker="o", ms=3, label=T("崩積土の飽和度(崩れる前。平均)", "saturation of the colluvium (before the failure; mean)"))
    ax.plot(t, fsm, color="#c0392b", lw=1.8, marker="o", ms=3, label=T("崩積土の安全率 Fs(崩れる前。中央値)", "safety factor Fs of the colluvium (before the failure; median)"))
    ax.axhline(1.0, color="#c0392b", lw=0.6, ls=":")
    ax.set_ylim(0.7, 1.15)
    ax.set_ylabel(T("飽和度、Fs", "saturation, Fs"))
    ax2 = ax.twinx()
    ax2.fill_between([0, 60.0], [80, 80], color=COL["rain"], alpha=0.15, step="post")
    ax2.set_ylim(0, 400)
    ax2.set_yticks([0, 80])
    ax2.set_ylabel(T("雨 (mm/h)", "rain (mm/h)"), color=COL["rain"])
    ax.legend(fontsize=8, loc="upper right")
    ax.set_title(T("(a) 雨の浸透と崩壊(雨は 60 分まで続く)", "(a) Rain infiltration and the failure (the rain lasts 60 minutes)"), fontsize=10, loc="left")

    ax = axes[1]
    ax.plot(t, s[:, 1] / 1e3, color="#d9a441", lw=1.8, label=T("斜面に残る崩積土", "colluvium left on the slope"))
    ax.plot(t, s[:, 4] / 1e3, color=COL["mix"], lw=1.8, label=T("流動中の土砂", "moving sediment"))
    ax.plot(t, s[:, 2] / 1e3, color=COL["dep"], lw=1.8, label=T("本川の堆積(堤体と、下流へ出た土砂)", "deposit in the main river (dam and sediment carried downstream)"))
    ax.plot(t, s[:, 3] / 1e3, color="#b08a5a", lw=1.4, ls="--", label=T("支流の堆積", "deposit in the tributary"))
    ax.set_ylabel(T("かさ体積 (千 m³)", "bulk volume (10³ m³)"))
    ax.legend(fontsize=8, ncol=2)
    ax.set_title(T("(b) 土砂の行き先", "(b) Where the sediment goes"), fontsize=10, loc="left")
    for ax in axes[:2]:
        ax.set_xlim(0, 30)
        ax.set_xlabel(T("時刻 (分)。はじめの 30 分だけ", "time (min); first 30 minutes only"), fontsize=8)

    ax = axes[2]
    bed = float(M.zf_axis(M.XT))
    ax.plot(th, lake, color=COL["water"], lw=1.8, label=T("堤体のすぐ上流の水位(x = 800 m)", "water level just upstream of the dam (x = 800 m)"))
    ax.plot(t, np.where(s[:, 5] > 0.5, s[:, 6], np.nan), color=COL["crest"], lw=1.8, label=T("堤体の天端(谷を横切る最低点)", "dam crest (lowest point across the valley)"))
    ax.axhline(bed, color="k", lw=0.6, ls=":")
    ax.text(0.5, bed + 0.3, T("合流点の元の河床", "original bed at the junction"), fontsize=8, ha="center",
            transform=ax.get_yaxis_transform())
    ax.set_ylabel(T("標高 (m)", "elevation (m)"))
    ax.set_title(T("(c) 湖の水位と堤体の高さ", "(c) Lake level and dam crest"), fontsize=10, loc="left")

    ax = axes[3]
    ti, qi = c.inflow()
    ax.plot(ti, qi, color="gray", lw=1.2, label=T("上流端 x = 80 m(流入)", "upstream end x = 80 m (inflow)"))
    ax.plot(th, q2, color="#c0392b", lw=1.9, label=T("堤体の直下 x = 1100 m", "just below the dam x = 1100 m"))
    ax.plot(th, q4, color="#1f3f6b", lw=1.4, label=T("集落 x = 2400 m", "village x = 2400 m"))
    ax.set_ylabel(T("流量 (m³/s)", "discharge (m³/s)"))
    ax.set_title(T("(d) 流量(10 m³/s から上は対数)", "(d) Discharge (logarithmic above 10 m³/s)"), fontsize=10, loc="left")
    tend = th[-1]
    if nxt is not None:                        # 後半(続けて計算した決壊)を細い線で
        tn, q2n, q4n, laken = nxt.hydro()
        cn = [nxt.dam(nxt.frame("Z", k)) for k, tt in nxt.frames]
        axes[2].plot(tn, laken, color=COL["water"], lw=0.8)
        axes[2].plot([tt / 60.0 for k, tt in nxt.frames], [v[1] for v in cn], color=COL["crest"], lw=0.8)
        axes[3].plot(tn, q2n, color="#c0392b", lw=0.8)
        axes[3].plot(tn, q4n, color="#1f3f6b", lw=0.8)
        axes[3].set_yscale("symlog", linthresh=10.0)         # 後半のピークまで入れる(10 m³/s から上は対数)
        axes[3].set_ylim(0, 1000)
        tend = tn[-1]
        for ax in axes[2:]:
            ax.axvline(th[-1], color="k", lw=0.8)
            ax.axvspan(th[-1], tend, color="#999999", alpha=0.08)
        axes[3].text(th[-1] + 1.5, 0.9 * axes[3].get_ylim()[1], T("後半(breach.md)", "second half (breach.md)"), fontsize=8, va="top")
    axes[2].legend(fontsize=8, loc="lower center", bbox_to_anchor=(0.45, 0.12))
    axes[3].legend(fontsize=8, loc="upper left", bbox_to_anchor=(0.0, 0.88))
    for ax in axes[2:]:
        ax.set_xlim(0, tend)
        ax.set_xlabel(T("時刻 (分)", "time (min)"))
    ta = arrival_time(c)
    for ax in axes:
        if ta is not None:
            ax.axvline(ta, color="k", lw=0.6, ls="--")
        ax.grid(alpha=0.25)
    if ta is not None:
        axes[0].text(ta + 0.3, 0.72, T("崩壊した土砂が合流点に届く", "the failed mass reaches the junction"), fontsize=8)
    save(fig, "series.svg")


def fig_formation(cases, tmin=T_CMP):
    """堤体のできかたの比較(堤体ができた後の縦断と、堆積の平面)。"""
    fig = plt.figure(figsize=(max(13.0, 1.9 * len(cases)), 7.6))
    gs = fig.add_gridspec(2, len(cases), height_ratios=[1.0, 1.15], hspace=0.3, wspace=0.12)
    ax = fig.add_subplot(gs[0, :])
    cols = ["#c0392b", "#1f5f8b", "#2e8b57", "#8b6a10", "#e67e22", "#7d3c98", "#4d4d4d"]
    c0 = cases[0]
    sel = (c0.xc > 650) & (c0.xc < 1200)
    ax.plot(c0.xc[sel], c0.thalweg(c0.z0)[sel], color="k", lw=1.0, label=T("元の河床", "original bed"))
    for c, col in zip(cases, cols):
        k, t = c.nearest(tmin)
        sel = (c.xc > 650) & (c.xc < 1200)
        ax.plot(c.xc[sel], c.thalweg(c.frame("Z", k))[sel], color=col, lw=1.6, label=lab(c.name))
    ax.set_xlabel("x (m)")
    ax.set_ylabel(T("標高 (m)", "elevation (m)"))
    ax.legend(fontsize=8, loc="upper right")                    # 堤体の下流の空いた所(天端に重ねない)
    ax.grid(alpha=0.25)
    ax.set_title(T(f"(a) {tmin:.0f} 分の本川の縦断(谷を横切る最低点)", f"(a) Long profile of the main river at {tmin:.0f} min (lowest point across the valley)"), fontsize=10, loc="left")
    for n, c in enumerate(cases):
        ax = fig.add_subplot(gs[1, n])
        k, t = c.nearest(tmin)
        ii = (c.xc >= 650.0) & (c.xc <= 1150.0)
        jj = (c.yc >= -70.0) & (c.yc <= 330.0)
        ext = [c.xc[ii][0] - c.dx / 2, c.xc[ii][-1] + c.dx / 2, c.yc[jj][-1] - c.dx / 2, c.yc[jj][0] + c.dx / 2]
        z = c.frame("Z", k)[np.ix_(jj, ii)]
        dz = z - c.z0[np.ix_(jj, ii)]
        ax.imshow(hillshade(z, c.dx), cmap="gray", extent=ext, vmin=0, vmax=1)
        im = ax.imshow(np.ma.masked_less(dz, 0.3), cmap="YlOrBr", extent=ext, vmin=0, vmax=14, alpha=0.9)
        ax.set_title(wrap(lab(c.name)), fontsize=9)
        ax.tick_params(labelsize=6)
        if n:
            ax.set_yticklabels([])
        ax.set_xlabel("x (m)", fontsize=7)
    cax = fig.add_axes([0.92, 0.12, 0.012, 0.32])
    fig.colorbar(im, cax=cax).set_label(T("堆積の厚さ (m)", "deposit thickness (m)"), fontsize=8)
    fig.text(0.125, 0.475, T("(b) 堆積の厚さ", "(b) Deposit thickness"), fontsize=10)
    save(fig, "formation.webp")


def wrap(ttl):
    """長い呼び名を 2 行に(隣のパネルの題と重ならないように)。"""
    for sep in ("(", " ("):
        if len(ttl) > 14 and sep in ttl:
            head, tail = ttl.split(sep, 1)
            return head + "\n" + sep.strip() + tail
    for sep in ("、", ", "):
        if len(ttl) > 14 and sep in ttl:
            head, tail = ttl.rsplit(sep, 1)
            return head + sep.strip() + "\n" + tail
    if len(ttl) > 20 and " " in ttl:         # 区切りのない英語の長い呼び名は、中ほどの空白で
        k = min((i for i, ch in enumerate(ttl) if ch == " "), key=lambda i: abs(i - len(ttl) / 2))
        return ttl[:k] + "\n" + ttl[k + 1:]
    return ttl


FCOL = {"fill_small": "#74add1", "base": "#c0392b", "fill_large": "#1f3f6b", "fill_d10": "#8b6a10",
        "fill_mix10": "#2e8b57", "drain": "#7d3c98"}


def fig_fill(done, mets):
    """湛水の比較: (a) 湖の水位(前半の終わりまで。続けて計算した後半を細い線で)、(b) 前半の終わりの堤体の縦断、
    (c) 仮排水路のあるときとないときの、堤体の直下と集落の流量。"""
    fig, axes = plt.subplots(3, 1, figsize=(10.5, 12.4), gridspec_kw=dict(hspace=0.34))
    ax = axes[0]
    tmax = 0.0
    for n in FILL + ("drain",):
        if n not in done:
            continue
        c = done[n]
        t, q2, q4, lake = c.hydro()
        ax.plot(t, lake, color=FCOL[n], lw=1.8, label=lab(n))
        tmax = max(tmax, t[-1])
        if mets[n]["zc0"] is not None:
            ax.plot([t[-1] - 12.0, t[-1] + 12.0], [mets[n]["zc0"]] * 2, color=FCOL[n], lw=3.0, alpha=0.6)
        nx = NEXT.get(n)
        if nx in done:
            tn, q2n, q4n, laken = done[nx].hydro()
            ax.plot(tn, laken, color=FCOL[n], lw=0.8, ls="--")
    ax.set_xlim(0, tmax + 20.0)
    ax.set_ylim(48.0, 68.0)
    ax.set_xlabel(T("時刻 (分)", "time (min)"))
    ax.set_ylabel(T("標高 (m)", "elevation (m)"))
    ax.legend(fontsize=8, loc="lower right", ncol=2)
    ax.grid(alpha=0.25)
    ax.set_title(T("(a) 堤体のすぐ上流(x = 800 m)の水位。太い横棒 = 天端の標高、破線 = 続けて計算した後半",
                   "(a) Water level just upstream of the dam (x = 800 m); bars = crest level, dashed = second half"),
                 fontsize=10, loc="left")
    ax = axes[1]
    first = True
    for n in FILL:
        if n not in done:
            continue
        c = done[n]
        t = c.hydro()[0][-1]                      # 保存の時刻(計算の終わり。地形は Z9998)
        sel = (c.xc > 700) & (c.xc < 1250)
        prof0 = c.thalweg(c.z0)
        if first:
            ax.axhline(0.0, color="k", lw=0.8)
            first = False
        ax.plot(c.xc[sel], (c.thalweg(c.bil("Z9998")) - prof0)[sel], color=FCOL[n], lw=1.6,
                label=lab(n) + T(f"({t:.0f} 分)", f" ({t:.0f} min)"))
    ax.set_xlabel("x (m)")
    ax.set_ylabel(T("元の河床からの高さ (m)", "height above the original bed (m)"))
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(alpha=0.25)
    ax.set_title(T("(b) 前半の終わりの堤体(本川の縦断。谷を横切る最低点)", "(b) Dam at the end of the first half (long profile; lowest point across the valley)"),
                 fontsize=10, loc="left")
    ax = axes[2]
    for n, nm, col in (("breach", T("仮排水路なし(基本ケースと続けた後半)", "no drain pipe (base case and its second half)"), FCOL["base"]),
                       ("drain", lab("drain"), FCOL["drain"])):
        if n in done:
            t, q2, q4, lake = done[n].full_hydro()
            ax.plot(t, q4, color=col, lw=1.6, label=nm + T("、集落 x = 2400 m", ", village x = 2400 m"))
            ax.plot(t, q2, color=col, lw=0.9, ls="--", label=nm + T("、堤体の直下 x = 1100 m", ", below the dam x = 1100 m"))
    ax.set_yscale("symlog", linthresh=10.0)
    ax.set_ylim(0, 1000)
    ax.set_xlabel(T("時刻 (分)", "time (min)"))
    ax.set_ylabel(T("流量 (m³/s)", "discharge (m³/s)"))
    ax.legend(fontsize=8, loc="upper left")
    ax.grid(alpha=0.25, which="both")
    ax.set_title(T("(c) 仮排水路: 流量(仮排水路の吐口は x = 1200 m。堤体の直下の測線より下流)",
                   "(c) Drain pipe: discharge (the outlet is at x = 1200 m, downstream of the line below the dam)"),
                 fontsize=10, loc="left")
    save(fig, "fill.svg")


# ---------------------------------------------------------------- 後半: 基本ケースの決壊
def fig_breach_seq(c, m):
    """決壊の経過の 4 コマ(堤体のまわり)。"""
    tov, tpk = m["tov"], m["tpk"]
    tend = c.frames[-1][1] / 60.0
    times = [tov - 10.0, 0.5 * (tov + tpk), tpk, tend]
    labels = [T("湖が天端に届くころ", "about when the lake reaches the crest"), T("越流が堤体を削る", "overtopping erodes the dam"),
              T("流量のピーク", "peak discharge"), T("計算の終わり", "end of the run")]
    ii = (c.xc >= 500.0) & (c.xc <= 1600.0)
    jj = (c.yc >= -90.0) & (c.yc <= 330.0)
    fig, axes = plt.subplots(2, 2, figsize=(14.0, 7.6), gridspec_kw=dict(hspace=0.22, wspace=0.1))
    ims = None
    for ax, tm, lb in zip(axes.flat, times, labels):
        cc, k, t = c.at(tm)
        ims = plan(ax, cc, k, ii, jj)
        ax.set_title(f"{t / 60:.0f} " + T("分: ", "min: ") + lb, fontsize=10)
        ax.set_xlabel("x (m)", fontsize=8)
        ax.set_ylabel("y (m)", fontsize=8)
        ax.tick_params(labelsize=7)
    plan_bars(fig, ims)
    fig.suptitle(T("基本ケースの決壊(前半の 200 分の状態から続ける。赤 = 流動中の土砂、茶 = 堆積、青 = 水)",
                   "Breach in the base case (continued from the state at 200 min; red = moving sediment, brown = deposit, blue = water)"),
                 fontsize=11, y=0.97)
    save(fig, "breach_seq.webp", dpi=120)


def fig_hydro(c, m):
    """基本ケースの決壊の時系列(後半): 湖の水位と天端、流量。"""
    t, q2, q4, lake = c.hydro()
    ti, qi = c.inflow()
    fr = c.frames
    crest = np.array([c.dam(c.frame("Z", k))[1] for k, tt in fr])
    tf_ = np.array([tt / 60.0 for k, tt in fr])
    fig, axes = plt.subplots(2, 1, figsize=(10.5, 7.6), sharex=True, gridspec_kw=dict(hspace=0.12))
    ax = axes[0]
    ax.plot(t, lake, color=COL["water"], lw=1.8, label=T("堤体のすぐ上流の水位(x = 800 m)", "water level just upstream of the dam (x = 800 m)"))
    ax.plot(tf_, crest, color=COL["crest"], lw=1.8, marker="o", ms=2.5, label=T("堤体の天端(谷を横切る最低点)", "dam crest (lowest point across the valley)"))
    ax.set_ylabel(T("標高 (m)", "elevation (m)"))
    ax.legend(fontsize=8, loc="lower left")
    ax.set_title(T("(a) 湖の水位と堤体の天端", "(a) Lake level and dam crest"), fontsize=10, loc="left")
    ax = axes[1]
    sel = ti >= t[0]
    ax.plot(ti[sel], qi[sel], color="gray", lw=1.2, label=T("上流端 x = 80 m(流入)", "upstream end x = 80 m (inflow)"))
    ax.plot(t, q2, color="#c0392b", lw=1.9, label=T("堤体の直下 x = 1100 m", "just below the dam x = 1100 m"))
    ax.plot(t, q4, color="#1f3f6b", lw=1.4, label=T("集落 x = 2400 m", "village x = 2400 m"))
    ax.set_ylabel(T("流量 (m³/s)", "discharge (m³/s)"))
    ax.set_xlabel(T("時刻 (分)", "time (min)"))
    ax.legend(fontsize=8, loc="upper right")
    ax.set_title(T("(b) 流量", "(b) Discharge"), fontsize=10, loc="left")
    for ax in axes:
        ax.axvline(m["tov"], color="k", lw=0.6, ls="--")
        ax.grid(alpha=0.25)
        ax.set_xlim(t[0], t[-1])
    axes[1].text(m["tov"] - 0.5, 0.92 * axes[1].get_ylim()[1], T("越流の開始", "overtopping starts"), fontsize=8, va="top", ha="right")
    save(fig, "hydro.svg")


def water_surface(c, k):
    """本川の縦断の水面(各 x で、谷を横切る最低点のセルの水位。水のないセルは欠測)。"""
    z = c.frame("Z", k)
    h = c.frame("H", k) + (c.frame("Hs", k) / CSTAR if c.has("Hs", k) else 0.0)
    j = c.thalweg_cells(z)
    i = np.arange(c.nx)
    return np.where(h[j, i] > 0.05, z[j, i] + h[j, i], np.nan)


def fig_profile(c, m):
    """基本ケースの決壊の本川の縦断(堤体と水面)。"""
    tov, tpk = m["tov"], m["tpk"]
    times = [tov - 2.0, tov + 3.0, tpk - 3.0, tpk, tpk + 6.0, tpk + 16.0, c.frames[-1][1] / 60.0]
    cols = plt.get_cmap("viridis")(np.linspace(0.0, 0.92, len(times)))
    fig, ax = plt.subplots(figsize=(11.0, 5.4))
    sel = (c.xc > 300) & (c.xc < 1500)
    ax.plot(c.xc[sel], c.thalweg(c.z0)[sel], color="k", lw=1.2, label=T("元の河床", "original bed"))
    for tm, col in zip(times, cols):
        cc, k, t = c.at(tm)
        ax.plot(c.xc[sel], cc.thalweg(cc.frame("Z", k))[sel], color=col, lw=1.8, label=f"{t / 60:.0f} " + T("分", "min"))
        ax.plot(c.xc[sel], water_surface(cc, k)[sel], color=col, lw=0.9, ls="--")
    ax.set_xlabel("x (m)")
    ax.set_ylabel(T("標高 (m)", "elevation (m)"))
    ax.legend(fontsize=8, ncol=2, title=T("実線 = 河床(谷を横切る最低点)、破線 = 水面", "solid = bed (lowest point across the valley), dashed = water surface"), title_fontsize=8)
    ax.set_title(T("本川の縦断: 堤体の形と水面の変化", "Long profile of the main river: dam shape and water surface"), fontsize=10)
    ax.grid(alpha=0.25)
    save(fig, "profile.svg")


def fig_village(cases):
    """集落の最大流動深(後半の計算の間の最大)と家屋の破壊率。"""
    fig, axes = plt.subplots(len(cases), 1, figsize=(11.0, 2.9 * len(cases)), sharex=True)
    axes = np.atleast_1d(axes)
    im = sc = None
    for ax, c in zip(axes, cases):
        ii = (c.xc >= 2000.0) & (c.xc <= M.LX)
        jj = (c.yc >= -60.0) & (c.yc <= 230.0)
        ext = [c.xc[ii][0] - c.dx / 2, c.xc[ii][-1] + c.dx / 2, c.yc[jj][-1] - c.dx / 2, c.yc[jj][0] + c.dx / 2]
        z = c.z0[np.ix_(jj, ii)]
        d = c.bil("D9999")[np.ix_(jj, ii)]
        ax.imshow(hillshade(z, c.dx), cmap="gray", extent=ext, vmin=0, vmax=1, alpha=0.6)
        im = ax.imshow(np.ma.masked_less(d, 0.05), cmap="Blues", extent=ext, vmin=0, vmax=2.5, alpha=0.9)
        hm = M.house_mask(c.x, c.y, c.dx)
        bs = c.bil("Bs9998")
        sc = ax.scatter(c.x[hm], c.y[hm], c=bs[hm], cmap="RdYlGn_r", vmin=0, vmax=1, s=16, marker="s", edgecolors="k", linewidths=0.3)
        n, mean, n50, n05 = houses(c)
        ax.set_title(f"{lab(c.name)}: " + T(f"家屋 {n} セルのうち破壊率 0.5 以上 {n50}、0.05 以上 {n05}(平均 {mean:.2f})",
                                           f"of {n} house cells, damage ratio ≥ 0.5 in {n50}, ≥ 0.05 in {n05} (mean {mean:.2f})"), fontsize=9, loc="left")
        ax.set_ylabel("y (m)", fontsize=8)
        ax.set_aspect("equal")
        ax.tick_params(labelsize=7)
    axes[-1].set_xlabel("x (m)", fontsize=8)
    cax = fig.add_axes([0.92, 0.55, 0.012, 0.3])
    fig.colorbar(im, cax=cax).set_label(T("最大流動深 (m)", "maximum flow depth (m)"), fontsize=8)
    cax = fig.add_axes([0.92, 0.15, 0.012, 0.3])
    fig.colorbar(sc, cax=cax).set_label(T("家屋の破壊率", "damage ratio of houses"), fontsize=8)
    save(fig, "village.webp")


PERT_COL = {"breach_m1": "#2c7bb6", "breach_eps": "#7d3c98", "breach_p1": "#d95f02"}


def crest_section(c, k, xd):
    """フレーム k の、x = xd の横断: (y, 地盤高)。谷底と谷壁の脚の範囲。"""
    z = c.frame("Z", k)
    i = int(np.argmin(np.abs(c.xc - xd)))
    band = np.abs(c.yc) < M.WG / 2 + 10.0
    o = np.argsort(c.yc[band])
    return c.yc[band][o], z[band, i][o]


def fig_spread(done, mets):
    """流入量を少し変えた計算(結果の幅)。越流の開始にそろえて重ねる。(c) は決壊口の横断形。"""
    names = [n for n in ("breach",) + SPREAD if n in done and mets[n]["tov"] is not None]
    if "breach" not in names or len(names) < 2:
        return False
    fig, axes = plt.subplots(1, 3, figsize=(16.0, 4.8), gridspec_kw=dict(wspace=0.22))

    def kw_of(n):
        if n == "breach":
            return dict(color="k", lw=2.2, zorder=5, label=T("基本ケース(流入 40 m³/s)", "base case (inflow 40 m³/s)"))
        return dict(color=PERT_COL[n], lw=1.3, label=lab(n))

    for n in sorted(names, key=M.case_inflow):
        t, q2, q4, lake = done[n].full_hydro()
        axes[0].plot(t - mets[n]["tov"], q2, **kw_of(n))
        axes[1].plot(t - mets[n]["tov"], q4, **kw_of(n))
    for ax, ttl in zip(axes[:2], (T("(a) 堤体の直下(x = 1100 m)の流量", "(a) Discharge just below the dam (x = 1100 m)"),
                                  T("(b) 集落(x = 2400 m)の流量", "(b) Discharge at the village (x = 2400 m)"))):
        ax.set_xlim(-5.0, 50.0)
        ax.set_ylim(0.0, 1.3 * ax.get_ylim()[1])
        ax.set_title(ttl, fontsize=10, loc="left")
        ax.set_xlabel(T("越流の開始からの時間 (分)", "time since the start of overtopping (min)"), fontsize=9)
        ax.set_ylabel(T("流量 (m³/s)", "discharge (m³/s)"))
        ax.grid(alpha=0.25)
    axes[0].legend(fontsize=7.5, loc="upper right")
    ax = axes[2]
    m0 = mets["breach"]
    c0 = done["breach"]
    cc, k, t = c0.at(m0["tov"] - 2.0)
    yy, zz = crest_section(cc, k, m0["xdam"])
    ax.step(yy, zz, where="mid", color="#777777", lw=2.6, label=T("越流の直前(4 ケース共通)", "just before overtopping (same in all four)"))
    for n in sorted(names, key=M.case_inflow):
        cc, k, t = done[n].at(mets[n]["tov"] + 15.0)
        yy, zz = crest_section(cc, k, m0["xdam"])
        ax.step(yy, zz, where="mid", **dict(kw_of(n), lw=1.6 if n == "breach" else 1.2))
    ax.set_title(T(f"(c) 天端(x = {m0['xdam']:.0f} m)の横断。越流の開始から 15 分後",
                   f"(c) Section across the crest (x = {m0['xdam']:.0f} m), 15 min after overtopping starts"), fontsize=10, loc="left")
    ax.set_xlabel(T("y (m)(大きい側が支流)", "y (m) (tributary on the large-y side)"), fontsize=9)
    ax.set_ylabel(T("標高 (m)", "elevation (m)"))
    ax.grid(alpha=0.25)
    lo, hi = ax.get_ylim()
    ax.set_ylim(lo, hi + 0.32 * (hi - lo))                      # 凡例を線の上に置く
    ax.legend(fontsize=7.5, loc="upper left")
    save(fig, "spread.svg")
    return True


# ---------------------------------------------------------------- 後半: 条件を変えた決壊
PANELS = (
    (("(a) 湛水量(盆地の幅)", "(a) Lake volume (basin width)"), ("breach_small", "breach", "breach_large")),
    (("(b) 流入量(200 分に切り替える)", "(b) Inflow (switched at 200 min)"), ("breach_q20", "breach", "breach_q80")),
    (("(c) 粒径と侵食係数", "(c) Grain size and erosion coefficient"), ("breach", "breach_d10cm", "breach_mix10", "breach_delte")),
    (("(d) 土砂を運ぶ式の選び方", "(d) Choice of transport laws"), ("breach", "breach_nofluv", "breach_imm0")),
)
PCOL = ["#1f5f8b", "#c0392b", "#2e8b57", "#8b6a10", "#7d3c98"]


def fig_conditions(done, mets):
    fig, axes = plt.subplots(2, 2, figsize=(13.0, 9.0), gridspec_kw=dict(hspace=0.3, wspace=0.18))
    for ax, (title, names) in zip(axes.flat, PANELS):
        k = 0
        for name in names:
            if name not in done or mets[name]["tov"] is None:
                continue
            t, q2, q4, lake = done[name].full_hydro()
            col = "k" if name == "breach" else PCOL[k]
            k += name != "breach"
            ax.plot(t - mets[name]["tov"], q2, color=col, lw=1.9 if name == "breach" else 1.5,
                    label=lab(name) + T(f"(越流 {mets[name]['tov']:.0f} 分)", f" (overtops at {mets[name]['tov']:.0f} min)"))
        ax.set_yscale("log")
        ax.set_ylim(8, 3000)
        ax.set_xlim(-10, 90)
        ax.grid(alpha=0.25, which="both")
        if ax.get_legend_handles_labels()[0]:
            ax.legend(fontsize=8, loc="upper right")
        ax.set_title(T(*title), fontsize=10, loc="left")
        ax.set_xlabel(T("越流の開始からの時間 (分)", "time since the start of overtopping (min)"), fontsize=8)
        ax.set_ylabel(T("堤体の直下の流量 (m³/s)", "discharge just below the dam (m³/s)"), fontsize=8)
    fig.suptitle(T("前半の保存から続けた決壊: 堤体の直下(x = 1100 m)の流量",
                   "Breaches continued from the saved first half: discharge just below the dam (x = 1100 m)"),
                 fontsize=11, y=0.95)
    save(fig, "conditions.svg")


def fig_breach_sum(done, mets):
    """ピーク流量(流入量との比)と、流出が流入を超えてからピークまでの時間。番号は 2 つのパネルで共通。"""
    names = [n for n in CONDS if n in done and mets[n]["qpk"] is not None]
    spread = [mets[n]["qpk"] for n in ("breach",) + SPREAD if n in done and mets[n]["qpk"] is not None]
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 6.0), gridspec_kw=dict(width_ratios=[1.3, 1.0], wspace=0.22))
    ax = axes[0]
    yy = np.arange(len(names))[::-1]
    qp = np.array([mets[n]["qpk"] for n in names])
    ax.barh(yy, qp, color=["#333333" if n == "breach" else "#8fb4d9" for n in names], height=0.62)
    for k, (y, n) in enumerate(zip(yy, names), 1):
        mm = mets[n]
        ax.plot(costa(mm["vlake"], mm["hdam0"]), y, "D", color="#c0392b", ms=5)
        ax.text(5200, y, f"{mm['qpk'] / mm['qin']:.1f}×", va="center", ha="right", fontsize=8)
        if n == "breach" and len(spread) > 1:
            ax.plot([min(spread), max(spread)], [y + 0.42] * 2, color="k", lw=1.2)
            ax.plot([min(spread)] * 2, [y + 0.32, y + 0.52], color="k", lw=1.2)
            ax.plot([max(spread)] * 2, [y + 0.32, y + 0.52], color="k", lw=1.2)
    ax.plot([], [], "D", color="#c0392b", ms=5, label=T("Costa (1988) の経験式 181 (V h / 10⁶)^0.43", "Costa (1988) regression 181 (V h / 10⁶)^0.43"))
    ax.plot([], [], color="k", lw=1.2, label=T("流入量を少し変えた 4 本の幅(基本ケース)", "range of four runs with slightly changed inflow (base)"))
    ax.set_yticks(yy)
    ax.set_yticklabels([f"{k}  {lab(n)}" for k, n in enumerate(names, 1)], fontsize=8)
    ax.set_xscale("log")
    ax.set_xlim(30, 6000)
    ax.set_ylim(-1.9, len(names) - 0.3)
    ax.set_xticks([50, 100, 200, 500, 1000, 2000])
    ax.set_xticklabels(["50", "100", "200", "500", "1000", "2000"])
    ax.set_xlabel(T("ピーク流量 (m³/s)。右端の数字は流入量との比", "peak discharge (m³/s); numbers at the right = ratio to the inflow"))
    ax.grid(alpha=0.25, axis="x", which="both")
    ax.legend(fontsize=8, loc="lower right")
    ax.set_title(T("(a) 堤体の直下のピーク流量", "(a) Peak discharge just below the dam"), fontsize=10, loc="left")
    ax = axes[1]
    for k, n in enumerate(names, 1):
        mm = mets[n]
        if mm["rise"] is None:
            continue
        ax.plot(max(mm["rise"], 0.3), mm["qpk"] / mm["qin"], "o", color="#333333" if n == "breach" else "#8fb4d9", ms=13,
                mec="#1f3f6b", mew=0.6)
        ax.text(max(mm["rise"], 0.3), mm["qpk"] / mm["qin"], str(k), fontsize=7, ha="center", va="center",
                color="w" if n == "breach" else "k")
    for n in SPREAD:
        if n in done and mets[n]["rise"] is not None:
            ax.plot(mets[n]["rise"], mets[n]["qpk"] / mets[n]["qin"], "+", color="k", ms=8)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.minorticks_off()
    ax.set_xticks([4, 5, 6, 8, 10, 12, 15, 20])
    ax.set_xticklabels(["4", "5", "6", "8", "10", "12", "15", "20"])
    ax.set_yticks([5, 6, 8, 10, 12, 15, 20, 25])
    ax.set_yticklabels(["5", "6", "8", "10", "12", "15", "20", "25"])
    ax.set_xlim(3.5, 21.0)
    ax.set_ylim(5.0, 27.0)
    ax.set_xlabel(T("流出が流入を超えてからピークまでの時間 (分)", "time from outflow = inflow to the peak (min)"))
    ax.set_ylabel(T("ピーク流量 / 流入量", "peak discharge / inflow"))
    ax.grid(alpha=0.25, which="both")
    ax.set_title(T("(b) 立ち上がりとピークの大きさ(番号は (a) と同じ。+ は結果の幅)",
                   "(b) Rise time and peak size (numbers as in (a); + = spread runs)"), fontsize=10, loc="left")
    save(fig, "breach_sum.svg")


# ---------------------------------------------------------------- 後半: 粒度の幅を持つ堤体と決壊のあと
MIX_FOOT = (800.0, 1100.0)   # 堤体の跡(決壊のあとに残る堆積を数える x の範囲。m)
MCOL = {"breach": "#9a9a9a", "breach_d10cm": "k", "breach_mix10": "#c0392b", "breach_mix10_sel2": "#e8590c",
        "after_one": "k", "after_mix": "#c0392b"}


def wet_deposit(c, k):
    """流れのかかっている堆積(水深 5 cm 以上で、土層が 2 cm 以上あるセル)。"""
    return (c.frame("H", k) > 0.05) & (c.frame("Sd", k) > 0.02)


def wet_dm_profile(c, k):
    """本川に沿う、流れのかかっている堆積の表層の平均粒径 (m)(各 x で横断の平均。該当するセルがなければ NaN)。"""
    wet = wet_deposit(c, k) & (np.abs(c.y) < M.WG / 2 + 30.0)
    dm = np.where(wet, c.frame("Dm", k), 0.0).sum(axis=0)
    n = wet.sum(axis=0)
    return np.where(n > 0, dm / np.maximum(n, 1), np.nan)


def after_series(c):
    """このケースのフレームごとの量: 時刻 (分)、決壊口の高さ(谷筋の最低点で測る堤体の高さ。m)、堤体の跡(MIX_FOOT)に
    残る堆積 (m³。かさ)、その下流の堆積 (m³)、堤体の跡で流れのかかっている堆積の表層の平均粒径 (cm。混合粒径だけ)。"""
    area = c.dx * c.dx
    main = c.y < M.WG / 2 + 30.0 + M.basin_north(c.x, c.g["wb"])
    foot = main & (c.x >= MIX_FOOT[0]) & (c.x < MIX_FOOT[1])
    down = main & (c.x >= MIX_FOOT[1])
    out = []
    for k, t in c.frames:
        z = c.frame("Z", k)
        dz = np.clip(z - c.z0, 0.0, None)
        dm = np.nan
        if c.has("Dm", k):
            wet = wet_deposit(c, k) & foot
            dm = c.frame("Dm", k)[wet].mean() * 100.0 if wet.any() else np.nan
        out.append((t / 60.0, c.dam(z)[2], dz[foot].sum() * area, dz[down].sum() * area, dm))
    return np.array(out)


def ledger_out(name):
    """終了時の粒径階ごとの台帳(Screen_<ケース>.log)から、系外へ出た固体の体積 (m³): (掃流砂 [粒径階], 土石流 [粒径階])。"""
    bed, deb = [], []
    try:
        for ln in open(f"Screen_{name}.log", encoding="utf-8", errors="replace"):
            if "ledger class" in ln and "stock initial" in ln and " out " in ln:
                v = float(ln.split(" out ")[1].split()[0])
                (deb if "debris-flow solids" in ln else bed).append(v)
    except OSError:
        pass
    return bed, deb


def fig_mixed(done, mets):
    """粒度の幅を持つ堤体: (a) 決壊のハイドログラフ、(b) 決壊口の高さ(前半の終わりから決壊のあとの 3 時間まで)、
    (c) 谷筋の縦断(決壊の計算の終わりと、そのあと 3 時間)、(d) 流れのかかる堆積の表層の平均粒径。"""
    fig, axes = plt.subplots(2, 2, figsize=(13.0, 8.8), gridspec_kw=dict(hspace=0.32, wspace=0.22))
    ax = axes[0, 0]
    for n in ("breach", "breach_d10cm", "breach_mix10", "breach_mix10_sel2"):
        if n in done and mets[n]["qpk"] is not None:
            t, q2, q4, lake = done[n].hydro()
            ax.plot(t, q2, color=MCOL[n], lw=2.4 if n in ("breach", "breach_d10cm") else 1.4,
                    label=lab(n) + T("(ピーク %.0f m³/s、%.0f 分)", " (peak %.0f m³/s at %.0f min)") % (mets[n]["qpk"], mets[n]["tpk"]))
    ax.set_xlabel(T("時刻 (分)", "time (min)"))
    ax.set_ylabel(T("堤体の直下の流量 (m³/s)", "discharge just below the dam (m³/s)"))
    ax.set_title(T("(a) 決壊のハイドログラフ(粒径 3 cm・10 cm と粒度の幅)", "(a) Breach hydrographs (3 cm, 10 cm and graded)"), fontsize=10, loc="left")
    ax.legend(fontsize=7.5, loc="upper right")
    ax.grid(alpha=0.3)
    # (b) 決壊口の高さ(前半の終わりから)
    ax = axes[0, 1]
    for n, ls, lb in (("after_one", "-", None), ("after_mix", "-", None), ("breach_mix10_sel2", "-", None)):
        if n not in done:
            continue
        c = done[n]
        rows = [(t / 60.0, cc.dam(cc.frame("Z", k))[2]) for cc, k, t in c.chain() if t >= c.root().frames[-1][1] - 1.0]
        r = np.array(rows)
        ax.plot(r[:, 0], r[:, 1], color=MCOL[n], lw=1.8, ls=ls,
                label=lab(n) if n != "breach_mix10_sel2" else lab(n))
        if n.startswith("after"):
            ax.axvline(c.t0 / 60.0, color="#777777", lw=0.6, ls=":")
    ax.set_xlabel(T("時刻 (分)", "time (min)"))
    ax.set_ylabel(T("決壊口の高さ (m)", "height of the breach channel (m)"))
    ax.set_title(T("(b) 決壊口の高さ(谷筋の最も高い所。点線から先は掃流砂だけ)", "(b) Breach-channel height (beyond the dotted line: bed load only)"),
                 fontsize=10, loc="left")
    ax.legend(fontsize=7.5, loc="upper right")
    ax.grid(alpha=0.3)
    one, mix = done.get("breach_d10cm"), done.get("breach_mix10")
    if one is None or mix is None:
        save(fig, "mixed.webp")
        return
    # (c) 谷筋の縦断(決壊の計算の終わりと、そのあと)
    ax = axes[1, 0]
    xs = one.xc
    seg = (xs > 780.0) & (xs < 1300.0)
    prof0 = one.thalweg(one.z0)
    zl = None
    for c in (one, mix):
        ax.plot(xs[seg], (c.thalweg(c.frame("Z", c.frames[-1][0])) - prof0)[seg], color=MCOL[c.name], lw=1.1, ls="--",
                label=lab(c.name) + T("、%g 分", ", %g min") % (c.frames[-1][1] / 60.0))
    for n in ("after_one", "after_mix"):
        if n in done:
            c = done[n]
            kl, tl = c.frames[-1]
            zl = c.frame("Z", kl)
            ax.plot(xs[seg], (c.thalweg(zl) - prof0)[seg], color=MCOL[n], lw=1.9,
                    label=lab(n) + T("、%g 分", ", %g min") % (tl / 60.0))
    zr = one.frame("Z", one.frames[-1][0]) if zl is None else zl
    j = one.thalweg_cells(zr)
    rock = one.z0[j, np.arange(one.nx)] - prof0
    ax.fill_between(xs[seg], rock[seg], -0.3, step="mid", color="#bdbdbd", lw=0, label=T("谷筋のセルの基盤", "bedrock of the thalweg cells"))
    ax.set_ylim(-0.3, None)
    ax.set_xlabel("x (m)")
    ax.set_ylabel(T("元の河床からの高さ (m)", "height above the original bed (m)"))
    ax.set_title(T("(c) 本川の谷筋の縦断(粒径 10 cm と、1・5・40 cm)", "(c) Long profile of the main valley (10 cm and 1, 5, 40 cm)"), fontsize=10, loc="left")
    ax.legend(fontsize=7.5, loc="upper right")
    ax.grid(alpha=0.3)
    # (d) 流れのかかっている堆積の表層の平均粒径
    ax = axes[1, 1]
    ax.plot(xs[seg], wet_dm_profile(mix, mix.frames[-1][0])[seg] * 100, color=MCOL["breach_mix10"], lw=1.1, ls="--",
            label=lab("breach_mix10") + T("、%g 分", ", %g min") % (mix.frames[-1][1] / 60.0))
    for n, ls, lw in (("after_mix", "-", 1.9), ("breach_mix10_sel2", "-", 1.4)):
        if n in done:
            c = done[n]
            kl, tl = c.frames[-1]
            ax.plot(xs[seg], wet_dm_profile(c, kl)[seg] * 100, color=MCOL[n], ls=ls, lw=lw,
                    label=lab(n) + T("、%g 分", ", %g min") % (tl / 60.0))
    ax.axhline(100 * M.mix_mean(M.MIX10), color="#777777", lw=0.8, ls=":")
    ax.set_xlabel("x (m)")
    ax.set_ylabel(T("表層の平均粒径 (cm)", "surface mean grain size (cm)"))
    ax.set_title(T("(d) 流れのかかる堆積の表層の平均粒径(1・5・40 cm。点線は材料の平均)",
                   "(d) Surface mean grain size under the flow (1, 5, 40 cm; dotted = material mean)"), fontsize=10, loc="left")
    ax.legend(fontsize=7.5)
    ax.grid(alpha=0.3)
    save(fig, "mixed.webp")


# ---------------------------------------------------------------- 数表
def table_formation(cases, tmin=T_CMP):
    print(f"\nDam formation ({tmin:.0f} min)")
    print("| Case | Failure (min) | Dam height (m) | Crest x (m) | Face slopes: upstream / downstream | Deposit in the main river (10⁴ m³) | Deposit in the tributary (10⁴ m³) | Sediment still moving (10⁴ m³) | Colluvium left on the slope (10⁴ m³) |")
    print("|---|---|---|---|---|---|---|---|---|")
    for c in cases:
        s = series(c)
        i = int(np.argmin(np.abs(s[:, 0] - tmin)))
        k, t = c.nearest(tmin)
        su, sd_, ln = face_slopes(c, c.frame("Z", k))
        print(f"| {c.name} | {f(fail_time(s), '%.0f')} | {s[i, 5]:.1f} | {s[i, 7]:.0f} | {f(su, '%.3f')} / {f(sd_, '%.3f')} (length {f(ln)} m) | "
              f"{s[i, 2] / 1e4:.1f} | {s[i, 3] / 1e4:.1f} | {s[i, 4] / 1e4:.1f} | {s[i, 1] / 1e4:.1f} |")


def face_slopes(c, z, frac=0.1):
    """堤体の法面の勾配(縦断の、天端から元の河床からの高さが天端の高さの frac 倍になる所までの平均)と、川に沿う長さ
    (高さが frac 倍を超える区間)。戻り値は (上流側, 下流側, 長さ m)。堤体がなければ None。"""
    prof = c.thalweg(z) - c.thalweg(c.z0)
    xd, zc, hd = c.dam(z)
    if hd < 1.0:
        return None, None, None
    i = int(np.argmin(np.abs(c.xc - xd)))
    lo = i
    while lo > 0 and prof[lo - 1] > frac * hd:
        lo -= 1
    hi = i
    while hi < c.nx - 1 and prof[hi + 1] > frac * hd:
        hi += 1
    zt = c.thalweg(z)
    su = (zt[i] - zt[lo]) / max((i - lo) * c.dx, c.dx)
    sd_ = (zt[i] - zt[hi]) / max((hi - i) * c.dx, c.dx)
    return su, sd_, (hi - lo + 1) * c.dx


def table_fill(done, mets):
    print("\nPonding (terrain and water level at the end of the first half)")
    print("| Case | Basin floor width (m) | Grain size | Failure (min) | Blockage (min) | Dam height (m) | Crest elevation (m) | Crest x (m) | Lake volume up to the crest (10⁴ m³) | "
          "End of the first half (min) | Water level then (m) | Difference from the crest (m) | Discharge then at x = 1100 m (m³/s) | Max discharge from after the rain (70 min) to the end of the first half (m³/s) | Start of overtopping in the continued second half (min) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for n in FILL + ("drain",):
        if n not in done:
            continue
        c, m = done[n], mets[n]
        t, q2, q4, lake = c.hydro()
        s = series(c) if c.has("Hs", c.frames[0][0]) else None
        tfail = fail_time(s) if s is not None else None
        tend = t[-1] if n != "drain" else 200.0                    # 保存の時刻(計算の終わり)
        iend = int(np.argmin(np.abs(t - tend)))
        w = (t >= 70.0) & (t <= tend)
        nx = NEXT.get(n)
        tov = mets[nx]["tov"] if nx in done else None
        g = c.g
        grain = {"fill_d10": "10 cm", "fill_mix10": "1, 5, 40 cm"}.get(n, "3 cm")
        print(f"| {n} | {g['wb']:g} | {grain} | {f(tfail)} | {f(m['tblk'], '%.1f')} | {f(m['hdam0'], '%.1f')} | {f(m['zc0'], '%.2f')} | {f(m['xdam'])} | "
              f"{f(None if m['vlake'] is None else m['vlake'] / 1e4, '%.1f')} | {tend:.0f} | {lake[iend]:.2f} | "
              f"{f(None if m['zc0'] is None else m['zc0'] - lake[iend], '%.2f')} | {q2[iend]:.2f} | {q2[w].max():.2f} | {f(tov, '%.1f')} |")
    if "drain" in done:
        c = done["drain"]
        t, q2, q4, lake = c.hydro()
        f3 = c.csv("flux", 3)                       # x = 1800 m(仮排水路の吐口 x = 1200 m より下流)
        q3 = np.interp(t, f3[:, 1], f3[:, 2])
        zin = float(M.zf_axis(M.CULV_XIN)) + M.CULV_RISE
        on = t[int(np.argmax(lake > zin))] if (lake > zin).any() else None
        print(f"drain: time the lake level exceeds the inlet invert {zin:.2f} m: {f(on, '%.1f')} min")
        for tm in (45.0, 60.0, 70.0, 90.0, 110.0, 150.0, 200.0, 240.0, t[-1]):
            i = int(np.argmin(np.abs(t - tm)))
            print(f"drain {t[i]:.0f} min: lake level {lake[i]:.2f} m, just below the dam {q2[i]:.2f} m³/s, x = 1800 m {q3[i]:.2f} m³/s"
                  f" (drain-pipe flow ≈ {q3[i] - q2[i]:.2f}), village {q4[i]:.2f} m³/s")
        print(f"drain: max lake level {lake.max():.2f} m ({t[int(np.argmax(lake))]:.0f} min), max discharge at the village {q4[t > 30].max():.1f} m³/s, "
              f"mean damage ratio of the houses {houses(c)[1]:.3f}, max flow depth on the floodplain {c.bil('D9999')[(c.x > 2100) & (c.y > M.WC / 2 + 5) & (c.y < 170)].max():.2f} m")


def table_breach(done, mets):
    print(f"\nBreach (continued from the save of the first half; remaining dam and lake level {T_LATE:.0f} min after the start of overtopping)")
    print("| Case | Inflow (m³/s) | Dam height (m) | Lake volume (10⁴ m³) | Start of overtopping (min) | Peak discharge: just below the dam / village (m³/s) | Ratio to the inflow | Overtopping to peak (min) | Rise (min) | "
          "Largest lake-level fall in 10 minutes (m) | Remaining dam (m) | Lake level (m) | Mean damage ratio by row (from the bank) | Mean damage ratio | Costa | Tabata et al. | Ishikawa et al. |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for n in CONDS + SPREAD:
        if n not in done:
            continue
        c, m = done[n], mets[n]
        if m["qpk"] is None:
            print(f"| {n} | {m['qin']:g} | no overtopping (end of the computation {c.frames[-1][1] / 60:.0f} min) |")
            continue
        ratio = m["qpk"] / m["qin"]
        late = "" if m["t1"] >= m["tov"] + T_LATE - 1.0 else f" ({m['t1']:.0f} min)"
        print(f"| {n} | {m['qin']:g} | {m['hdam0']:.1f} | {m['vlake'] / 1e4:.1f} | {m['tov']:.1f} | {m['qpk']:.0f} / {m['qpk_v']:.0f} | {ratio:.1f} | "
              f"{m['tpk'] - m['tov']:.1f} | {f(m['rise'], '%.1f')} | {f(m['drop10'], '%.1f')} | {m['hdam1']:.1f}{late} | {m['lake1']:.2f} | "
              f"{' / '.join('%.2f' % v for v in house_rows(c))} | {houses(c)[1]:.2f} | {costa(m['vlake'], m['hdam0']):.0f} | "
              f"{tabata(m['hdam0'], m['qin']):.0f} | {ishikawa(m['vlake'], m['hdam0']):.0f} |")
    print("\nSpread of the results (aligned on the time from the start of overtopping)")
    print("| Case | Inflow (m³/s) | Start of overtopping (min) | Peak discharge: just below the dam / village (m³/s) | Overtopping to peak (min) | Intermediate dip | Mean damage ratio by row (from the bank) |")
    print("|---|---|---|---|---|---|---|")
    for n in sorted([n for n in ("breach",) + SPREAD if n in done], key=M.case_inflow):
        m = mets[n]
        if m["tov"] is None:
            continue
        t, q2, q4, lake = done[n].full_hydro()
        lo = [q2[(t >= m["tov"] + a) & (t < m["tov"] + a + 10.0)].min() for a in (20.0, 30.0, 40.0)]
        print(f"| {n} | {m['qin']:g} | {m['tov']:.1f} | {m['qpk']:.0f} / {m['qpk_v']:.0f} | {m['tpk'] - m['tov']:.1f} | "
              f"{dip_ratio(done[n], m):.2f} | {' / '.join('%.2f' % v for v in house_rows(done[n]))} | "
              f"min discharge in each 10 min, 20-50 min after the start of overtopping {', '.join('%.0f' % v for v in lo)} m³/s |")
        for a in (100.0, 200.0, 300.0, 400.0):
            ia = np.argmax((t >= m["tov"]) & (q2 > a)) if ((t >= m["tov"]) & (q2 > a)).any() else None
            if ia is not None:
                print(f"    {n}: discharge exceeds {a:.0f} m³/s {t[ia] - m['tov']:.2f} min after the start of overtopping")


def table_mixed(done, mets):
    print("\nDam of graded sediment (breach)")
    for n in ("breach", "breach_d10cm", "breach_mix10", "breach_mix10_sel2"):
        if n in done and mets[n]["qpk"] is not None:
            m, c = mets[n], done[n]
            t, q2, q4, lake = c.hydro()
            k = c.frames[-1][0]
            print(f"{n}: peak {m['qpk']:.1f} m³/s at {m['tpk']:.1f} min (overtopping {m['tov']:.1f} min, rise {f(m['rise'], '%.1f')} min), "
                  f"at the end of the computation ({t[-1]:.0f} min) dam height {c.dam(c.frame('Z', k))[2]:.2f} m, lake level {lake[-1]:.2f} m")
    for n in ("breach_mix10", "breach_mix10_sel2"):
        if n in done:
            c = done[n]
            dm = wet_dm_profile(c, c.frames[-1][0]) * 100.0
            for x0, x1 in ((MIX_FOOT[0], MIX_FOOT[1]), (MIX_FOOT[1], 1400.0), (1400.0, 2000.0)):
                seg = (c.xc >= x0) & (c.xc < x1)
                if np.isfinite(dm[seg]).any():
                    print(f"{n} end of the computation: surface mean grain size of the deposit under the flow at x = {x0:g}-{x1:g} m {np.nanmean(dm[seg]):.2f} cm"
                          f" ({np.nanmin(dm[seg]):.2f}-{np.nanmax(dm[seg]):.2f})")
    print("After the breach. case, time (min), breach height (m), deposit on the dam site (m³, bulk), deposit downstream (m³), surface mean grain size on the dam site (cm), lake level (m)")
    for n in ("after_one", "after_mix"):
        if n not in done:
            continue
        c = done[n]
        s = after_series(c)
        t, q2, q4, lake = c.hydro()
        t0 = s[0, 0]
        for hh in (0.0, 0.5, 1.0, 2.0, 3.0):
            r = s[np.argmin(np.abs(s[:, 0] - (t0 + 60.0 * hh)))]
            print(f"{n}, {r[0]:.0f}, {r[1]:.2f}, {r[2]:.0f}, {r[3]:.0f}, {r[4]:.1f}, {lake[np.argmin(np.abs(t - r[0]))]:.2f}")
        print(f"{n}: lowering of the breach {s[0, 1] - s[-1, 1]:.2f} m, loss of the deposit on the dam site {s[0, 2] - s[-1, 2]:.0f} m³ ({(1.0 - s[-1, 2] / s[0, 2]) * 100:.1f} %)")
        if not np.isnan(s[-1, 4]):
            k = c.frames[-1][0]
            dm = c.frame("Dm", k)[wet_deposit(c, k) & (c.x >= MIX_FOOT[0]) & (c.x < MIX_FOOT[1]) & (np.abs(c.y) < M.WG / 2 + 30.0)] * 100.0
            print(f"{n}: surface mean grain size of the deposit under the flow on the dam site at the end of the computation: mean {dm.mean():.1f} cm, max {dm.max():.1f} cm")
    if "breach_mix10_sel2" in done:
        c = done["breach_mix10_sel2"]
        s = after_series(c)
        t, q2, q4, lake = c.hydro()
        for tm in (240.0, 270.0, 300.0, 330.0, 360.0):
            r = s[np.argmin(np.abs(s[:, 0] - tm))]
            print(f"breach_mix10_sel2 {r[0]:.0f} min: breach height {r[1]:.2f} m, lake level {lake[np.argmin(np.abs(t - r[0]))]:.2f} m, surface mean grain size {r[4]:.1f} cm")
    print("Solids that left the domain (m³). case: bed load [per size class] / debris flow [per size class]")
    for n in ("fill_mix10", "breach_mix10", "breach_mix10_sel2", "after_mix"):
        bed, deb = ledger_out(n)
        if bed or deb:
            tb, td = sum(bed), sum(deb)
            print(f"{n}: " + ", ".join(f"{v:.1f}" for v in bed) + (" (fractions " + ", ".join(f"{v / tb:.2f}" for v in bed) + ")" if tb > 0 and len(bed) > 1 else "")
                  + " / " + ", ".join(f"{v:.1f}" for v in deb) + (" (fractions " + ", ".join(f"{v / td:.2f}" for v in deb) + ")" if td > 0 and len(deb) > 1 else ""))


def main():
    fig_setup()
    cases = load()
    done = {n: c for n, c in cases.items() if c.ok}
    print("computed:", " ".join(done) if done else "none (only setup.webp was drawn)")
    mets = {n: metrics(c) for n, c in done.items()}
    # ---- 前半
    if "base" in done:
        base = done["base"]
        s = series(base)
        tf = fail_time(s)
        print("base: failure", tf, "min, arrival at the confluence", arrival_time(base), "min")
        fig_sequence(base, tf)
        fig_series(base, s, done.get("breach"), mets["base"])
    form = [done[n] for n in FORM if n in done]
    if len(form) > 1:
        fig_formation(form)
        table_formation(form)
    if "base" in done:
        fig_fill(done, mets)
        table_fill(done, mets)
    # ---- 後半
    if "breach" in done and mets["breach"]["tov"] is not None:
        b, m = done["breach"], mets["breach"]
        fig_breach_seq(b, m)
        fig_hydro(b, m)
        fig_profile(b, m)
        print("breach:", {k: (round(float(v), 2) if v is not None else None) for k, v in m.items()})
    vil = [done[n] for n in ("breach_small", "breach", "breach_large", "breach_d10cm") if n in done]
    if vil:
        fig_village(vil)
    fig_spread(done, mets)
    if any(n in done for n in CONDS):
        fig_conditions(done, mets)
        fig_breach_sum(done, mets)
        table_breach(done, mets)
    if "breach_d10cm" in done or "breach_mix10" in done:
        fig_mixed(done, mets)
        table_mixed(done, mets)


if __name__ == "__main__":
    main()
