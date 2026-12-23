#!/usr/bin/env python3
"""tsunami_dune: 津波の土砂移動の大型水路実験 TSTLE(Yoshii ら 2017・2018)の入力と設定を作る

  python3 make_init.py                 CASES と SENS のすべてのケースの入力(input_dx<格子>/<実験>/)と設定
                                       (param_<ケース>.txt)を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: C8 C8_beta C13_dx5)

ケース名は <実験>[_<設定>]。
  <実験>   C1・C2・C3(陸の勾配 0.02)、C6・C7・C8(0.01)、C11・C12・C13(0)。C1 と C6 は砂丘なし。C3・C8・C13 は
           とがった大きな波、ほかは段波
  なし     移動床。掃流砂(芦田・道上)+ 浮遊砂(板倉・岸)。浮遊砂の沈降の係数は既定の 1(濃度が鉛直に一様)
  _beta    沈降の係数を濃度の鉛直分布から求める(f_suspbeta = 1。流れの遅い所ほど大きい)
  _b3      沈降の係数を一定値 3 にする
  _rn      砂に働くせん断を、水路の粗度 0.012 でなく砂粒の粗度 0.0101 で求める(sed_rn)
  _vr      巻き上げを van Rijn の巻き上げ関数(f_esform = 3。係数は文献の値)で、沈降の係数を _beta と同じに求める
  _vrh     _vr の巻き上げの係数を半分にする
  _dx5     格子 5 cm(省略時 10 cm)
  _fix     固定床(土砂を計算しない)。水位・流速の比べに使う
  param.txt は C8 の注釈付きの雛形で、ほかのケースの param_<ケース>.txt は、入力・結果・時間刻み・格子の行を差し替え、
  &list_geomorph の行を変えて書く。

座標: x は水路の入口からの距離(論文と同じ。陸向きが正)、標高は静水面が 0。汀線は x = 40 m。
計算の領域は x = 2.0 m(固定床の水路の計測点。沖の境界の水位を与える)から水路の端まで。

入力の作り方(README の「入力の作り方」):
  地盤高   海底は勾配 0.02(x = 40 m で標高 0)、陸は実験ごとの勾配。砂丘は x = 40.4〜41.2 m の台形(天端 40.7〜40.9 m、
           高さ 0.2 m)
  砂の厚さ x < 40 m で 0.3 m、40〜50 m で 0.3 → 0.1 m、その先は 0(固定床)。砂丘は全部が砂
  陸の端   水路の端(勾配 0.02 で x = 65 m、ほかは 90 m)の先に、勾配 −0.05 の固定床の下りを 6 m と、常に空の水位規定
           セルを 1 列置く。端を越えた水と砂を受けて捨てる。下りは、端の手前の流れに排水の影響を戻さないためのもの
  沖の水位 固定床の水路の x = 2.0 m の水位の計測(data_yoshii/stage_<実験>.csv.gz)の 0.25 秒の移動平均
"""
import gzip
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_yoshii")

# ---- 実験(Yoshii ら 2017 の表 1、2018 の表 1): 陸の勾配、水路の端 (m)、砂丘があるか、波の形
EXPS = {"C1": (0.02, 65.0, False, "段波"), "C2": (0.02, 65.0, True, "段波"), "C3": (0.02, 65.0, True, "とがった波"),
        "C6": (0.01, 90.0, False, "段波"), "C7": (0.01, 90.0, True, "段波"), "C8": (0.01, 90.0, True, "とがった波"),
        "C11": (0.0, 90.0, True, "段波"), "C12": (0.0, 90.0, True, "段波"), "C13": (0.0, 90.0, True, "とがった波")}
X0 = 2.0                       # 計算の領域の沖の端(水位の計測点)
X_SHORE = 40.0                 # 汀線
SEA_SLOPE = 0.02
DUNE = [40.4, 40.7, 40.9, 41.2]     # 砂丘の台形の角の x
DUNE_H = 0.2
SAND = ([40.0, 50.0], [0.3, 0.1])   # 砂の厚さ(沖は 0.3 m。50 m から先は砂なし)
APRON, APRON_SLOPE = 6.0, 0.05      # 陸の端の先の下り
DRAIN = 0.05                        # 排水セルの河床の段差
GAUGES = [20.0, 30.0, 40.0, 44.0, 50.0, 56.0, 64.0, 72.0, 80.0]     # プローブ(計測の点。x)

# ---- 計算の設定
DX_BASE = 0.10
DT_PER_DX = 0.08               # dt = 0.08 Δx(クーラン数 0.4 前後)
SMOOTH_S = 0.25                # 沖の水位の移動平均の幅 (s)
ALPHA = {"vr": 3.3e-4, "vrh": 1.65e-4}      # van Rijn の巻き上げ関数の係数 α(文献の値と、その半分)
TAUSC = 0.07                   # 限界無次元掃流力(論文の値。掃流砂の fluv_tausc と同じ)
RN_GRAIN = 0.0101              # 砂粒の粗度 n_s = k_s^(1/6) / (7.66 √g)、k_s = d50 = 0.2 mm
BASE = "C8"                    # param.txt そのもののケース
CASES = [c + s for s in ("", "_beta", "_vr") for c in EXPS]
SENS = [c + s for s in ("_b3", "_rn", "_vrh", "_dx5", "_fix") for c in ("C2", "C3", "C7", "C8", "C13")]


