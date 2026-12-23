#!/usr/bin/env python3
"""dambreak_bend: 直角に曲がる水路のダム破壊流の実験(Soares Frazão & Zech 2002)の入力と設定を作る

  python3 make_init.py                 CASES と SENS のすべてのケースの入力(input_<格子>/)と設定(param_<ケース>.txt)を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: bend straight)

ケース名は <水路>[_<感度>...]。
  水路   bend = 直角に曲がる水路(論文の実験)、straight = 曲がりのない、長さが同じ直線の水路
  感度   _n3・_n6・_n12・_n48 = 水路の幅を何セルに分けるか(既定は 24。格子 16.5・8.25・4.12・1.03 cm)
         _r30 = 水路を格子の軸から 30° 回す(側壁が階段になる)
         _ov0 = 段を越える流れの扱い f_overfall を既定の 0 に戻す(&list_enc)
         _fv0 = 乾いた床へ進む前縁の扱い f_front_velocity を既定の 0 に戻す(&list_enc)
         _wall = 側壁の摩擦を、側壁に接するセルの粗度を上げて表す(下の「側壁の摩擦」)
         _nu = 運動方程式の拡散項(ゼロ方程式モデル)を入れる f_diffusion_term = 2(&list_enc)
         _h20 = 貯水槽の初めの水深を 0.20 m(水路の床から。論文は 0.25 m。README の「初めの水位」)
  param.txt は bend(幅 24 セル)の注釈付きの雛形で、ほかのケースの param_<ケース>.txt は、時間刻み・入力・結果の場所と
  &list_enc の行を差し替えて書く。

座標: 論文の図 10 の座標(X = 貯水槽の上流の壁から下流向き、Y = 貯水槽の南の壁から図の上向き)を、そのまま計算の東と北に
とる(ラスタの 1 行目が Y の大きい側)。_r30 は、曲がりの内側の角を中心に反時計回りに回す。

入力の作り方(README の「入力の作り方」):
  水路     幅 W = 0.495 m を N セルに分け、格子間隔を Δx = W/N とする。ゲートの面(X = 2.39 m)と側壁(Y = 0.445・0.94 m、
           X = 6.31・6.805 m)がセルの境界に乗る。貯水槽の壁と水路の終わりは、セルの中心が中にあるセルを領域にする
           (最も近いセルの境界に移る)。_r30 では、どの壁もセルの中心で決め、階段になる。
  地盤高   水路の床を 0、貯水槽の床を −0.33 m とする。側壁は領域の外(マスク 0)にする。
  下流端   水路の終わりの先に、同じ幅の低い床(地盤高 Z_CHUTE)を CHUTE の長さだけ置き、格子の枠を自由流出にする(論文の
           free chute。段の先を普通のセルにする形で、examples/breach_forest・test/brink と同じ)。
  初期     貯水槽の水面を水路の床から 0.25 m(水深 0.58 m)にする。水路は乾いている。ゲートは t = 0 に瞬時に開く。
  粗度     Manning の n = 0.011(論文が定常流で測った水路の値)。貯水槽も同じ値にする。
  側壁の摩擦   ENCflow は底の摩擦だけを数える。_wall は、側壁の面(高さ h)にも同じ n の摩擦がかかるとして、側壁に接する
           セルの粗度を n √(1 + m h_w/Δx) にする(m = そのセルが接する側壁の数、h_w = 代表の水深 H_WALL)。底の摩擦の力が
           n² に、摩擦を受ける面積が Δx + m h に比例することから求めた近似で、独自の簡略化。
  計測     水路の軸の上に、ゲートからの距離 DS_AXIS おきにプローブを置く。プローブはセルの値を補間しないので、点を囲む
           セル中心(点がセルの境界に乗ると 2 つか 4 つ)に置き、plot_results.py が双 1 次の重みで平均する(probes.csv)。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_soares2002")

# ---- 実験(論文の図 3・本文)
L_RES, W_RES = 2.39, 2.44        # 貯水槽の長さ(X)と幅(Y) (m)
Z_RES = -0.33                    # 貯水槽の床の高さ (m。水路の床が 0)
H0 = 0.25                        # 貯水槽の初めの水面の高さ (m。水路の床から)
W = 0.495                        # 水路の幅 (m)
Y_CH = 0.445                     # 水路の南の壁の Y(貯水槽の南の壁から)
L_UP, L_DN = 3.92, 2.92          # 曲がりの上流・下流の区間の長さ (m)
RN = 0.011                       # Manning の n(定常流で測った水路の値)
X_IN = L_RES + L_UP              # 曲がりの内側の角の X(6.31 m)
Y_IN = Y_CH + W                  # 曲がりの内側の角の Y(0.94 m)
S_MID = L_UP + W / 2             # ゲートから曲がりの中心までの、軸に沿う距離(4.1675 m)
S_END = L_UP + W + L_DN          # ゲートから水路の終わりまでの、軸に沿う距離(7.335 m)

# ---- 計算の設定
N_BASE = 24                      # 水路の幅のセルの数
DT_PER_DX = 0.2                  # dt は 0.2 Δx (s) 以下
DT_REC = 0.02                    # プローブの出力の間隔 (s。param.txt の dt_recrd)
Z_CHUTE = -0.30                  # 水路の終わりの先の低い床の地盤高 (m)
CHUTE = 0.10                     # その長さ (m。4 セル以上)
Z_OUT = 0.60                     # 領域の外のセルの地盤高(使われない)
DS_AXIS = 0.05                   # 軸の上のプローブの間隔 (m)
H_WALL = 0.10                    # 側壁の摩擦の代表の水深 (m)
H0_LOW = 0.20                    # _h20 の初めの水面の高さ (m)
ANGLE = {"r30": 30.0}            # 水路を回す角度 (°)
BASE = "bend"
CASES = ["bend", "straight"]
SENS = ["bend_ov0", "bend_fv0", "bend_n3", "bend_n6", "bend_n12", "bend_n48", "bend_r30", "bend_wall", "bend_nu",
        "bend_h20"]
TAGS = ("n3", "n6", "n12", "n48", "r30", "ov0", "fv0", "wall", "nu", "h20")
EPS = 1e-9


def parse_case(name):
    """ケース名から (曲がりの有無, 水路の幅のセルの数, 感度の印の集合) を返す"""
    m = re.fullmatch(r"(bend|straight)((?:_(?:%s))*)" % "|".join(TAGS), name)
    if not m:
        sys.exit(f"make_init.py: unknown case {name}")
    tags = set(re.findall(r"_(%s)(?=_|$)" % "|".join(TAGS), m.group(2)))
    ns = [int(t[1:]) for t in tags if re.fullmatch(r"n\d+", t)]
    if len(ns) > 1:
        sys.exit(f"make_init.py: case {name} has more than one grid")
    return m.group(1) == "bend", ns[0] if ns else N_BASE, tags


def time_step(n):
    """時間刻み (s): 0.2 Δx 以下で、プローブの出力の間隔 DT_REC を割り切る最も大きい値"""
    return DT_REC / math.ceil(DT_REC / (DT_PER_DX * W / n) - 1e-9)


def input_name(name):
    """入力のフォルダの名前(同じ入力のケースは共有する)"""
    bend, n, tags = parse_case(name)
    return ("input_" if bend else "input_straight_") + f"n{n}" + "".join(
        f"_{t}" for t in ("r30", "wall", "h20") if t in tags)


def case_title(name):
    """設定ファイルの見出しに書くケースの説明"""
    bend, n, tags = parse_case(name)
    t = "直角に曲がる水路" if bend else "曲がりのない直線の水路"
    t += "".join(s for k, s in (
        ("r30", "、格子の軸から 30° 回した配置"), ("ov0", "、f_overfall = 0"), ("fv0", "、f_front_velocity = 0"),
        ("wall", "、側壁の摩擦をセルの粗度で表す"), ("nu", "、f_diffusion_term = 2"),
        ("h20", f"、初めの水面 {H0_LOW:.2f} m")) if k in tags)
    return t + f"、幅 {n} セル(格子 {100 * W / n:.3g} cm)"


class Layout:
    """格子と、実験の座標(X, Y)との対応。配列の行 0 は南。格子の座標 (x, y) = 回した後の座標"""

    def __init__(self, bend, n, angle=0.0):
        self.bend, self.n, self.angle = bend, n, angle
        self.dx = dx = W / n
        self.c, self.s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        chute = max(CHUTE, 4 * dx)
        # 領域の部分(実験の座標の長方形 X0, X1, Y0, Y1)
        self.res = (0.0, L_RES, 0.0, W_RES)
        if bend:
            self.channel = [(L_RES, X_IN + W, Y_CH, Y_CH + W), (X_IN, X_IN + W, Y_CH, Y_IN + L_DN)]
            self.chute = (X_IN, X_IN + W, Y_IN + L_DN, Y_IN + L_DN + chute)
        else:
            self.channel = [(L_RES, L_RES + S_END, Y_CH, Y_CH + W)]
            self.chute = (L_RES + S_END, L_RES + S_END + chute, Y_CH, Y_CH + W)
        if angle == 0.0:
            # ゲートの面と側壁をセルの境界に乗せ、下流端の側の枠は低い床の終わりに、ほかは領域の外の 1 セルの外に置く
            self.x0 = L_RES - (round(L_RES / dx) + 1) * dx
            self.y0 = Y_CH - (round(Y_CH / dx) + 1) * dx
            xe = self.chute[1] + (dx if bend else 0.0)
            yn = max(self.chute[3], W_RES + dx) if bend else W_RES + dx
            self.nx, self.ny = (int(round((e - o) / dx)) for e, o in ((xe, self.x0), (yn, self.y0)))
        else:
            # 回した領域を囲む枠。低い床は枠まで続ける(枠の辺で切れる)
            pts = [self.rotate(x, y) for r in [self.res] + self.channel for x in r[:2] for y in r[2:]]
            lo, hi = np.min(pts, axis=0), np.max(pts, axis=0)
            e = self.chute
            tip = np.array([self.rotate(x, y) for x in e[:2] for y in e[2:]])
            lo, hi = np.minimum(lo, tip.min(axis=0)) - dx, np.maximum(hi, tip.max(axis=0)) + dx
            self.x0, self.y0 = lo
            self.nx, self.ny = (int(math.ceil((hi[k] - lo[k]) / dx)) for k in (0, 1))
            far = 1.0                              # 枠の外まで届く長さ (m)
            self.chute = (e[0], e[1], e[2], e[3] + far)
        self.xc = self.x0 + (np.arange(self.nx) + 0.5) * dx
        self.yc = self.y0 + (np.arange(self.ny) + 0.5) * dx
        gx, gy = np.meshgrid(self.xc, self.yc)
        self.X, self.Y = self.unrotate(gx, gy)     # セル中心の実験の座標
        self.is_res = self.inside(self.res)
        self.is_chute = self.inside(self.chute)
        self.is_channel = np.zeros_like(self.is_res)
        for r in self.channel:
            self.is_channel |= self.inside(r)
        self.is_channel &= ~(self.is_res | self.is_chute)
        self.mask = self.is_res | self.is_channel | self.is_chute

    def rotate(self, X, Y):
        """実験の座標 → 格子の座標(内側の角を中心に反時計回り)"""
        a, b = X - X_IN, Y - Y_IN
        return X_IN + self.c * a - self.s * b, Y_IN + self.s * a + self.c * b

    def unrotate(self, x, y):
        a, b = x - X_IN, y - Y_IN
        return X_IN + self.c * a + self.s * b, Y_IN - self.s * a + self.c * b

    def inside(self, r):
        """セル中心が長方形 r の中にあるセル(境界の上は、大きい側の端だけ含めない)"""
        return ((self.X > r[0] - EPS) & (self.X < r[1] - EPS) & (self.Y > r[2] - EPS) & (self.Y < r[3] - EPS))

    def axis_point(self, s):
        """ゲートから軸に沿って s (m) の点の、実験の座標"""
        if self.bend and s > S_MID:
            return X_IN + W / 2, Y_CH + W / 2 + (s - S_MID)
        return L_RES + s, Y_CH + W / 2

    def cells_around(self, X, Y):
        """点(実験の座標)を囲む領域の中のセルと双 1 次の重み [(列, 行, 重み)]。領域の外のセルを除いて重みを直す"""
        x, y = self.rotate(X, Y)
        ax, ay = round((x - self.x0) / self.dx - 0.5, 6), round((y - self.y0) / self.dx - 0.5, 6)
        i0, j0 = math.floor(ax), math.floor(ay)
        wx, wy = ax - i0, ay - j0
        cand = [(i0, j0, (1 - wx) * (1 - wy)), (i0 + 1, j0, wx * (1 - wy)), (i0, j0 + 1, (1 - wx) * wy),
                (i0 + 1, j0 + 1, wx * wy)]
        out = [(i, j, w) for i, j, w in cand
               if w > 1e-6 and 0 <= i < self.nx and 0 <= j < self.ny and self.is_channel[j, i]]
        tot = sum(w for _, _, w in out)
        return [(i, j, w / tot) for i, j, w in out]


_LAYOUT = {}


def layout(name):
    """ケースの格子(同じ配置は作り直さない)"""
    bend, n, tags = parse_case(name)
    key = (bend, n, ANGLE["r30"] if "r30" in tags else 0.0)
    if key not in _LAYOUT:
        _LAYOUT[key] = Layout(*key)
    return _LAYOUT[key]


def wall_roughness(g):
    """側壁の摩擦を足した粗度の分布(水路のセルだけ。モジュールの説明の「側壁の摩擦」)"""
    m = np.pad(g.mask, 1)
    walls = sum((~m[1 + dj:g.ny + 1 + dj, 1 + di:g.nx + 1 + di]).astype(int)
                for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    return np.where(g.is_channel, RN * np.sqrt(1.0 + walls * H_WALL / g.dx), RN)


def write_input(name):
    """input_<格子>/ に地盤高・領域・初期水深・粗度・境界・プローブを書き、フォルダを返す"""
    g = layout(name)
    tags = parse_case(name)[2]
    ddir = os.path.join(HERE, input_name(name))
    os.makedirs(ddir, exist_ok=True)
    z = np.where(g.is_res, Z_RES, np.where(g.is_chute, Z_CHUTE, np.where(g.mask, 0.0, Z_OUT)))
    level = H0_LOW if "h20" in tags else H0
    h = np.where(g.is_res, level - Z_RES, 0.0)
    np.savetxt(os.path.join(ddir, "z.txt"), z[::-1], fmt="%.2f")              # ファイルは 1 行目が北
    np.savetxt(os.path.join(ddir, "mask.txt"), g.mask[::-1].astype(int), fmt="%d")
    np.savetxt(os.path.join(ddir, "hinit.txt"), h[::-1], fmt="%.2f")
    if "wall" in tags:
        np.savetxt(os.path.join(ddir, "rn.txt"), wall_roughness(g)[::-1], fmt="%.5f")

    def kv(text, com):                            # 注釈の桁をそろえる
        return f"  {text}".ljust(31) + "! " + com + "\n"

    with open(os.path.join(ddir, "geoinfo.txt"), "w", encoding="utf-8") as f:
        f.write(f"! make_init.py が書いた格子(水路の幅 {g.n} セル、有効なセル {int(g.mask.sum())})\n&list_geoinfo\n"
                f"  nx = {g.nx}\n  ny = {g.ny}\n" + kv(f"dx = {g.dx:.8g}", f"水路の幅 {W} m / {g.n}")
                + f"  dy = {g.dx:.8g}\n  f_ztype = 1\n"
                + kv("fn_z = 'z.txt'", f"地盤高 (m。水路の床 0、貯水槽の床 {Z_RES:g}、水路の先の低い床 {Z_CHUTE:g})")
                + "  f_masktype = 1\n" + kv("fn_mask = 'mask.txt'", "領域(貯水槽・水路・水路の先の低い床。側壁の外は 0)")
                + ("  f_rntype = 1\n" + kv("fn_rn = 'rn.txt'", "Manning の n(側壁に接するセルは側壁の摩擦の分だけ大きい)")
                   if "wall" in tags else "  f_rntype = 0\n" + kv(f"rn0 = {RN:g}", "Manning の n(論文)")) + "/\n")
    # 低い床が接する枠の辺を自由流出にする(ほかの辺に接するのは領域の外のセルだけなので、書いても働かない)
    edge = {"n": g.mask[-1].any(), "s": g.mask[0].any(), "w": g.mask[:, 0].any(), "e": g.mask[:, -1].any()}
    with open(os.path.join(ddir, "boundary.txt"), "w", encoding="utf-8") as f:
        f.write("! make_init.py が書いた境界。水路の終わりの先の低い床が格子の枠に接し、そこから水が出る\n&list_bound_edge\n"
                + "".join(f"  f_bc_{k} = 1                ! 自由流出\n" for k in "nswe" if edge[k]) + "/\n")
    points = []
    for s in np.arange(1, int(round(S_END / DS_AXIS + 0.2))) * DS_AXIS:
        points += [(s, i, j, w) for i, j, w in g.cells_around(*g.axis_point(s))]
    with open(os.path.join(ddir, "record.txt"), "w", encoding="utf-8") as f:
        f.write("! make_init.py が書いたプローブ(セル番号。行は北から)。軸に沿う距離との対応と重みは probes.csv\n"
                "&list_record\n")
        for k, (_, i, j, _) in enumerate(points, 1):
            f.write(f"  pbxy(:,{k}) = {i + 1}, {g.ny - j}\n")
        f.write("/\n")
    with open(os.path.join(ddir, "probes.csv"), "w", encoding="utf-8") as f:
        f.write("# s = ゲートから水路の軸に沿う距離 (m)。同じ s のプローブを重み w で平均する\nno,s,w\n")
        for k, (s, _, _, w) in enumerate(points, 1):
            f.write(f"{k},{s:.3f},{w:.4f}\n")
    print(f"{os.path.relpath(ddir, HERE)}: dx = {100 * g.dx:.3f} cm, nx = {g.nx}, ny = {g.ny}, cells = "
          f"{int(g.mask.sum())}, probes = {len(points)}, reservoir area = {g.is_res.sum() * g.dx ** 2:.3f} m2 "
          f"(experiment {L_RES * W_RES:.3f})")
    return ddir


def write_param(name):
    """param.txt(bend の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く"""
    if name == BASE:
        return
    _, n, tags = parse_case(name)
    rel = input_name(name)
    # 差し替えは キー → 値(注釈は雛形のものを残す)
    rep = {"dt": f"{time_step(n):g}", "fn_geoinfo": f"'{rel}/geoinfo.txt'", "fn_boundary": f"'{rel}/boundary.txt'",
           "fn_record": f"'{rel}/record.txt'", "dir_data": f"'{rel}'", "dir_result": f"'result_{name}'"}
    if "ov0" in tags:
        rep["f_overfall"] = "0"
    if "fv0" in tags:
        rep["f_front_velocity"] = "0"
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done, in_note = set(), False
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        st = line.strip()
        if st.startswith("! examples/dambreak_bend:"):       # 見出しの題名をこのケースのものに
            line = line.split("—")[0] + "— " + case_title(name)
        if "このファイルは bend" in st:                      # 雛形の説明の行は書かない
            in_note = True
        if in_note:
            in_note = not st.endswith("に作る")
            continue
        key = line.split("=")[0].strip() if "=" in line and not st.startswith("!") else None
        if key in rep:
            head, _, tail = line.partition("=")
            vc = tail.split("!", 1)
            col = line.index("!") if len(vc) > 1 else 0          # 注釈の桁は雛形の行にそろえる
            line = f"{head}= {rep[key]}"
            if len(vc) > 1:
                line = line.ljust(max(col, len(line) + 1)) + "!" + vc[1]
            done.add(key)
        out.append(line)
        if key == "f_front_velocity" and "nu" in tags:
            out.append("  f_diffusion_term = 2      ! 運動方程式の拡散項(ゼロ方程式モデル。既定 0)")
    missing = set(rep) - done
    if missing:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(missing)}")
    with open(os.path.join(HERE, f"param_{name}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out).rstrip() + "\n")


def main():
    names = sys.argv[1:] or CASES + SENS
    built = set()
    for name in names:
        if input_name(name) not in built:
            write_input(name)
            built.add(input_name(name))
        write_param(name)


if __name__ == "__main__":
    main()
