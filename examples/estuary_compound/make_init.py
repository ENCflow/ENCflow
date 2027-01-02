#!/usr/bin/env python3
"""estuary_compound の入力と設定の生成(1 つの河口に重なる洪水・高潮・高波と、津波)

    python3 make_init.py          全ケースの地形・境界の入力(data/)と設定(param_<ケース>.txt)を書く
    python3 make_init.py list     本体の 10 ケースの名前を表示する(Makefile の run が使う)
    python3 make_init.py check    確認の 6 ケースの名前を表示する(Makefile の check が使う)

地形(西が沖、東が陸。高さは、ふだんの海面から):
  浜    勾配 1/50 で沖へ深くなり、水深 12 m で平らになる。陸は +4 m(津波のケースは +8 m)で平らになる。
  川    幅 100 m。河口の川底は −2 m、上流へ 1/2000 で上がる。汀線の沖では、海底が −2 m になる所まで溝が続く。
外力:
  洪水 400 m³/s(川の上流の端)、高潮 1.5 m(沖の端の水位)、高波(有義波高 3 m、周期 10 s)、
  満潮 1 m と、津波(沖の端の水位を、10 分かけて 2 m 上げて戻す、正弦の山 1 つ)。
値はこの例題で決めた、説明のための値(特定の河口ではない。README)。設定は、注釈の付いた 2 つの雛形(param.txt と
param_ts_all.txt)の行を差し替えて書く。使わない外力の行は、注釈にする。
"""
import math
import os
import re
import sys

XSH = 800.0                    # 汀線(ふだん)の、沖の端からの距離 (m)
DEEP = 12.0                    # 沖の水深 (m)
SBEACH = 1.0 / 50.0            # 浜の勾配
WRIV = 100.0                   # 川の幅 (m)
ZMOUTH = -2.0                  # 河口の川底の高さ (m)
SRIV = 1.0 / 2000.0            # 川底の勾配
LY = 800.0                     # 南北の長さ (m)
RN = 0.025                     # マニングの粗度(param.txt と同じ値)
G = 9.8                        # 重力加速度 (m/s²)
DX = 10.0                      # 格子幅 (m)
Q0, SURGE, TIDE = 400.0, 1.5, 1.0             # 洪水 (m³/s)・高潮 (m)・満潮 (m)
TS_AMP, TS_T0, TS_LEN = 2.0, 60.0, 10.0       # 津波の山の高さ (m)・始まり (分)・長さ (分)

# 高潮と高波のケース: (洪水, 高潮, 高波, 格子幅, ほかに差し替える行)。all は param.txt そのもの
STORM = {
    "flood": (1, 0, 0, DX, {}),
    "waves": (0, 0, 1, DX, {}),
    "flood_surge": (1, 1, 0, DX, {}),
    "flood_waves": (1, 0, 1, DX, {}),
    "surge_waves": (0, 1, 1, DX, {}),
    "all": (1, 1, 1, DX, {}),
    "all_dt300": (1, 1, 1, DX, {"dt_wave": "300"}),
    "all_nomix": (1, 1, 1, DX, {"wf_break_visc": "0.0"}),
    "all_1way": (1, 1, 1, DX, {"f_wf_current": "0"}),
    "all_dx20": (1, 1, 1, 20.0, {}),
}
# 津波のケース: (洪水, 満潮, 格子幅, ほかに差し替える行)。ts_all は param_ts_all.txt そのもの
TSUNAMI = {
    "ts": (0, 0, DX, {}),
    "ts_flood": (1, 0, DX, {}),
    "ts_tide": (0, 1, DX, {}),
    "ts_all": (1, 1, DX, {}),
    "ts_all_novisc": (1, 1, DX, {"f_bore_visc": "0", "f_adaptive_runge": "1"}),
    "ts_all_dx20": (1, 1, 20.0, {}),
}
TEMPLATE = {"all": "param.txt", "ts_all": "param_ts_all.txt"}
CHECK = ("all_dt300", "all_nomix", "all_1way", "all_dx20", "ts_all_novisc", "ts_all_dx20")
MAIN = [c for c in list(STORM) + list(TSUNAMI) if c not in CHECK]