def parse_case(name):
    """ケース名から (実験, 格子, 設定の印の集合) を返す"""
    m = re.fullmatch(r"(C\d+)((?:_beta|_b3|_rn|_dx5|_fix|_vrh|_vr)*)", name)
    if not m or m.group(1) not in EXPS:
        sys.exit(f"make_init.py: unknown case {name}")
    tags = set(re.findall(r"_(beta|b3|rn|dx5|fix|vrh|vr)", m.group(2)))
    return m.group(1), 0.05 if "dx5" in tags else DX_BASE, tags


def case_title(name):
    """設定ファイルの見出しに書くケースの説明"""
    exp, dx, tags = parse_case(name)
    slope, _, dune, wave = EXPS[exp]
    t = f"{exp}({wave}、{'砂丘あり' if dune else '砂丘なし'}、陸の勾配 {slope:g}、格子 {dx * 100:g} cm"
    if "fix" in tags:
        return t + "、固定床)"
    for k, txt in (("vr", "文献の値"), ("vrh", "文献の値の半分")):
        if k in tags:
            t += f"、van Rijn の巻き上げ関数(係数は{txt})"
    t += "、沈降の係数は" + ("濃度の鉛直分布から" if tags & {"beta", "vr", "vrh"} else "一定値 3" if "b3" in tags else "既定の 1")
    return t + ("、砂粒の粗度)" if "rn" in tags else ")")


def input_dir(exp, dx):
    return f"input_dx{dx * 100:g}/{exp}"


def read_csv(path):
    """data_yoshii/ の CSV(# の行を飛ばし、1 行目が列名)を列名 → 配列の辞書で返す"""
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        lines = [ln for ln in f if not ln.startswith("#")]
    a = np.array([[float(v) for v in ln.split(",")] for ln in lines[1:]])
    return {c: a[:, k] for k, c in enumerate(lines[0].strip().split(","))}


def section(exp, dx):
    """縦断の x・地盤高・砂の厚さ・水路のセル数(その先は下りと排水セル)"""
    slope, xend, dune, _ = EXPS[exp]
    n = int(round((xend - X0) / dx))
    x = X0 + np.arange(n) * dx
    land = lambda a: (a - X_SHORE) * slope
    z = np.where(x < X_SHORE, (x - X_SHORE) * SEA_SLOPE, land(x))
    sd = np.interp(x, *SAND) * (x <= SAND[0][1])
    if dune:
        body = np.interp(x, DUNE, [land(DUNE[0]), land(DUNE[0]) + DUNE_H, land(DUNE[0]) + DUNE_H, land(DUNE[3])],
                         left=-9.0, right=-9.0)
        body = np.maximum(body, z)
        sd, z = sd + (body - z), body
    m = int(round(APRON / dx))
    z = np.r_[z, z[-1] - APRON_SLOPE * dx * np.arange(1, m + 1)]
    z = np.r_[z, z[-1] - DRAIN]
    sd = np.r_[sd, np.zeros(m + 1)]
    return X0 + np.arange(len(z)) * dx, z, sd, n


