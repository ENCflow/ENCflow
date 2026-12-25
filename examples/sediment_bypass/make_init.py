#!/usr/bin/env python3
"""examples/sediment_bypass の入力と設定ファイルの生成(make が呼ぶ)。

  python3 make_init.py          入力(data_bypass/・data_nobypass/)と設定(param_<ケース>.txt)を書く
  python3 make_init.py list     ケース名を 1 行ずつ出す

模式の貯水池と土砂バイパストンネル(SBT。実在の施設ではない。値は模式値)。勾配 1/100 の谷(谷底の幅 100 m)に、
堤高 26 m のダム(常時満水位 NWL は河床から 20 m)を地形で置く。SBT ありでは、
  - 貯水池の末端(x = 1,000〜1,020 m)に分派堰(谷を横切る 2 列。天端は河床から WEIR_H)
  - 堰の直上流の左岸(北)から取り込み、谷の外の尾根を通ってダムの 200 m 下流で谷に戻るトンネル
を置く。トンネルは天井のない幅 1 セル(10 m)の溝として地形に刻む(独自の簡略化。ラスタのまま表す)。底は侵食しない
(土層厚 0。積もった土砂だけが動く)。周りの尾根は水が越えない高さにする。SBT なしは、堰もトンネルもない同じ谷とダム。

座標: x は谷を下る向き(西端 0)、y は谷の中心線を 0 として北が正。入力ファイルは先頭行が北端。

出力(data_<地形>/):
  z.txt          地盤高 (m)
  sd.txt         土層厚 (m)(すべて 0 = 元の河床とトンネルの底は侵食しない)
  einit.txt      初期水位 (m)(池のセルは常時満水位。ほかは地盤高 = 乾いた状態)
  inflow.txt     上流端の流入セル(谷底のセル。i j)
  flood_q.txt    大出水を含む年の流量の時系列(分, m³/s)
  flood_qb.txt   同じく掃流砂の給砂の時系列(分, m³/s 固体体積)
設定: param.txt(SBT ありの基本ケース。注釈つきの雛形)の行を差し替えて param_<ケース>.txt を書く。
"""
import os
import sys

import numpy as np

# ---------------------------------------------------------------- 格子と谷・ダム (m)
DX = 10.0                       # 格子間隔(トンネルの幅 = 1 セル)
LX = 3500.0                     # 谷の長さ(x: 0〜LX)
YMIN, YMAX = -110.0, 150.0      # 領域の y の範囲(北側にトンネルの通る尾根)
S0 = 0.01                       # 谷の河床勾配
WF = 50.0                       # 谷底の半幅
CROSS = 0.005                   # 谷底の横断勾配(谷の中心へ)
WALL = 0.6                      # 谷壁の勾配(31°)
X_DAM0, X_DAM1 = 2980.0, 3000.0  # ダムの列(2 列。1 列の天端では直下の落差で越流量が過大になる)
Z_DAM = 100.0                   # ダムの位置の河床
CREST = 126.0                   # ダムの天端
NWL = 120.0                     # 常時満水位(越流部の天端)
SPILL = (-20.0, 20.0)           # 越流部の y の範囲(幅 40 m)
RIDGE = 32.0                    # 尾根(台地)の高さ(河床から)
# ---------------------------------------------------------------- 分派堰とトンネル
X_W0, X_W1 = 1000.0, 1020.0     # 分派堰の列(2 列)
WEIR_H = 6.0                    # 分派堰の天端(堰の位置の河床から)
X_IN = 990.0                    # トンネルの呑口の x(堰の直上流)
X_OUT = 3200.0                  # トンネルの吐口の x(ダムの 200 m 下流)
Y_T = 130.0                     # トンネルの本体の y
# ---------------------------------------------------------------- 流入(param.txt と対)
Q_BASE, QB_BASE = 200.0, 0.2    # 代表の出水の流量 (m³/s) と掃流砂の給砂 (m³/s 固体体積)
Q_BIG, QB_BIG = 500.0, 0.45     # 大出水(トンネルの容量を超える)。給砂は MPM で流量の約 0.9 乗
YEAR_MIN = 144.0                # 1 年 = 出水 10 日 = 240 時間を morfac 100 で 144 分
BIG_MIN = 24.0                  # 1 年のうち大出水の時間(水理の分。2 日)
NYEAR = 5

