#!/usr/bin/env python3
"""ea_2d_benchmark の入口のページの図と表の値。計算の終わったテストだけを扱う(各テストの図は test*/plot_results.py)

  python3 plot_overview.py [en|tables]     図(引数なしは figs/ へ日本語、en は en/figs/ へ英語)か、数表(標準出力)

  summary.svg    系列ごとの、計算が参加モデルの幅の中にある時間の割合
"""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ea2d  # noqa: E402
import eafig as ef  # noqa: E402
from eafig import L, plt  # noqa: E402

# テスト: (ディレクトリ, 設定のケース)
TESTS = {"1": ("test1", ""), "2": ("test2", ""), "3": ("test3", ""), "4": ("test4", ""), "5": ("test5", ""), "6A": ("test6", ""), "6B": ("test6", "6b"),
         "7": ("test7", ""), "8A": ("test8a", ""), "8B": ("test8b", "")}
NAME = {"1": L("敷居の奥の窪地", "depression behind a sill"), "2": L("16 個の窪地", "sixteen depressions"), "3": L("盛り上がりを越える水", "water passing a hump"), "4": L("平らな氾濫原", "flat floodplain"),
        "5": L("谷を下る洪水", "flood in a valley"), "6A": L("建物とダム破壊(模型)", "building, dam break (laboratory)"), "6B": L("建物とダム破壊(実物大)", "building, dam break (full size)"), "7": L("川と氾濫原", "river and floodplains"),
        "8A": L("市街地の豪雨", "cloudburst over a town"), "8B": L("下水からの溢水", "surcharged sewer")}


def load(test):
    """{点: 系列}。Test 7・8B は、断面平均の流速や、マンホールからあふれる流量を足したもの(各テストの plot_results.py の load)"""
    d, case = TESTS[test]
    c = ea2d.Case(os.path.join(HERE, d), case)
    if not c.done:
        return None
    if test not in ("7", "8B"):
        return c.points
    s = importlib.util.spec_from_file_location("plot_" + d, os.path.join(HERE, d, "plot_results.py"))
    keep, names = list(sys.path), ("make_inputs", "refs")
    sys.path.insert(0, os.path.join(HERE, d))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    sys.path[:] = keep
    for n in names:                                           # 同じ名前の部品が、ほかのテストのものと混ざらないようにする
        sys.modules.pop(n, None)
    return m.P


def shares():
    """[(系列, 幅の中の割合 (%), はずれ)]。計算でもモデルでも水の届かない点(Test 2 の点 9)は除く"""
    out = []
    for t in TESTS:
        p = load(t)
        if p:
            out += [(k,) + ea2d.verdict(k, p[k[1]]) for k in ea2d.keys_of(t)]
    return [v for v in out if np.isfinite(v[1])]


def figures():
    rows, tests = shares(), list(TESTS)
    lack = [t for t in tests if not any(k[0] == t for k, *_ in rows)]
    if lack:                                                  # 一部のテストだけの図で、もとの図を上書きしない
        print("summary.svg: not redrawn (not computed yet: Test %s)" % ", ".join(lack))
        return
    fig, ax = plt.subplots(figsize=(8.6, 0.4 * len(tests) + 0.9))
    mark = {"level": ("o", ef.C_CALC), "speed": ("D", ef.C_DX), "discharge": ("s", ef.C_SCH)}
    for y, t in enumerate(tests):
        for q, dy in (("level", -0.17), ("speed", 0.17), ("discharge", 0.17)):
            v = np.array([p for k, p, _ in rows if k[0] == t and k[2] == q])
            ax.plot(v, np.full(len(v), y + dy), mark[q][0], color=mark[q][1], ms=5.5, mec="white", mew=0.7, alpha=0.9, zorder=3)
            n = int((v >= 99.95).sum())
            if n > 1:                                         # 100 % に重なる点の数
                ax.text(101.6, y + dy, "×%d" % n, va="center", fontsize=7, color=ef.C_NOTE)
    ax.set_yticks(range(len(tests)), ["Test %s  %s" % (t, NAME[t]) for t in tests], color=ef.C_REF, fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlim(-2, 105.5)
    ef.tidy(ax, x=L("計算が、浅水流方程式を解くモデルの幅の中にある時間の割合 (%)", "share of the time with ENCflow inside the range of the full shallow-water models (%)"))
    for q in mark:
        ax.plot([], [], mark[q][0], color=mark[q][1], ms=5.5, label=ef.WHAT[q].split(" (")[0])
    ax.legend(loc="lower right", bbox_to_anchor=(1.0, 0.99), ncol=3, frameon=False, fontsize=8, borderaxespad=0.2)
    ef.savefig(fig, "summary.svg")


def tables():
    rows = shares()
    print("share of the time inside the range of the full shallow-water models (%), number of series")
    for t in TESTS:
        for q in ea2d.QUANTITY:
            v = [p for k, p, _ in rows if k[0] == t and k[2] == q]
            if v:
                print("  Test %-3s %-9s %2d series: lowest %5.1f, mean %5.1f, highest %5.1f; at least 99 %%: %d" % (t, q, len(v), min(v), np.mean(v), max(v), sum(p >= 99 for p in v)))
    v = np.array([p for _, p, _ in rows])
    print("  all %d series: %d at least 99 %%, %d at least 90 %%, %d below 50 %%" % (len(v), (v >= 99).sum(), (v >= 90).sum(), (v < 50).sum()))
    for q in ea2d.QUANTITY:
        v = np.array([p for k, p, _ in rows if k[2] == q])
        print("  %-9s %d series: %d at least 99 %%, %d at least 90 %%, %d below 50 %%, median %.1f" % (q, len(v), (v >= 99).sum(), (v >= 90).sum(), (v < 50).sum(), np.median(v)))


if __name__ == "__main__":
    ef.run(HERE, figures, tables)