def build_input(exp, dx):
    """input_dx<格子>/<実験>/ に地盤高・砂の厚さ・沖の水位・水位規定セル・プローブを書く"""
    ddir = os.path.join(HERE, input_dir(exp, dx))
    os.makedirs(ddir, exist_ok=True)
    x, z, sd, n = section(exp, dx)
    np.savetxt(os.path.join(ddir, "z.txt"), z[None, :], fmt="%.5f")
    np.savetxt(os.path.join(ddir, "sd.txt"), sd[None, :], fmt="%.4f")
    for name, i in (("stage_cells.txt", 1), ("drain_cells.txt", len(x))):
        with open(os.path.join(ddir, name), "w") as f:
            f.write(f"{i} 1\n")
    d = read_csv(os.path.join(DATA, f"stage_{exp}.csv.gz"))
    t, eta = d["t_s"], d["eta_m"]
    w = int(round(SMOOTH_S / (t[1] - t[0]))) | 1                    # 奇数個の移動平均
    eta = np.convolve(np.pad(eta, w // 2, "edge"), np.ones(w) / w, "valid")
    np.savetxt(os.path.join(ddir, "stage.txt"), np.c_[t / 60.0, eta], fmt=["%.7f", "%.5f"])   # 時刻 (min) 水位 (m)
    gx = [g for g in GAUGES if g < EXPS[exp][1]]
    with open(os.path.join(ddir, "record.txt"), "w", encoding="utf-8") as f:
        f.write("! make_init.py が書いたプローブ(セル番号 i, j)。x (m) は " + "、".join(f"{g:g}" for g in gx) + "\n"
                "&list_record\n  pbxytype = 0\n")
        for k, g in enumerate(gx, 1):
            f.write(f"  pbxy(:,{k}) = {int(round((g - X0) / dx)) + 1}, 1\n")
        f.write("/\n")
    print(f"{os.path.relpath(ddir, HERE)}: nx = {len(x)} (flume {n}), sand = {sd.sum() * dx * 1000:.0f} L/m, "
          f"max stage = {eta.max():.3f} m")
    return len(x)


def write_param(name, exp, dx, nx, tags):
    """param.txt(C8 の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く。

    差し替えは キー → (値, 注釈)。注釈が None なら雛形の注釈を残し、値が None なら行を消す。"""
    if name == BASE:
        return
    slope, xend, _, _ = EXPS[exp]
    rel, fix = input_dir(exp, dx), "fix" in tags
    rep = {"dt": (f"{DT_PER_DX * dx:g}", None), "fn_record": (f"'{rel}/record.txt'", None),
           "dir_data": (f"'{rel}'", None), "dir_result": (f"'result_{name}'", None),
           "nx": (f"{nx}", f"x = 2.0〜{xend:.1f} m の水路と、その先の固定床の下り 6 m・空の排水セル 1 列"),
           "dx": (f"{dx:g}", None), "dy": (f"{dx:g}", None)}
    gm = {}
    if fix:
        for k in ("fn_geomorph", "f_out_z", "f_out_hs", "f_sdtype", "fn_sd"):
            rep[k] = (None, None)
    for k in tags & set(ALPHA):
        gm["f_esform"] = ("3", "巻き上げ量の式: van Rijn の巻き上げ関数(強い流れの減衰つき)")
        gm["susp_esa"] = (f"{ALPHA[k]:g}", "巻き上げ関数の係数 α" + ("(文献の値 0.00033 = 既定)" if k == "vr" else "(文献の値の半分)"))
        gm["susp_tausc"] = (f"{TAUSC:g}", "浮遊砂の限界無次元掃流力(掃流砂と同じ値)")
    if tags & {"beta", "vr", "vrh"}:
        gm["f_suspbeta"] = ("1", "沈降の係数 β = a/(1 − e^(−a))、a = w_f/(c_k κ u*)(c_k = 0.2 は既定)。流れが弱いほど大きい")
    if "b3" in tags:
        gm["susp_beta"] = ("3.0", "沈降の係数(既定 1 = 濃度が鉛直に一様)")
    if "rn" in tags:
        gm["sed_rn"] = (f"{RN_GRAIN:g}", "砂に働くせん断を砂粒の粗度で求める。n_s = d50^(1/6) / (7.66 √g)")
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done, in_gm, in_note = set(), False, False

    def put(line, val, com):
        head, _, tail = line.partition("=")
        vc = tail.split("!", 1)
        col = line.index("!") if len(vc) > 1 else 28          # 注釈の桁は雛形の行にそろえる
        line = f"{head}= {val}"
        c = com if com is not None else (vc[1].strip() if len(vc) > 1 else None)
        return line.ljust(max(col, len(line) + 1)) + "! " + c if c else line

    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        st = line.strip()
        if st.startswith("! examples/tsunami_dune:"):          # 見出しの題名をこのケースのものに
            line = line.split("—")[0] + "— " + case_title(name)
        if "このファイルは C8" in st:                            # 雛形の説明の行は書かない
            in_note = True
        if in_note:
            in_note = not st.endswith("に作る")
            continue
        if st.startswith("&list_geomorph"):
            if fix:
                break                # 固定床は &list_geomorph を書かない(param.txt の最後の群)
            in_gm = True
        if in_gm and st.startswith("!f_suspbeta"):             # 雛形のコメントアウトの行(_beta では有効な行を足す)
            continue
        key = line.split("=")[0].strip() if "=" in line and not st.startswith("!") else None
        table = gm if in_gm else rep
        if key in table:
            done.add(key)
            val, com = table[key]
            if val is None:
                continue
            line = put(line, val, com)
        if in_gm and st == "/":
            for k, (val, com) in gm.items():    # 雛形にない行(f_suspbeta など)は群の終わりに足す
                if k not in done:
                    out.append(put(f"  {k} = 0", val, com))
                    done.add(k)
            in_gm = False
        out.append(line)
    missing = (set(rep) | set(gm)) - done
    if missing:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(missing)}")
    with open(os.path.join(HERE, f"param_{name}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out).rstrip() + "\n")


def main():
    names = sys.argv[1:] or CASES + SENS
    built = {}
    for name in names:
        exp, dx, tags = parse_case(name)
        if (exp, dx) not in built:
            built[exp, dx] = build_input(exp, dx)
        write_param(name, exp, dx, built[exp, dx], tags)


if __name__ == "__main__":
    main()
