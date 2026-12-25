#!/usr/bin/env python3
"""breach_mississippi: 公開の地形・堤防・土地被覆・水位・流量のデータと、報告書の図から、例題の data_millercity/ を作る

  python3 -I extract_data.py <元のデータを置いたディレクトリ>

例題を計算するだけなら、このスクリプトは要らない(data_millercity/ は例題に含めてある)。numpy・scipy・rasterio・pyproj・
matplotlib が要る。元のデータ(どれも米国政府の機関のもの。取得元と利用条件は README の「データの出典と利用条件」):

  ned19_*_sast_area8_1997.img   1997 年の地形(1/9 秒)の 4 枚。USGS National Elevation Dataset
  USGS_13_n37w090.tif・USGS_13_n38w090.tif   現行の地形(1/3 秒)。USGS 3D Elevation Program
  BaseTerrainAndBathymetry.tif  川底を含む地形(30 m、フィート)。USGS、doi:10.5066/P9AQ364R
  levees.json                   堤防の線と天端の高さ。陸軍工兵隊 National Levee Database(堤防の線の層を、西経 89.5〜89.1 度・
                                北緯 36.9〜37.25 度で問い合わせた結果。緯度経度と、フィートの天端の高さ)
  landcover1992.tif             1992 年の土地被覆(30 m)。USGS Annual NLCD
  the_q.json                    Thebes(07022000)の日平均の流量。USGS National Water Information System
  day_com.json・day_pri.json・day_tho.json・day_bir.json   朝 8 時の水位(フィート)。陸軍工兵隊 St. Louis 地区

書くファイル(data_millercity/。格子は 100 m、235 x 188 セル、UTM 16N。標高は NAVD88 の m):
  code.txt        セルの種類(0 計算の外、1 川、2 川の側の陸(堤防の外の河川敷)、3 Powers 島の堤防の西、4 堤内地、5 下流の川)
  ground.txt      破堤する前の地盤高。堤防は除いてある
  roughness.txt   粗度係数の 1000 倍(1992 年の土地被覆から)
  crest.txt       堤防の線の近くの川の側のセルに与える、堤防の天端の高さ(堤防がないセルは 0)
  rivermile.txt   川に沿う距離(Ohio 川との合流点から。マイル)
  scour1994.csv   1994 年 2 月の測量の洗掘を与えるセルの地盤高
  sections1994.csv・levees.csv   図に使う、測量の断面と堤防の線
  river1993.csv   川の流量と水位
break1993.csv(報告書の表 1 を写したもの)と adcp_sections.csv(図 12 から水深を読んだもの)は、このスクリプトは書かない。
"""
import glob
import json
import os
import sys
from datetime import datetime, timedelta

import numpy as np
import rasterio
from matplotlib.path import Path
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy import ndimage as ndi
from scipy.interpolate import LinearNDInterpolator
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'data_millercity')
FT = 0.3048
T93 = datetime(1993, 7, 1)
UTM = 'EPSG:26916'
X0, X1, Y0, Y1 = 280000.0, 308000.0, 4093000.0, 4125000.0              # 10 m の格子の範囲
NX, NY = int((X1 - X0) / 10), int((Y1 - Y0) / 10)
E, N = np.meshgrid(X0 + 10 * (np.arange(NX) + 0.5), Y1 - 10 * (np.arange(NY) + 0.5))
DX = 100.0
G0, G1, H0, H1 = 280000.0, 307800.0, 4093000.0, 4123400.0              # 100 m の格子にまとめる範囲
W0, W1, V0, V1 = 282000.0, 305500.0, 4097500.0, 4116300.0              # 書き出す範囲
GAUGE = {'com': (283056, 4115709, 39.5, 301.6), 'pri': (290356, 4100363, 28.2, 298.95),   # E, N, 川の距離, 零点 (ft NAVD88)
         'tho': (298795, 4100559, 20.2, 279.03), 'bir': (307894, 4093993, 2.0, 273.91), 'the': (281473, 4122303, 43.7, 299.71)}
# 土地被覆(NLCD)の区分ごとの粗度係数。HEC-RAS の手引きなどの、よく使われる値の範囲から選んだ
MANNING = {11: .025, 21: .05, 22: .06, 23: .08, 24: .10, 31: .03, 41: .10, 42: .10, 43: .10, 52: .07, 71: .04, 81: .045, 82: .045,
           90: .10, 95: .06}


