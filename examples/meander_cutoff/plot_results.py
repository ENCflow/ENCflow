#!/usr/bin/env python3
"""examples/meander_cutoff の結果の図と数表。

  python3 plot_results.py      # figs/(日本語ラベルの図)と数表
  python3 plot_results.py en   # en/figs/(英語ラベルの図)と数表

  figs/sequence.webp           出水あり(result)の経過: 流速と河床変化(30 分 = 地形 5 h ごと)
  figs/states.webp             全構成の流れの状態(流れている・滞水・乾いた初期河道)の推移
  figs/final_slump_fines.webp  出水なし・粘着性+崩落土塊+細粒分(result_slump_fines)の終了時と細粒分の厚さ

領域(plot_setup.py と同じ定義): ループ = 初期河道のうち y > 70 m(2,265 セル。x = 160 m より西が
ループ 1、東がループ 2)。
「流れている」は h > 0.05 m かつ |V| > 0.3 m/s。3 つの陸 = 出水で流れが横切る初期の陸(ループ 1 の脚の間
x = 100〜120 m・y = 55〜90 m、2 つのループの間 x = 150〜175 m・y = 90〜140 m、ループ 2 の脚の間
x = 205〜225 m・y = 100〜145 m)。下の湾曲 = 2 つのループをつなぐ南へ張り出す湾曲(初期河道のうち
y <= 70 m・x = 115〜210 m。469 セル)。
出水なしの構成は数表(20 h ごと)の後に全出力(5 h ごと)の推移、計算領域の南北の端に水が届いた時刻と、
終了時にループ 2 の滞水が流れている河道と水面でつながる割合(水深 > 0.05 m のセルの 4 近傍の連結)を、
細粒分の構成は細粒分の厚い所を出す。
存在する結果ディレクトリだけを扱う。台帳は画面出力 Screen_<名>.log(param.txt は Screen.log)から読む。
依存: numpy, matplotlib
"""
import os
import re
import sys
from collections import deque
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_init as mi
from plot_setup import loops, LANDS_XY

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


def save(fig, name, dpi=80):
    """図を保存して閉じる(.svg か可逆の .webp。figsave.py が見つからなければ .png)。"""
    path = os.path.join(FIGDIR, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=dpi)
    else:
        path = os.path.splitext(path)[0] + ".png"
        fig.savefig(path, dpi=dpi)
    plt.close(fig)
    print("wrote", os.path.relpath(path))


MORFAC = 10.0
z0 = np.loadtxt("z.txt"); h0 = np.loadtxt("h.txt")
NY, NX = z0.shape
DX = mi.DX
x = (np.arange(NX) + 0.5) * DX
y = (np.arange(NY) + 0.5) * DX
ext = [0, NX * DX, 0, NY * DX]
loop = loops(h0)
# 上流側のループ(ループ 1)と下流側のループ(ループ 2)。x = 160 m は 2 つのループの間の陸
LOOPS = ((loop & (x[None, :] <= 160.0)), (loop & (x[None, :] > 160.0)))
# 出水で流れが横切る 3 つの陸(初期の陸のセル): ループ 1 の脚の間、2 つのループの間、ループ 2 の脚の間
LANDS = [("between the limbs of loop 1",) + LANDS_XY[0],
         ("between the two loops",) + LANDS_XY[1],
         ("between the limbs of loop 2",) + LANDS_XY[2]]
LANDM = [(h0 == 0) & (x[None, :] >= xa) & (x[None, :] <= xb) & (y[:, None] >= ya) & (y[:, None] <= yb)
         for _, (xa, xb), (ya, yb) in LANDS]
