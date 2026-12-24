#!/usr/bin/env python3
"""first_flush: 模擬の市街地の入力と、ケースごとの設定を作る(make が呼ぶ。numpy だけを使う)

  python3 make_init.py                 CASES・SENS・FINE のすべてのケースの入力(input_dx<格子>/)と設定
                                       (param_<ケース>.txt)を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: shower_up_none)

ケース名は <雨>_<町>_<貯留>[_<変更>]。
  雨      shower = 夕立(1 時間に 20 mm)、gentle = ゆるい雨(3 時間に 20 mm)、small = 小さい雨(1 時間に 10 mm)、
          large = 大きい雨(3 時間に 50 mm)。どれも、まん中が最も強い三角形の雨
  町      up・down = 汚れの多い街区(面積の 2 割。単位面積の汚れがほかの HOT 倍)が上流・下流の端にある町、
          even = 汚れが一様な町。汚れの合計は 3 つとも同じ
  貯留    none = ためない。outlet・streets・dirty = 町全体の平均で D_TANK (mm) 分の容量を、町の出口に 1 つ・すべての街路の
          出口(20 か所)・汚れの多い街区の街路の出口(4 か所)に置く。streetsmax・dirtymax = 同じ場所に、満水に
          ならない大きさで置く(plot_results.py が、どの容量でも止まる汚れの量をこの 1 回の計算から読む)
  変更    roof = 屋根の雨を全部しみ込ませる、k200・k37 = 洗い出しの係数を 1 成分の 200・37 /m にする、
          dthalf = 時間刻みを半分にする、dx333 = 格子を 3.33 m にする(時間刻みも 1/3)
  param.txt は shower_up_outlet の注釈付きの雛形で、ほかのケースの param_<ケース>.txt は、時間・格子・貯留槽・雨・
  しみ込み・汚れ・結果の行を差し替えて書く。

町(1,100 m × 550 m = 60.5 ha。特定の町の再現ではない模式の配置):
  道路    幅 10 m。東西の大通り(中央)に幹線の水路、大通りに直交する街路 10 本(110 m おき)と、街路に直交する裏通り
          4 本(大通りから 110 m・220 m)に側溝。側溝と水路は、格子より細い河道(深さと幅を与える)で表す。勾配は、街路と
          裏通りが 1/200、幹線の水路が 1/1000(大通りの面は水平で、水路の底が下流へ深くなる)
  街区    100 m 四方。道路に面した 10 m の帯が屋根、その内側の 10 m の帯が舗装した庭先、残りが庭。縁石の分
          (0.15 m)だけ道路より高く、近い道路へ 1 % で下がる
  出口    町の東に、川へ出る水路 50 m(2 つ目のセルが出口の貯留槽)。東の辺は自由流出
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- 町(長さは m)
N_STREET, PITCH, N_HALF, N_OUT = 10, 11, 27, 5     # 街路の本数、街路の間隔・大通りから町の端まで・出口の水路(10 m の数)
BACKS = (11, 22)                           # 裏通りの、大通りからの距離(10 m の数)
S_STREET, S_BLOCK, S_TRUNK, CURB = 1 / 200, 0.01, 1 / 1000, 0.15     # 街路と裏通り・街区・幹線の水路の勾配、縁石の高さ
DITCH = {"street": (1.0, 0.60), "back": (0.6, 0.40)}                 # 側溝の幅と深さ
W_TRUNK, D_TRUNK = (1.5, 3.0), 1.5         # 幹線の水路の幅(上流の端・下流の端)、上流の端の深さ
Z_AVENUE = 10.0                            # 大通りの面の標高
RN = {"street": 0.015, "back": 0.015, "trunk": 0.015, "outlet": 0.015, "roof": 0.02, "yard": 0.015, "garden": 0.10}
LOSS = {"garden": 10.0, "outlet": 0.0}     # 初期損失 (mm。ほかは 1)
INFIL = {"garden": 0.8}                    # 初期損失の後の雨のうち、しみ込む割合(ほかは 0)
LOAD = {"street": 15.0, "back": 15.0, "trunk": 15.0, "yard": 8.0, "roof": 2.5}     # 雨の前にたまっている汚れ (kg/ha)
N_DIRTY, HOT = 2, 4.0                      # 汚れの多い街区(街路の本数)、単位面積の汚れの倍率
ROADS = ("street", "back", "trunk")

# ---- 計算の設定
STORMS = {"shower": (20.0, 60, 1.5, 2), "gentle": (20.0, 180, 2.5, 4), "small": (10.0, 60, 1.5, 2),
          "large": (50.0, 180, 1.5, 4)}    # 総雨量 (mm)、長さ (min)、時間刻み (s)、計算の終わり (h)
D_TANK = 2.5                               # 貯留槽の容量(町全体の平均の深さ mm)
CAP_MAX = 1000.0                           # 満水にならない容量 (m)
KR, FRAC = (500, 60), (0.12, 0.88)         # 洗い出しの係数 (1/m) と割合(速い成分・遅い成分。例題 street_washoff の土砂 D5)
TANKS = ("none", "outlet", "streets", "dirty", "streetsmax", "dirtymax")
CHANGES = ("roof", "k200", "k37", "dthalf", "dx333")
BASE = "shower_up_outlet"
CASES = ["shower_up_none", "shower_up_outlet", "shower_up_streets", "shower_up_dirty", "shower_up_streetsmax",
         "shower_up_dirtymax", "shower_down_none", "shower_down_dirtymax", "shower_even_none",
         "shower_even_streetsmax", "shower_even_dirtymax", "shower_up_none_roof", "shower_up_dirtymax_roof"]
SENS = [f"{r}_up_{t}" for r in ("small", "gentle", "large") for t in ("none", "dirtymax")] \
    + [f"shower_up_{t}_{k}" for k in ("k200", "k37", "dthalf") for t in ("none", "dirtymax")]
FINE = ["shower_up_none_dx333", "shower_up_dirtymax_dx333"]


def parse_case(name):
    """ケース名を (雨, 町, 貯留, 変更) に分ける(変更がなければ空の文字列)"""
    m = re.fullmatch(r"(%s)_(up|down|even)_(%s)(?:_(%s))?" % tuple("|".join(v) for v in (STORMS, TANKS, CHANGES)), name)
    if not m:
        sys.exit(f"make_init.py: unknown case {name}")
    return m.group(1), m.group(2), m.group(3), m.group(4) or ""


def grid_dir(m):
    return "input_dx10" if m == 1 else f"input_dx{1000 / m:.0f}"


class Town:
    """町の格子。m = 10 m あたりのセルの数(奇数)。配列は行 0 が北、列 0 が西"""

    def __init__(self, m=1):
        self.m, self.dx, h = m, 10.0 / m, m // 2
        self.nx, self.ny = (N_STREET * PITCH + N_OUT) * m, (2 * N_HALF + 1) * m
        self.i10, self.j10 = np.arange(self.nx) // m, np.arange(self.ny) // m       # 10 m の列・行
        self.x, self.y = (np.arange(self.nx) + 0.5) * self.dx, (np.arange(self.ny) + 0.5) * self.dx
        self.streets = [PITCH * k + 5 for k in range(N_STREET)]                     # 街路の列(10 m)
        self.backs = [N_HALF + s * d for d in BACKS for s in (-1, 1)]               # 裏通りの行(10 m)
        self.centre = np.arange(m * 200) % m == h                                   # 10 m の道のまん中のセル(側溝)
        self.jc = N_HALF * m + h                                                    # 幹線の水路の行
        self.use = self.land_use()
        self.town = ~np.isin(self.use, ("", "outlet"))
        self.area = np.count_nonzero(self.town) * self.dx ** 2                      # 町の面積 (m2)

    def land_use(self):
        """10 m の升目に、道路(street・back・trunk)・屋根・庭先・庭・出口の水路を割り当てて、格子へ写す"""
        jj, ii = np.arange(2 * N_HALF + 1), np.arange(N_STREET * PITCH)
        near = np.minimum(np.abs(ii[None, :] - np.array(self.streets)[:, None]).min(axis=0)[None, :],
                          np.abs(jj[None, :] - np.array(self.backs + [N_HALF])[:, None]).min(axis=0)[:, None])  # 道路までの升目の数
        a = np.full((jj.size, ii.size + N_OUT), "", dtype="<U8")
        a[:, :ii.size] = np.select([near == 1, near == 2, near > 2], ["roof", "yard", "garden"], "")
        a[np.ix_(self.backs, ii)] = "back"
        a[:, self.streets] = "street"
        a[N_HALF, :ii.size] = "trunk"
        a[N_HALF, ii.size:] = "outlet"
        a = a[np.ix_(self.j10, self.i10)]
        a[(a == "outlet") & ~self.centre[:self.ny, None]] = ""                      # 出口は水路の行だけ
        return a

    def elevation(self):
        """地盤高 (m)。町の外は 99"""
        yc = (N_HALF + 0.5) * 10.0
        dy = np.abs(self.y - yc)[:, None]                                           # 大通りまでの距離
        xs = np.array([(c + 0.5) * 10.0 for c in self.streets])
        dxs = np.abs(self.x[None, :] - xs[:, None]).min(axis=0)[None, :]            # 最も近い街路までの距離
        street = Z_AVENUE + S_STREET * dy + 0.0 * dxs
        # 街区の面: 3 種類の道路のうち、縁石 + 1 % で最も低くなるもの
        cand = [np.where(dxs > 5, street + CURB + S_BLOCK * (dxs - 5), np.inf),
                np.where(dy > 5, Z_AVENUE + CURB + S_BLOCK * (dy - 5) + 0.0 * dxs, np.inf)]
        for d in BACKS:
            for s in (-1, 1):
                dd = np.abs(self.y - (yc + s * d * 10.0))[:, None]
                cand.append(np.where(dd > 5, Z_AVENUE + S_STREET * (d * 10.0 + dxs) + CURB + S_BLOCK * (dd - 5), np.inf))
        z = np.min(cand, axis=0)
        back = Z_AVENUE + S_STREET * (np.abs(self.j10 - N_HALF)[:, None] * 10.0 + dxs)
        for u, v in (("street", street), ("back", back)):
            z = np.where(self.use == u, v, z)
        z[np.isin(self.use, ("trunk", "outlet"))] = Z_AVENUE
        z[self.use == ""] = 99.0
        return z

    def ditches(self):
        """側溝と水路のセルのマスク、深さ (m)、幅 (m)。裏通り → 街路 → 幹線の順に重ね、交差点の中でも途切れさせない"""
        row, col = self.centre[:self.ny, None], self.centre[None, :self.nx]         # 道のまん中の行・列
        cells = {"back": self.town & row & np.isin(self.j10, self.backs)[:, None],
                 "street": self.town & col & np.isin(self.i10, self.streets)[None, :]}
        t = row & np.isin(self.use, ("trunk", "outlet"))
        depth, width = np.zeros(t.shape), np.zeros(t.shape)
        for u, c in cells.items():
            width[c], depth[c] = DITCH[u]
        f = np.minimum(self.x / (N_STREET * PITCH * 10.0), 1.0)[None, :]
        width = np.where(t, W_TRUNK[0] + (W_TRUNK[1] - W_TRUNK[0]) * f, width)
        depth = np.where(t, D_TRUNK + S_TRUNK * self.x[None, :], depth)
        return cells["back"] | cells["street"] | t, depth, width

    def check_ditches(self):
        """溝が途切れていないこと(川への出口のほかの溝のセルの隣に、底のより低い溝のセルがあること)を確かめる"""
        rw, depth, _ = self.ditches()
        bed = np.pad(np.where(rw, self.elevation() - depth, np.inf), 1, constant_values=np.inf)
        low = np.min([np.roll(bed, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0)], axis=0)
        stuck = rw & (low >= bed)[1:-1, 1:-1]
        if stuck[:, :-1].any():
            sys.exit(f"make_init.py: {np.count_nonzero(stuck[:, :-1])} ditch cell(s) have no lower ditch cell next to them")

    def by_use(self, table, default):
        """土地利用ごとの値の表から分布を作る"""
        a = np.full(self.use.shape, float(default))
        for u, v in table.items():
            a[self.use == u] = v
        return a

    def dirty(self, town):
        """汚れの多い街区のマスクと、その街路の列(10 m)。一様な町(even)では、上流の町と同じ街区"""
        cols = self.streets[-N_DIRTY:] if town == "down" else self.streets[:N_DIRTY]
        return self.town & np.isin(self.i10, np.arange(cols[0] - 5, cols[-1] + 6))[None, :], cols

    def load(self, town):
        """雨の前にたまっている汚れ (kg/ha)。町の合計は 3 つの町で同じ"""
        b = np.where(self.town, self.by_use(LOAD, 0.0), 0.0)
        hot = np.where(self.dirty("up")[0], HOT, 1.0)
        if town == "even":
            return b * (b * hot).sum() / b.sum()
        return b * np.where(self.dirty(town)[0], HOT, 1.0)

    def tank_cells(self, tank, town):
        """貯留槽のセル (行, 列)"""
        if tank == "none":
            return []
        h = self.m // 2
        if tank == "outlet":
            return [(self.jc, (N_STREET * PITCH + 1) * self.m + h)]
        cols = self.streets if tank.startswith("streets") else self.dirty(town)[1]
        return [(self.jc + s * self.m, c * self.m + h) for c in cols for s in (-1, 1)]


def tank_tag(tank, town):
    """貯留槽の入力の名前(汚れの多い街区の街路は、下流の町だけ場所が違う)"""
    if not tank.startswith("dirty"):
        return tank
    return tank.replace("dirty", "dirtydown" if town == "down" else "dirtyup")


def save(ddir, name, a, fmt):
    np.savetxt(os.path.join(ddir, name), a, fmt=fmt)


def write_grid(m, cases):
    """input_dx<格子>/ に、町の入力と、cases が使う貯留槽の入力を書く"""
    g = Town(m)
    ddir = os.path.join(HERE, grid_dir(m))
    os.makedirs(ddir, exist_ok=True)
    g.check_ditches()
    rw, depth, width = g.ditches()
    save(ddir, "z.txt", g.elevation(), "%.4f")
    save(ddir, "mask.txt", g.use != "", "%d")
    save(ddir, "rw.txt", rw, "%d")
    save(ddir, "depth.txt", depth, "%.4f")
    save(ddir, "rn.txt", g.by_use(RN, 0.015), "%.3f")
    save(ddir, "loss.txt", g.by_use(LOSS, 1.0), "%.1f")
    save(ddir, "infil.txt", g.by_use(INFIL, 0.0), "%.2f")
    save(ddir, "infil_roof.txt", g.by_use({**INFIL, "roof": 1.0}, 0.0), "%.2f")
    for t in ("up", "down", "even"):
        save(ddir, f"load_{t}.txt", g.load(t), "%.4f")
    for tag, (tank, town) in {tank_tag(*parse_case(c)[2:0:-1]): parse_case(c)[2:0:-1] for c in cases}.items():
        cells, w, cap = g.tank_cells(tank, town), width.copy(), np.zeros(width.shape)
        for j, i in cells:
            w[j, i] = 0.0
            cap[j, i] = CAP_MAX if tank.endswith("max") else D_TANK / 1000.0 * g.area / len(cells) / g.dx ** 2
        save(ddir, f"width_{tag}.txt", w, "%.3f")
        if cells:
            save(ddir, f"rscap_{tag}.txt", cap, "%.5f")
    with open(os.path.join(ddir, "record.txt"), "w", encoding="utf-8") as f:
        yc = (N_HALF + 0.5) * 10.0
        f.write("! make_init.py が書いた測線。幹線の水路を横切る(座標は格子の西の端・南の端からの距離 m。東向きが正)\n"
                "&list_record\n  flxytype = 1\n")
        for n, (x, note) in enumerate(((215.0, "汚れの多い街区(上流の端)のすぐ下流"), (1105.0, "出口の貯留槽の上流"),
                                       (1135.0, "川への出口")), 1):
            e = g.dx / 2 - 1e-3                                                     # セルの端から端まで
            f.write(f"  flxy(:,{n}) = {x:.1f}, {yc - e:.4f}, {x:.1f}, {yc + e:.4f}     ! {note}\n")
        f.write("/\n")
    ha = g.dx ** 2 / 1e4
    print(f"{grid_dir(m)}: nx = {g.nx}, ny = {g.ny}, dx = {g.dx:.4g} m, town {g.area / 1e4:.1f} ha, load "
          f"{g.load('up').sum() * ha:.1f} kg, tank of {D_TANK} mm = {D_TANK / 1000 * g.area:.0f} m3")
    print("  land use (%): " + ", ".join(
        f"{u} {100 * np.count_nonzero(g.use == u) * g.dx ** 2 / g.area:.1f}" for u in ROADS + ("roof", "yard", "garden")))


def case_title(name):
    rain, town, tank, change = parse_case(name)
    total, dur = STORMS[rain][:2]
    t = {"shower": "夕立", "gentle": "ゆるい雨", "small": "小さい雨", "large": "大きい雨"}[rain]
    t += f"({dur // 60} 時間に {total:g} mm)、"
    t += {"up": "汚れの多い街区が上流", "down": "汚れの多い街区が下流", "even": "汚れが一様"}[town] + "、"
    where = {"outlet": "出口", "streets": "すべての街路", "dirty": "汚れの多い街区の街路"}
    t += "貯留槽なし" if tank == "none" else where[tank.replace("max", "")] + (
        "に満水にならない貯留槽" if tank.endswith("max") else f"に {D_TANK} mm 分の貯留槽")
    return t + {"": "", "roof": "、屋根の雨は全部しみ込む", "k200": "、洗い出しの係数 200 /m", "k37": "、洗い出しの係数 37 /m",
                "dthalf": "、時間刻み半分", "dx333": "、格子 3.33 m"}[change]


def write_param(name):
    """param.txt(shower_up_outlet の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く"""
    if name == BASE:
        return
    rain, town, tank, change = parse_case(name)
    m = 3 if change == "dx333" else 1
    g, ddir, tag = Town(m), grid_dir(m), tank_tag(tank, town)
    total, dur, dt, tt = STORMS[rain]
    rep = {"dt": f"{dt / (2 if change == 'dthalf' else m):g}", "tt_c": f"'{tt}h'", "fn_record": f"'{ddir}/record.txt'",
           "dir_data": f"'{ddir}'", "dir_result": f"'result_{name}'", "nx": g.nx, "ny": g.ny, "dx": f"{g.dx:.10g}",
           "dy": f"{g.dx:.10g}", "fn_width": f"'width_{tag}.txt'", "fn_wq_bd0": f"'load_{town}.txt'",
           "prval(:,2)": f"{dur / 2:g}, {2 * total / (dur / 60):g}", "prval(:,3)": f"{dur}, 0",
           "fn_icalpha_full": "'infil_roof.txt'" if change == "roof" else "'infil.txt'",
           "wq_pool_frac": f"{FRAC[0]}, {FRAC[1]}", "wq_wash_kr": f"{KR[0]}, {KR[1]}"}
    note = {"prval(:,1)": f"時刻 (min), 強さ (mm/h)。三角形で、合計 {total:g} mm",
            "tt_c": f"計算終了。雨は初めの {dur // 60} 時間"}
    drop = []
    if tank == "none":                                       # 貯留槽なし: ため池を使わない
        drop += ["fn_rscap", "f_out_hrs"]
        note["fn_width"] = "側溝と水路の幅 (m)"
    else:
        rep["fn_rscap"] = f"'rscap_{tag}.txt'"
    if change in ("k200", "k37"):                            # 1 成分の洗い出し
        drop.append("wq_pool_frac")
        rep["wq_wash_kr"] = change[1:]
        note["wq_wash_kr"] = "雨滴型の洗い出し係数 (1/m)"
    if change == "roof":
        note["fn_icalpha_full"] = "その後の雨のうち、しみ込んで流れ出ない割合。庭 0.8、屋根 1、ほかは 0"
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done, in_note = set(), False
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        st = line.strip()
        if st.startswith("! examples/first_flush:"):         # 見出しの題名をこのケースのものに
            line = line.split("—")[0] + "— " + case_title(name)
        if "このファイルは shower_up_outlet" in st:          # 雛形の説明の行は書かない
            in_note = True
        if in_note:
            in_note = not st.endswith("に作る")
            continue
        key = line.split("=")[0].strip() if "=" in line and not st.startswith("!") else None
        if key in drop:
            done.add(key)
            continue
        if key in rep or key in note:
            head, _, tail = line.partition("=")
            val, bar, com = tail.partition("!")
            col = line.index("!") if bar else 28
            line = f"{head}= {rep.get(key, val.strip())}"
            if bar or key in note:
                line = line.ljust(max(col, len(line) + 1)) + "! " + note.get(key, com.strip())
            done.add(key)
        out.append(line)
    missing = (set(rep) | set(note) | set(drop)) - done - {"wq_pool_frac"}
    if missing:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(missing)}")
    with open(os.path.join(HERE, f"param_{name}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out).rstrip() + "\n")


def main():
    names = sys.argv[1:] or CASES + SENS + FINE
    grids = {}
    for name in names:
        grids.setdefault(3 if parse_case(name)[3] == "dx333" else 1, []).append(name)
    for m, cases in grids.items():
        write_grid(m, cases)
    for name in names:
        write_param(name)
    print(f"wrote the parameter files of {len(names)} cases ({BASE} uses param.txt)")


if __name__ == "__main__":
    main()