# ---------------------------------------------------------------- 報告書と地形図から読み取った線
def fig8(p):
    """報告書(Jacobson & Oberg 1997)の図 8B の画素 → 座標。道路の交点で合わせた(ずれは 25 m ほど)"""
    return np.array([(288120 + 2.04 * x, 4109805 - 2.04 * y) for x, y in p])


def map67(p):
    """1967 年の 1/24,000 の地形図(USGS、Thebes SW と Cache)から切り出した画像の画素 → 座標"""
    return np.array([(288200 + 1.7143 * x, 4109900 - 1.7143 * y) for x, y in p])


BREAK = fig8([(175, 305), (345, 592)])                                 # 破堤した堤防の両端
CONN = fig8([(345, 592), (400, 560), (450, 546), (485, 566)])          # 1993 年の堤防の、今の線と違う所
CROSS = fig8([(545, 355), (480, 600)])                                 # 堤内地の横堤(計算には入れず、地形から除く)
SCOUR = fig8([(160, 300), (250, 385), (330, 405), (375, 372), (440, 345), (545, 350), (640, 395), (738, 482), (825, 572), (878, 620),
              (912, 688), (930, 730), (915, 762), (955, 828), (995, 958), (1020, 1058), (1020, 1165), (990, 1245), (940, 1185),
              (935, 1085), (892, 988), (825, 945), (785, 905), (790, 850), (760, 785), (705, 748), (610, 650), (555, 600), (490, 590),
              (400, 580), (345, 612), (305, 640), (235, 520), (190, 430)])
REFILL = np.array([(288440, 4109215), (288700, 4109150), (289300, 4109120), (289620, 4108960), (289900, 4108660), (290060, 4108470),
                   (290450, 4108570), (290510, 4108430), (290160, 4108160), (290110, 4107900), (290215, 4107700), (290215, 4107330),
                   (290060, 4107120), (289810, 4107120), (289590, 4107450), (289430, 4107900), (289330, 4108250), (289240, 4108560),
                   (289020, 4108690), (288830, 4108540), (288650, 4108540), (288250, 4109215)], float)     # 1967 年の地形で埋め戻す範囲
CONTOUR = {329: [(60, 235), (140, 405), (215, 565), (300, 765), (345, 885), (400, 1015)],                  # 等高線の点(ft NGVD29)
           325: [(80, 145), (170, 330), (230, 440), (300, 600), (380, 720), (430, 820), (470, 910), (530, 1040), (490, 365), (560, 425),
                 (600, 475), (640, 525), (700, 580), (760, 680), (830, 740), (870, 790), (950, 862), (1010, 922), (720, 762), (820, 832),
                 (900, 902), (980, 982), (1030, 1082), (1070, 1182), (1110, 1352)],
           322.5: [(330, 520), (390, 640), (440, 690), (480, 750), (510, 860), (545, 960), (760, 950), (820, 1050), (880, 1150),
                   (960, 1250), (980, 1350), (640, 640)],
           321: [(650, 700), (760, 772), (900, 860), (1030, 940), (1100, 1085), (1140, 1205), (1155, 1300), (1165, 1420)],
           318: [(490, 510)],
           332: [(660, 505), (760, 615), (860, 725), (905, 765), (985, 795), (1040, 925), (1110, 1085), (1172, 1235), (1215, 1345)],
           335: [(640, 470), (740, 560), (850, 680), (930, 740)],
           327: [(650, 800), (720, 900), (640, 1000), (620, 1200), (750, 1150), (1000, 1150), (1050, 1300), (900, 1000), (700, 1400),
                 (850, 1450)]}
NGVD_TO_NAVD = -0.11                                                   # この付近の、NGVD29 から NAVD88 への差 (m)
POWERS = np.array([(282700, 4114470), (283050, 4114480), (283400, 4114520), (283600, 4114250), (283760, 4113800), (284000, 4113330),
                   (284180, 4112950), (284520, 4112420), (284900, 4111950), (285130, 4111500), (285450, 4111020), (285800, 4110700),
                   (286200, 4110330), (286560, 4109990), (286780, 4109690), (287060, 4109660), (287230, 4109480), (287330, 4109230),
                   (287500, 4108880), (287480, 4108450), (287430, 4108000), (287440, 4107560), (287490, 4107100), (287490, 4106700),
                   (287480, 4106330), (287300, 4106020), (287200, 4105880)], float)      # Powers 島の堤防(1997 年の地形から読んだ線)