LANDALL = LANDM[0] | LANDM[1] | LANDM[2]
# 下の湾曲: ループ 1 の下流側の脚から南へ回ってループ 2 の上流側の脚へつなぐ湾曲(初期河道のうち y <= 70 m)
BEND = (h0 > 0) & (y[:, None] <= 70.0) & (x[None, :] > 115.0) & (x[None, :] < 210.0)
# (結果ディレクトリ, 設定ファイル, 画面出力, 日本語名, 英語名)
CASES = [("result", "param.txt", "Screen.log", "出水あり(安息角 40°)", "flood (repose 40°)"),
         ("result_slump", "param_slump.txt", "Screen_slump.log", "出水あり+崩落土塊", "flood + slump blocks"),
         ("result_noflood", "param_noflood.txt", "Screen_noflood.log", "出水なし: 対照(安息角 40°)", "no flood: control (repose 40°)"),
         ("result_slump_noflood", "param_slump_noflood.txt", "Screen_slump_noflood.log", "出水なし: 安息角 40° + 崩落土塊",
          "no flood: repose 40° + slump blocks"),
         ("result_slump_cohesive", "param_slump_cohesive.txt", "Screen_slump_cohesive.log", "出水なし: 粘着性 + 崩落土塊",
          "no flood: cohesive + slump blocks"),
         ("result_slump_fines", "param_slump_fines.txt", "Screen_slump_fines.log", "出水なし: 粘着性 + 崩落土塊 + 細粒分",
          "no flood: cohesive + slump blocks + fines")]
# 計算中の結果(FILENUMBER.csv が空)は外す
CASES = [c for c in CASES if os.path.exists(c[0] + "/FILENUMBER.csv") and
         any(l.strip() and not l.startswith("#") for l in open(c[0] + "/FILENUMBER.csv"))]
NAME = {c[0]: (c[4] if EN else c[3]) for c in CASES}


def rd(rdir, name, k):
    return np.loadtxt("%s/%s%04d.txt" % (rdir, name, k))


def times(rdir):
    """出力番号 → 水理の時間 (s)"""
    return {int(l.split(",")[0]): float(l.split(",")[2])
            for l in open(rdir + "/FILENUMBER.csv") if not l.startswith("#") and int(l.split(",")[0]) < 9000}


def hydrograph(pfile):
    """設定ファイルの inflow_val(分, m³/s)。ENCflow と同じく折れ線で補間する"""
    pts = sorted((float(m.group(1)), float(m.group(2))) for m in
                 (re.match(r"\s*inflow_val\(1:2,\d+,1\)\s*=\s*([0-9.]+),\s*([0-9.]+)", l) for l in open(pfile)) if m)
    tq = np.array(pts)
    return lambda ts: float(np.interp(ts / 60.0, tq[:, 0], tq[:, 1]))


# ループの頂点(中心線の向きが東になる点。路長 s = LIN + Λ/2 と LIN + 3Λ/2)の x
APEX_X = [min(mi.pts, key=lambda p: abs(p[0] - s))[1] - mi.XMIN for s in (mi.LIN + mi.LAM / 2, mi.LIN + 1.5 * mi.LAM)]


def qtop(h, vv, n):
    """ループ n(0, 1)の頂部を回る流量の目安: 頂点を南北に切る線(y >= 140 m)に沿う h|V| Δx の和(m³/s)。
    出力は流速の大きさだけなので、流れが線に直交しない所や渦があると大きめに出る"""
    j = int(APEX_X[n] / DX); m = y >= 140.0
    return float((h[m, j] * vv[m, j]).sum() * DX)


def qbend(h, vv):
    """下の湾曲を通る流量の目安: 湾曲の底を南北に切る線(x = 165 m、y <= 70 m)に沿う h|V| Δx の和(m³/s)"""
    j = int(165.0 / DX); m = y <= 70.0
    return float((h[m, j] * vv[m, j]).sum() * DX)


def state(rdir, k):
    h = rd(rdir, "H", k); vv = rd(rdir, "V", k); z = rd(rdir, "Z", k)
    flowing = (h > 0.05) & (vv > 0.3)
    return h, vv, z, flowing