NOTE = {                       # 差し替えた行の注釈
    ("e0", "0.0"): "! 始めの水面(ふだんの海面)",
    ("stage_eta(1)", "0.0"): "! ふだんの海面 (m)",
    ("fn_wavefield", "''"): "! 高波を入れない(末尾の &list_wavefield は読まれない)",
    ("wf_break_visc", "0.0"): "! 砕ける波の乱れによる混合を入れない",
    ("f_wf_current", "0"): "! 流れは波を変えない",
    ("dt_wave", "300"): "! 波を解き直す間隔 (s)。all は 60",
    ("f_bore_visc", "0"): "! 段波の先頭だけに働く粘性なし(既定)",
    ("f_adaptive_runge", "1"): "! 流量が急に変わったエッジを 4 段で計算し直す",
}


def setting(case):
    """ケースの (領域の種類, 洪水の流量, 沖の海面(始めの水面と、沖の端で保つ水位), 高波の有無, 格子幅)。"""
    if case in STORM:
        q, s, w, dx, _ = STORM[case]
        return "storm", Q0 * q, SURGE * s, w, dx
    q, t, dx, _ = TSUNAMI[case]
    return "river", Q0 * q, TIDE * t, 0, dx


def origin(case):
    """津波の確認のケースの、もとのケースの名前(始めの水面と、津波の時系列を共有する)。"""
    return case.replace("_dx20", "").replace("_novisc", "")


def dims(kind, dx):
    lx = 2500.0 if kind == "storm" else 6800.0
    return int(round(lx / dx)), int(round(LY / dx))


def river_rows(dx):
    """川の行(0 から数えた番号の範囲。北の行が 0)。"""
    ny, nb = int(round(LY / dx)), int(round(WRIV / dx))
    j1 = (ny - nb) // 2
    return j1, j1 + nb


def bed(kind, dx):
    """地盤高 [行][列] と、列の中心の河口からの距離 s(上流が正)。"""
    nx, ny = dims(kind, dx)
    zland = 4.0 if kind == "storm" else 8.0
    s = [(i + 0.5) * dx - XSH for i in range(nx)]
    beach = [min(max(v * SBEACH, -DEEP), zland) for v in s]
    river = [min(b, ZMOUTH + max(v, 0.0) * SRIV) for b, v in zip(beach, s)]
    j1, j2 = river_rows(dx)
    return [river if j1 <= j < j2 else beach for j in range(ny)], s


def backwater(q, sea, smax, ds=1.0):
    """河口の水位を sea に固定したときの、川の水面(広い矩形の川の、流れが落ち着いたときの式)。
    河口から上流へ ds ごとの水位の並びを返す。dh/ds = (S_f − S_0)/(1 − Fr²)、S_f = n²u²/h^(4/3)。"""
    n = int(round(smax / ds))
    if q == 0.0:
        return [max(sea, ZMOUTH + k * ds * SRIV) for k in range(n + 1)]

    def dh(h):
        u = q / WRIV / h
        return (RN * RN * u * u / h ** (4.0 / 3.0) - SRIV) / (1.0 - u * u / (G * h))

    h, out = sea - ZMOUTH, [sea]
    for k in range(n):
        a = dh(h)
        b = dh(h + 0.5 * ds * a)
        c = dh(h + 0.5 * ds * b)
        d = dh(h + ds * c)
        h += ds * (a + 2.0 * b + 2.0 * c + d) / 6.0
        out.append(ZMOUTH + (k + 1) * ds * SRIV + h)
    return out


def tsunami(sea):
    """沖の端の水位の時系列 (分, m)。"""
    pts = [(0.0, sea), (TS_T0, sea)]
    for k in range(1, 41):
        pts.append((TS_T0 + TS_LEN * k / 40.0, sea + TS_AMP * math.sin(math.pi * k / 40.0)))
    return pts + [(9999.0, sea)]