# ---------------------------------------------------------------- ケース
#   geom: 地形、flood: 大出水を含む年、corner: 壁の角の規則(&list_enc の f_opening_dynamic = 4)を足す、note: 設定の 2 行目の説明
CASES = {
    "bypass": dict(geom="bypass", flood=False, note="SBT あり。代表の出水だけ"),
    "nobypass": dict(geom="nobypass", flood=False, note="SBT なし(堰もトンネルもない)。代表の出水だけ"),
    "bypass_flood": dict(geom="bypass", flood=True, note="SBT あり。毎年 2 日の大出水 500 m³/s を含む"),
    "nobypass_flood": dict(geom="nobypass", flood=True, note="SBT なし。毎年 2 日の大出水 500 m³/s を含む"),
    "bypass_flood_corner": dict(geom="bypass", flood=True, corner=True,
                                note="bypass_flood に、壁の角の規則を足す(f_opening_dynamic = 4)"),
}


def zbed(x):
    """谷の中心線の元河床(ダムの位置 (X_DAM0 + X_DAM1)/2 で Z_DAM)。"""
    return Z_DAM + S0 * (0.5 * (X_DAM0 + X_DAM1) - x)


def grid():
    nx = int(round(LX / DX))
    ny = int(round((YMAX - YMIN) / DX))
    xc = (np.arange(nx) + 0.5) * DX
    yc = YMAX - (np.arange(ny) + 0.5) * DX
    return nx, ny, xc, yc


def valley(x, y):
    ay = np.abs(y)
    z = zbed(x) + np.where(ay <= WF, CROSS * ay, CROSS * WF + WALL * (ay - WF))
    z = np.minimum(z, zbed(x) + RIDGE)
    dam = (x > X_DAM0) & (x < X_DAM1)
    z = np.where(dam, np.maximum(z, CREST), z)
    z = np.where(dam & (y > SPILL[0]) & (y < SPILL[1]), NWL, z)
    return z


def tunnel_cells(xc, yc):
    """トンネルのセルの (j, i)(0 始まり)の列: 呑口の脚(北へ)→ 本体(東へ)→ 吐口の脚(南へ)。"""
    i_in = int(np.argmin(np.abs(xc - X_IN)))
    i_out = int(np.argmin(np.abs(xc - X_OUT)))
    j_t = int(np.argmin(np.abs(yc - Y_T)))
    j_v = int(np.argmin(np.abs(yc - (WF - 0.5 * DX))))     # 谷底の北端のセルの行
    path = [(j, i_in) for j in range(j_v - 1, j_t, -1)]
    path += [(j_t, i) for i in range(i_in, i_out + 1)]
    path += [(j, i_out) for j in range(j_t + 1, j_v)]
    return path


def terrain(bypass):
    """地盤高・初期水位・トンネルのセルの印。"""
    nx, ny, xc, yc = grid()
    x, y = np.meshgrid(xc, yc)
    z = valley(x, y)
    tun = np.zeros_like(z, dtype=bool)
    if bypass:
        weir = (x > X_W0) & (x < X_W1) & (np.abs(y) <= WF + 30)
        z = np.where(weir, np.maximum(z, zbed(x) + WEIR_H), z)
        path = tunnel_cells(xc, yc)
        z_in, z_out = zbed(xc[path[0][1]]), zbed(xc[path[-1][1]])   # 呑口と吐口の敷 = その位置の谷の河床
        s = np.arange(len(path)) * DX
        for (j, i), zi in zip(path, z_in + (z_out - z_in) * s / s[-1]):
            z[j, i] = zi
            tun[j, i] = True
    x_up = X_W1 if bypass else 0.0          # 池はダムより上流(SBT ありは堰より下流)
    pool = (x < X_DAM0) & (x > x_up) & (z < NWL) & ~tun
    e = np.where(pool, NWL, z)
    return z, e, tun