def label4(m):
    """真のセルの 4 近傍の連結成分の番号(0 = 偽のセル)"""
    lab = np.zeros(m.shape, int)
    n = 0
    for j0, i0 in zip(*np.nonzero(m)):
        if lab[j0, i0]:
            continue
        n += 1
        lab[j0, i0] = n
        dq = deque([(j0, i0)])
        while dq:
            j, i = dq.popleft()
            for jj, ii in ((j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)):
                if 0 <= jj < m.shape[0] and 0 <= ii < m.shape[1] and m[jj, ii] and not lab[jj, ii]:
                    lab[jj, ii] = n
                    dq.append((jj, ii))
    return lab


def ledger(log):
    out = {}
    if not os.path.exists(log):
        return out
    pats = {"repose": r"angle-of-repose avalanching moved\s+([0-9.Ee+-]+)",
            "rockfall": r"rockfall moved\s+([0-9.Ee+-]+)",
            "fines": r"bed load carried\s+([0-9.Ee+-]+)",
            "dzclip": r"fluvial dzmax clip fired on\s+([0-9]+)"}
    for line in open(log, errors="replace"):
        for k, p in pats.items():
            m = re.search(p, line)
            if m:
                out[k] = float(m.group(1))
    return out


# ------------------------------------------------------------------ 数表
print("regions: loops %d cells (loop 1 %d, loop 2 %d), lower bend %d cells; apexes of the loops at x = %.0f m and %.0f m" % (
    loop.sum(), LOOPS[0].sum(), LOOPS[1].sum(), BEND.sum(), APEX_X[0], APEX_X[1]))