# 報告書の図 16(1994 年 2 月の測量)の断面: 北東の端からの距離 (m) と標高 (m)。位置は図 8B の画素
SECTION = {
    1: ([(172, 291), (352, 607)],
        [(0, 103.5), (70, 103.5), (75, 100), (100, 97), (130, 93), (157, 86.5), (190, 87), (230, 85), (275, 83), (285, 81), (320, 78.7),
         (370, 79.8), (400, 78), (435, 77.6), (475, 82.5), (510, 84), (555, 86), (590, 89.5), (610, 93.5), (625, 97.5), (665, 97.5),
         (675, 103.5), (705, 103.5), (715, 98.5), (740, 97.5)]),
    2: ([(192, 291), (372, 600)],
        [(0, 100), (70, 100), (130, 99), (135, 96), (180, 90.5), (220, 90), (275, 90.5), (335, 80.5), (390, 80), (420, 81.5), (440, 80),
         (465, 80), (490, 81.5), (520, 86.5), (540, 85), (570, 85), (590, 86.5), (625, 87), (640, 95), (645, 98), (680, 98), (685, 99),
         (705, 99.5), (725, 104)]),
    3: ([(270, 225), (402, 555)],
        [(0, 99.7), (90, 99.5), (150, 100), (250, 99.3), (350, 98.5), (420, 96.5), (455, 96), (500, 92), (545, 89.5), (595, 89),
         (640, 86.5), (690, 85.5), (715, 92), (725, 96), (740, 104)]),
    4: ([(580, 340), (455, 612)],
        [(0, 102), (50, 102), (60, 100), (75, 93), (100, 88.5), (130, 90.5), (150, 93), (180, 94), (215, 95.5), (250, 93.5), (310, 91),
         (360, 90), (400, 88), (430, 87), (470, 87), (490, 88.5), (510, 92.5), (525, 90.5), (560, 89.5), (580, 91), (600, 97), (605, 99),
         (620, 98.5)]),
    5: ([(732, 442), (518, 688)],
        [(0, 101), (55, 101), (60, 96), (80, 91), (130, 87.5), (170, 87.5), (205, 91), (300, 91.5), (340, 93), (400, 94), (440, 97),
         (460, 99), (500, 98.5), (540, 99.5), (640, 99.5), (655, 100.5), (665, 104)]),
    6: ([(878, 600), (650, 773)],
        [(0, 100.5), (50, 100), (55, 97), (65, 93), (90, 90), (160, 91), (215, 93.5), (270, 95.5), (330, 96), (400, 98), (410, 99),
         (590, 100)]),
    7: ([(963, 845), (835, 940), (745, 967)],
        [(0, 99), (20, 97.5), (45, 97.5), (55, 94), (90, 92), (130, 93), (170, 95.5), (200, 97.5), (240, 97), (270, 94.5), (300, 93),
         (320, 97), (330, 98.5), (420, 99), (430, 96), (490, 96), (500, 99), (530, 99)]),
    8: ([(1017, 985), (778, 1095)],
        [(0, 99), (30, 98), (90, 98), (95, 95), (115, 95.5), (150, 93.5), (180, 92), (195, 93), (205, 98), (215, 99), (290, 99),
         (370, 98), (430, 98), (440, 97.5), (480, 98.5), (540, 99)])}


# ---------------------------------------------------------------- 10 m の格子
def warp(path, method, scale=1.0, dtype='f4', crs=None):
    fill = np.nan if dtype == 'f4' else 0
    out = np.full((NY, NX), fill, dtype)
    with rasterio.open(path) as r:
        kw = dict(src_nodata=r.nodata, dst_nodata=np.nan) if dtype == 'f4' else {}
        reproject(rasterio.band(r, 1), out, src_transform=r.transform, src_crs=r.crs or crs, dst_transform=from_origin(X0, Y1, 10, 10),
                  dst_crs=UTM, resampling=method, **kw)
    return out * scale if scale != 1.0 else out