def flood_series():
    """大出水を含む年の流量と給砂の時系列(各年: 120 分は代表の出水、24 分は大出水。間は 2 分で切り替える)。"""
    rows = []
    for n in range(NYEAR):
        t0 = YEAR_MIN * n
        t1 = YEAR_MIN - BIG_MIN
        rows += [(t0, Q_BASE, QB_BASE), (t0 + t1 - 1, Q_BASE, QB_BASE),
                 (t0 + t1 + 1, Q_BIG, QB_BIG), (t0 + YEAR_MIN - 1, Q_BIG, QB_BIG)]
    rows.append((YEAR_MIN * NYEAR, Q_BASE, QB_BASE))
    return np.array(rows)


def write_geom(name):
    nx, ny, xc, yc = grid()
    z, e, _ = terrain(name == "bypass")
    d = f"data_{name}"
    os.makedirs(d, exist_ok=True)
    np.savetxt(f"{d}/z.txt", z, fmt="%.3f")
    np.savetxt(f"{d}/sd.txt", np.zeros_like(z), fmt="%.1f")
    np.savetxt(f"{d}/einit.txt", e, fmt="%.3f")
    with open(f"{d}/inflow.txt", "w") as f:
        for j in range(ny):
            if abs(yc[j]) <= WF:
                f.write(f"1 {j + 1}\n")
    fs = flood_series()
    np.savetxt(f"{d}/flood_q.txt", fs[:, :2], fmt="%.1f")
    np.savetxt(f"{d}/flood_qb.txt", fs[:, [0, 2]], fmt="%.2f")


def write_param(name):
    """param.txt(SBT ありの基本ケース)の行を差し替えて param_<name>.txt を書く(bypass は param.txt を使う)。"""
    if name == "bypass":
        return
    c = CASES[name]
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name}: {c['note']})。"
           "編集は param.txt と make_init.py で"]
    for line in open("param.txt", encoding="utf-8").read().splitlines():
        key = line.split("=")[0].strip() if "=" in line and not line.lstrip().startswith("!") else None
        if key == "dir_data":
            line = f"  dir_data = 'data_{c['geom']}'"
            if c["geom"] != "bypass":
                line = f"{line:<27} ! 基本ケースは 'data_bypass'(SBT なし: 堰もトンネルもない)"
        elif key == "dir_result":
            line = f"  dir_result = 'result_{name}'"
        elif c["flood"] and key and key.startswith("inflow_val("):
            if key.startswith("inflow_val(1:2,1,1)"):
                line = ("  fn_inflow_val(1) = 'flood_q.txt'      ! 流量の時系列 (分, m³/s): 1 年 144 分のうち 120 分は 200、"
                        "24 分は 500(基本ケースは 200 で一定)")
            else:
                continue
        elif c["flood"] and key and key.startswith("inflow_qb("):
            if key.startswith("inflow_qb(1:2,1,1)"):
                line = ("  fn_inflow_qb(1) = 'flood_qb.txt'      ! 掃流砂の給砂の時系列 (分, m³/s 固体体積): 200 のとき 0.2、"
                        "500 のとき 0.45(基本ケースは 0.2 で一定)")
            else:
                continue
        if c.get("corner") and key == "fn_initial":
            out.append("  fn_enc = '-'")
        out.append(line)
    if c.get("corner"):             # 雛形にない &list_enc を足す(既定の設定で動く雛形のままにする)
        out += ["", "&list_enc", "  f_opening_dynamic = 4     ! 塞がれた開口の振り替えに、壁の角の規則を足す(既定は 3)", "/"]
    with open(f"param_{name}.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def main():
    if sys.argv[1:] == ["list"]:
        print("\n".join(CASES))
        return
    for g in ("bypass", "nobypass"):
        write_geom(g)
    for name in CASES:
        write_param(name)


if __name__ == "__main__":
    main()
