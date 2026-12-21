#!/usr/bin/env python3
"""test/filldep の入力と派生の設定を書く。Run.sh・Run_MPI.sh が頭で呼ぶ。

窪地充填 f_fill_depres(&list_initial。src/m_state.f90 の fill_depression。developer.md §179)の検定。
地盤高・マスクはテキストのラスタ(先頭行が北)で、値は小数 4 桁の固定の書式で書く(Check_filldep.py は
同じ文字列から期待値を求める)。Δx = Δy = 10 m。

  構成 basin(param_basin.txt。f_fill_depres = 1)  30 列 × 20 行
    東へ 1/100 で下る斜面 zp(i) = 1 + 0.1 (29 − i)。東の 2 列(29・30 列)は海。
    A 池: 壁(斜面 + 3 m)の輪で囲んだ 5 × 5 の窪地(斜面 − 1 m)。西の壁(上流側)に 1 セルの切れ目
          (斜面 + 0.5 m = 3.9 m)があり、水位は切れ目の高さ 3.9 m になる。窪地の中に深い穴(斜面 − 3 m)と
          水位より高い島(4.5 m)を置く
    B 窪: 深さ 2 m の 5 × 5 の窪地。東の縁が計算の外(マスク 0 の 3 × 3 のセル)に接し、そこから抜けて水は残らない
    C 窪: 深さ 2 m の 3 × 4 の窪地。西の格子の端に接し、端の列の地盤高(1.8 m)まで水が残る
  構成 channel(param_channel.txt。1)  3 列 × 7000 行
    壁(100 m)にはさまれた幅 1 セルの水路が南へ 1/1000 で下り、南の端の行は海。北から 100 行目に深さ 1 m の
    穴(水深は 0.99 m)
  構成 river(param_river.txt。1)  60 列 × 9 行。海も計算の外もない
    5 行目が川(東へ 1/100 で下る。河道マスク)、両岸は川より 2 m 高い。川の 30 列目に深さ 1 m の穴、
    北岸(3 行目)の 20〜22 列目に深さ 1.5 m のくぼみ。川は東の格子の端から出ていく
  派生(make_input.py が param_river.txt の置き換えで書く):
    wrk_param_river_s.txt   river を転置した格子(9 列 × 60 行。川は 5 列目を南へ下り、南の端から出ていく)
    wrk_param_river2.txt    f_fill_depres = 2(河道だけ)。初期水深 h0 = 0.05 m
    wrk_param_river3.txt    f_fill_depres = 3(河道だけ + 地盤高へ転換)。初期水深 h0 = 0.05 m
    wrk_param_noout.txt     f_fill_depres = 2 で、川を 5〜55 列目だけにする(どの排水口にも届かない) → 止まる
"""
import os

OUT = 'data_filldep'

# 構成 basin
BX, BY = 30, 20
SEA_I = (29, 30)                        # 海の列
POND = (6, 10, 4, 8)                    # A 池の窪地(i1, i2, j1, j2)。壁はその外側 1 セルの輪
NOTCH = (5, 6)                          # 切れ目(西の壁)
HOLE = (8, 6)                           # 深い穴
ISLAND = (9, 7)                         # 島
OUTSIDE = (21, 23, 13, 15)              # 計算の外(マスク 0)
BOWL_B = (16, 20, 12, 16)               # B 窪(計算の外に接する)
BOWL_C = (1, 3, 15, 18)                 # C 窪(西の端に接する)

# 構成 channel
CX, CY = 3, 7000
C_HOLE = 100                            # 穴の行

# 構成 river
RX, RY = 60, 9
R_ROW = 5                               # 川の行
R_PIT = 30                              # 川の穴の列
R_HOLLOW = (20, 22, 3)                  # 北岸のくぼみ(i1, i2, 行)
NOOUT = (5, 55)                         # wrk_param_noout の川の列の範囲


def fmt(v):
    return '%.4f' % v


def inside(i, j, box):
    i1, i2, j1, j2 = box
    return i1 <= i <= i2 and j1 <= j <= j2


