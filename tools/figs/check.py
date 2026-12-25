#!/usr/bin/env python3
"""図のファイルの形式の検査(developer.md §34.10)。Python 標準ライブラリのみ。

  python3 tools/figs/check.py [--root DIR]

図の形式は名前の拡張子で選び、test/Scripts/figsave.py の save で書く: 線・点・文字だけの図は .svg、地図・場など
面を塗る図と点や線の極端に多い図は .webp(可逆)。.svg にできない図は save が止める。チュートリアル(tutorials/。
gnuplot で描く)とアイコン(docs/icon/)は .png のまま。
  1. リポジトリの .webp はすべて可逆(VP8L)。非可逆の圧縮(VP8)では画素が元の図と変わる(matplotlib の
     savefig に .webp の名前だけを渡すと非可逆になる)
  2. test/・examples/ の .svg は figsave.save が書いた形: 幅と高さが px(PNG と同じ大きさに表示される)、日付と
     matplotlib の版がない(同じ図なら同じ中身)、文字が文字のまま(図形にしない)、画像を埋め込まない(面を塗る図は .webp)。
     docs/figs/ の .svg(ユーザーガイドの模式図。make_guide_figs.py が仕上げる)は、幅と高さが px で日付がない
     (字形を図形にした図と、残した画像を埋め込む図がある)。同じ名前の .png を残している図は調べない
     (docs/figs/guide/_publish.py の KEEP)
  3. test/・examples/ の同じディレクトリに、名前が同じで形式の違う図を置かない(描き直したら古い形式を消す)
  4. PNG の図(test/・examples/・docs/figs/ の .png)の数が PNG_LIMIT と同じ。新しい図を .png で足さない。
     .svg・.webp に移して減ったら、同じ変更で PNG_LIMIT を下げる(減る向きにだけ変わる)
git の管理下のファイルと、まだ足していない(無視されない)ファイルを見る。部分取得で手元に無いファイルは、
数えるが中身は読まない。不一致があれば行ごとに報告して終了コード 1。ファイルは変更しない。
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

FIG_EXT = (".png", ".svg", ".webp")
PNG_SCOPE = ("test/", "examples/", "docs/figs/")
PNG_LIMIT = 838
SVG_SCOPE = ("test/", "examples/")
DOCS = "docs/figs/"
SVG_ROOT = re.compile(rb"<svg\b[^>]*>")
SVG_SIZE = re.compile(rb'(?<![\w-])(width|height)="([0-9.]+)([a-z%]*)"')
SVG_GLYPH = re.compile(rb'<path id="[^"]+-[0-9a-f]+"')       # svg.fonttype path の字形(フォント名-文字コード)


def figure_files(root: Path) -> list[str]:
    """図のファイル(FIG_EXT)の相対パス。git の管理下と、まだ足していない無視されないもの(git がなければ全部)。
    作業ツリーで消したファイルは除く(部分取得で取り出していないファイルは git が消したと見ないので残る)"""
    def listed(*options):
        out = subprocess.run(["git", "ls-files", "-z", *options, "--"] + [f"*{ext}" for ext in FIG_EXT], cwd=root,
                             capture_output=True, check=True).stdout
        return {f for f in out.decode("utf-8", "surrogateescape").split("\0") if f}
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=root,
                             capture_output=True, check=True).stdout.decode().strip()
        if Path(top).resolve() == root.resolve():
            return sorted(listed("--cached", "--others", "--exclude-standard") - listed("--deleted"))
    except (OSError, subprocess.CalledProcessError):
        pass
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*")
                  if p.suffix in FIG_EXT and p.is_file() and ".git" not in p.parts)


def webp_chunks(data: bytes) -> list[bytes]:
    """RIFF/WEBP の chunk の名前の並び(WebP でなければ ValueError)"""
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise ValueError("not a RIFF/WEBP file")
    names, pos = [], 12
    while pos + 8 <= len(data):
        size = int.from_bytes(data[pos + 4:pos + 8], "little")
        names.append(data[pos:pos + 4])
        pos += 8 + size + (size & 1)
    return names


def webp_issue(data: bytes) -> str | None:
    try:
        names = webp_chunks(data)
    except ValueError as exc:
        return str(exc)
    if b"VP8L" not in names or b"VP8 " in names or b"ANIM" in names:
        return "not a lossless still WebP (VP8L): save it with test/Scripts/figsave.py (the pixels equal the PNG)"
    return None


def svg_issues(data: bytes, docs: bool = False) -> list[str]:
    """docs: ユーザーガイドの模式図(字形の図形と画像の埋め込みを許す)"""
    root = SVG_ROOT.search(data)
    if not root:
        return ["no <svg> element"]
    issues = []
    units = {m.group(1).decode(): m.group(3).decode() for m in SVG_SIZE.finditer(root.group(0))}
    if units.get("width") != "px" or units.get("height") != "px":
        issues.append("the width and height of <svg> are not in px (figsave.save writes the pixel size of the PNG "
                      "of the same dpi, so that the figure shows at the same size)")
    if b"<dc:date>" in data:
        issues.append("the SVG carries a date (figsave.save leaves it out: the same figure gives the same file)")
    if docs:
        return issues
    if b"Matplotlib v" in data:
        issues.append("the SVG carries the matplotlib version (figsave.save leaves it out: the same figure gives the "
                      "same file)")
    if SVG_GLYPH.search(data):
        issues.append("the text is drawn as paths (figsave.save keeps the text as text: svg.fonttype none)")
    if b"<image" in data:
        issues.append("the SVG embeds a raster image (imshow and the like): save the figure as .webp")
    return issues


def check(root: Path) -> tuple[list[str], list[str]]:
    errors, files = [], figure_files(root)
    webps = [rel for rel in files if rel.endswith(".webp") and (root / rel).is_file()]
    for rel in webps:
        issue = webp_issue((root / rel).read_bytes())
        if issue:
            errors.append(f"{rel}: {issue}")
    svgs = [rel for rel in files if rel.endswith(".svg") and rel.startswith(SVG_SCOPE) and (root / rel).is_file()]
    for rel in svgs:
        errors += [f"{rel}: {issue}" for issue in svg_issues((root / rel).read_bytes())]
    listed = set(files)
    guide = [rel for rel in files if rel.endswith(".svg") and rel.startswith(DOCS) and rel.count("/") == 2
             and rel[:-4] + ".png" not in listed and (root / rel).is_file()]
    for rel in guide:
        errors += [f"{rel}: {issue}" for issue in svg_issues((root / rel).read_bytes(), docs=True)]
    stems = {}
    for rel in files:
        if rel.startswith(SVG_SCOPE):
            stem, ext = rel.rsplit(".", 1)
            stems.setdefault(stem, []).append(ext)
    for stem, exts in sorted(stems.items()):
        if len(exts) > 1:
            errors.append(f"{stem}.{{{','.join(sorted(exts))}}}: the same figure in {len(exts)} formats "
                          "(keep the one the script writes; delete the other and relink the README)")
    pngs = sum(1 for rel in files if rel.endswith(".png") and rel.startswith(PNG_SCOPE))
    where = ", ".join(PNG_SCOPE)
    if pngs > PNG_LIMIT:
        errors.append(f"{pngs} PNG figures in {where} (PNG_LIMIT {PNG_LIMIT}): draw new figures as .svg (lines, "
                      "markers and text) or .webp (maps and fields) with test/Scripts/figsave.py")
    elif pngs < PNG_LIMIT:
        errors.append(f"{pngs} PNG figures in {where}: lower PNG_LIMIT in tools/figs/check.py from {PNG_LIMIT} to "
                      f"{pngs} (it only goes down)")
    notes = [f"info: {len(webps)} WebP, {len(svgs)} SVG in {', '.join(SVG_SCOPE)} and {len(guide)} SVG in {DOCS} "
             f"checked; {pngs} PNG figures in {where} (PNG_LIMIT {PNG_LIMIT})"]
    return errors, notes


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Check of the file formats of the figures (developer.md §34.10).")
    ap.add_argument("--root", default=Path(__file__).resolve().parents[2], type=Path)
    args = ap.parse_args(argv)
    errors, notes = check(args.root.resolve())
    for line in notes:
        print(f"figs: {line}")
    for line in errors:
        print(f"figs: ERROR {line} (developer.md §34.10)")
    print(f"figs: {len(errors)} issue(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
