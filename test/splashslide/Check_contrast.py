#!/usr/bin/env python3
# splashslide: 固結/未固結の対照検定(developer.md §48)
#   構成1(param_c: f_splash のみ = 固結崖)では、崖縁の y 方向起伏
#   (谷の指標)が初期擾乱から成長する。
#   構成2(param_l: + f_debris/f_slide, c'=0 = 未固結崖)では、崖の土層が
#   安定判定 Fs<1 → 流動化で全層崩れて崖の下へ流れ、崖は f_splash で削れない
#   岩盤のまま初めの擾乱の形で残る(谷は育たない。白ママ型)。
# 起伏の指標 relief は、初めの地形の崖面帯(列平均標高が 0.5〜8.5 m の列。列 11〜13)の
# 列ごとの y 方向の標準偏差の平均。最後も同じ列で取る(崖が後退しても列を入れ替えない。
# 各時刻の列で取ると、構成2 は土層が崩れて列平均が 1.2〜1.3 m 下がり、帯が 1 列ずれて比が下がる)。
# 検定:
#   (1) 固結:   relief(final)/relief(init) >= 1.15(谷の成長)
#   (2) 未固結: relief(final)/relief(init) <= 1.05(起伏が育たない = 谷が維持されない)
#   (3) 両構成: 台地の内部(列 1〜6、x <= 12 m)は無傷(|Δz| < 0.05 m)
#   (4) 両構成: 岩盤の面より下を削らない(z_end >= z_0 − sd0 − 1e-4 m。sd0 = 1.3。
#       岩盤の面 z − sd は侵食・崩壊・堆積で動かない。1e-4 m は Z ファイルの印字
#       (小数 4 桁)の丸めの分)
import sys
import numpy as np

SD0 = 1.3      # 初めの土層厚(param の sd0。その下は削れない岩盤)

def zone(z0):
    """崖面帯の列(列平均標高が台地と平地の間。初めの地形で決める)"""
    cols = [c for c in range(z0.shape[1]) if 0.5 < z0[:, c].mean() < 8.5]
    assert cols, "no cliff-zone columns found"
    return cols

def relief(z, cols):
    """列 cols の y 方向起伏(標準偏差)の平均"""
    return float(np.mean([z[:, c].std() for c in cols]))

def above_bedrock(z0, z1):
    """z_end − (z_0 − sd0) の最小(m)。印字どうしの差を 1e-4 m の整数倍に丸めて、
    浮動小数の誤差で境目の値が判定を割らないようにする"""
    return float(np.rint((z1 - (z0 - SD0)) * 1e4).min()) * 1e-4

rc = 0
def check(name, ok, detail):
    global rc
    print("%s %s (%s)" % ("PASS:" if ok else "FAIL:", name, detail))
    if not ok:
        rc = 1

zc0 = np.loadtxt("result_c/Z0000.txt"); zc1 = np.loadtxt("result_c/Z9998.txt")
zl0 = np.loadtxt("result_l/Z0000.txt"); zl1 = np.loadtxt("result_l/Z9998.txt")

cc = zone(zc0)
cl = zone(zl0)
gc = relief(zc1, cc) / relief(zc0, cc)
gl = relief(zl1, cl) / relief(zl0, cl)
cs = lambda cols: "columns %d-%d" % (cols[0] + 1, cols[-1] + 1)
check("coherent cliff: relief grows", gc >= 1.15, "x%.2f >= 1.15, %s" % (gc, cs(cc)))
check("loose cliff: relief does not grow", gl <= 1.05, "x%.2f <= 1.05, %s" % (gl, cs(cl)))

dpc = np.abs(zc0[:, :6] - zc1[:, :6]).max()
dpl = np.abs(zl0[:, :6] - zl1[:, :6]).max()
check("plateau interior intact (coherent)", dpc < 0.05, "max|dz| = %.4f m" % dpc)
check("plateau interior intact (loose)", dpl < 0.05, "max|dz| = %.4f m" % dpl)

bc = above_bedrock(zc0, zc1)
bl = above_bedrock(zl0, zl1)
check("no erosion below the bedrock surface (coherent)", bc >= -1e-4,
      "min(z - (z0 - %.1f)) = %.4f m >= -0.0001 m" % (SD0, bc))
check("no erosion below the bedrock surface (loose)", bl >= -1e-4,
      "min(z - (z0 - %.1f)) = %.4f m >= -0.0001 m" % (SD0, bl))

sys.exit(rc)