def merge(paths, method):
    out = np.full((NY, NX), np.nan, 'f4')
    for p in sorted(paths):
        a = warp(p, method)
        k = np.isnan(out) & ~np.isnan(a)
        out[k] = a[k]
    return out


def levees(src):
    """堤防の線: 名前 → [(E, N, 天端の高さ m)]"""
    t = Transformer.from_crs('EPSG:4269', UTM, always_xy=True)
    out = {}
    with open(os.path.join(src, 'levees.json')) as f:
        for q in json.load(f)['features']:
            for p in q['geometry']['paths']:
                a = np.array([t.transform(v[0], v[1]) + (v[2] * FT,) for v in p])
                if np.hypot(*np.diff(a[:, :2], axis=0).T).sum() >= 300:
                    out.setdefault(q['attributes']['SEGMENT_NAME'], []).append(a)
    return out


def raster(lines, step=4.0):
    m = np.zeros((NY, NX), bool)
    for p in lines:
        for a, b in zip(p[:-1], p[1:]):
            q = a + (b - a) * np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / step)))[:, None]
            i, j = ((Y1 - q[:, 1]) / 10).astype(int), ((q[:, 0] - X0) / 10).astype(int)
            k = (i >= 0) & (i < NY) & (j >= 0) & (j < NX)
            m[i[k], j[k]] = True
    return m


def inside(poly):
    return Path(poly).contains_points(np.c_[E.ravel(), N.ravel()]).reshape(NY, NX)


def terrain(src, line):
    """破堤する前の地盤高と、川の水面の範囲(10 m の格子)"""
    old = merge(glob.glob(os.path.join(src, 'ned19_*_sast_area8_1997.img')), Resampling.average)
    now = merge([os.path.join(src, 'USGS_13_%s.tif' % s) for s in ('n38w090', 'n37w090')], Resampling.bilinear)
    bed = warp(os.path.join(src, 'BaseTerrainAndBathymetry.tif'), Resampling.bilinear, FT)
    land = np.where(np.isfinite(old), old, now)
    # 川: 合成地形が、陸の地形より 0.7 m 以上低く、96.5 m より低い、広い所
    ch = np.isfinite(bed) & (bed < now) & (bed < land - 0.7) & (bed < 96.5)
    ch = ndi.binary_opening(ch, iterations=2)
    lab, n = ndi.label(ch)
    ch = np.isin(lab, 1 + np.where(ndi.sum(ch, lab, range(1, n + 1)) > 3000)[0])
    ch = ndi.binary_dilation(ch, iterations=2) & np.isfinite(bed) & (bed < land)
    # 洗掘と新しい堤防の範囲は、1967 年の等高線の間を内挿した地盤で埋め戻す(川岸の肩より陸の側だけ)
    p = np.vstack([map67(v) for v in CONTOUR.values()])
    old67 = LinearNDInterpolator(p, np.concatenate([[k * FT + NGVD_TO_NAVD] * len(v) for k, v in CONTOUR.items()]))(E, N)
    shoulder = map67(CONTOUR[329])
    ins = (inside(REFILL) | inside(SCOUR)) & (E > np.interp(-N, -shoulder[:, 1], shoulder[:, 0]) - 25.0)
    old67[ins & (E > 290045) & (N > 4108100)] = np.nan
    z = np.where(ins, old67, land)
    # 堤防の線から 45 m の範囲は、まわりの地盤で埋める
    body = ndi.binary_dilation(raster([line[:, :2] for line in line['Len Small Levee'][:1]] + [POWERS, CROSS, line['1993']]), iterations=4)
    z[body & ~ch & ~ins] = np.nan
    hole = np.isnan(z) & ins
    ring = ndi.binary_dilation(hole, iterations=6) & ~ndi.binary_dilation(hole, iterations=2) & np.isfinite(z) & ~ch
    z[hole] = LinearNDInterpolator(np.c_[E[ring], N[ring]], z[ring])(E[hole], N[hole])
    return np.where(ch & ~ins, bed, fill(z)), ch


def fill(a):
    """欠けたセルを、まわりの値の重み付き平均で埋める"""
    m = np.isfinite(a)
    w = ndi.gaussian_filter(m.astype(float), 4)
    v = ndi.gaussian_filter(np.where(m, a, 0.0), 4)
    r = a.copy()
    k = ~m & (w > 1e-3)
    r[k] = (v / np.maximum(w, 1e-9))[k]
    if np.isnan(r).any():
        r = r[tuple(ndi.distance_transform_edt(~np.isfinite(r), return_distances=False, return_indices=True))]
    return r