for rdir, pfile, log, _, name_en in CASES:
    tm = times(rdir); ks = sorted(tm)
    Q = hydrograph(pfile)
    flood = max(Q(t) for t in tm.values()) > 20.0
    print()
    print("## %s(%s)" % (name_en, rdir))
    print("| t (min) | Landform time (h) | Q (m³/s) | Flowing cells in the loops | Discharge round the top (estimate), loop 1 / 2 (m³/s) "
          "| Flowing cells on the three lands (of %d cells) / mean bed change of the lands (m) | Flowing cells in the lower bend (of %d cells) "
          "| Wet outside the initial channel | Deepest scour (m) |" % (LANDALL.sum(), BEND.sum()))
    print("|---|---|---|---|---|---|---|---|---|")
    # 出水ありは全出力(30 分 = 地形 5 h ごと)、出水なし(地形 180 h)は 20 h ごと
    for k in (ks[1:] if flood else [k for k in ks if k > 0 and k % 4 == 0]):
        h, vv, z, fl = state(rdir, k)
        print("| %.0f | %.0f | %.0f | %d | %.1f / %.1f | %d / %+.2f | %d | %d | %.2f |" % (
            tm[k] / 60, tm[k] * MORFAC / 3600, Q(tm[k]), (fl & loop).sum(), qtop(h, vv, 0), qtop(h, vv, 1),
            (fl & LANDALL).sum(), (z - z0)[LANDALL].mean(), (fl & BEND).sum(), ((h > 0.05) & (h0 == 0)).sum(), (z - z0).min()))
    # 短絡の時期: ループで流れているセルが初めてループのセル数の半分を下回った出力(初期の出力 0 は流速 0 なので除く)
    nloop = {k: (state(rdir, k)[3] & loop).sum() for k in ks[1:]}
    cut = next((k for k in ks[1:] if nloop[k] < 0.5 * loop.sum()), None)
    K = ks[-1]
    h, vv, z, fl = state(rdir, K); dz = z - z0

    def interval(k):
        return "between %.0f and %.0f h of landform time" % (tm[ks[ks.index(k) - 1]] * MORFAC / 3600, tm[k] * MORFAC / 3600)
    print("cutoff (flowing cells in the loops < %d): %s" % (0.5 * loop.sum(), "none" if cut is None else interval(cut)))
    if cut is not None:
        # 短絡の後に流れがループへ戻った時期: ループで流れているセルが 1 出力で 100 以上増えた出力
        # (出水なしでは、2 つのループの間の陸が切れてループ 1 からループ 2 の上流側の脚へ流れが入る時)
        back = next((k for k in ks[ks.index(cut) + 1:] if nloop[k] - nloop[ks[ks.index(k) - 1]] >= 100), None)
        print("flow returned to the loops after the cutoff (flowing cells in the loops up by 100 or more in one output): %s" % (
            "none" if back is None else interval(back)))
    if not flood:
        ser = [state(rdir, k) for k in ks[1:]]
        print("all outputs (morphological time %s h): flowing cells in the loops %s" % (
            ", ".join("%.0f" % (tm[k] * MORFAC / 3600) for k in ks[1:]), " ".join("%d" % (s_[3] & loop).sum() for s_ in ser)))
        print("all outputs: indicative discharge around the top of loop 2 (m³/s) %s" % " ".join("%.1f" % qtop(s_[0], s_[1], 1) for s_ in ser))
        print("all outputs: indicative discharge through the lower bend (m³/s) %s" % " ".join("%.1f" % qbend(s_[0], s_[1]) for s_ in ser))
        print("all outputs: wet cells outside the initial channel %s" % " ".join("%d" % ((s_[0] > 0.05) & (h0 == 0)).sum() for s_ in ser))
        # 計算領域の南北の端の行に水が届いた最初の出力(端は壁として働き、河岸はそこから先へ後退しない)
        for nm, jr, m in (("south, lower bend (x < 230 m)", 0, x < 230), ("south, bend before the outlet straight (x >= 230 m)", 0, x >= 230),
                          ("north, loop 1 (x <= 160 m)", NY - 1, x <= 160), ("north, loop 2 (x > 160 m)", NY - 1, x > 160)):
            wr = [(s_[0][jr] > 0.05) & m for s_ in ser]
            first = next((tm[ks[1:][q]] * MORFAC / 3600 for q, w_ in enumerate(wr) if w_.any()), None)
            if first is not None:
                xs = x[np.any(wr, axis=0)]
                print("edge of the domain in the %s: first reached by water at the output of %.0f h, x = %.0f-%.0f m, wet cells in the row at the end %d" % (
                    nm, first, xs.min() - DX / 2, xs.max() + DX / 2, wr[-1].sum()))
    print("lands at the end: " + "; ".join("%s: flowing %d / %d cells, mean bed change %+.2f m" % (
        LANDS[n][0], (fl & m).sum(), m.sum(), dz[m].mean()) for n, m in enumerate(LANDM)))
    print("at the end: wet cells %d (outside the initial channel %d), flowing cells in the loops %d" % (
        (h > 0.05).sum(), ((h > 0.05) & (h0 == 0)).sum(), (fl & loop).sum()))
    sf = rd(rdir, "Sf", K) if os.path.exists("%s/Sf%04d.txt" % (rdir, K)) else None
    for n, lp in enumerate(LOOPS):
        print("initial channel of loop %d at the end (%d cells): flowing %d, standing water %d, dry %d, mean bed change %+.2f m%s" % (
            n + 1, lp.sum(), (fl & lp).sum(), ((h > 0.05) & ~fl & lp).sum(), ((h <= 0.05) & lp).sum(), dz[lp].mean(),
            "" if sf is None else ", fines thickness Sf mean %.2f m, max %.2f m" % (sf[lp].mean(), sf[lp].max())))
    print("initial channel of the lower bend at the end (%d cells): flowing %d, standing water %d, dry %d, mean bed change %+.2f m" % (
        BEND.sum(), (fl & BEND).sum(), ((h > 0.05) & ~fl & BEND).sum(), ((h <= 0.05) & BEND).sum(), dz[BEND].mean()))
    if not flood:
        # 流れているセルを最も多く含む水面(水深 > 0.05 m の 4 近傍の連結)に入るループ 2 の滞水のセル
        lab = label4(h > 0.05)
        ids, cnt = np.unique(lab[fl], return_counts=True)
        still = (h > 0.05) & ~fl & LOOPS[1]
        joined = still & (lab == ids[cnt.argmax()])
        print("cells of the standing water in loop 2 at the end joined by the water surface to the flowing channel: %d / %d (%.0f %%)" % (
            joined.sum(), still.sum(), 100.0 * joined.sum() / max(still.sum(), 1)))
    if sf is not None:
        jm, im_ = np.unravel_index(sf.argmax(), sf.shape)
        print("fines thickness Sf: mean over the wet cells %.2f m, mean over the wet cells outside the initial channel %.2f m, max %.2f m (x = %.0f m, y = %.0f m)" % (
            sf[h > 0.05].mean(), sf[(h > 0.05) & (h0 == 0)].mean(), sf.max(), x[im_], y[jm]))
        # ループ 2 の厚い所(頂点 x で上流側・下流側の脚に分ける)
        for side, sm in (("upstream leg", x[None, :] <= APEX_X[1]), ("downstream leg", x[None, :] > APEX_X[1])):
            for th in (0.3, 0.5):
                m = LOOPS[1] & sm & (sf > th)
                if m.any():
                    jj, ii = np.nonzero(m)
                    print("loop 2, %s, Sf > %.1f m: %d cells, x = %.0f-%.0f m, y = %.0f-%.0f m, Sf %.2f-%.2f m, dry %d" % (
                        side, th, m.sum(), x[ii].min(), x[ii].max(), y[jj].min(), y[jj].max(), sf[m].min(), sf[m].max(),
                        (m & (h <= 0.05)).sum()))
        # ループ 2 の上部(短絡の直前の出力で水のあったセルのうち x > 170 m、y >= 100 m)の細粒分の推移: 流れの止まった間と、戻った後
        fc = [(st[3] & loop).sum() for st in ser]
        kc = next((q for q, c in enumerate(fc) if c < loop.sum() / 2), None)
        if kc:
            up = (ser[kc - 1][0] > 0.05) & (x[None, :] > 170) & (y[:, None] >= 100)
            print("fines in the upper part of loop 2 (%d cells inside / %d outside the initial channel), mean thickness (m): %s" % ((up & (h0 > 0)).sum(), (up & (h0 == 0)).sum(),
                "; ".join("%.0f h %.2f / %.2f" % (tm[k] * MORFAC / 3600, s_[up & (h0 > 0)].mean(), s_[up & (h0 == 0)].mean()) for k, s_ in ((k, rd(rdir, "Sf", k)) for k in ks[1:][kc - 1:]))))
            print("fines in the upper part of loop 2 outside the initial channel at the end: max %.2f m, share of the cells above 0.5 m %.0f %%" % (
                sf[up & (h0 == 0)].max(), 100 * (sf[up & (h0 == 0)] > 0.5).mean()))
        lm = (x[None, :] >= 120) & (x[None, :] <= 160) & (y[:, None] >= 20) & (y[:, None] <= 100) & (sf > 0)
        print("fines in the lower part of the downstream leg of loop 1 (x = 120-160 m, y = 20-100 m): mean %.2f m, max %.2f m; total volume of the fines in the bed %.0f m³, on dry cells %.0f %%" % (
            sf[lm].mean(), sf[lm].max(), sf.sum() * DX * DX, 100 * sf[h <= 0.05].sum() / sf.sum()))
        print("6 cells with the thickest Sf: " + "; ".join("%.2f m at x = %.0f, y = %.0f m (depth %.2f m, velocity %.2f m/s)" % (
            sf[j, i], x[i], y[j], h[j, i], vv[j, i]) for j, i in
            (np.unravel_index(t, sf.shape) for t in np.argsort(sf.ravel())[::-1][:6])))
    lg = ledger(log)
    if lg:
        print("ledger: angle-of-repose avalanching %s m³, slump blocks %s m³, fines carried with the bed load %s m³, fluv_dzmax fired on %s edges" % tuple(
            "–" if lg.get(k) is None else "{:,.0f}".format(lg[k]) for k in ("repose", "rockfall", "fines", "dzclip")))


