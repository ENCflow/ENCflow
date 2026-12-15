#!/usr/bin/env python3
"""tools/figs/check.py の単体テスト(標準ライブラリのみ)"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check  # noqa: E402


def riff(*chunks) -> bytes:
    """RIFF/WEBP の入れ物(chunk の中身は形だけ)"""
    body = b"WEBP"
    for name, data in chunks:
        body += name + len(data).to_bytes(4, "little") + data + (b"\0" if len(data) % 2 else b"")
    return b"RIFF" + len(body).to_bytes(4, "little") + body


LOSSLESS = riff((b"VP8L", b"\x2f" + bytes(20)))
VERSION = ("<dc:creator><cc:Agent><dc:title>Matplotlib v3.10.7, https://matplotlib.org/</dc:title></cc:Agent>"
           "</dc:creator><dc:type/>")
LOSSY = riff((b"VP8 ", bytes(31)))
SVG = """\
<?xml version="1.0" encoding="utf-8" standalone="no"?>
<svg xmlns:xlink="http://www.w3.org/1999/xlink" width="1242px" height="856px" viewBox="0 0 745.3 513.5" \
xmlns="http://www.w3.org/2000/svg" version="1.1">
 <metadata><rdf:RDF><cc:Work><dc:type/><dc:format>image/svg+xml</dc:format></cc:Work></rdf:RDF></metadata>
 <defs><path id="m0164002408" d="M 0 0 L 0 3.5"/></defs>
 <g id="text_1"><text style="font-family: IPAGothic, sans-serif">水深 h (m)</text></g>