def powers_crest(src):
    """Powers 島の堤防の天端: 1997 年の地形(2.5 m に内挿)の、線から 60 m の範囲の最大"""
    s = np.r_[0, np.hypot(*np.diff(POWERS, axis=0).T).cumsum()]
    q = np.arange(0, s[-1], 50.0)
    x = np.c_[np.interp(q, s, POWERS[:, 0]), np.interp(q, s, POWERS[:, 1])]
    e0, n1 = np.floor((x[:, 0].min() - 200) / 10) * 10, np.ceil((x[:, 1].max() + 200) / 10) * 10
    shape = (int((n1 - x[:, 1].min() + 200) / 2.5), int((x[:, 0].max() + 200 - e0) / 2.5))
    a = np.full(shape, np.nan, 'f4')
    for p in sorted(glob.glob(os.path.join(src, 'ned19_*_sast_area8_1997.img'))):
        b = np.full(shape, np.nan, 'f4')
        with rasterio.open(p) as r:
            reproject(rasterio.band(r, 1), b, src_transform=r.transform, src_crs=r.crs, src_nodata=r.nodata, dst_nodata=np.nan,
                      dst_transform=from_origin(e0, n1, 2.5, 2.5), dst_crs=UTM, resampling=Resampling.bilinear)
        k = np.isfinite(b) & (b > 0) & (b < 400) & ~np.isfinite(a)
        a[k] = b[k]
    c = []
    for u, v in x:
        i, j = int((n1 - v) / 2.5), int((u - e0) / 2.5)
        w = a[max(i - 24, 0):i + 25, max(j - 24, 0):j + 25]
        c.append(np.nanmax(w) if np.isfinite(w).mean() > 0.7 else np.nan)
    c = np.array(c)
    k = np.isfinite(c)
    return q, np.interp(q, q[k], ndi.median_filter(c[k], 3))


