#!/usr/bin/env python3
"""runoff_contrast の入力と設定の生成(同じ流域・同じ雨で、土地だけを替えた 5 ケース)

    python3 make_init.py          地形と土地の入力(data/)と、各ケースの設定(param_<ケース>.txt)を書く

地形は、例題 source_area の make_catchment.py を呼んで、秩父の 50 m 格子から切り出す(同じ流域。データは複製しない)。
設定は、注釈の付いた param.txt(森林の急な山。ケース forest)の行を差し替えて書く。

ケース(CHANGE が、forest から変える行):
  forest   森林の急な山。雨は全部しみ込める。土の下の岩は、水を通さない
  bare     地表がしみ込みにくい山(火山灰をかぶった直後や、踏み固められた裸地)
  town     斜面のうち、河道に近い側の半分のセルを舗装した山
  aquifer  土の下の岩も水を通す山(割れ目の多い、新しい火山の岩など)
  gentle   高さを 1/10 にした、緩い丘
依存: numpy
"""
import os
import re
import subprocess
import sys

import numpy as np

DX = 50.0                      # 格子間隔 (m)
PAVED = 0.5                    # 舗装する斜面セルの割合(河道に近い順)
KSV = 200.0                    # 森林の浸透能 (mm/h。param.txt の gw_ksv_mmh と同じ)
RN, RN_RW, RN_PAVED = 0.3, 0.05, 0.02         # 粗度: 斜面・河道(param.txt の rn0・rn0_rw と同じ)・舗装
LOWER = 0.1                    # gentle の高さの倍率
MAKE_CATCHMENT = os.path.join("..", "source_area", "make_catchment.py")

# ケース → (1 行の説明, {差し替える行: (値, 注釈)})
CHANGE = {
    "forest": ("森林の急な山", {}),
    "bare": ("地表がしみ込みにくい山", {
        "gw_ksv_mmh": ("5.0", "! 浸透能(しみ込める雨の強さの上限。mm/h)。火山灰をかぶった直後の斜面など"),
    }),
    "town": ("斜面の半分を舗装した山", {
        "f_rntype": ("1", "! 粗度はセルごと(fn_rn)"),
        "rn0": ("0.3", "! f_rntype = 1 では使わない(粗度は fn_rn)\n"
                       "  fn_rn = 'rn_town.txt'     ! 粗度のマップ(舗装 0.02、残りの斜面 0.3、河道 0.05)"),
        "gw_ksv_mmh": ("200.0", "! 下のマップを与えると使わない\n"
                                "  fn_gw_ksv = 'ksv_town.txt'  ! 浸透能のマップ (mm/h)。舗装は 0、残りは 200"),
    }),
    "aquifer": ("土の下の岩も水を通す山", {
        "f_gwlayer2": ("1", "! 土の下の岩も水を通す(風化基岩層。下の &list_gwflow_layer2)"),
    }),
    "gentle": ("高さを 1/10 にした、緩い丘", {
        "fn_z": ("'z_gentle.txt'", "! 高さを 1/10 にした地形"),
    }),
}


def channel_distance(mask, rw):
    """斜面セルの、最も近い河道セルまでの直線距離 (m)。斜面でないセルは -1。"""
    js, is_ = np.where(mask & ~rw)
    jc, ic = np.where(mask & rw)
    d = np.empty(js.size)
    for k in range(0, js.size, 2000):
        dj = js[k:k + 2000, None] - jc[None, :]
        di = is_[k:k + 2000, None] - ic[None, :]
        d[k:k + 2000] = np.sqrt((dj ** 2 + di ** 2).min(axis=1)) * DX
    out = np.full(mask.shape, -1.0)
    out[js, is_] = d
    return out


def write_inputs():
    subprocess.run([sys.executable, MAKE_CATCHMENT, "--out", "data"], check=True)
    z = np.loadtxt("data/z.txt")
    mask = np.loadtxt("data/mask.txt") > 0
    rw = np.loadtxt("data/rw.txt") > 0
    np.savetxt("data/z_gentle.txt", z * LOWER, fmt="%.4f")
    dist = channel_distance(mask, rw)
    slope = dist >= 0.0
    paved = slope & (dist <= np.percentile(dist[slope], 100.0 * PAVED))
    np.savetxt("data/paved.txt", paved.astype(int), fmt="%d")
    np.savetxt("data/ksv_town.txt", np.where(paved, 0.0, KSV), fmt="%.1f")
    np.savetxt("data/rn_town.txt", np.where(rw, RN_RW, np.where(paved, RN_PAVED, RN)), fmt="%.3f")
    print("paved cells: %.1f %% of the catchment (within %.0f m of a channel)"
          % (100.0 * paved.sum() / mask.sum(), dist[paved].max()))


def write_param(case):
    """param.txt の行を差し替えて param_<ケース>.txt を書く。差し替える行が見つからなければ止める。"""
    label, sub = CHANGE[case]
    sub = dict(sub)
    sub["dir_result"] = ("'result_%s'" % case, "")
    left, out = set(sub), []
    for k, line in enumerate(open("param.txt", encoding="utf-8")):
        if k == 1:
            line = "! runoff_contrast %s(ケース %s。param.txt から make_init.py が書いた)\n" % (label, case)
        m = re.match(r"^\s*(\w+)\s*=", line)
        if m and m.group(1) in left:
            left.discard(m.group(1))
            val, com = sub[m.group(1)]
            line = ("  %s = %s" % (m.group(1), val)).ljust(28) + com
            line = line.rstrip() + "\n"
        out.append(line)
    if left:
        raise SystemExit("make_init.py: not found in param.txt: " + ", ".join(sorted(left)))
    path = "param_%s.txt" % case
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(out)
    print("wrote", path)


def main():
    write_inputs()
    for case in CHANGE:
        if case != "forest":
            write_param(case)


if __name__ == "__main__":
    main()