</svg>
"""


def write(root: Path, name: str, body) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(body, bytes):
        path.write_bytes(body)
    else:
        path.write_text(body, encoding="utf-8")


def repo(files) -> Path:
    """files: {相対パス: 中身}。.png は中身を問わない"""
    root = Path(tempfile.mkdtemp())
    for rel, body in files.items():
        write(root, rel, body)
    return root


def run(files, limit):
    with mock.patch.object(check, "PNG_LIMIT", limit):
        return check.check(repo(files))


class WebpTest(unittest.TestCase):
    def test_chunks(self):
        self.assertEqual(check.webp_chunks(riff((b"VP8X", bytes(10)), (b"ALPH", b"a"), (b"VP8 ", b"b"))),
                         [b"VP8X", b"ALPH", b"VP8 "])
        with self.assertRaises(ValueError):
            check.webp_chunks(b"\x89PNG\r\n\x1a\n" + bytes(20))

    def test_lossless_only(self):
        self.assertIsNone(check.webp_issue(LOSSLESS))
        self.assertIsNone(check.webp_issue(riff((b"VP8X", bytes(10)), (b"VP8L", b"x"), (b"EXIF", b"e"))))
        for data in (LOSSY, riff((b"VP8X", bytes(10)), (b"ALPH", b"a"), (b"VP8 ", b"b")),
                     riff((b"VP8X", bytes(10)), (b"ANIM", bytes(6)), (b"ANMF", b"f"), (b"VP8L", b"x"))):
            self.assertIn("not a lossless still WebP", check.webp_issue(data))
        self.assertEqual(check.webp_issue(b"GIF89a"), "not a RIFF/WEBP file")


class SvgTest(unittest.TestCase):
    def test_figsave_form(self):
        self.assertEqual(check.svg_issues(SVG.encode()), [])

    def test_each_rule(self):
        cases = {
            SVG.replace('width="1242px" height="856px"', 'width="745.3pt" height="513.5pt"'): "not in px",
            SVG.replace("<dc:type/>", "<dc:date>2026-12-15T10:00:00</dc:date><dc:type/>"): "carries a date",
            SVG.replace("<dc:type/>", VERSION): "carries the matplotlib version",
            SVG.replace('<path id="m0164002408"', '<path id="DejaVuSans-Bold-30"'): "drawn as paths",
            SVG.replace("</defs>", '</defs><image width="10" height="10" xlink:href="data:image/png;base64,"/>'):
                "embeds a raster image",
        }
        for text, words in cases.items():
            issues = check.svg_issues(text.encode())
            self.assertEqual(len(issues), 1, issues)
            self.assertIn(words, issues[0])
        self.assertEqual(check.svg_issues(b"<html></html>"), ["no <svg> element"])

    def test_guide_figures(self):
        """ユーザーガイドの模式図は、字形の図形・画像の埋め込み・版を許し、px と日付だけを調べる"""
        guide = SVG.replace('<path id="m0164002408"', '<path id="IPAGothic-28"').replace("<dc:type/>", VERSION)
        guide = guide.replace("</defs>", '</defs><image width="10" height="10" xlink:href="data:image/png;base64,"/>')
        self.assertEqual(check.svg_issues(guide.encode(), docs=True), [])
        self.assertEqual(len(check.svg_issues(guide.encode())), 3)
        pt = guide.replace('width="1242px" height="856px"', 'width="745.3pt" height="513.5pt"')
        self.assertEqual(len(check.svg_issues(pt.encode(), docs=True)), 1)
        self.assertIn("not in px", check.svg_issues(pt.encode(), docs=True)[0])


class CheckTest(unittest.TestCase):
    def test_clean(self):
        errors, notes = run({"test/a/figs/setup.svg": SVG, "test/a/figs/depth.webp": LOSSLESS,
                             "test/a/en/figs/setup.svg": SVG, "examples/b/figs/map.png": "png",
                             "docs/figs/x.png": "png", "tutorials/c/figs/y.png": "png", "docs/icon/z.png": "png"},
                            limit=2)
        self.assertEqual(errors, [])
        self.assertEqual(notes, ["info: 1 WebP, 2 SVG in test/, examples/ and 0 SVG in docs/figs/ checked; 2 PNG "
                                 "figures in test/, examples/, docs/figs/ (PNG_LIMIT 2)"])

    def test_scope(self):
        """WebP はどこでも調べる。SVG は test/・examples/ と、docs/figs/ の直下で同じ名前の PNG を残していないもの"""
        pt = SVG.replace('width="1242px" height="856px"', 'width="745.3pt" height="513.5pt"')
        errors, _ = run({"docs/figs/a.webp": LOSSY, "docs/figs/b.svg": pt, "docs/figs/kept.svg": pt,
                         "docs/figs/kept.png": "png", "docs/figs/guide/c.svg": pt, "docs/icon/d.svg": pt,
                         "examples/c/figs/d.svg": pt}, limit=1)
        px = ("the width and height of <svg> are not in px (figsave.save writes the pixel size of the PNG of the same "
              "dpi, so that the figure shows at the same size)")
        self.assertEqual(errors, [
            "docs/figs/a.webp: not a lossless still WebP (VP8L): save it with test/Scripts/figsave.py "
            "(the pixels equal the PNG)",
            f"examples/c/figs/d.svg: {px}", f"docs/figs/b.svg: {px}"])

    def test_same_figure_in_two_formats(self):
        errors, _ = run({"test/a/figs/setup.png": "png", "test/a/figs/setup.svg": SVG,
                         "test/a/en/figs/setup.svg": SVG, "docs/figs/b.png": "png", "docs/figs/b.svg": SVG},
                        limit=2)
        self.assertEqual(errors, ["test/a/figs/setup.{png,svg}: the same figure in 2 formats (keep the one the "
                                  "script writes; delete the other and relink the README)"])

    def test_png_limit_only_goes_down(self):
        files = {"test/a/figs/setup.png": "png", "examples/b/figs/r.png": "png"}
        errors, _ = run(files, limit=1)
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("2 PNG figures in test/, examples/, docs/figs/ (PNG_LIMIT 1): draw new "
                                             "figures as .svg"), errors[0])
        errors, _ = run(files, limit=3)
        self.assertEqual(errors, ["2 PNG figures in test/, examples/, docs/figs/: lower PNG_LIMIT in "
                                  "tools/figs/check.py from 3 to 2 (it only goes down)"])

    @unittest.skipUnless(shutil.which("git"), "git is not installed")
    def test_git_lists_tracked_and_new_files_but_not_ignored_ones(self):
        root = repo({".gitignore": "*.png\n!test/*/figs/*.png\n", "test/a/figs/setup.png": "png",
                     "test/a/figs/old.png": "png", "test/a/figs/new.png": "png", "test/a/result/frame.png": "png",
                     "test/a/figs/b.webp": LOSSY})
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        subprocess.run(["git", "add", "test/a/figs/setup.png", "test/a/figs/old.png"], cwd=root, check=True)
        self.assertEqual(check.figure_files(root), ["test/a/figs/b.webp", "test/a/figs/new.png",
                                                    "test/a/figs/old.png", "test/a/figs/setup.png"])
        # 部分取得で取り出していない(skip-worktree): 数えるが中身は読まない。作業ツリーで消した: 数えない
        subprocess.run(["git", "update-index", "--skip-worktree", "test/a/figs/setup.png"], cwd=root, check=True)
        (root / "test/a/figs/setup.png").unlink()
        (root / "test/a/figs/old.png").unlink()
        self.assertEqual(check.figure_files(root), ["test/a/figs/b.webp", "test/a/figs/new.png",
                                                    "test/a/figs/setup.png"])
        with mock.patch.object(check, "PNG_LIMIT", 2):
            errors, _ = check.check(root)
        self.assertEqual(errors, ["test/a/figs/b.webp: not a lossless still WebP (VP8L): save it with "
                                  "test/Scripts/figsave.py (the pixels equal the PNG)"])


if __name__ == "__main__":
    unittest.main()
