#!/usr/bin/env python3
"""ユーザーガイド各章の説明図を docs/figs/ に描く(日英)。

  使い方: python3 make_guide_figs.py [章名 ...]   (docs/figs/ で実行。引数なしで全章)
  各章の図は guide/fig_<章名>.py の draw(lang) が描く(データ不要の模式図。matplotlib)。描いた PNG・SVG は
  最後に guide/_publish.py が仕上げる(ページが載せる SVG の大きさを PNG の画素数にして PNG を消す。SVG の
  無い図は可逆 WebP にする。developer.md §34.11)。
  ネスティングの図は make_nest_figs.py。計算本体の外(方針 10)。
"""
import glob, importlib, os, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "guide"))
from _publish import publish  # noqa: E402
names = sys.argv[1:] or sorted(os.path.basename(f)[4:-3] for f in glob.glob(os.path.join(here, "guide", "fig_*.py")))
for n in names:
    mod = importlib.import_module("fig_" + n)
    for lang in ("ja", "en"):
        print("wrote", os.path.relpath(mod.draw(lang), here))
for path in publish():
    print("published", os.path.relpath(path, here))
