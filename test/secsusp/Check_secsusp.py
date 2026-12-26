#!/usr/bin/env python3
# secsusp 検定(developer.md §182・§183・§254)
#   8 構成(on・ccw・off・ck・sat・cap・onf・satf)の結果を読み、浮遊砂の二次流の輸送(susp_secflow)と、急な湾曲での
#   二次流の飽和(sec_sat。§183)・浮遊砂の体積濃度の上限(susp_cmax。§183)を判定する。
#     (1) 内向きの流束(on・ck・sat・onf・satf): 半径 R_b の円を 0〜300 s に内向きに横切った浮遊砂の量 I_num(R_b)
#         (外側の領域の河床変化と浮遊砂の量の収支。輸送が保存形なので厳密)を、理論の流束
#         Q = 2π R_b h C α_s r U(r = N* h/R_b、α_s は濃度分布の係数。sat は r に飽和の補正 f(β) を掛ける。
#         β の α_U は計算した流速の大きさの半径方向の勾配から)の時間積分 I_th と比べ、
#         |I_num/I_th − 1| < TOL_FLUX(R_b = 14.0・14.5・15.0 m。satf は TOL_FLUX_SATF)
#         onf・satf は、流速が運ぶ分の流量を組み替える(f_scalar_flux = 1)ほかは on・sat と同じ
#     (2) 対照(off): 二次流の輸送なしの |I_num| が、on の I_th の TOL_OFF 倍未満(同じ R_b)
#     (3) 回る向き(ccw): 逆回りの ccw の I_num が on と一致する(相対 TOL_MIRROR。同じ R_b)。セルごとの
#         鏡像の一致は見ない(流れの計算自体が、この回る流れで鏡像を相対 1e-5 程度でしか保たない)
#     (4) 保存(8 構成): Σ (h_s + (1 − λ) Δz) A が、Σ h_s A の TOL_MASS 倍未満
#     (5) 上限(cap): 出力のすべての時刻で体積濃度 h_s/(h + h_s) の最大が susp_cmax·(1 + TOL_CAP) 以下で、
#         少なくとも 1 つの時刻で susp_cmax·(1 − TOL_CAP) 以上(上限が働いた)。判定する円の I_num が on と
#         相対 TOL_CAPLOC 未満で一致する(上限は内壁の前に集まる所だけに働く)
#   使い方: Check_secsusp.py(カレントの result_<構成>/・save_<構成>/ を読む)
#   Fig.py は flux_table・ring_profile を import して図 2 を描く
import math
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_init as mi  # noqa: E402

TOL_FLUX, TOL_OFF, TOL_MIRROR, TOL_MASS = 0.05, 0.03, 1.0e-5, 1.0e-10
TOL_CAP, TOL_CAPLOC = 1.0e-6, 0.01                     # 出力は単精度(相対 6e-8 の丸め)
TOL_FLUX_SATF = 0.06                                   # satf の許容(14.0 m の円の格子の誤差が大きい。Δx = 0.25 m では 0.4 %)
RB_JUDGE = (14.0, 14.5, 15.0)                          # 判定する円の半径 (m)
RB_ALL = tuple(13.0 + 0.5 * k for k in range(9))      # 表と図に載せる半径 13.0〜17.0 m
K1, K2, DTF = 0, 30, 10.0                              # 積分の区間: 出力番号 0〜30(0〜300 s。10 s ごと)
TAGS = ("on", "ccw", "off", "ck", "sat", "cap", "onf", "satf")
SAT_TAGS = ("sat", "satf")                                    # 二次流の飽和 f(β) を使う構成

_jj, _ii = np.mgrid[1:mi.NY + 1, 1:mi.NX + 1]
R = np.hypot((_ii - 0.5) * mi.DX - mi.XC, (_jj - 0.5) * mi.DX - mi.YC)
MASK = (R >= mi.RIN) & (R <= mi.ROUT)
AREA = mi.DX * mi.DX


def read_bil(tag, name, k):
    """result_<tag>/<name><k>.bil(単精度。行 = j)"""
    a = np.fromfile("result_%s/%s%04d.bil" % (tag, name, k), dtype="<f4")
    return a.reshape(mi.NY, mi.NX).astype(float)


def read_rec(f):
    n = struct.unpack("<i", f.read(4))[0]
    p = f.read(n)
    assert struct.unpack("<i", f.read(4))[0] == n, "record marker mismatch"
    return p


