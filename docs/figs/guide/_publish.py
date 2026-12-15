"""ユーザーガイドの図を公開する形に仕上げる(make_guide_figs.py・make_nest_figs.py が最後に呼ぶ。developer.md §34.11)。

guide/ の各スクリプトは docs/figs/ に <名前>.png と <名前>.svg(SVG を書かない図は .png だけ)を書く。ページが載せるのは
SVG で、PNG は大きさの基準に使ってから消す。
  - SVG のある図: SVG の幅と高さを PNG の画素数(px)にして(PNG と同じ大きさに表示される)、PNG を消す
  - SVG の無い図: PNG を可逆 WebP(画素は同じ)にして、PNG を消す
  - KEEP の図は PNG を残す: スクリプトが読む入力(*_preserved)、GitHub のプレビュー用(social_preview。PNG で
    登録する)、ページが PNG を載せている図(parallel_bands。handoff 00bo)
中身が同じなら書き換えない(test/Scripts/figsave.py)。
"""
import os
import re
import sys

FIGS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # docs/figs
sys.path.insert(0, os.path.join(FIGS, os.pardir, os.pardir, 'test', 'Scripts'))
import figsave  # noqa: E402

KEEP = re.compile(r'_preserved(_en)?$|^parallel_bands(_en)?$|^social_preview$')


def publish(figs=FIGS):
    """figs の PNG を仕上げ、公開する SVG・WebP のパスの一覧を返す。"""
    out = []
    for name in sorted(os.listdir(figs)):
        stem, ext = os.path.splitext(name)
        if ext != '.png' or KEEP.search(stem):
            continue
        png_path = os.path.join(figs, name)
        with open(png_path, 'rb') as f:
            png = f.read()
        svg_path = os.path.join(figs, stem + '.svg')
        if os.path.isfile(svg_path):
            with open(svg_path, encoding='utf-8', newline='') as f:
                text = f.read()
            out.append(figsave.write_text(svg_path, figsave.set_size(text, *figsave.png_size(png))))
        else:
            out.append(figsave.write_webp(os.path.join(figs, stem + '.webp'), png))
        os.remove(png_path)
    return out
