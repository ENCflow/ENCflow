#!/usr/bin/env python3
"""計算と実験の比較の値(plot_results.py と README の表が使う)。使い方: python3 compare.py [ケース ...](表を英語で表示)

波高計: 計算の終わりではなく、沖の水位の記録がある 22.5 s までを比べる。計測の値は、零点を引かず配布された値のまま使う
遡上高: 期間中に WET 以上の水深になった陸のセルの、標高 + 最大の水深 の最大値(水面の高さ)。同じセルの標高だけの値も出す
"""
import os
import sys

import numpy as np

import make_init as mi

HERE = os.path.dirname(os.path.abspath(__file__))
T_END = 22.5
WET = 0.0005                                               # 遡上とみなす水深 (m)
# 遡上高の実測 (cm)。Matsuyama・Tanaka 2001 の 6 回の試行。NTHMP 2012 の表 7-3 から
TRIALS = ("209_105", "209_106", "209_107", "210_101", "210_102", "210_103")
RUNUP = {"max": (8.75, 9.00, 8.00, 9.00, 10.00, 9.00),
         "2.2062": (5.25, 5.75, 5.50, 6.50, 6.75, 6.50),
         "2.32": (5.25, 5.50, 5.50, 5.75, 5.75, 5.75)}


def gauges():
    return np.genfromtxt(os.path.join(mi.DATA, "gages.csv"), delimiter=",", skip_header=1)


def done(case):
    return os.path.exists(os.path.join(HERE, "result_" + case, "H9999.bil"))


class Result:
    def __init__(self, case):
        self.case = case
        self.m, self.ext, _ = mi.CASES[case]
        self.dir = os.path.join(HERE, "result_" + case)
        self.z = np.loadtxt(os.path.join(HERE, mi.folder(self.m, self.ext), "z.txt"))
        self.x, self.y = mi.centers(self.m, self.ext, self.z.shape)

    def bil(self, name):
        return np.fromfile(os.path.join(self.dir, name + ".bil"), "<f4").reshape(self.z.shape)

    def probe(self, k):
        """時刻 (s) と水位 (cm)"""
        v = []
        with open(os.path.join(self.dir, "probes", "probe%04d.csv" % k)) as f:
            for ln in f:
                try:
                    v.append([float(q) for q in ln.rstrip().rstrip(",").split(",")[:4]])
                except ValueError:
                    pass
        a = np.array(v)
        shift = 0.0 if mi.nested(self.ext) else self.ext * mi.D0 / np.sqrt(9.8 * mi.H0)   # long: 延ばした区間を長波が通る時間
        return a[:, 1] * 60.0 - shift, (a[:, 2] + a[:, 3]) * 100.0   # 時刻は分の列から(時の列は 0.036 s 刻みに丸められている)

    def levels(self):
        """陸のセルに届いた水面の高さ (m)。届かなければ nan"""
        h = self.bil("H9999")
        return np.where((self.z > 0) & (h >= WET), self.z + h, np.nan)

    def runup(self):
        """{場所: (水面の高さ, 標高だけ) (cm)} と、最大の位置"""
        lev = self.levels()
        gnd = np.where(np.isnan(lev), np.nan, self.z)
        j, i = np.unravel_index(np.nanargmax(lev), lev.shape)
        out = {"max": (100 * lev[j, i], 100 * np.nanmax(gnd))}
        for k in ("2.2062", "2.32"):
            q = np.argmin(abs(self.y - float(k)))
            out[k] = (100 * np.nanmax(lev[q]), 100 * np.nanmax(gnd[q]))
        return out, (self.x[i], self.y[j])


def runup(case):
    """遡上高。入れ子のケースは子格子で読む"""
    return Result(mi.CHILD.get(case, case)).runup()


def peak(t, e):
    q = t <= T_END
    k = np.argmax(np.where(q, e, -99))
    return e[k], t[k]


def table(cases):
    g = gauges()
    q = g[:, 0] <= T_END
    obs = [peak(g[:, 0], g[:, k]) for k in (1, 2, 3)]
    print("%-9s" % "case" + "".join("  gauge %d: peak cm   at s  ratio  rms" % n for n, _, _ in mi.GAUGES) + "   run-up cm: max(ground)  y=2.2062       y=2.32")
    print("%-9s" % "measured" + "".join("         %6.2f  %6.2f              " % o for o in obs)
          + "          " + "  ".join("%5.2f        " % np.mean(RUNUP[k]) for k in RUNUP))
    for c in cases:
        r = Result(c)
        s = "%-9s" % c
        for k in (1, 2, 3):
            t, e = r.probe(k)
            p = peak(t, e)
            rms = np.sqrt(np.mean((np.interp(g[q, 0], t, e) - g[q, k]) ** 2))
            s += "         %6.2f  %6.2f  %5.2f %5.2f " % (p[0], p[1], p[0] / obs[k - 1][0], rms)
        u, at = runup(c)
        print(s + "          " + "  ".join("%5.2f (%5.2f)" % u[k] for k in RUNUP) + "  at x = %.3f y = %.3f" % at)


if __name__ == "__main__":
    a = sys.argv[1:] or [c for c in mi.CASES if done(c)]
    if any(c not in mi.CASES for c in a):
        sys.exit("usage: python3 compare.py [case ...]\nprints the comparison with the measurements for the finished cases")
    table(a)