# ------------------------------------------------------------------ 図
def sequence(rdir, pfile, fname):
    """初期(流速 0)を除く全出力の流速と河床変化"""
    tm = times(rdir); ks = sorted(tm)[1:]
    Q = hydrograph(pfile)
    fig, axes = plt.subplots(len(ks), 2, figsize=(12, 2.95 * len(ks)))
    for n, k in enumerate(ks):
        h, vv, z, fl = state(rdir, k)
        ax = axes[n, 0]
        im = ax.imshow(np.where(h > 0.05, vv, np.nan), origin="lower", extent=ext, cmap="magma", vmin=0, vmax=2)
        ax.contour(x, y, h0 > 0, levels=[0.5], colors="c", linewidths=0.4)
        ax.set_title(T("|V| (m/s) %.0f 分、Q = %.0f m³/s(地形 %.0f h)", "|V| (m/s) at %.0f min, Q = %.0f m³/s (landform %.0f h)")
                     % (tm[k] / 60, Q(tm[k]), tm[k] * MORFAC / 3600), fontsize=9, loc="left")
        fig.colorbar(im, ax=ax, shrink=0.85, pad=0.01)
        ax = axes[n, 1]
        im = ax.imshow(z - z0, origin="lower", extent=ext, cmap="RdBu_r", vmin=-2, vmax=2)
        ax.contour(x, y, h0 > 0, levels=[0.5], colors="k", linewidths=0.3)
        ax.set_title(T("河床変化 z − z0 (m)", "bed change z − z0 (m)"), fontsize=9, loc="left")
        fig.colorbar(im, ax=ax, shrink=0.85, pad=0.01)
    for ax in axes.ravel():
        ax.tick_params(labelsize=7)
    fig.tight_layout(); save(fig, fname)