# ---------------------------------------------------------------- 100 m の格子
def cells(src, line, z, ch):
    """川の側と陸の側に分け、100 m のセルの平均の地盤高・粗度・堤防の天端を作る"""
    lc = warp(os.path.join(src, 'landcover1992.tif'), Resampling.nearest, dtype='u1', crs='EPSG:5070')
    ring = np.vstack([line['1993'], [(299400, 4100300), (299800, 4098500), (299000, 4095800), (297500, 4094800), (290000, 4097000),
                                     (286500, 4104000)], POWERS[::-1], [(281000, 4115500), (279000, 4124500), (285000, 4124500)]])
    river = rasterize([({'type': 'Polygon', 'coordinates': [[tuple(p) for p in ring] + [tuple(ring[0])]]}, 1)], out_shape=(NY, NX),
                      transform=from_origin(X0, Y1, 10, 10), fill=0, dtype='uint8').astype(bool)
    river |= ch & (N < 4105800)
    # 計算に入れる範囲: 高い所と、ほかの堤防(ミズーリ州側の Commerce–Birds Point 堤防、Cairo の堤防)に囲まれた、つながった範囲
    main = [p[:, :2] for k, v in line.items() if k.startswith('Comm') for p in v]
    cairo = [p[:, :2] for k, v in line.items() if k.startswith(('Cairo', 'Mound', 'Cache', 'City')) for p in v]
    block = raster(main) | raster(cairo)
    ends = [p[k] for p in main + cairo for k in (0, -1)] + [np.array(q, float) for q in ((282250, 4115200), (300400, 4109050))]
    for a in range(len(ends)):                                                # 堤防の線の切れ目(200 m 以内)と、丘の縁をつなぐ
        for b in range(a):
            d = ends[a] - ends[b]
            if np.hypot(*d) < (200 if a < len(ends) - 2 else 420):
                block |= raster([np.array([ends[b], ends[a]])])
    ok = (z < np.where((N > 4111000) & (E < 286500), 106.0, 103.3)) & ~ndi.binary_dilation(block, iterations=1)
    ok &= (E > G0) & (E < G1) & (N > H0) & (N < H1) & ~((N > 4113600) & (E > 288500)) & ~((N > 4109000) & (E > 296800))
    lab = ndi.label(ok)[0]
    act = lab == lab[int((Y1 - 4109000) / 10), int((288000 - X0) / 10)]
    i0, j0, m, k = int((Y1 - H1) / 10), int((G0 - X0) / 10), int((H1 - H0) / DX), int((G1 - G0) / DX)

    def block10(a):
        return a[i0:i0 + 10 * m, j0:j0 + 10 * k].reshape(m, 10, k, 10)
    nr, nl = block10(act & river).sum((1, 3)), block10(act & ~river).sum((1, 3))
    rw, x = nr >= nl, nr + nl >= 50
    side = np.where(rw[:, None, :, None], block10(act & river), block10(act & ~river))
    count = np.maximum(side.sum((1, 3)), 1)
    man = np.vectorize(lambda v: MANNING.get(int(v), .045))(np.arange(256))[lc]

    def mean(a):
        return (block10(a) * side).sum((1, 3)) / count
    lab = ndi.label(x)[0]
    x = lab == lab[int((H1 - 4109000) / DX), int((288000 - G0) / DX)]
    e, n = np.meshgrid(G0 + DX * (np.arange(k) + 0.5), H1 - DX * (np.arange(m) + 0.5))
    g = {'x': x, 'rw': rw & x, 'E': e, 'N': n, 'z': np.where(x, mean(np.where(act, z, 0.0).astype(float)), 0.0),
         'rn': mean(man), 'ch': np.where(x, mean(ch.astype(float)), 0.0)}
    # 天端: 堤防の線から 2.5 セル以内の川の側のセルに、最も近い線の点の高さ。破堤口から 700 m 以内は 104.2 m(復旧後の堤防の
    # 高さではなく、報告書の、破堤の時の川の水位と天端の差から決めた値)
    crest = np.full((m, k), -999.0)
    db = line['Len Small Levee'][0]
    p1 = dense(line['1993'])
    z1 = db[cKDTree(db[:, :2]).query(p1)[1], 2]
    z1 = np.where(np.hypot(p1[:, 0] - 288800, p1[:, 1] - 4108900) < 700, 104.2, z1)
    p2 = dense(POWERS)
    z2 = np.interp(np.r_[0, np.hypot(*np.diff(p2, axis=0).T).cumsum()], *powers_crest(src))
    for p, v in ((p1, z1), (p2, z2)):
        d, i = cKDTree(p).query(np.c_[e.ravel(), n.ravel()])
        w = (d.reshape(m, k) < 2.5 * DX) & rw & (crest < -900)
        crest[w] = v[i.reshape(m, k)[w]]
    g['crest'] = np.where(x, crest, -999.0)
    return g


def dense(p, step=10.0):
    s = np.r_[0, np.hypot(*np.diff(p[:, :2], axis=0).T).cumsum()]
    t = np.arange(0, s[-1], step)
    return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]


def river_miles(g):
    """川に沿う距離: 5 つの水位計の距離を、川のセルの上で調和関数(まわりの平均)で補間する。陸のセルは最も近い川のセルの値"""
    m = g['x'] & (g['ch'] > 0.3)
    lab = ndi.label(m)[0]
    m = lab == np.bincount(lab[lab > 0]).argmax()
    idx = -np.ones(m.shape, int)
    idx[m] = np.arange(m.sum())
    a, r, fix = lil_matrix((m.sum(), m.sum())), np.zeros(m.sum()), {}
    for e, n, mile, _ in (GAUGE[k] for k in ('the', 'com', 'pri', 'tho', 'bir')):
        fix[np.unravel_index(np.where(m, np.hypot(g['E'] - e, g['N'] - n), 1e9).argmin(), m.shape)] = mile
    for j, i in zip(*np.where(m)):
        q = idx[j, i]
        if (j, i) in fix:
            a[q, q], r[q] = 1, fix[j, i]
            continue
        for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            if 0 <= j + dj < m.shape[0] and 0 <= i + di < m.shape[1] and m[j + dj, i + di]:
                a[q, q] += 1
                a[q, idx[j + dj, i + di]] -= 1
        if a[q, q] == 0:
            a[q, q], r[q] = 1, 95.0
    w = np.full(m.shape, np.nan)
    w[m] = spsolve(a.tocsr(), r)
    return w[tuple(ndi.distance_transform_edt(~m, return_distances=False, return_indices=True))]