def write_inputs(case):
    """地形・境界のセル・始めの水面・津波の時系列。ケースで共通のものは、同じ名前で 1 回だけ書く。"""
    kind, q, sea, _, dx = setting(case)
    nx, ny = dims(kind, dx)
    tag = "dx%d" % round(dx)
    j1, j2 = river_rows(dx)
    z, s = bed(kind, dx)
    files = {
        "z_%s_%s.txt" % (kind, tag): lambda f: f.writelines(" ".join("%.4f" % v for v in row) + "\n" for row in z),
        "cells_sea_%s.txt" % tag: lambda f: f.writelines("1 %d\n" % (j + 1) for j in range(ny)),
        "cells_river%s_%s.txt" % ("_storm" if kind == "storm" else "", tag):
            lambda f: f.writelines("%d %d\n" % (nx, j + 1) for j in range(j1, j2)),
    }
    if kind == "river":
        eta = backwater(q, sea, s[-1] + dx)
        line = " ".join("%.4f" % (sea if v < 0.0 else eta[int(round(v))]) for v in s) + "\n"
        files["e_%s_%s.txt" % (origin(case), tag)] = lambda f: f.writelines(line for _ in range(ny))
        files["level_%s.txt" % origin(case)] = lambda f: f.writelines("%8.3f %8.4f\n" % p for p in tsunami(sea))
    for name, put in files.items():
        path = os.path.join("data", name)
        if not os.path.exists(path):
            with open(path, "w") as f:
                put(f)
            print("wrote", path)


def write_param(case):
    kind, q, sea, wave, dx = setting(case)
    if case in TEMPLATE:
        return
    base = "all" if kind == "storm" else "ts_all"
    tag = "dx%d" % round(dx)
    nx, ny = dims(kind, dx)
    sub = {"dir_result": "'result_%s'" % case, "nx": str(nx), "ny": str(ny), "dx": "%.1f" % dx, "dy": "%.1f" % dx,
           "dt": "%.1f" % (0.05 * dx), "fn_z": "'z_%s_%s.txt'" % (kind, tag),
           "fn_stage_cell(1)": "'cells_sea_%s.txt'" % tag,
           "fn_inflow_cell(1)": "'cells_river%s_%s.txt'" % ("_storm" if kind == "storm" else "", tag)}
    drop = set() if q else {"fn_inflow_cell(1)", "inflow_val(:,1,1)", "inflow_val(:,2,1)"}
    if kind == "storm":
        sub.update({"e0": "%.1f" % sea, "stage_eta(1)": "%.1f" % sea})
        sub.update(STORM[case][4])
        if not wave:
            sub["fn_wavefield"] = "''"
            drop |= {"wf_break_visc"}
    else:
        name = origin(case)
        sub.update({"fn_hinit": "'e_%s_%s.txt'" % (name, tag), "fn_stage_val(1)": "'level_%s.txt'" % name})
        sub.update(TSUNAMI[case][3])
    out = []
    for k, line in enumerate(open(TEMPLATE[base], encoding="utf-8")):
        if k == 1:
            line = "! examples/estuary_compound — ケース %s(%s から make_init.py が書いた。値の意味は、もとの注釈を参照)\n" \
                % (case, TEMPLATE[base])
        m = re.match(r"^(\s*)(\w+(?:\([^)]*\))?)(\s*=\s*)([^!\n]*?)(\s*)(!.*)?$", line.rstrip("\n"))
        if m and m.group(2) in drop:
            line = "! " + line.strip() + "\n"
        elif m and m.group(2) in sub and sub[m.group(2)] != m.group(4):
            head = m.group(1) + m.group(2) + m.group(3)
            val = sub[m.group(2)]
            com = NOTE.get((m.group(2), val), m.group(6) or "")
            line = ((head + val).ljust(max(len(head + val) + 1, len(head + m.group(4) + m.group(5)))) + com).rstrip() + "\n"
        out.append(line)
    path = "param_%s.txt" % case
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(out)
    print("wrote", path)


def main():
    if len(sys.argv) > 1:
        print(" ".join(CHECK if sys.argv[1] == "check" else MAIN))
        return
    os.makedirs("data", exist_ok=True)
    for case in list(STORM) + list(TSUNAMI):
        write_inputs(case)
        write_param(case)


if __name__ == "__main__":
    main()
