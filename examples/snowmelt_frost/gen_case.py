#!/usr/bin/env python3
"""examples/snowmelt_frost の入力を data/ に書く(make が呼ぶ)。

2 つの斜面と谷からなる小さな模擬流域(V 字谷)。谷は北へ下り、北端の 1 行は出口のセル(水位規定で常に空にする
排水口)だけが計算の範囲。

  data/z.txt      地盤高 (m)。谷底は出口で 100 m、上流へ勾配 SC、斜面は谷底から横へ勾配 SH(尾根まで 500 m)
  data/mask.txt   領域マスク(流域の 21 × 30 セルと出口のセル)
  data/meteo_spring.txt   段階 A(融雪期 60 日)の気温の &list_meteo(日ごとの折れ線。出口の標高の気温)
  data/meteo_winter.txt   段階 B(冬から春 200 日)の気温の &list_meteo

気温は出口の標高(temp_zref = 100 m)の値で、標高による減率 0.65 ℃/100 m を計算の中で掛ける(f_temp_lapse = 1)。
"""
import math
import os

OUT = 'data'
NX, NY = 21, 31           # 列(東西)、行(北端の 1 行は出口)
DX = 50.0                 # 格子 (m)
IC = 11                   # 谷底の列(1 始まり)
Z0, SC, SH = 100.0, 0.05, 0.2   # 出口の谷底 (m)、谷底の勾配、斜面の勾配


def zcell(i, j):
    """セル (i, j)(1 始まり、j = 1 が北端)の地盤高。j = 1 は出口のセル"""
    return Z0 + SC * (j - 2) * DX + SH * abs(i - IC) * DX


def spring_temp(d):
    """段階 A の気温 (℃、出口の標高): 1 日 0.3 ℃ ずつ暖まり、16〜19 日目と 24〜27 日目に暖かい日が続く"""
    t = -4.0 + 0.3 * d
    for a, b, amp in ((16.0, 19.0, 4.0), (24.0, 27.0, 5.0)):
        if a - 1.0 <= d <= b + 1.0:
            w = min(1.0, d - (a - 1.0), (b + 1.0) - d)
            t += amp * max(w, 0.0)
    return t


def winter_temp(d):
    """段階 B の気温 (℃、出口の標高): 11 月 1 日(0 日目)に +6 ℃、28 日目に 0 ℃、75〜105 日目に −8 ℃、
    140 日目に 0 ℃、200 日目に +12 ℃(折れ線)。融雪期の 147〜149 日目と 152〜154 日目に暖かい日が続く"""
    pts = ((0.0, 6.0), (28.0, 0.0), (75.0, -8.0), (105.0, -8.0), (140.0, 0.0), (200.0, 12.0))
    t = pts[-1][1]
    for (d0, t0), (d1, t1) in zip(pts[:-1], pts[1:]):
        if d0 <= d <= d1:
            t = t0 + (t1 - t0) * (d - d0) / (d1 - d0)
            break
    for a, b, amp in ((147.0, 149.0, 4.0), (152.0, 154.0, 5.0)):
        if a - 1.0 <= d <= b + 1.0:
            w = min(1.0, d - (a - 1.0), (b + 1.0) - d)
            t += amp * max(w, 0.0)
    return t


def write_meteo(path, func, ndays, title):
    with open(path, 'w') as f:
        f.write(f'! {title}(gen_case.py が書く。経過日数, 気温 ℃。出口の標高 100 m の値)\n')
        f.write('&list_meteo\n')
        for k in range(ndays + 1):
            f.write('  tempval(1:2,%d) = %.1f, %.3f\n' % (k + 1, float(k), func(float(k))))
        f.write('  f_temp_lapse = 1          ! 標高による気温減率\n')
        f.write('  temp_lapse = 0.65         ! ℃/100 m\n')
        f.write('  temp_zref = 100.0         ! 基準の標高 = 出口の谷底\n')
        f.write('/\n')


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'z.txt'), 'w') as f:
        for j in range(1, NY + 1):
            f.write(' '.join('%.3f' % zcell(i, j) for i in range(1, NX + 1)) + '\n')
    with open(os.path.join(OUT, 'mask.txt'), 'w') as f:
        for j in range(1, NY + 1):
            f.write(' '.join('1' if (j > 1 or i == IC) else '0' for i in range(1, NX + 1)) + '\n')
    write_meteo(os.path.join(OUT, 'meteo_spring.txt'), spring_temp, 60, '段階 A: 融雪期 60 日の気温')
    write_meteo(os.path.join(OUT, 'meteo_winter.txt'), winter_temp, 200, '段階 B: 11 月 1 日から 200 日の気温')
    print(f'gen_case: wrote {OUT}/ (z, mask, meteo_spring, meteo_winter)')


if __name__ == '__main__':
    main()
