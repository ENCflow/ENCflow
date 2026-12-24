#!/usr/bin/env python3
"""lava_lab: 斜面を下る粘い流れが障害物に当たる室内実験(Dietterich ら 2015・2017)の入力と設定を作る

  python3 make_init.py                 CASES と SENS のすべてのケースの入力(input_<配置>/)と設定(param_<ケース>.txt)を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: free wall)

ケース名は <障害物>[_<感度>...]。
  障害物   free = 障害物なし、v90 = 先端が 90° の三角形(辺 4 cm。先端を上流に向ける)、wall = 流れに直交する長さ 8 cm の壁
  感度     _d025・_d1 = 格子間隔を 0.25・1 cm にする(既定は 0.5 cm)
           _r45 = 斜面の向きを格子の軸から 45° 回す
           _diag0 = 流動を 4 近傍にする(lv_diagratio = 0)
           _hor = 斜面に沿った座標でなく、水平の距離と鉛直の厚さで解く(ふつうの地形の与え方)
           _v52 = 粘度を原典の表の 52.0 Pa·s にする(wall)
           _t3 = 壁の流れの向きの厚さを 3 cm にする(wall。既定は 1 cm)
  param.txt は free の注釈付きの雛形で、ほかのケースの param_<ケース>.txt は、入力と結果の場所・粘度・密度などの行を
  差し替えて書く。

座標: X = 噴火口(板の穴)の中心から斜面に沿って下る距離、Y = 中心線からの横の距離。ふつうは X を格子の東に、Y を北にとる
(ラスタの 1 行目が Y の大きい側)。_r45 は、噴火口の中心のまわりに反時計回りに回す。

入力の作り方(README の「計算の設定」):
  斜面     潤滑近似の式は、斜面に沿った座標では q = −(ρ g cosθ / 3η) d³ ∇(d − X tanθ) になる(d = 斜面に垂直な厚さ)。これは
           ENCflow の式 q = −(ρ g / 3η) h³ ∇(z + h) で、地盤高を z = −X tanθ、密度を ρ cosθ にしたものと同じ。そこで、格子を
           斜面に沿った距離で作り、地盤高に tanθ、密度に cosθ を入れる。溶岩厚 Hl は、斜面に垂直な厚さになる。
           _hor は、格子の X を水平の距離(セルの幅 Δ cosθ)、地盤高を標高(−X sinθ)、密度を ρ のままにする(Hl は鉛直の厚さ)。
  噴火口   1 × 1 cm(論文のモデルの設定)。中にセルの中心があるセルに、合わせて毎秒 1 mL を入れる。
  障害物   セルの中心が中にあるセルの地盤を 3 cm 高くする(実験の障害物の高さ)。壁の流れの向きの厚さは論文にないので 1 cm とする。
  領域     論文のモデルの 101 × 101 cm のうち、流れが届く範囲(X_UP・X_DOWN・Y_HALF)だけをとる。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- 実験(Dietterich ら 2017 の表 1。長さは cm)
SLOPE = 15.0                     # 板の傾き (°)
RHO = 1443.0                     # シロップの密度 (kg/m3)
Q = 1.0e-6                       # 噴出率 (m3/s。毎秒 1 mL)
VISC = {"free": 78.1, "v90": 96.0, "wall": 43.8}         # 粘度 (Pa s)
VISC_2015 = {"free": 78.1, "v90": 96.0, "wall": 52.0}    # 原典(Dietterich ら 2015 の補足の表 3)の粘度。wall だけが違う
X_OBST = 25.0                    # 噴火口の中心から障害物の先端までの距離
X_MEAS = 24.5                    # 厚さを測る位置(障害物の 0.5 cm 手前の中心線)
SIDE = 4.0                       # 障害物の辺の長さ(壁は 2 辺で 8 cm)
OBST_HEIGHT = 3.0                # 障害物の高さ

# ---- 計算の設定
D_BASE = 0.5                     # 格子間隔 (cm。論文のモデルと同じ)
WALL_T = 1.0                     # 壁の流れの向きの厚さ (cm。仮定)
VENT = 1.0                       # 噴火口の 1 辺 (cm)
X_UP, X_DOWN, Y_HALF = 9.0, 84.0, 18.0                   # 領域(噴火口から上流・下流・片側の幅。cm)
BASE = "free"
CASES = ["free", "v90", "wall"]
SENS = ["free_d025", "v90_d025", "wall_d025", "free_d1", "v90_d1", "wall_d1", "free_r45", "v90_r45", "wall_r45",
        "free_diag0", "v90_diag0", "wall_diag0", "free_hor", "wall_hor", "wall_v52", "wall_t3"]
SPACING = {"d025": 0.25, "d1": 1.0}
TAGS = ("d025", "d1", "r45", "diag0", "hor", "v52", "t3")
TITLE = {"free": "障害物なし", "v90": "90° の障害物", "wall": "流れに直交する壁"}
EPS = 1e-9


def parse_case(name):
    """ケース名から (障害物, 感度の印の集合) を返す"""
    m = re.fullmatch(r"(free|v90|wall)((?:_(?:%s))*)" % "|".join(TAGS), name)
    if not m:
        sys.exit(f"make_init.py: unknown case {name}")
    return m.group(1), set(re.findall(r"_(%s)(?=_|$)" % "|".join(TAGS), m.group(2)))


def viscosity(name):
    """ケースの粘度 (Pa s)"""
    obst, tags = parse_case(name)
    return (VISC_2015 if "v52" in tags else VISC)[obst]


def input_name(name):
    """入力のフォルダの名前(同じ入力のケースは共有する)"""
    obst, tags = parse_case(name)
    return f"input_{obst}" + "".join(f"_{t}" for t in ("d025", "d1", "r45", "hor", "t3") if t in tags)


def case_title(name):
    """設定ファイルの見出しに書くケースの説明"""
    obst, tags = parse_case(name)
    d = layout(name).d
    return TITLE[obst] + f"、格子 {d:g} cm" + "".join(s for k, s in (
        ("r45", "、斜面を格子の軸から 45° 回した配置"), ("diag0", "、4 近傍(lv_diagratio = 0)"),
        ("hor", "、水平の距離と鉛直の厚さで解く"), ("v52", "、粘度 52.0 Pa·s"), ("t3", "、壁の厚さ 3 cm")) if k in tags)


class Layout:
    """格子と、斜面の座標(X, Y)との対応。長さは cm、配列の行 0 は南(ファイルは行 0 が北)"""

    def __init__(self, obst, d=D_BASE, angle=0.0, wall_t=WALL_T):
        self.obst, self.d, self.angle, self.wall_t = obst, d, angle, wall_t
        self.c, self.s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        # 噴火口の中心は、1 辺が偶数のセルならセルの角に、奇数ならセルの中心に置く
        off = 0.0 if round(VENT / d) % 2 == 0 else 0.5 * d
        pts = np.array([self.to_grid(x, y) for x in (-X_UP, X_DOWN) for y in (-Y_HALF, Y_HALF)])
        lo = np.floor(pts.min(axis=0) / d + EPS) * d - off
        self.nx, self.ny = (int(math.ceil((pts.max(axis=0)[k] - lo[k]) / d - EPS)) for k in (0, 1))
        self.x0, self.y0 = lo
        self.xg = self.x0 + (np.arange(self.nx) + 0.5) * d
        self.yg = self.y0 + (np.arange(self.ny) + 0.5) * d
        gx, gy = np.meshgrid(self.xg, self.yg)
        self.X, self.Y = self.c * gx + self.s * gy, -self.s * gx + self.c * gy     # セルの中心の斜面の座標
        self.vent = (np.abs(self.X) < 0.5 * VENT) & (np.abs(self.Y) < 0.5 * VENT)
        self.wall = self.inside_obstacle()

    def to_grid(self, X, Y):
        """斜面の座標 → 格子の座標"""
        return self.c * X - self.s * Y, self.s * X + self.c * Y

    def inside_obstacle(self):
        """セルの中心が障害物の中にあるセル"""
        a = self.X - X_OBST
        if self.obst == "wall":
            return (a > -EPS) & (a < self.wall_t - EPS) & (np.abs(self.Y) < SIDE + EPS)
        if self.obst == "v90":                       # 先端の角が 90° なので、先端から a 下流の片側の幅は a
            return (a > -EPS) & (a < SIDE * math.cos(math.radians(45.0)) + EPS) & (np.abs(self.Y) < a + EPS)
        return np.zeros_like(a, bool)

    def sample(self, h, X, Y=0.0):
        """点(X, Y)の値。まわりの 4 セルの中心から双 1 次で内挿する(障害物のセルは除いて重みを直す)"""
        x, y = self.to_grid(X, Y)
        ax, ay = round((x - self.x0) / self.d - 0.5, 6), round((y - self.y0) / self.d - 0.5, 6)
        i, j = math.floor(ax), math.floor(ay)
        wx, wy = ax - i, ay - j
        cand = [(i, j, (1 - wx) * (1 - wy)), (i + 1, j, wx * (1 - wy)), (i, j + 1, (1 - wx) * wy), (i + 1, j + 1, wx * wy)]
        cand = [(a, b, w) for a, b, w in cand if w > 1e-6 and not self.wall[b, a]]
        return sum(w * h[..., b, a] for a, b, w in cand) / sum(w for _, _, w in cand)


_LAYOUT = {}


def layout(name):
    """ケースの格子(同じ配置は作り直さない)"""
    obst, tags = parse_case(name)
    d = [SPACING[t] for t in tags if t in SPACING]
    if len(d) > 1:
        sys.exit(f"make_init.py: case {name} has more than one grid")
    key = (obst, d[0] if d else D_BASE, 45.0 if "r45" in tags else 0.0, 3.0 if "t3" in tags else WALL_T)
    if key not in _LAYOUT:
        _LAYOUT[key] = Layout(*key)
    return _LAYOUT[key]


def write_input(name):
    """input_<配置>/ に格子・地盤高・噴火口のセルを書く"""
    g = layout(name)
    hor = "hor" in parse_case(name)[1]
    th = math.radians(SLOPE)
    ddir = os.path.join(HERE, input_name(name))
    os.makedirs(ddir, exist_ok=True)
    # 地盤高 (m)。下流の端(X = X_DOWN)を 0 とする
    z = 0.01 * ((X_DOWN - g.X) * (math.sin(th) if hor else math.tan(th)) + np.where(g.wall, OBST_HEIGHT, 0.0))
    np.savetxt(os.path.join(ddir, "z.txt"), z[::-1], fmt="%.8f")              # ファイルは 1 行目が北
    j, i = np.nonzero(g.vent)
    np.savetxt(os.path.join(ddir, "vent.txt"), np.column_stack([i + 1, g.ny - j]), fmt="%d")

    def kv(text, com):                            # 注釈の桁をそろえる
        return f"  {text}".ljust(31) + "! " + com + "\n"

    dx = 0.01 * g.d * (math.cos(th) if hor else 1.0)
    with open(os.path.join(ddir, "geoinfo.txt"), "w", encoding="utf-8") as f:
        f.write(f"! make_init.py が書いた格子({TITLE[g.obst]}、格子間隔 {g.d:g} cm)\n&list_geoinfo\n"
                f"  nx = {g.nx}\n  ny = {g.ny}\n"
                + kv(f"dx = {dx:.10g}", "水平の距離で測ったセルの幅 (m)" if hor else "斜面に沿って測ったセルの幅 (m)")
                + f"  dy = {0.01 * g.d:.10g}\n  f_ztype = 1\n"
                + kv("fn_z = 'z.txt'", "標高 (m。−X sinθ と障害物)" if hor else "地盤高 (m。−X tanθ と障害物。README)") + "/\n")
    print(f"{os.path.relpath(ddir, HERE)}: dx = {g.d:g} cm, nx = {g.nx}, ny = {g.ny}, vent cells = {int(g.vent.sum())}, "
          f"obstacle cells = {int(g.wall.sum())}")


def write_param(name):
    """param.txt(free の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く"""
    if name == BASE:
        return
    obst, tags = parse_case(name)
    rel = input_name(name)
    # 差し替えは キー → 値(注釈は雛形のものを残す)
    rep = {"fn_geoinfo": f"'{rel}/geoinfo.txt'", "dir_data": f"'{rel}'", "dir_result": f"'result_{name}'",
           "lv_visc": f"{viscosity(name):g}"}
    if "hor" in tags:
        rep["lv_rho"] = f"{RHO:g}"
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done, in_note = set(), False
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        st = line.strip()
        if st.startswith("! examples/lava_lab:"):            # 見出しの題名をこのケースのものに
            line = line.split("—")[0] + "— " + case_title(name)
        if "このファイルは free" in st:                      # 雛形の説明の行は書かない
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
                note = "! 密度 (kg/m3)" if key == "lv_rho" else "!" + vc[1]
                line = line.ljust(max(col, len(line) + 1)) + note
            done.add(key)
        out.append(line)
        if key == "lv_tauy" and "diag0" in tags:
            out.append("  lv_diagratio = 0.0        ! 流動を 4 近傍にする(既定 1/3 = 8 近傍の 9 点)")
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
