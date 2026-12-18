#!/usr/bin/env python3
"""gwsill の検定: 淡塩2層の地下の塩水 zone の、帯水層の底の段の敷居(f_salt_sill。developer.md §154)。

  python3 Check_gwsill.py sill   result_sill     f_salt_sill = 1
  python3 Check_gwsill.py nosill result_nosill   f_salt_sill = 0(既定。検定が規則を見分けることの確かめ)

止水壁は、壁の行の帯水層の底を天端(−1.0 m)まで上げて表す。初めは陸の全域で海面まで塩水で、涵養で
たまった内陸の淡水が天端を越えて海側へ流れる。淡水の流れで内陸の塩水の上面は壁に近いほど高く傾き
(静止した塩水では Φs = η + εζ が一様なので、淡水の水頭 η が下がる向きに界面 ζ は 1/ε 倍上がる)、
壁の隣のセルで天端より上に出た塩水が壁を越える。

  sill   (1) 最後の出力で、壁の隣の内陸のセルの塩水の上面 ζ が天端の ±0.02 m(天端より上の塩水は越え、
             下の塩水は越えない)
         (2) すべての出力で、そのセルの ζ が天端 − 0.02 m より上(天端より下の塩水が抜けることはない)
         (3) 最後の出力で、内陸の塩水のあるセルの Φs の幅(最大 − 最小)が 0.002 m 以下(残った塩水が静止)
  nosill (4) 最後の出力で、壁の隣の内陸のセルの ζ が天端より 0.2 m 以上低い(敷居がないと、壁の行へ入る水が
             内陸のセルの組成のまま運ばれ、天端より下の塩水も越える)
  両方   (5) 塩水の台帳 salt.csv の地下の整合クランプで消えた量 lost_gw_m3 が 0

分布は bil(float32)で読む。CI のランナーで回すので標準ライブラリだけで書く(developer.md §10)。
"""
import os
import struct
import sys

# 使い方の表示(端末に出す文は英語。developer.md §34.2)。冒頭の docstring は日本語の説明として残す
USAGE = """Check_gwsill.py: checks of gwsill: the sill at a step of the aquifer bottom for the subsurface saline zone of the
two-layer fresh/saline model (f_salt_sill; developer.md §154)

  python3 Check_gwsill.py sill   result_sill     f_salt_sill = 1
  python3 Check_gwsill.py nosill result_nosill   f_salt_sill = 0 (default; the check tells the two rules apart)
"""

NX, NSEA, NSEAWARD, NINLAND = 3, 2, 5, 10
NY = NSEA + NSEAWARD + 1 + NINLAND
JWALL = NSEA + NSEAWARD        # 止水壁の行(0 始まり)
SY = 0.2
BASE = -20.0
CREST = -1.0
EPS = 0.025
DX = 20.0

TOL = {
    'crest': 0.02,      # (1)(2) 天端からのずれ (m)
    'phis': 0.002,      # (3) 内陸の塩水の Φs の幅 (m)
    'drop': 0.2,        # (4) 敷居なしで天端より下がる量の下限 (m)
}


def frames(res):
    out = []
    with open(os.path.join(res, 'FILENUMBER.csv')) as f:
        next(f)
        for line in f:
            r = [c.strip() for c in line.split(',')]
            if len(r) >= 3 and int(r[0]) < 9000:
                out.append((int(r[0]), float(r[2])))
    return out


def column(res, name, k):
    """真ん中の列(先頭行が北端)"""
    with open(os.path.join(res, '%s%04d.bil' % (name, k)), 'rb') as f:
        data = f.read()
    v = struct.unpack('<%df' % (NX * NY), data[:4 * NX * NY])
    return [v[j * NX + NX // 2] for j in range(NY)]


def state(res, k):
    hg = column(res, 'Hg', k)
    hgs = column(res, 'Hgs', k)
    eta = [BASE + hg[j] / SY for j in range(NY)]
    zeta = [BASE + hgs[j] / SY for j in range(NY)]
    salt = sum(hgs[j] for j in range(JWALL + 1, NY)) * DX * DX * NX   # 内陸の塩水の体積 (m3)
    return eta, zeta, hgs, salt


def lost_gw(res):
    with open(os.path.join(res, 'salt.csv')) as f:
        head = [c.strip() for c in next(f).split(',')]
        col = head.index('lost_gw_m3')
        last = None
        for line in f:
            if line.strip():
                last = float(line.split(',')[col])
    return last


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ('sill', 'nosill'):
        print(USAGE)
        sys.exit(2)
    case, res = sys.argv[1], sys.argv[2]
    fr = frames(res)
    jn = JWALL + 1                 # 壁の隣の内陸のセル
    ok = True
    zmin = None
    for k, t in fr:
        eta, zeta, hgs, salt = state(res, k)
        if k == fr[0][0]:
            salt0 = salt
        if t > 0.0:
            zmin = zeta[jn] if zmin is None else min(zmin, zeta[jn])
    eta, zeta, hgs, salt = state(res, fr[-1][0])
    years = fr[-1][1] / (365.25 * 86400.0)
    print(f'{case}: after {years:.1f} years: water table next to the wall {eta[jn]:+.4f} m, '
          f'at the inland end {eta[NY - 1]:+.4f} m; salt surface next to the wall {zeta[jn]:+.4f} m '
          f'(crest {CREST:+.1f} m); inland salt {salt:.1f} m3 ({salt / salt0 - 1.0:+.2%} from the start)')
    if case == 'sill':
        d = zeta[jn] - CREST
        flag = 'ok  ' if abs(d) <= TOL['crest'] else 'FAIL'
        ok = ok and abs(d) <= TOL['crest']
        print(f'  {flag} (1) salt surface next to the wall - crest = {d:+.4f} m at the end (tolerance {TOL["crest"]} m)')
        d = zmin - CREST
        flag = 'ok  ' if d >= -TOL['crest'] else 'FAIL'
        ok = ok and d >= -TOL['crest']
        print(f'  {flag} (2) lowest salt surface next to the wall over all outputs - crest = {d:+.4f} m '
              f'(must be > {-TOL["crest"]} m)')
        ps = [eta[j] + EPS * zeta[j] for j in range(jn, NY) if hgs[j] > 1.0e-3]
        span = max(ps) - min(ps)
        flag = 'ok  ' if span <= TOL['phis'] else 'FAIL'
        ok = ok and span <= TOL['phis']
        print(f'  {flag} (3) span of the salt potential eta + eps*zeta over {len(ps)} inland salt cells = {span:.5f} m '
              f'(tolerance {TOL["phis"]} m; the trapped salt is at rest)')
    else:
        d = CREST - zeta[jn]
        flag = 'ok  ' if d >= TOL['drop'] else 'FAIL'
        ok = ok and d >= TOL['drop']
        print(f'  {flag} (4) without the sill rule the salt surface next to the wall ends {d:.3f} m below the crest '
              f'(must be >= {TOL["drop"]} m: the check tells the rule apart)')
    lg = lost_gw(res)
    flag = 'ok  ' if lg == 0.0 else 'FAIL'
    ok = ok and lg == 0.0
    print(f'  {flag} (5) salt.csv lost_gw_m3 = {lg:.3e} (salt removed by the consistency clamp)')
    print(f'=== gwsill {case}: {"PASS" if ok else "FAIL"} ===')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
