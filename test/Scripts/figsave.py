#!/usr/bin/env python3
"""図の保存(検証ケース・例題・ユーザーガイドの図化スクリプトから使う。matplotlib・numpy・Pillow のみ)。

    import figsave
    figsave.save(fig, 'figs/profile.svg', dpi=120, bbox_inches='tight')   # 線・点・文字だけの図
    figsave.save(fig, 'figs/depth.webp', dpi=120, bbox_inches='tight')    # 地図・場など面を塗る図

名前の拡張子で形式を選ぶ(developer.md §34.10)。迷ったら .svg で保存し、止められたら .webp にする。
- .svg: 線・点・文字だけの図(模式図・計算結果のグラフ)。文字は文字のまま書き(svg.fonttype none)、
  見る側に同じ字体が無いときのために総称の sans-serif を足す。同じ図なら同じ中身にする(svg.hashsalt を
  固定し、日付を入れない)。幅と高さを、同じ dpi の PNG と同じ画素数にする(GitHub などで PNG と同じ
  大きさに表示される。拡大しても粗くならない)。画像が埋め込まれる図(imshow など)と、git に入る大きさ
  (圧縮後)が可逆 WebP より大きくなる図(pcolormesh・contourf・点や線が極端に多い図)は、書かずに止める。
- .webp: 面を塗る図と、点や線が極端に多い図。可逆(画素は PNG と同じ)。matplotlib の版によらず書ける
  ように、PNG に描いてから Pillow で変換する。
- .png: 旧来の図のため(新しい図には使わない)。
どの形式も、既存のファイルと中身(SVG は文字列、WebP・PNG は画素)が同じなら書き換えない(図化の環境の
版が変わってバイト列だけが変わり、履歴が重くなるのを防ぐ)。図は閉じない(閉じるのは呼んだ側)。
"""
import io
import os
import re
import zlib

import numpy as np
import matplotlib
from PIL import Image

SALT = 'encflow'          # svg.hashsalt(同じ図なら SVG の中の識別子も同じにする)
FORMATS = ('.svg', '.webp', '.png')


class FigureFormatError(ValueError):
    """選んだ形式がその図に合わない(.svg にできない図など)。"""


def _dpi(fig, dpi):
    if dpi not in (None, 'figure'):
        return float(dpi)
    value = matplotlib.rcParams['savefig.dpi']
    return float(fig.dpi if value == 'figure' else value)


def _png(fig, dpi, kw):
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=dpi, **kw)
    return buf.getvalue()


def _webp(png):
    out = io.BytesIO()
    Image.open(io.BytesIO(png)).save(out, format='WEBP', lossless=True, exact=True)
    return out.getvalue()


def _pixels(source):
    return np.asarray(Image.open(source).convert('RGBA'))


def _same_pixels(path, png):
    if not os.path.isfile(path):
        return False
    try:
        old, new = _pixels(path), _pixels(io.BytesIO(png))
    except (OSError, ValueError):
        return False
    return old.shape == new.shape and bool((old == new).all())


def _sans(match):
    families = match.group(1)
    return match.group(0) if 'sans-serif' in families else f'font-family: {families}, sans-serif'


def svg_text(fig, dpi=None, **kw):
    """図を SVG の文字列にする(保存の規約を当てた形。書かない)。"""
    dpi = _dpi(fig, dpi)
    buf = io.BytesIO()
    with matplotlib.rc_context({'svg.fonttype': 'none', 'svg.hashsalt': SALT}):
        fig.savefig(buf, format='svg', dpi=dpi, metadata={'Date': None}, **kw)
    text = re.sub(r"font-family: ([^;\"]+)", _sans, buf.getvalue().decode('utf-8'))
    return set_pixel_size(text, dpi)


def set_pixel_size(text, dpi):
    """<svg> の幅と高さ(pt)を、同じ dpi の PNG と同じ画素数(px)に直す(viewBox は変えない)。"""
    def px(match):
        return f'{match.group(1)}="{float(match.group(2)) * dpi / 72.0:.0f}px"'
    head = re.search(r'<svg\b[^>]*>', text)
    if not head:
        raise FigureFormatError('no <svg> element')
    fixed = re.sub(r'\b(width|height)="([0-9.]+)pt"', px, head.group(0))
    return text[:head.start()] + fixed + text[head.end():]


def save(fig, path, dpi=None, **kw):
    """図を path に書き、path を返す。形式は拡張子(.svg・.webp・.png)で選ぶ。"""
    ext = os.path.splitext(path)[1].lower()
    if ext not in FORMATS:
        raise FigureFormatError(f'{path}: use .svg (lines, markers and text) or .webp (maps and fields)')
    if 'format' in kw:
        raise FigureFormatError(f'{path}: the format is chosen by the extension; do not pass format=')
    dpi = _dpi(fig, dpi)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if ext == '.svg':
        text = svg_text(fig, dpi, **kw)
        if '<image' in text:
            raise FigureFormatError(f'{path}: the figure contains raster images (imshow and the like); '
                                    'save it as .webp')
        packed, webp = len(zlib.compress(text.encode('utf-8'), 6)), len(_webp(_png(fig, dpi, kw)))
        if packed > webp:
            raise FigureFormatError(f'{path}: the SVG is {packed / 1e3:.0f} kB in git, larger than the '
                                    f'lossless WebP ({webp / 1e3:.0f} kB); save it as .webp')
        if os.path.isfile(path) and open(path, encoding='utf-8').read() == text:
            return path
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        return path
    png = _png(fig, dpi, kw)
    if _same_pixels(path, png):
        return path
    with open(path, 'wb') as f:
        f.write(_webp(png) if ext == '.webp' else png)
    return path
