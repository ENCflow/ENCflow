#!/usr/bin/env python3
"""図の保存(検証ケース・例題・ユーザーガイドの図化スクリプトから使う。matplotlib・numpy・Pillow のみ)。

    import figsave
    figsave.save(fig, 'figs/profile.svg', dpi=120, bbox_inches='tight')   # 線・点・文字だけの図
    figsave.save(fig, 'figs/depth.webp', dpi=120, bbox_inches='tight')    # 地図・場など面を塗る図

名前の拡張子で形式を選ぶ(developer.md §34.10)。迷ったら .svg で保存し、止められたら .webp にする。
- .svg: 線・点・文字だけの図(模式図・計算結果のグラフ)。文字は文字のまま書き(svg.fonttype none)、
  見る側に同じ字体が無いときのために総称の sans-serif を足す。同じ図なら同じ中身にする(svg.hashsalt を
  固定し、日付と matplotlib の版を入れない)。幅と高さを、同じ dpi で描いた PNG の画素数(px)にする(GitHub などで PNG と
  同じ大きさに表示される。拡大しても粗くならない)。画像が埋め込まれる図(imshow など)と、git に入る大きさ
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
import struct
import zlib

import numpy as np
import matplotlib
from PIL import Image

SALT = 'encflow'          # svg.hashsalt(同じ図なら SVG の中の識別子も同じにする)
FORMATS = ('.svg', '.webp', '.png')
SVG_ROOT = re.compile(r'<svg\b[^>]*>')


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


def png_size(png):
    """PNG のバイト列の幅と高さ(画素数)。"""
    if png[:8] != b'\x89PNG\r\n\x1a\n' or png[12:16] != b'IHDR':
        raise FigureFormatError('not a PNG')
    return struct.unpack('>II', png[16:24])


def set_size(text, width, height):
    """SVG の文字列の <svg> の幅と高さを width・height(px)にする(viewBox は変えない)。"""
    head = SVG_ROOT.search(text)
    if not head:
        raise FigureFormatError('no <svg> element')
    fixed = head.group(0)
    for key, value in (('width', width), ('height', height)):
        fixed, count = re.subn(rf'(?<![\w-]){key}="[^"]*"', f'{key}="{int(value)}px"', fixed, count=1)
        if count != 1:
            raise FigureFormatError(f'<svg> has no {key}')
    return text[:head.start()] + fixed + text[head.end():]


def svg_text(fig, dpi=None, **kw):
    """図を SVG の文字列にする(文字は文字のまま、識別子を固定、日付と版なし。幅と高さは pt のまま)。"""
    buf = io.BytesIO()
    with matplotlib.rc_context({'svg.fonttype': 'none', 'svg.hashsalt': SALT}):
        fig.savefig(buf, format='svg', dpi=_dpi(fig, dpi), metadata={'Date': None, 'Creator': None}, **kw)
    return re.sub(r"font-family: ([^;\"]+)", _sans, buf.getvalue().decode('utf-8'))


def write_text(path, text):
    """文字列を path に書く(同じ中身なら書かない)。"""
    if os.path.isfile(path):
        with open(path, encoding='utf-8', newline='') as f:
            if f.read() == text:
                return path
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    return path


def write_webp(path, png):
    """PNG のバイト列を可逆 WebP で path に書く(画素が同じなら書かない)。"""
    if not _same_pixels(path, png):
        with open(path, 'wb') as f:
            f.write(_webp(png))
    return path


def save(fig, path, dpi=None, **kw):
    """図を path に書き、path を返す。形式は拡張子(.svg・.webp・.png)で選ぶ。"""
    ext = os.path.splitext(path)[1].lower()
    if ext not in FORMATS:
        raise FigureFormatError(f'{path}: use .svg (lines, markers and text) or .webp (maps and fields)')
    if 'format' in kw:
        raise FigureFormatError(f'{path}: the format is chosen by the extension; do not pass format=')
    dpi = _dpi(fig, dpi)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    png = _png(fig, dpi, kw)
    if ext == '.svg':
        text = set_size(svg_text(fig, dpi, **kw), *png_size(png))
        if '<image' in text:
            raise FigureFormatError(f'{path}: the figure contains raster images (imshow and the like); '
                                    'save it as .webp')
        packed, webp = len(zlib.compress(text.encode('utf-8'), 6)), len(_webp(png))
        if packed > webp:
            raise FigureFormatError(f'{path}: the SVG is {packed / 1e3:.0f} kB in git, larger than the '
                                    f'lossless WebP ({webp / 1e3:.0f} kB); save it as .webp')
        return write_text(path, text)
    if ext == '.webp':
        return write_webp(path, png)
    if not _same_pixels(path, png):
        with open(path, 'wb') as f:
            f.write(png)
    return path
