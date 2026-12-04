#!/usr/bin/env python3
"""nhsolitary: 孤立波の伝播を解析する(docs/nonhydrostatic_plan.md §11 Phase 5 Test 3)

  使い方: ./Solitary.py [--slope] [--adv] [result_dir ...]   既定は result(NH), result_h(静水圧), result_a(活性集合)
  水深分布 H00NN.txt(dt_file ごと)の中央行から、波頂の位置 x_c(t)・高さ a(t) を追い、
  伝播速度(線形回帰)、理論値 c = √(g(H+a0))、波形の保存(最終時刻の波形を初期波形を
  x_c だけずらしたものと比較した RMS 誤差 / a0)を表にする。計算本体の外(方針 10)。
  c_1L は、1 層の非静水圧補正の式そのものの孤立波の速さ(f_layer1。README の理論の節)に、速さを当てはめた
  区間の波頂の高さの平均を入れた値。--slope は底面勾配項(f_nh_slope = 1)の計算に、--adv は鉛直加速度の移流項
  (f_nh_advection = 1)の計算に使う式に替える(両方を付けた計算には両方を指定する)。
"""
import sys, os, math, glob
import numpy as np
G = 9.8
def f_layer1(eps, slope=False, adv=False):
    """1 層の非静水圧補正の式の孤立波の速さ F = c/√(gH)。eps = 波高 / 静水の水深、s = 1/(1 + eps)。
       slope = False, adv = False: 既定(φ = (h²/4) ∂²u/∂x∂t、圧力の項 ∂φ/∂x)  F² = 5(1 + 2s)/(2 + 4s + 6s² + 3s³)
       slope = True,  adv = False: 底面勾配項(圧力の項 (1/h) ∂(hφ)/∂x)        F² = (5/2)(1 + s)²/(1 + 2s + 3s² + 4s³)
       slope = False, adv = True : 鉛直加速度の移流項(φ に u ∂²u/∂x² − (∂u/∂x)² の分を足す)
                                   F² = 2[eps − ln(1 + eps)]/[ln(1 + eps) − (1 − s²)/2]
       slope = True,  adv = True : 両方                                          F² = 1 + eps
       形を変えずに進む波の式を 1 回積分して得る(独自の導出。developer.md §165.4。移流項つきの 2 つは §165.7)"""
    s = 1.0 / (1.0 + eps)
    if slope and adv:
        return math.sqrt(1.0 + eps)
    if adv:
        return math.sqrt(2.0 * (eps - math.log1p(eps)) / (math.log1p(eps) - 0.5 * (1.0 - s * s)))
    if slope:
        return math.sqrt(2.5 * (1 + s) ** 2 / (1 + 2 * s + 3 * s ** 2 + 4 * s ** 3))
    return math.sqrt(5 * (1 + 2 * s) / (2 + 4 * s + 6 * s ** 2 + 3 * s ** 3))
def load(resdir):
    files = sorted(glob.glob(os.path.join(resdir, "H[0-9][0-9][0-9][0-9].txt")))
    files = [f for f in files if not f.endswith(("H9998.txt", "H9999.txt"))]
    times = {}
    for l in open(os.path.join(resdir, "FILENUMBER.csv")):
        if l.startswith("#"): continue
        c = l.split(","); times[int(c[0])] = float(c[2])
    out = []
    for f in files:
        k = int(os.path.basename(f)[1:5])
        a = np.loadtxt(f)
        out.append((times.get(k, float("nan")), a[a.shape[0] // 2, :]))
    return out
def analyze(resdir, dx, H, slope=False, adv=False):
    prof = load(resdir)
    t0, h0 = prof[0]
    x = (np.arange(len(h0)) + 0.5) * dx
    a0 = h0.max() - H
    ic = int(np.argmax(h0)); x0 = x[ic]
    rows = []
    for t, h in prof:
        ic = int(np.argmax(h))
        # 放物線補間で波頂位置を細かく
        if 0 < ic < len(h) - 1:
            y0, y1, y2 = h[ic - 1], h[ic], h[ic + 1]
            d = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2) if (y0 - 2 * y1 + y2) != 0 else 0.0
        else:
            d = 0.0
        rows.append((t, x[ic] + d * dx, h.max() - H))
    rows = np.array(rows)
    sel = rows[:, 0] > 0
    c_fit = np.polyfit(rows[sel, 0], rows[sel, 1], 1)[0]
    c_th = math.sqrt(G * (H + a0))
    a_mean = rows[sel, 2].mean()                     # 速さを当てはめた区間の波頂の高さの平均
    c_1l = f_layer1(a_mean / H, slope, adv) * math.sqrt(G * H)
    # 波形の保存: 最終時刻の波形と、初期波形を波頂移動量だけずらしたもの
    tN, hN = prof[-1]
    shift = rows[-1, 1] - x0
    h0s = np.interp(x - shift, x, h0, left=H, right=H)
    win = np.abs(x - rows[-1, 1]) < 15.0
    rms = math.sqrt(np.mean((hN[win] - h0s[win]) ** 2)) / a0
    # 後続波(波頂より後ろ 15〜60 m)の最大振幅
    back = (x < rows[-1, 1] - 15.0) & (x > rows[-1, 1] - 60.0)
    trail = (np.abs(hN[back] - H).max() / a0) if back.any() else float("nan")
    return dict(a0=a0, c_fit=c_fit, c_th=c_th, aN=rows[-1, 2], rms=rms, trail=trail, rows=rows,
                a_mean=a_mean, c_1l=c_1l)
if __name__ == "__main__":
    args = sys.argv[1:]
    slope = "--slope" in args; adv = "--adv" in args
    dirs = [a for a in args if not a.startswith("--")] or ["result", "result_h", "result_a"]
    dx = 0.25; H = 1.0
    print(f"{'case':10s} {'a0/H':>6s} {'c_fit':>7s} {'c_th':>7s} {'c_fit/c_th':>10s} {'a_mean/a0':>9s} {'c_1L':>7s} {'c_fit/c_1L':>10s} "
          f"{'aN/a0':>7s} {'RMS/a0':>7s} {'trail/a0':>8s}")
    for d in dirs:
        if not os.path.isdir(d): continue
        r = analyze(d, dx, H, slope, adv)
        print(f"{d:10s} {r['a0']/H:6.3f} {r['c_fit']:7.4f} {r['c_th']:7.4f} {r['c_fit']/r['c_th']:10.4f} "
              f"{r['a_mean']/r['a0']:9.4f} {r['c_1l']:7.4f} {r['c_fit']/r['c_1l']:10.4f} "
              f"{r['aN']/r['a0']:7.4f} {r['rms']:7.4f} {r['trail']:8.4f}")
        for t, xc, a in r['rows'][::3]:
            print(f"    t={t:5.1f}  x_c={xc:7.2f}  a={a:.4f}")