def basin_z(i, j):
    if i in SEA_I:
        return 0.0
    zp = 1.0 + 0.1 * (29 - i)
    if (i, j) == NOTCH:
        return zp + 0.5
    if (i, j) == HOLE:
        return zp - 3.0
    if (i, j) == ISLAND:
        return 4.5
    if inside(i, j, POND):
        return zp - 1.0
    i1, i2, j1, j2 = POND
    if inside(i, j, (i1 - 1, i2 + 1, j1 - 1, j2 + 1)):
        return zp + 3.0                 # 壁の輪
    if inside(i, j, BOWL_B) or inside(i, j, BOWL_C):
        return zp - 2.0
    return zp


def basin_mask(i, j):
    return 0 if inside(i, j, OUTSIDE) else 1


def channel_z(i, j):
    if j == CY:
        return 0.0                      # 海
    if i != 2:
        return 100.0                    # 壁
    zc = 1.0 + 0.01 * (CY - j)
    return zc - 1.0 if j == C_HOLE else zc


def river_z(i, j):
    zr = 1.0 + 0.1 * (RX - i)
    if j == R_ROW:
        return zr - 1.0 if i == R_PIT else zr
    i1, i2, jh = R_HOLLOW
    if j == jh and i1 <= i <= i2:
        return zr + 2.0 - 1.5
    return zr + 2.0


def write(name, nx, ny, f):
    with open(os.path.join(OUT, name), 'w') as fo:
        for j in range(1, ny + 1):
            fo.write(' '.join(f(i, j) for i in range(1, nx + 1)) + '\n')


def variant(src, out, pairs):
    p = open(src, encoding='utf-8').read()
    for a, b in pairs:
        assert p.count(a) == 1, f'not found exactly once in {src}: {a}'
        p = p.replace(a, b)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(p)


def main():
    os.makedirs(OUT, exist_ok=True)
    write('basin_z.txt', BX, BY, lambda i, j: fmt(basin_z(i, j)))
    write('basin_mask.txt', BX, BY, lambda i, j: str(basin_mask(i, j)))
    write('basin_sea.txt', BX, BY, lambda i, j: '1' if i in SEA_I else '0')
    write('channel_z.txt', CX, CY, lambda i, j: fmt(channel_z(i, j)))
    write('channel_sea.txt', CX, CY, lambda i, j: '1' if j == CY else '0')
    write('river_z.txt', RX, RY, lambda i, j: fmt(river_z(i, j)))
    write('river_rw.txt', RX, RY, lambda i, j: '1' if j == R_ROW else '0')
    write('river_s_z.txt', RY, RX, lambda i, j: fmt(river_z(j, i)))       # 転置
    write('river_s_rw.txt', RY, RX, lambda i, j: '1' if i == R_ROW else '0')
    write('noout_rw.txt', RX, RY, lambda i, j: '1' if j == R_ROW and NOOUT[0] <= i <= NOOUT[1] else '0')

    res = "dir_result = 'result_river'"
    variant('param_river.txt', 'wrk_param_river_s.txt', [
        (res, "dir_result = 'result_river_s'"),
        ('  nx = 60\n  ny = 9\n', '  nx = 9\n  ny = 60\n'),
        ("fn_z = 'river_z.txt'", "fn_z = 'river_s_z.txt'"),
        ("fn_rw = 'river_rw.txt'", "fn_rw = 'river_s_rw.txt'")])
    for m in (2, 3):
        variant('param_river.txt', f'wrk_param_river{m}.txt', [
            (res, f"dir_result = 'result_river{m}'"),
            ('  f_fill_depres = 1 ', f'  f_fill_depres = {m} '),
            ('  h0 = 0.0 ', '  h0 = 0.05 ')])
    variant('param_river.txt', 'wrk_param_noout.txt', [
        (res, "dir_result = 'result_noout'"),
        ('  f_fill_depres = 1 ', '  f_fill_depres = 2 '),
        ("fn_rw = 'river_rw.txt'", "fn_rw = 'noout_rw.txt'")])
    print(f'make_input: basin {BX} x {BY}, channel {CX} x {CY}, river {RX} x {RY} (and its transpose); '
          'variants river_s, river2, river3, noout')


if __name__ == '__main__':
    main()
