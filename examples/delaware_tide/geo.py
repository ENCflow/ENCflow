"""delaware_tide: UTM 18N(NAD83。EPSG:26918)と緯度・経度の変換

横メルカトル図法の Krüger の級数(n の 3 次まで。この範囲で誤差は 1 mm 以下)。例題のほかのスクリプトから使う。
"""
import numpy as np

A, F, K0, LON0 = 6378137.0, 1.0 / 298.257222101, 0.9996, -75.0
N = F / (2.0 - F)
R = A / (1.0 + N) * (1.0 + N**2 / 4.0 + N**4 / 64.0)
AL = (N / 2 - 2 * N**2 / 3 + 5 * N**3 / 16, 13 * N**2 / 48 - 3 * N**3 / 5, 61 * N**3 / 240)
BE = (N / 2 - 2 * N**2 / 3 + 37 * N**3 / 96, N**2 / 48 + N**3 / 15, 17 * N**3 / 480)
DE = (2 * N - 2 * N**2 / 3 - 2 * N**3, 7 * N**2 / 3 - 8 * N**3 / 5, 56 * N**3 / 15)


def latlon_to_utm(lat, lon):
    """緯度・経度(度)→ 東西 x・南北 y (m)"""
    p, dl, c = np.radians(lat), np.radians(lon - LON0), 2.0 * np.sqrt(N) / (1.0 + N)
    t = np.sinh(np.arctanh(np.sin(p)) - c * np.arctanh(c * np.sin(p)))
    xi, et = np.arctan2(t, np.cos(dl)), np.arcsinh(np.sin(dl) / np.sqrt(t * t + np.cos(dl)**2))
    x = et + sum(a * np.cos(2 * j * xi) * np.sinh(2 * j * et) for j, a in enumerate(AL, 1))
    y = xi + sum(a * np.sin(2 * j * xi) * np.cosh(2 * j * et) for j, a in enumerate(AL, 1))
    return 500000.0 + K0 * R * x, K0 * R * y


def utm_to_latlon(x, y):
    """東西 x・南北 y (m)→ 緯度・経度(度)"""
    xi, et = y / (K0 * R), (x - 500000.0) / (K0 * R)
    a = xi - sum(b * np.sin(2 * j * xi) * np.cosh(2 * j * et) for j, b in enumerate(BE, 1))
    e = et - sum(b * np.cos(2 * j * xi) * np.sinh(2 * j * et) for j, b in enumerate(BE, 1))
    ch = np.arcsin(np.sin(a) / np.cosh(e))
    return (np.degrees(ch + sum(d * np.sin(2 * j * ch) for j, d in enumerate(DE, 1))),
            LON0 + np.degrees(np.arctan2(np.sinh(e), np.cos(a))))