# 流れの状態の色: 乾いた陸、乾いた初期河道、滞水(h > 0.05 m、|V| <= 0.3 m/s)、
# 初期河道の中で流れている、初期河道の外で流れている
SCOL = np.array([[0.99, 0.98, 0.95], [0.78, 0.78, 0.78], [0.62, 0.80, 0.95], [0.45, 0.05, 0.08], [0.92, 0.33, 0.20]])
SLAB = [T("乾いた陸", "dry land"), T("乾いた初期河道", "dry initial channel"), T("滞水(|V| ≤ 0.3 m/s)", "standing water (|V| ≤ 0.3 m/s)"),
        T("流れている(初期河道の中)", "flowing (inside initial channel)"), T("流れている(初期河道の外)", "flowing (outside initial channel)")]


def states(fname):
    """各構成の流れの状態。出水ありは地形 5・15・20・30 h、出水なしは 80・100・140・180 h"""
    rows = [c for c in CASES]
    hrs_f, hrs_n = [5, 15, 20, 30], [80, 100, 140, 180]
    fig, axes = plt.subplots(len(rows), 4, figsize=(15, 2.75 * len(rows) + 0.6), squeeze=False)
    for i, (rdir, pfile, _, _, _) in enumerate(rows):
        tm = times(rdir); ks = sorted(tm)
        Q = hydrograph(pfile)
        flood = max(Q(t) for t in tm.values()) > 20.0
        for n, hr in enumerate(hrs_f if flood else hrs_n):
            ax = axes[i, n]
            k = min(ks, key=lambda kk: abs(tm[kk] * MORFAC / 3600 - hr))
            h, vv, z, fl = state(rdir, k)
            cat = np.where(h0 > 0, 1, 0)
            cat = np.where((h > 0.05) & ~fl, 2, cat)
            cat = np.where(fl & (h0 > 0), 3, cat)
            cat = np.where(fl & (h0 == 0), 4, cat)
            ax.imshow(SCOL[cat], origin="lower", extent=ext, interpolation="nearest")
            ax.contour(x, y, loop, levels=[0.5], colors="k", linewidths=0.4)
            ax.set_title(T("地形 %.0f h、Q = %.0f m³/s。ループで流れている %d", "landform %.0f h, Q = %.0f m³/s; loop flowing %d")
                         % (tm[k] * MORFAC / 3600, Q(tm[k]), (fl & loop).sum()), fontsize=8, loc="left")
            ax.tick_params(labelsize=6)
            if n == 0:
                ax.set_ylabel(NAME[rdir], fontsize=8)
    from matplotlib.patches import Patch
    hd = [Patch(facecolor=SCOL[j], edgecolor="0.5", label=SLAB[j]) for j in range(5)]
    from matplotlib.lines import Line2D
    hd += [Line2D([], [], color="k", lw=0.8, label=T("ループ(初期河道のうち y > 70 m)", "loop (initial channel, y > 70 m)"))]
    fig.legend(handles=hd, loc="lower center", ncol=3, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, 0.045, 1, 1)); save(fig, fname)