def read_rle(f):
    n, nrun = struct.unpack("<2q", read_rec(f))
    assert n == mi.NX * mi.NY, "unexpected array size %d" % n
    runs = struct.unpack("<%dq" % (2 * nrun), read_rec(f))
    raw = read_rec(f)
    packed = struct.unpack("<%dd" % (len(raw) // 8), raw)
    out = np.zeros(n)
    i = k = 0
    for r in range(nrun):
        i += runs[2 * r]
        lit = runs[2 * r + 1]
        out[i:i + lit] = packed[k:k + lit]
        i += lit
        k += lit
    return out.reshape(mi.NY, mi.NX)


def read_state(tag):
    """save_<tag>/state.dat の h・z・h_s(倍精度。並びは h, z, hrs, hg, sd, hs)"""
    with open("save_%s/state.dat" % tag, "rb") as f:
        h = read_rle(f)
        z = read_rle(f)
        for _ in range(3):
            read_rle(f)
        hs = read_rle(f)
    return h, z, hs


def alpha_s(a):
    """α_s = 1 − 2 (1/a − 1/(e^a − 1))(本体の m_secflow と同じ場合分け)"""
    a = np.asarray(a, float)
    out = np.zeros_like(a)
    s = (a > 0) & (a < 1e-2)
    out[s] = a[s] / 6 - a[s] ** 3 / 360
    m = (a >= 1e-2) & (a <= 40)
    out[m] = 1 - 2 * (1 / a[m] - 1 / np.expm1(a[m]))
    big = a > 40
    out[big] = 1 - 2 / a[big]
    return out


def alpha_u(v):
    """α_U = (R/U) ∂U/∂R(流速の大きさ U の、中心から外向きの勾配の比。強制渦で 1、自由渦で −1)。
    ∂U/∂x・∂U/∂y はセルの中央差分(縁の行・列は 0。判定する円のセルの近傍はすべて円環の中)"""
    gx = np.zeros_like(v)
    gy = np.zeros_like(v)
    gx[:, 1:-1] = (v[:, 2:] - v[:, :-2]) / (2 * mi.DX)
    gy[1:-1, :] = (v[2:, :] - v[:-2, :]) / (2 * mi.DX)
    ex = ((_ii - 0.5) * mi.DX - mi.XC) / R          # 外向きの単位ベクトル(x は i、y は j の増える向き)
    ey = ((_jj - 0.5) * mi.DX - mi.YC) / R
    return R / np.where(v > 0, v, 1.0) * (gx * ex + gy * ey)


def sat_factor(h, rr, alu):
    """二次流の飽和の補正 f(β) = [1 + (β/β_s)^m]^(−2/m)、β = C_f^(−0.275) (h/R)^(1/2) (α_U + 1)^(1/4)
    (Blanckaert・de Vriend 2010 の式 (16)。C_f = g n²/h^(1/3)。α_U < −1 は β = 0)。f と β を返す"""
    cf = mi.G * mi.N_MANNING ** 2 / h ** (1.0 / 3.0)
    beta = cf ** (-0.275) * np.sqrt(h / rr) * np.maximum(alu + 1.0, 0.0) ** 0.25
    return (1.0 + (beta / mi.BSAT) ** mi.MSAT) ** (-2.0 / mi.MSAT), beta


def theory_flux(tag, k, rb):
    """出力 k の時刻の、半径 rb の円を内向きに横切る理論の流束 Q = 2π rb ⟨h² C α_s N* V / R⟩ (m³/s)
    (⟨⟩ は |R − rb| < Δx/2 のセルの平均。r = N* h/R は円形の流線の曲率 1/R から。sat は r に f(β) を
    掛ける)。α_s と f(β)(飽和を使わない構成は 1)も返す"""
    h = read_bil(tag, "H", k)
    v = np.hypot(read_bil(tag, "u", k), read_bil(tag, "v", k))
    hs = read_bil(tag, "Hs", k)
    sel = MASK & (np.abs(R - rb) < mi.DX / 2)
    fs = np.ones(int(sel.sum()))
    if tag in SAT_TAGS:
        fs = sat_factor(h[sel], R[sel], alpha_u(v)[sel])[0]
    h, v, hs, rr = h[sel], v[sel], hs[sel], R[sel]
    us = np.sqrt(mi.G * mi.N_MANNING ** 2 * v ** 2 / h ** (1.0 / 3.0))
    al = alpha_s(mi.WF / (mi.CK[tag] * mi.KARMAN * us))
    f = al * fs * mi.NSTAR * h * v * hs / rr         # h C α_s r U(C = h_s/h)
    return 2 * math.pi * rb * f.mean(), al, fs


def outside_sums(tag, k, rb):
    """半径 rb より外のセルの Σ h_s A と Σ z A(出力 k)"""
    sel = MASK & (R > rb)
    return AREA * read_bil(tag, "Hs", k)[sel].sum(), AREA * read_bil(tag, "Z", k)[sel].sum()


def flux_table(tag, radii=RB_ALL):
    """半径ごとの (rb, I_num, I_th)。I_num = −[(1 − λ) Δ(Σ z A) + Δ(Σ h_s A)](外側の収支)、
    I_th = Q の台形積分(10 s ごと)"""
    rows = []
    for rb in radii:
        m1, z1 = outside_sums(tag, K1, rb)
        m2, z2 = outside_sums(tag, K2, rb)
        inum = -((1 - mi.POROSITY) * (z2 - z1) + (m2 - m1))
        q = [theory_flux(tag, k, rb)[0] for k in range(K1, K2 + 1)]
        ith = DTF * (sum(q) - 0.5 * (q[0] + q[-1]))
        rows.append((rb, inum, ith))
    return rows


def max_fraction(tag, k):
    """出力 k の体積濃度 h_s/(h + h_s) の最大(円環のセル)"""
    h = read_bil(tag, "H", k)
    hs = read_bil(tag, "Hs", k)
    return float((hs / np.where(MASK, h + hs, 1.0))[MASK].max())


def ring_profile(tag, k=K2):
    """出力 k の濃度 C = h_s/h の、半径 0.5 m ごとの平均(中心の半径, 平均)"""
    c = read_bil(tag, "Hs", k) / np.where(MASK, read_bil(tag, "H", k), 1.0)
    edges = np.arange(mi.RIN, mi.ROUT + 1e-9, mi.DX)
    rc, cm = [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = MASK & (R >= lo) & (R < hi)
        rc.append(0.5 * (lo + hi))
        cm.append(c[sel].mean())
    return np.array(rc), np.array(cm)


def main():
    ok = True
    tables = {tag: dict((rb, (inum, ith)) for rb, inum, ith in flux_table(tag)) for tag in TAGS}
    for tag in ("on", "ck", "sat", "onf", "satf"):
        tol = TOL_FLUX_SATF if tag == "satf" else TOL_FLUX
        _, al, fs = theory_flux(tag, K2, 15.0)
        print("    %-4s α_s (R = 15 m, t = 300 s) = %.3f to %.3f" % (tag, al.min(), al.max()))
        if tag in SAT_TAGS:
            print("    %-4s f(β) (R = 15 m, t = 300 s) = %.3f to %.3f" % (tag, fs.min(), fs.max()))
        for rb in RB_ALL:
            inum, ith = tables[tag][rb]
            judged = rb in RB_JUDGE
            good = abs(inum / ith - 1) < tol
            mark = ("PASS" if good else "FAIL") if judged else "(info)"
            print("(1) %-4s R_b = %4.1f m: I_num = %.4e m³, I_th = %.4e m³, ratio = %.3f %s"
                  % (tag, rb, inum, ith, inum / ith, mark + (" (tol %.2f)" % tol if judged else "")))
            if judged:
                ok = ok and good
    for rb in RB_JUDGE:
        inum = tables["off"][rb][0]
        ith = tables["on"][rb][1]
        good = abs(inum) < TOL_OFF * ith
        print("(2) off R_b = %4.1f m: |I_num| / I_th(on) = %.4f (< %.2f) : %s"
              % (rb, abs(inum) / ith, TOL_OFF, "PASS" if good else "FAIL"))
        ok = ok and good
    for rb in RB_JUDGE:
        d = tables["ccw"][rb][0] / tables["on"][rb][0] - 1
        good = abs(d) < TOL_MIRROR
        print("(3) ccw R_b = %4.1f m: I_num(ccw)/I_num(on) − 1 = %+.1e (tol %.0e) : %s"
              % (rb, d, TOL_MIRROR, "PASS" if good else "FAIL"))
        ok = ok and good
    for tag in TAGS:
        h, z, hs = read_state(tag)
        tot = AREA * (hs + (1 - mi.POROSITY) * z)[MASK].sum()
        ref = AREA * hs[MASK].sum()
        good = abs(tot) < TOL_MASS * ref
        print("(4) %-4s Σ(h_s + (1 − λ) Δz) A = %+.2e m³ (Σ h_s A = %.4e m³, tol %.0e) : %s"
              % (tag, tot, ref, TOL_MASS, "PASS" if good else "FAIL"))
        ok = ok and good
    fmax = [max_fraction("cap", k) for k in range(K1, K2 + 1)]
    good = max(fmax) <= mi.CMAX * (1 + TOL_CAP)
    print("(5) cap max volume fraction = %.7f (all outputs, ≤ susp_cmax = %.4f) : %s"
          % (max(fmax), mi.CMAX, "PASS" if good else "FAIL"))
    ok = ok and good
    nbind = sum(1 for x in fmax if x >= mi.CMAX * (1 - TOL_CAP))
    good = nbind > 0
    print("(5) cap outputs where the limit acted = %d / %d : %s" % (nbind, len(fmax), "PASS" if good else "FAIL"))
    ok = ok and good
    for rb in RB_JUDGE:
        d = tables["cap"][rb][0] / tables["on"][rb][0] - 1
        good = abs(d) < TOL_CAPLOC
        print("(5) cap R_b = %4.1f m: I_num(cap)/I_num(on) − 1 = %+.4f (tol %.2f) : %s"
              % (rb, d, TOL_CAPLOC, "PASS" if good else "FAIL"))
        ok = ok and good
    print("== secsusp check: %s ==" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