def codes(g):
    """セルの種類(冒頭の説明)。川は Commerce から Price Landing まで、下流の川は堤内地から 2 セルの範囲だけを残す"""
    x, rw, e, n, ch = g['x'], g['rw'], g['E'], g['N'], g['ch']
    up = rw & (n < 4116300) & (n > 4099000) & (e < 290400)
    west = x & ~rw & (e < 287700) & (n > 4105700)
    low = x & ~rw & ((ch < .5) | ((e < 293000) & (n > 4103000))) & ~west & (e > 287700) & (n > 4098000) & ~((n < 4100200) & (e < 290400))
    lab = ndi.label(low)[0]
    land = lab == lab[int((H1 - 4107500) / DX), int((291500 - G0) / DX)]
    hold = ndi.binary_dilation(land, iterations=2) & x & (ch >= .5) & ~up & (n < 4108500) & (e > 294000)
    code = np.select([hold, up & (ch >= .5), up, west, land], [5, 1, 2, 3, 4], 0)
    code = code[int((H1 - V1) / DX):int((H1 - V0) / DX), int((W0 - G0) / DX):int((W1 - G0) / DX)]
    lab = ndi.label(code > 0)[0]
    return np.where(lab == np.bincount(lab[lab > 0]).argmax(), code, 0)


# ---------------------------------------------------------------- 1994 年の測量
def profile(k, n):
    """断面 k に沿う n 点の (E, N, 標高)"""
    p, a = fig8(SECTION[k][0]), np.array(SECTION[k][1], float)
    s = np.r_[0, np.hypot(*np.diff(p, axis=0).T).cumsum()]
    u = np.linspace(0, 1, n)
    return np.c_[np.interp(u * s[-1], s, p[:, 0]), np.interp(u * s[-1], s, p[:, 1]), np.interp(u * a[-1, 0], a[:, 0], a[:, 1])]


def scour_cells(g, code, ground):
    """隣り合う断面の間を、断面に沿う相対位置をそろえて直線で内挿し、セルごとに平均する。破堤前の地盤より低い所だけ"""
    p = {k: profile(k, 300) for k in SECTION}
    first, last = p[1].copy(), p[8].copy()
    first[:, :2] -= (90.0, 50.0)                                              # 断面 1 の形のまま、川岸まで延ばす
    last[:, :2] += 0.55 * (p[8][:, :2] - p[7][:, :2])                         # 断面 8 の先で、99 m の地盤へすりつける
    last[:, 2] = 99.0
    seq = [first] + [p[k] for k in range(1, 9)] + [last]
    q = np.vstack([a + (b - a) * f for a, b in zip(seq[:-1], seq[1:]) for f in np.linspace(0, 1, 80)])
    i, j = ((q[:, 0] - W0) / DX).astype(int), ((V1 - q[:, 1]) / DX).astype(int)
    c, s = np.zeros(code.shape), np.zeros(code.shape)
    np.add.at(c, (j, i), 1)
    np.add.at(s, (j, i), q[:, 2])
    return np.where((c > 0) & (code > 0), np.minimum(ground, s / np.maximum(c, 1)), ground)


# ---------------------------------------------------------------- 書き出し
def simplify(p, tol):
    """線の点を、ずれが tol より小さい範囲で間引く(Douglas–Peucker)"""
    keep = np.zeros(len(p), bool)
    keep[[0, -1]] = True
    todo = [(0, len(p) - 1)]
    while todo:
        a, b = todo.pop()
        if b <= a + 1:
            continue
        d, q = p[b] - p[a], p[a + 1:b] - p[a]
        n = np.hypot(*d)
        r = np.abs(d[0] * q[:, 1] - d[1] * q[:, 0]) / n if n > 0 else np.hypot(*q.T)
        k = int(r.argmax())
        if r[k] > tol:
            keep[a + 1 + k] = True
            todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return p[keep]


def write(name, lines):
    with open(os.path.join(OUT, name), 'w') as f:
        f.write('\n'.join(lines) + '\n')
    print('written: %s' % name)


def matrix(name, a, fmt):
    write(name, [' '.join('0' if v == 0 else fmt % v for v in r) for r in a])