def final(rdir, fname, fines=False):
    tm = times(rdir); K = sorted(tm)[-1]
    h, vv, z, fl = state(rdir, K)
    n = 4 if fines else 3
    fig, axes = plt.subplots(1, n, figsize=(5.4 * n, 4.0))
    im = axes[0].imshow(np.where(h > 0.05, h, np.nan), origin="lower", extent=ext, cmap="Blues", vmin=0, vmax=3)
    axes[0].set_title(T("水深 (m)", "depth (m)"), fontsize=9.5, loc="left"); fig.colorbar(im, ax=axes[0], shrink=0.85, pad=0.01)
    im = axes[1].imshow(np.where(h > 0.05, vv, np.nan), origin="lower", extent=ext, cmap="magma", vmin=0, vmax=2)
    axes[1].set_title("|V| (m/s)", fontsize=9.5, loc="left"); fig.colorbar(im, ax=axes[1], shrink=0.85, pad=0.01)
    im = axes[2].imshow(z - z0, origin="lower", extent=ext, cmap="RdBu_r", vmin=-2, vmax=2)
    axes[2].set_title("z − z0 (m)", fontsize=9.5, loc="left"); fig.colorbar(im, ax=axes[2], shrink=0.85, pad=0.01)
    if fines:
        sf = rd(rdir, "Sf", K)
        im = axes[3].imshow(np.where(sf > 0.005, sf, np.nan), origin="lower", extent=ext, cmap="YlOrBr", vmin=0, vmax=1.0)
        axes[3].set_title(T("細粒分の厚さ Sf (m)", "bed fines thickness Sf (m)"), fontsize=9.5, loc="left")
        fig.colorbar(im, ax=axes[3], shrink=0.85, pad=0.01)
    for ax in axes:
        ax.contour(x, y, h0 > 0, levels=[0.5], colors="k", linewidths=0.4)
        ax.set_xlabel("x (m)", fontsize=8); ax.set_ylabel("y (m)", fontsize=8); ax.tick_params(labelsize=7)
    fig.suptitle(T("%s: 地形 %.0f h(黒 = 初期の河岸)", "%s: landform %.0f h (black = initial banks)")
                 % (NAME[rdir], tm[K] * MORFAC / 3600), fontsize=10, x=0.01, ha="left")
    fig.tight_layout(); save(fig, fname, dpi=90)


if "result" in NAME:
    sequence("result", "param.txt", "sequence.webp")
if CASES:
    states("states.webp")
if "result_slump_fines" in NAME:
    final("result_slump_fines", "final_slump_fines.webp", fines=True)