def river_series(src):
    with open(os.path.join(src, 'the_q.json')) as f:
        v = json.load(f)['value']['timeSeries'][0]['values'][0]['value']
    q = {r['dateTime'][:10]: float(r['value']) * FT ** 3 for r in v}
    st = {}
    for k in ('com', 'pri', 'tho', 'bir'):
        with open(os.path.join(src, 'day_%s.json' % k)) as f:
            for t, h, *_ in json.load(f)['values']:
                if h is not None:                                             # 時刻は協定世界時のミリ秒。現地の夏時間は 5 時間遅れ
                    st[k, (datetime(1970, 1, 1) + timedelta(seconds=t / 1000 - 5 * 3600)).strftime('%Y-%m-%d')] = (h + GAUGE[k][3]) * FT
    out = ['# Mississippi River in 1993. discharge: USGS 07022000 at Thebes, daily mean (m3/s). levels: US Army Corps of Engineers, '
           'St. Louis District, 08:00 local time, m NAVD88', 'date,thebes_discharge_m3s,commerce_m,price_landing_m,thompson_landing_m,birds_point_m']
    for d in range(10, 65):
        s = (T93 + timedelta(days=d)).strftime('%Y-%m-%d')
        out.append('%s,%.0f,' % (s, q[s]) + ','.join('%.2f' % st[k, s] for k in ('com', 'pri', 'tho', 'bir')))
    write('river1993.csv', out)


def main(src):
    os.makedirs(OUT, exist_ok=True)
    line = levees(src)
    a = line['Len Small Levee'][0]                                            # 今の堤防の線の、破堤した所を 1993 年の線に替える
    i0 = np.argmin(np.hypot(a[:, 0] - 288450, a[:, 1] - 4109195))
    i1 = i0 + np.argmin(np.hypot(a[i0:, 0] - CONN[-1, 0], a[i0:, 1] - CONN[-1, 1]))
    line['1993'] = np.vstack([a[:i0, :2], BREAK, CONN[1:], a[i1:, :2]])
    z, ch = terrain(src, line)
    g = cells(src, line, z, ch)
    mile = river_miles(g)
    code = codes(g)
    cut = np.s_[int((H1 - V1) / DX):int((H1 - V0) / DX), int((W0 - G0) / DX):int((W1 - G0) / DX)]
    on = code > 0
    ground = np.where(on, g['z'][cut], 0.0)
    matrix('code.txt', code, '%d')
    matrix('ground.txt', ground, '%.2f')
    matrix('roughness.txt', np.where(on, np.round(g['rn'][cut] * 1000), 0), '%d')
    matrix('crest.txt', np.where(on & (g['crest'][cut] > -900), g['crest'][cut], 0.0), '%.2f')
    matrix('rivermile.txt', np.where(on, mile[cut], 0.0), '%.1f')
    after = scour_cells(g, code, ground)
    j, i = np.where(np.abs(after - ground) > 1e-6)
    write('scour1994.csv', ['i,j,ground_m'] + ['%d,%d,%.2f' % (b + 1, c + 1, after[c, b]) for c, b in zip(j, i)])
    print('cells %d, scoured cells %d, scoured volume %.2f million m3' % (on.sum(), len(j), (ground - after).sum() * DX ** 2 / 1e6))
    write('sections1994.csv',
          ['# ground after the flood along 8 sections across the scour, surveyed in February 1994, read from Jacobson & Oberg (1997) '
           'Fig. 16 by this example (UTM zone 16N; levels m NAVD88; reading error about 0.5 m; positions from Fig. 8B, about 25 m)',
           'section,easting_m,northing_m,ground_m'] + ['%d,%.0f,%.0f,%.1f' % (k, *v) for k in SECTION for v in profile(k, 40)])
    write('levees.csv',
          ['# levee lines in 1993 (UTM zone 16N, NAD83, m). main: Len Small levee, National Levee Database with the 1993 alignment near '
           'the break from Jacobson & Oberg (1997) Fig. 8B; powers: levee of Powers Island, digitized from the 1997 terrain; break: the '
           'broken part', 'line,easting_m,northing_m']
          + ['%s,%.0f,%.0f' % (k, *v) for k, p in (('main', simplify(line['1993'], 15.0)), ('powers', simplify(POWERS, 5.0)), ('break', BREAK))
             for v in p])
    river_series(src)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: python3 -I extract_data.py <directory of the source files>')
    main(sys.argv[1])
