#!/usr/bin/env python3
"""tools/consistency/check.py の単体テスト(標準ライブラリのみ)"""
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check  # noqa: E402

SRC = """\
module list_a
  namelist /list_a/ aa, &   ! コメント
                    ab, ac
  namelist /list_b/ ba
  namelist /save_info/ save_version
end module
"""

SAMPLE = """\
! 設定例
&list_a
  ! 説明文の式 E = mc2 は代入として読まない
  aa = 1            ! 有効な行
  !ab = 2.5         ! コメントアウトした例
  !ac(1:2,1) = 0, 1
/
&list_a_2
  aa = 3
/
&list_b
  !ba = 'x.txt'
/
"""


def write(root: Path, name: str, body: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def samples_repo(ja=SAMPLE, en=None):
    root = Path(tempfile.mkdtemp())
    write(root, "src/list_a.f90", SRC)
    write(root, "examples/List_samples/list_a.txt", ja)
    write(root, "examples/List_samples/en/list_a.txt", en if en is not None else ja.replace("説明文", "prose"))
    return root


README_JA = """\
| ディレクトリ | 内容 | 機能 | 検証 |
|---|---|---|---|
| **区分** | | | |
| [a/](a/) | ケース a | 機能 | ref・解析 |
| [b/](b/) | ケース b | 機能 | 解析 |
| Scripts/ | 共通 | — | — |
"""
README_EN = """\
| Directory | Contents | Features | Verification |
|---|---|---|---|
| [a/](a/en/README.md) | case a | feature | ref, analytic |
| [b/](b/en/README.md) | case b | feature | analytic |
"""


def tests_repo(ja=README_JA, en=README_EN, dirs=("a", "b"), refs=("a",)):
    root = Path(tempfile.mkdtemp())
    for d in list(dirs) + ["Scripts"]:
        (root / "test" / d).mkdir(parents=True, exist_ok=True)
    for d in refs:
        (root / "test" / d / "reference").mkdir(parents=True, exist_ok=True)
    write(root, "test/README.md", ja)
    write(root, "test/README.en.md", en)
    return root


GUIDE_TOC = """\
# ガイド

- [骨格](#骨格)
- [時刻](users_guide/time.md) — 説明 <details><summary>解説(2 件)</summary>
  - [入門](users_guide/courant.md) — 説明
  - [方針](users_guide/policy.md) — 説明
  </details>
- [構造物](users_guide/structure.md) <details><summary>解説(1 件)</summary>
  - [水理則](users_guide/hydraulics.md) — 説明
  </details>
- [索引](users_guide/params_index.md)

---

- [本文の箇条書き](users_guide/time.md)
  - [目次ではない](users_guide/other.md)
"""

TUTORIAL_TABLE = """\
本文

| 分野(章ページ) | 詳説ページ |
|---|---|
| [時刻](users_guide/time.md) | [入門](users_guide/courant.md)(入門)、[方針](users_guide/policy.md) |
| [構造物](users_guide/structure.md)・[境界](users_guide/boundary.md) | [水理則](users_guide/hydraulics.md) |

本文
"""


def guide_repo(table=TUTORIAL_TABLE, toc=GUIDE_TOC):
    root = Path(tempfile.mkdtemp())
    write(root, "docs/users_guide.md", toc)
    write(root, "docs/en/users_guide.md", toc)
    write(root, "docs/tutorial.md", table)
    write(root, "docs/en/tutorial.md", table.replace("| 分野(章ページ) | 詳説ページ |",
                                                    "| Field (chapter page) | Explanation pages |"))
    return root


TOC_JA = """\
# ガイド

## 目次

- [骨格](#骨格)
- [時刻](users_guide/time.md) — 時間軸・時間刻み <details><summary>解説(2 件)</summary>
  - [入門](users_guide/courant.md) — クーラン数・陽解法と陰解法(入門)
  - [方針](users_guide/policy.md) — 固定刻みの理由(中級〜上級)
  </details>
- [座標](users_guide/coordinates.md)(&list_coord)— 経緯度格子
- [外部連携(BMI)](../bmi/README.md) — 計算を進める(BMI 2.0。別ビルド)

---

- [本文の箇条書き](users_guide/time.md) — 既定 4 の経緯(目次の外なので調べない)
"""

TOC_EN = """\
# Guide

## Table of contents

- [Skeleton](#skeleton)
- [Time](users_guide/time.md) — time axis, time step <details><summary>Explanations (2)</summary>
  - [Primer](users_guide/courant.md) — Courant number, explicit and implicit methods (primer)
  - [Policy](users_guide/policy.md) — why a fixed step (intermediate to advanced)
  </details>
- [Coordinates](users_guide/coordinates.md) (&list_coord) — geographic grids, a time history of displacement
- [Interoperability (BMI)](../../bmi/README.en.md) — advancing the run (BMI 2.0; built separately)

---

- [Body list](users_guide/time.md) -- default 4 (outside the table of contents)
"""


def toc_repo(ja=TOC_JA, en=TOC_EN):
    root = Path(tempfile.mkdtemp())
    write(root, "docs/users_guide.md", ja)
    write(root, "docs/en/users_guide.md", en)
    return root


class TocTest(unittest.TestCase):
    def test_clean(self):
        # 第I部の節へのリンクと水平線より後の箇条書きは調べない。「経緯度」と "time history" は書かないものに当たらない
        errors, notes = check.check_toc(toc_repo())
        self.assertEqual(errors, [])
        self.assertIn("info: docs/users_guide.md: 3 chapter line(s), 2 explanation line(s)", notes)
        self.assertIn("info: docs/en/users_guide.md: 3 chapter line(s), 2 explanation line(s)", notes)

    def test_length_by_kind_counts_link_text_only(self):
        lim = check.TOC_LIMITS["ja"]
        at = TOC_JA.replace("時間軸・時間刻み", "あ" * lim["chapter"]).replace(
            "固定刻みの理由(中級〜上級)", "い" * (lim["explanation"] - 7) + "(中級〜上級)")
        url = "https://example.com/" + "y" * 300
        en = TOC_EN.replace("time axis, time step", f"[{'x' * check.TOC_LIMITS['en']['chapter']}]({url})")
        errors, _ = check.check_toc(toc_repo(ja=at, en=en))
        self.assertEqual(errors, [])
        over = at.replace("あ" * lim["chapter"], "あ" * (lim["chapter"] + 1)).replace(
            "い" * (lim["explanation"] - 7), "い" * (lim["explanation"] - 6))
        errors, _ = check.check_toc(toc_repo(ja=over))
        self.assertEqual(len(errors), 2)
        self.assertTrue(errors[0].startswith("docs/users_guide.md:6: users_guide/time.md: the description of this "
                                             f"chapter line has {lim['chapter'] + 1} visible characters, over the "
                                             f"limit of {lim['chapter']}"))
        self.assertTrue(errors[1].startswith("docs/users_guide.md:8: users_guide/policy.md: the description of this "
                                             f"explanation line has {lim['explanation'] + 1} visible characters"))

    def test_separator(self):
        ja = TOC_JA.replace("(../bmi/README.md) — 計算", "(../bmi/README.md) 計算")
        en = TOC_EN.replace("(&list_coord) — geographic", "(&list_coord) -- geographic")
        errors, _ = check.check_toc(toc_repo(ja=ja, en=en))
        self.assertEqual(len(errors), 2)
        self.assertTrue(errors[0].startswith("docs/users_guide.md:11: ../bmi/README.md: write the description after "
                                             "the link"))
        self.assertTrue(errors[1].startswith("docs/en/users_guide.md:10: users_guide/coordinates.md: write the "
                                             "description after the link"))

    def test_marks_only_at_the_end_of_explanation_lines(self):
        ja = (TOC_JA.replace("陽解法と陰解法(入門)", "陽解法と陰解法(時刻の管理の補足)")
              .replace("— 経緯度格子", "— 経緯度格子(入門)"))
        en = TOC_EN.replace("(intermediate to advanced)", "(supplement to time; intermediate to advanced)")
        errors, _ = check.check_toc(toc_repo(ja=ja, en=en))
        self.assertEqual([e.split(": mark ")[0] for e in errors],
                         ["docs/users_guide.md:7: users_guide/courant.md",
                          "docs/users_guide.md:10: users_guide/coordinates.md",
                          "docs/en/users_guide.md:8: users_guide/policy.md"])

    def test_values_counts_and_history(self):
        ja = (TOC_JA.replace("時間軸・時間刻み", "既定 4 の時間刻み").replace("固定刻みの理由", "固定刻みになった経緯")
              .replace("経緯度格子", "全 893 パラメータ"))
        en = (TOC_EN.replace("time axis, time step", "time step (default 4)")
              .replace("why a fixed step", "how the fixed step came to be")
              .replace("a time history of displacement", "as in earlier versions"))
        errors, _ = check.check_toc(toc_repo(ja=ja, en=en))
        self.assertEqual([e.split("'")[1] for e in errors], ["既定 4", "経緯", "全 8", "default 4", "came to be", "earlier"])

    def test_the_parameter_count_checked_elsewhere(self):
        # 全パラメータ索引の行の「全 N パラメータ」は tools/params_index/check.py が照合するので書いてよい。ほかの件数は誤り
        ja = TOC_JA.replace("\n\n---", "\n- [全パラメータ索引](users_guide/params_index.md) — 全 893 パラメータの名前から章を引く"
                            "\n\n---")
        en = TOC_EN.replace("\n\n---", "\n- [Full parameter index](users_guide/params_index.md) — reverse lookup from "
                            "all 893 parameter names to their chapters\n\n---")
        errors, _ = check.check_toc(toc_repo(ja=ja, en=en))
        self.assertEqual(errors, [])
        errors, _ = check.check_toc(toc_repo(ja=ja.replace("章を引く", "章を引く(全 50 グループ)"),
                                             en=en.replace("chapters", "chapters in all 50 groups")))
        self.assertEqual([e.split("'")[1] for e in errors], ["全 5", "all 5"])

    def test_missing_heading_file_and_entries(self):
        root = toc_repo(ja=TOC_JA.replace("## 目次", "## もくじ"))
        (root / "docs" / "en" / "users_guide.md").unlink()
        errors, _ = check.check_toc(root)
        self.assertEqual(errors, ["docs/users_guide.md: the heading '## 目次' was not found",
                                  "docs/en/users_guide.md: not found"])
        errors, _ = check.check_toc(toc_repo(en="## Table of contents\n\n---\n"))
        self.assertEqual(errors, ["docs/en/users_guide.md: no entries found in the table of contents"])


class GuideTest(unittest.TestCase):
    def test_clean_and_toc_ends_at_rule(self):
        # 水平線より後の字下げの箇条書き(other.md)は目次に数えない
        root = guide_repo()
        self.assertEqual(check.guide_explanations(root / "docs/users_guide.md"),
                         {"users_guide/courant.md": "users_guide/time.md",
                          "users_guide/policy.md": "users_guide/time.md",
                          "users_guide/hydraulics.md": "users_guide/structure.md"})
        self.assertEqual(check.check_guide(root)[0], [])

    def test_missing_extra_duplicate_and_wrong_row(self):
        bad = (TUTORIAL_TABLE.replace("、[方針](users_guide/policy.md)", "、[他](users_guide/other.md)")
               .replace("[水理則](users_guide/hydraulics.md) |", "[水理則](users_guide/hydraulics.md)、[入門](users_guide/courant.md) |"))
        errors, _ = check.check_guide(guide_repo(bad))
        self.assertTrue(any("policy.md (under users_guide/time.md" in e and "missing" in e for e in errors))
        self.assertTrue(any("other.md is not an explanation page" in e for e in errors))
        self.assertTrue(any("courant.md is listed 2 times" in e for e in errors))
        self.assertTrue(any("courant.md is under users_guide/time.md" in e and "left column" in e for e in errors))
        self.assertEqual(len([e for e in errors if e.startswith("docs/en/tutorial.md")]), 4)

    def test_table_not_found(self):
        errors, _ = check.check_guide(guide_repo(TUTORIAL_TABLE.replace("詳説ページ |", "解説 |")))
        self.assertTrue(any("docs/tutorial.md: the table" in e and "was not found" in e for e in errors))


class SamplesTest(unittest.TestCase):
    def test_clean(self):
        errors, notes = check.check_samples(samples_repo())
        self.assertEqual(errors, [])

    def test_parse_variant_and_prose(self):
        root = samples_repo()
        items = check.sample_assignments(root / "examples/List_samples/list_a.txt", check.namelists(root))
        self.assertEqual([(g, n, i, v, a) for _no, g, n, i, v, a in items],
                         [("list_a", "aa", "", "1", True), ("list_a", "ab", "", "2.5", False),
                          ("list_a", "ac", "(1:2,1)", "0, 1", False), ("list_a", "aa", "", "3", True),
                          ("list_b", "ba", "", "'x.txt'", False)])

    def test_unknown_name_and_group(self):
        bad = SAMPLE.replace("!ab = 2.5", "!ad = 2.5").replace("&list_b", "&list_z")
        errors, _ = check.check_samples(samples_repo(bad, bad))
        self.assertTrue(any("ad is not declared in namelist /list_a/" in e for e in errors))
        self.assertTrue(any("&list_z is not a namelist group" in e for e in errors))

    def test_removed_parameter_is_reported(self):
        # 廃止して検出だけ残す名前は宣言に数えず、設定例に書かれていたら誤り(未宣言とは別の文言)
        with mock.patch.object(check, "REMOVED", {("list_a", "ab")}):
            root = samples_repo()
            self.assertEqual(check.namelists(root)["list_a"], {"aa", "ac"})
            errors, _ = check.check_samples(root)
            self.assertTrue(any("ab was removed from namelist /list_a/" in e for e in errors))
            self.assertFalse(any("ab is not declared" in e for e in errors))
            errors, _ = check.check_samples(samples_repo(SAMPLE.replace("  !ab = 2.5         ! コメントアウトした例\n", ""),
                                                         SAMPLE.replace("  !ab = 2.5         ! コメントアウトした例\n", "")))
            self.assertEqual(errors, [])

    def test_ja_en_differ(self):
        errors, _ = check.check_samples(samples_repo(en=SAMPLE.replace("!ab = 2.5", "!ab = 3.5")))
        self.assertTrue(any("sequence of assignments" in e and "item 2" in e for e in errors))
        errors, _ = check.check_samples(samples_repo(en=SAMPLE.replace("  !ac(1:2,1) = 0, 1\n", "")))
        self.assertTrue(any("sequence of assignments" in e for e in errors))
        errors, _ = check.check_samples(samples_repo(en=SAMPLE.replace("  aa = 1 ", "  !aa = 1")))
        self.assertTrue(any("sequence of assignments" in e for e in errors))

    def test_absent_parameters_are_info_only(self):
        errors, notes = check.check_samples(samples_repo(SAMPLE.replace("  !ba = 'x.txt'\n", ""),
                                                         SAMPLE.replace("  !ba = 'x.txt'\n", "")))
        self.assertEqual(errors, [])
        self.assertTrue(any("1 of 4 parameters appear in no settings example (list_b 1)" in n for n in notes))


class TestsTest(unittest.TestCase):
    def test_clean(self):
        errors, _ = check.check_tests(tests_repo())
        self.assertEqual(errors, [])

    def test_missing_and_extra_rows(self):
        errors, _ = check.check_tests(tests_repo(dirs=("a", "b", "c")))
        self.assertTrue(any("test/c/ is not listed" in e for e in errors))
        errors, _ = check.check_tests(tests_repo(dirs=("a",)))
        self.assertTrue(any("b/ is listed but test/b/ does not exist" in e for e in errors))

    def test_duplicate_and_en_order(self):
        dup = README_JA.replace("| [b/](b/)", "| [a/](a/) | 重複 | 機能 | ref |\n| [b/](b/)")
        errors, _ = check.check_tests(tests_repo(ja=dup))
        self.assertTrue(any("a/ is listed 2 times" in e for e in errors))
        swapped = "\n".join(README_EN.split("\n")[:2] + [README_EN.split("\n")[3], README_EN.split("\n")[2]]) + "\n"
        errors, _ = check.check_tests(tests_repo(en=swapped))
        self.assertTrue(any("differs from test/README.md from row 1" in e for e in errors))

    def test_ref_column(self):
        errors, _ = check.check_tests(tests_repo(refs=("a", "b")))
        self.assertTrue(any("b/ has reference/ but the verification column does not say ref" in e for e in errors))
        errors, _ = check.check_tests(tests_repo(refs=()))
        self.assertTrue(any("a/ says ref but has no reference/" in e for e in errors))


CI_YML = """\
jobs:
  serial:
    steps:
      - run: |
          for c in a b; do
            (cd "test/$c" && ./Run.sh)
          done
  mpi:
    steps:
      - run: |
          for c in a; do
            (cd "test/$c" && ./Run_MPI.sh 2)
          done
"""

NIGHTLY_YML = """\
env:
  REF_CASES: c
  VERIFY_CASES: d
  VERIFY_MPI_CASES: d
jobs:
  full:
    steps:
      - run: |
          for c in $REF_CASES; do
            (cd "test/$c" && ./Run.sh)
          done
"""

RUN_A = """\
#!/bin/bash
# 合否は Check_a.py。図は Fig.py で描く(CI では回さない)
sdir=$(dirname "$(readlink -f "$0")")
python3 "$sdir/make_a.py" || exit 1
cat > p.txt <<EOF
  fn_plot = 'plot.py'
EOF
python3 "$sdir/Check_a.py" || rc=1   # 判定 (Fig.py は使わない)
"""


def imports_repo(files=None):
    root = Path(tempfile.mkdtemp())
    write(root, ".github/workflows/ci.yml", CI_YML)
    write(root, ".github/workflows/nightly.yml", NIGHTLY_YML)
    base = {
        "test/a/Run.sh": RUN_A,
        "test/a/Run_MPI.sh": 'python3 ../Scripts/common.py\n',
        "test/a/make_a.py": "import math, os\nimport helper_a\n",
        "test/a/helper_a.py": "import json\nfrom collections import Counter\n",
        "test/a/Check_a.py": "import sys\nimport helper_a\n",
        "test/a/Fig.py": "import matplotlib.pyplot as plt\n",
        "test/a/plot.py": "import numpy\n",
        "test/Scripts/common.py": "import subprocess\n",
        "test/b/Run.sh": 'python3 Check_b.py\n',
        "test/b/Check_b.py": "import re\n",
        "test/c/Run.sh": 'python3 -c "import sys; sys.path.insert(0, \'.\'); import mod_c" || exit 1\n',
        "test/c/mod_c.py": "import pathlib\n",
        "test/d/Run.sh": "python3 - <<'PY' || rc=1\nimport sys\nPY\n",
        "test/d/Run_MPI.sh": "echo d\n",
    }
    base.update(files or {})
    for name, body in base.items():
        if body is not None:
            write(root, name, body)
    return root


class ImportsTest(unittest.TestCase):
    def test_clean(self):
        errors, notes = check.check_imports(imports_repo())
        self.assertEqual(errors, [])
        # make_a・helper_a・Check_a・common・Check_b・c の -c・mod_c・d のヒアドキュメント(Fig.py・plot.py は数えない)
        self.assertTrue(any("8 Python source(s) run by 4 CI/nightly case(s)" in n for n in notes))

    def test_case_lists(self):
        self.assertEqual(check.ci_cases(imports_repo()), ["a", "b", "c", "d"])

    def test_third_party_in_script_and_local_module(self):
        errors, _ = check.check_imports(imports_repo({
            "test/b/Check_b.py": "import re\nimport numpy as np\n",
            "test/a/helper_a.py": "import json\nfrom matplotlib import pyplot\n",
        }))
        self.assertEqual(len(errors), 2)
        self.assertTrue(any(e.startswith("test/b/Check_b.py:2: imports numpy") for e in errors))
        self.assertTrue(any(e.startswith("test/a/helper_a.py:2: imports matplotlib") for e in errors))

    def test_inline_and_heredoc_code(self):
        errors, _ = check.check_imports(imports_repo({
            "test/c/Run.sh": 'python3 -c "import scipy.stats"\n',
            "test/d/Run.sh": "python3 - <<'PY' || rc=1\nimport sys\nimport pandas\nPY\n",
        }))
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("test/c/Run.sh:1 (python3 -c), line 1: imports scipy" in e for e in errors))
        self.assertTrue(any("test/d/Run.sh:1 (heredoc), line 2: imports pandas" in e for e in errors))

    def test_guarded_and_relative_imports(self):
        body = ("try:\n    import numpy\nexcept ImportError:\n    numpy = None\n"
                "try:\n    import yaml\nexcept (ValueError, ModuleNotFoundError):\n    yaml = None\n"
                "from . import sibling\n"
                "try:\n    import toml\nexcept ValueError:\n    pass\n")
        errors, _ = check.check_imports(imports_repo({"test/b/Check_b.py": body}))
        self.assertEqual(errors, ["test/b/Check_b.py:11: imports toml, which is not in the Python standard library "
                                  "(the CI and nightly runners have no numpy etc.; developer.md §10)"])

    def test_missing_case_and_syntax_error(self):
        root = imports_repo({"test/d/Run.sh": None, "test/d/Run_MPI.sh": None})
        (root / "test" / "d").mkdir(parents=True, exist_ok=True)
        errors, _ = check.check_imports(root)
        self.assertEqual(errors, [])    # 実行するスクリプトがないケースは調べるものがない
        root = imports_repo({"test/b/Check_b.py": "def f(:\n"})
        (root / "test" / "c" / "Run.sh").unlink()
        (root / "test" / "c" / "mod_c.py").unlink()
        (root / "test" / "c").rmdir()
        errors, _ = check.check_imports(root)
        self.assertTrue(any("test/c/: listed in the CI or nightly case lists but does not exist" in e for e in errors))
        self.assertTrue(any(e.startswith("test/b/Check_b.py: cannot parse as Python") for e in errors))

    def test_old_python_is_skipped(self):
        with mock.patch.object(check.sys, "stdlib_module_names", None, create=True):
            errors, notes = check.check_imports(imports_repo({"test/b/Check_b.py": "import numpy\n"}))
        self.assertEqual(errors, [])
        self.assertTrue(any("skipped" in n for n in notes))

    def test_shell_comment(self):
        self.assertEqual(check.strip_shell_comment('echo "a # b" # c'), 'echo "a # b" ')
        self.assertEqual(check.strip_shell_comment("echo $# x"), "echo $# x")
        self.assertEqual(check.strip_shell_comment("# x.py"), "")

    def test_rest_lists_may_import_numpy(self):
        root = imports_repo({".github/workflows/nightly.yml": rest_nightly("  REST_CASES_1: e\n"),
                             "test/e/Run.sh": "python3 Check_e.py\n",
                             "test/e/Check_e.py": "import numpy as np\nimport json\n"})
        errors, notes = check.check_imports(root)
        self.assertEqual(errors, [])
        self.assertTrue(any("run by 5 CI/nightly case(s)" in n for n in notes))
        write(root, "test/e/Check_e.py", "import numpy\nimport scipy\n")
        errors, _ = check.check_imports(root)
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("test/e/Check_e.py:2: imports scipy, which is neither in the Python "
                                             "standard library nor installed by the jobs of the remaining cases"))

    def test_numpy_is_not_allowed_when_the_case_is_also_in_another_list(self):
        root = imports_repo({".github/workflows/nightly.yml": rest_nightly("  REST_REF_CASES: b\n"),
                             "test/b/Check_b.py": "import numpy\n"})
        errors, _ = check.check_imports(root)
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("test/b/Check_b.py:1: imports numpy, which is not in the Python"))

    def test_module_shared_with_a_strict_case_is_checked_strictly(self):
        # 0rest(残りの一覧だけ)が先に読む共有のモジュールを、numpy を許さない a も読む → 厳しい方で調べ直す
        root = imports_repo({".github/workflows/nightly.yml": rest_nightly("  REST_CASES_2: 0rest\n"),
                             "test/0rest/Run.sh": "python3 ../Scripts/common.py\n",
                             "test/Scripts/common.py": "import numpy\n"})
        errors, _ = check.check_imports(root)
        self.assertEqual(errors, ["test/Scripts/common.py:1: imports numpy, which is not in the Python standard "
                                  "library (the CI and nightly runners have no numpy etc.; developer.md §10)"])


def rest_nightly(lines: str) -> str:
    """NIGHTLY_YML の env に残りのケースの一覧の行を足したもの"""
    return NIGHTLY_YML.replace("  VERIFY_MPI_CASES: d\n", "  VERIFY_MPI_CASES: d\n" + lines)


class CicasesTest(unittest.TestCase):
    def test_clean_and_case_without_run_script(self):
        root = imports_repo()
        (root / "test" / "manual").mkdir()          # Run.sh のないディレクトリは調べない
        write(root, "test/Scripts/Run_case.sh", "echo\n")
        errors, notes = check.check_cicases(root)
        self.assertEqual(errors, [])
        self.assertTrue(any("4 case(s) with Run.sh; 4 in the case lists (0 in REST lists)" in n for n in notes))

    def test_case_no_job_runs(self):
        errors, _ = check.check_cicases(imports_repo({"test/e/Run.sh": "echo e\n"}))
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("test/e/: has Run.sh but no CI job runs it"))

    def test_workflow_step_and_rest_list_cover_cases(self):
        root = imports_repo({"test/e/Run.sh": "echo e\n", "test/f/Run.sh": "echo f\n",
                             ".github/workflows/nightly.yml": rest_nightly("  REST_CASES_1: f\n") +
                             "  bmi:\n    steps:\n      - run: |\n          cd test/e\n          ./Run.sh\n"})
        errors, notes = check.check_cicases(root)
        self.assertEqual(errors, [])
        self.assertTrue(any("(1 in REST lists), 1 run only by workflow steps" in n for n in notes))

    def test_rest_case_in_another_list_or_twice(self):
        root = imports_repo({".github/workflows/nightly.yml": rest_nightly("  REST_REF_CASES: c\n"
                                                                            "  REST_CASES_1: e\n  REST_CASES_2: e\n"),
                             "test/e/Run.sh": "echo e\n"})
        errors, _ = check.check_cicases(root)
        self.assertEqual(len(errors), 2)
        self.assertTrue(any(e.startswith("test/c/: listed in REF_CASES, REST_REF_CASES;") for e in errors))
        self.assertTrue(any(e.startswith("test/e/: listed in REST_CASES_1, REST_CASES_2;") for e in errors))

    def test_no_lists(self):
        root = imports_repo({".github/workflows/ci.yml": "jobs: {}\n", ".github/workflows/nightly.yml": "env: {}\n"})
        errors, _ = check.check_cicases(root)
        self.assertEqual(errors, [f"no case lists found in {check.CI_WORKFLOW} / {check.NIGHTLY_WORKFLOW}"])


def comparison_page(lang, row1=None, row2=None):
    """比較ページ: 提供形態の表(5 列)の行が 5 行目、プロセスカバレッジの表(4 列)の行が 11 行目"""
    h1, h2 = check.COMPARISON_LIMITS[lang]
    row1 = row1 or "| **A** | B | C | D | short |"
    row2 = row2 or "| [p](users_guide/p.md) | ○ x | X, Y | short |"
    return f"# t\n\n{h1}\n|---|---|---|---|---|\n{row1}\n\n## 2\n\n{h2}\n|---|---|---|---|\n{row2}\n\nnote\n"


def lengths_repo(cells=None, pages=None):
    """一覧の表 4 つ(INDEX_LIMITS)と比較ページ(日英)を持つ作業ディレクトリ。cells は {相対パス: 内容の列の文字列}、
    pages は {言語: 比較ページの中身}"""
    root = Path(tempfile.mkdtemp())
    for rel in check.INDEX_LIMITS:
        body = (cells or {}).get(rel, "short summary")
        write(root, rel, f"| ディレクトリ | 内容 | 主な機能 |\n|---|---|---|\n| **見出し** | | |\n"
                         f"| [a/](a/) | {body} | f_a |\n| [b/](b/en/README.md) | ok | f_b | ref |\n")
    for lang, rel in check.COMPARISON.items():
        write(root, rel, (pages or {}).get(lang) or comparison_page(lang))
    return root


class LengthsTest(unittest.TestCase):
    def test_clean(self):
        errors, _ = check.check_lengths(lengths_repo())
        self.assertEqual(errors, [])

    def test_long_cell_is_reported_with_line(self):
        limit = check.INDEX_LIMITS["test/README.md"]
        errors, _ = check.check_lengths(lengths_repo({"test/README.md": "あ" * (limit + 1)}))
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("test/README.md:4: a/: the contents cell has "
                                             f"{limit + 1} characters, over the limit of {limit}"))

    def test_limit_itself_and_trailing_sections_pass(self):
        limit = check.INDEX_LIMITS["examples/README.md"]
        cells = {"examples/README.md": "あ" * limit + "(§110.22〜§110.24・§114)",
                 "test/README.md": "い" * check.INDEX_LIMITS["test/README.md"] + "(developer.md §112・§113)"}
        errors, _ = check.check_lengths(lengths_repo(cells))
        self.assertEqual(errors, [])

    def test_parenthesis_that_is_not_only_sections_is_counted(self):
        limit = check.INDEX_LIMITS["examples/README.en.md"]
        errors, _ = check.check_lengths(lengths_repo({"examples/README.en.md": "x" * limit + " (see §5)"}))
        self.assertEqual(len(errors), 1)
        self.assertIn("examples/README.en.md:4: a/", errors[0])

    def test_missing_file_and_empty_table(self):
        root = lengths_repo()
        (root / "examples" / "README.en.md").unlink()
        write(root, "test/README.md", "no table\n")
        errors, _ = check.check_lengths(root)
        self.assertIn("examples/README.en.md: not found", errors)
        self.assertIn("test/README.md: no table rows found", errors)

    def test_comparison_cells_by_column(self):
        lim = check.COMPARISON_LIMITS["ja"]["| プロセス | ENCflow | 同等以上を持つ代表 | 備考 |"]
        at_limit = comparison_page("ja", row2=f"| [p](users_guide/p.md) | ○ | X | {'あ' * lim[3]} |")
        errors, _ = check.check_lengths(lengths_repo(pages={"ja": at_limit}))
        self.assertEqual(errors, [])
        over = comparison_page("ja", row2=f"| [p](users_guide/p.md) | ○ {'い' * lim[1]} | X | {'あ' * (lim[3] + 1)} |")
        errors, _ = check.check_lengths(lengths_repo(pages={"ja": over}))
        self.assertEqual(len(errors), 2)
        self.assertTrue(errors[0].startswith(f"docs/comparison.md:11: p: the ENCflow cell has {lim[1] + 2} visible "
                                             f"characters, over the limit of {lim[1]}"))
        self.assertTrue(errors[1].startswith(f"docs/comparison.md:11: p: the 備考 cell has {lim[3] + 1} visible "
                                             f"characters, over the limit of {lim[3]}"))

    def test_comparison_counts_link_text_only(self):
        lim = check.COMPARISON_LIMITS["en"]["| Model | Developer | Cost | Code | Notes |"][4]
        url = "https://example.com/" + "y" * 200
        ok = comparison_page("en", row1=f"| A | B | Free | Open | [{'x' * lim}]({url}) |")
        errors, _ = check.check_lengths(lengths_repo(pages={"en": ok}))
        self.assertEqual(errors, [])
        long = comparison_page("en", row1=f"| **A** | B | Free | Open | **{'x' * lim}** `z` |")
        errors, _ = check.check_lengths(lengths_repo(pages={"en": long}))
        self.assertEqual(len(errors), 1)
        self.assertIn(f"docs/en/comparison.md:5: A: the Notes cell has {lim + 2} visible", errors[0])

    def test_comparison_header_cells_and_missing_page(self):
        renamed = comparison_page("ja").replace("| プロセス |", "| 過程 |")
        extra = comparison_page("en", row2="| [p](users_guide/p.md) | Yes | X | note | extra |")
        root = lengths_repo(pages={"ja": renamed, "en": extra})
        errors, _ = check.check_lengths(root)
        self.assertEqual(errors, ["docs/comparison.md: expected one table with the header "
                                  "| プロセス | ENCflow | 同等以上を持つ代表 | 備考 |, found 0",
                                  "docs/en/comparison.md:11: 5 cells, while the header has 4"])
        (root / "docs" / "en" / "comparison.md").unlink()
        write(root, "docs/comparison.md", comparison_page("ja").replace("\n| **A** | B | C | D | short |\n", "\n"))
        errors, _ = check.check_lengths(root)
        self.assertEqual(errors, ["docs/comparison.md: no rows under the header | モデル | 開発元 | 費用 | コード | 備考 |",
                                  "docs/en/comparison.md: not found"])



def emphasis_repo(files):
    """{相対パス: 中身} の Markdown を置いた作業ディレクトリ(git の管理下でないので *.md を探す)"""
    root = Path(tempfile.mkdtemp())
    for rel, body in files.items():
        write(root, rel, body)
    return root


CLEAN_EMPHASIS = """\
# 見出し

これは**太字**です。**▶ 再生**を押し、**▶(再生)** の後に空白、「**時間刻み**」も太字になる。
<strong>▶(再生)</strong>を押す。the **ENC grid (default)**, which works.
コードスパン `**a)**b` と \\*\\*エスケープ\\*\\* は数えない。<!-- **c)**d -->

***

```fortran
x = a**(b)**c
```

| 列 | **値(m)** |
|---|---|
"""


class EmphasisTest(unittest.TestCase):
    def test_clean(self):
        errors, notes = check.check_emphasis(emphasis_repo({"README.md": CLEAN_EMPHASIS, "docs/en/a.md": "**fine** text\n"}))
        self.assertEqual(errors, [])
        self.assertIn("info: 2 Markdown file(s) checked", notes)

    def test_closing_after_parenthesis_is_reported(self):
        errors, _ = check.check_emphasis(emphasis_repo({"t/README.md": "手順\n4. **▶(再生)**を押す\n"}))
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("t/README.md:2: **▶(再生)** does not render as bold "
                                             "(the closing ** has ')' inside and 'を' outside)"))
        self.assertIn("<strong>…</strong>", errors[0])

    def test_opening_before_bracket_is_reported_on_the_first_line(self):
        errors, _ = check.check_emphasis(emphasis_repo({"a.md": "前の行\nこれは**「時間\n刻み」**です\n"}))
        self.assertEqual(len(errors), 1)
        self.assertIn("a.md:2: **「時間 刻み」**", errors[0])
        self.assertIn("the opening ** has '「' inside and 'は' outside", errors[0])
        self.assertIn("the closing ** has '」' inside and 'で' outside", errors[0])

    def test_symbol_after_opening_counts_as_punctuation(self):
        # CommonMark 0.31 counts symbols (S) as punctuation; GitHub's cmark-gfm does not. Both must render.
        errors, _ = check.check_emphasis(emphasis_repo({"a.md": "その**▶ 再生**を押す\n"}))
        self.assertEqual(len(errors), 1)
        self.assertIn("the opening ** has '▶' inside and 'の' outside", errors[0])

    def test_unpaired_delimiter(self):
        errors, _ = check.check_emphasis(emphasis_repo({"a.md": "**ok** and a ** stray\n"}))
        self.assertEqual(len(errors), 1)
        self.assertIn("a.md:1: an unpaired **", errors[0])

    def test_strong_failures_positions(self):
        src = "x\n\n**a(b)**c\n"
        (oi, oj, ci, cj, why), = check.strong_failures(src)
        self.assertEqual(src[oi:oj], "**")
        self.assertEqual(src[ci:cj], "**")
        self.assertEqual(src[oi:cj], "**a(b)**")


FIG_README = """\
# test/{name}

![配置](figs/setup.png)

```
![コードブロックの中の画像は数えない](other.png)
```

![結果](figs/result.png) と、外部の画像 ![x](https://example.org/x.png)
"""
FIG_SCRIPT = "F.save(fig, 'setup.png')\nF.save(fig, 'result.png')\n"


def testfigs_repo(cases):
    """cases: {ケース名: {相対パス: 中身}}。図の .png は中身を問わない"""
    root = Path(tempfile.mkdtemp())
    write(root, "test/Scripts/figlib.py", "")
    for name, files in cases.items():
        for rel, body in files.items():
            write(root, f"test/{name}/{rel}", body)
    return root


def fig_case(name="a", **override):
    files = {"README.md": FIG_README.format(name=name), "en/README.md": FIG_README.format(name=name),
             "figs/setup.png": "png", "figs/result.png": "png", "en/figs/setup.png": "png",
             "en/figs/result.png": "png", "Fig.py": FIG_SCRIPT}
    files.update(override)
    return {k: v for k, v in files.items() if v is not None}


class TestfigsTest(unittest.TestCase):
    def test_clean(self):
        errors, notes = check.check_testfigs(testfigs_repo({"a": fig_case(), "b": fig_case("b")}))
        self.assertEqual(errors, [])
        self.assertIn("info: 2 test case(s) checked", notes)

    def test_setup_and_result_figures_are_required(self):
        only_result = FIG_README.replace("figs/setup.png", "figs/result.png")
        only_setup = FIG_README.replace("figs/result.png", "figs/setup.png")
        errors, _ = check.check_testfigs(testfigs_repo({
            "a": fig_case("a", **{"README.md": only_result, "en/README.md": only_result}),
            "b": fig_case("b", **{"README.md": only_setup, "en/README.md": only_setup})}))
        self.assertEqual(errors, [
            "test/a/README.md embeds no setup figure (figs/setup*: the geometry and the conditions) "
            "(developer.md §35.19)",
            "test/b/README.md embeds no result figure (figs/* other than setup*) (developer.md §35.19)"])

    def test_svg_and_webp_figures(self):
        # 図の形式は拡張子で選ぶ(developer.md §34.10)。.svg・.webp も旧来の .png と同じに数える。ほかの形式は figs/ の外と同じ扱い
        readme = FIG_README.replace("figs/setup.png", "figs/setup.svg").replace("figs/result.png", "figs/result.webp")
        files = {"README.md": readme, "en/README.md": readme, "figs/setup.svg": "svg", "figs/result.webp": "webp",
                 "en/figs/setup.svg": "svg", "en/figs/result.webp": "webp",
                 "Fig.py": "F.save(fig, 'setup.svg')\nF.save(fig, 'result.webp')\n"}
        errors, _ = check.check_testfigs(testfigs_repo({"a": files}))
        self.assertEqual(errors, [])
        jpg = readme.replace("figs/result.webp", "figs/result.jpg")
        errors, _ = check.check_testfigs(testfigs_repo({"a": dict(files, **{"README.md": jpg, "en/README.md": jpg})}))
        self.assertIn("test/a/README.md:9: the image figs/result.jpg is not in figs/ of the case", errors[0])

    def test_images_outside_figs_and_missing_files(self):
        readme = FIG_README + "\n![旧図](fig_old.png)\n"
        errors, _ = check.check_testfigs(testfigs_repo({"a": fig_case(**{
            "README.md": readme, "figs/result.png": None, "en/figs/setup.png": None})}))
        self.assertEqual(len(errors), 3, errors)
        self.assertIn("test/a/README.md:9: figs/result.png does not exist", errors[0])
        self.assertIn("test/a/README.md:11: the image fig_old.png is not in figs/ of the case", errors[1])
        self.assertIn("test/a/en/README.md:3: figs/setup.png does not exist", errors[2])

    def test_english_figures_have_the_same_names(self):
        en = FIG_README.replace("figs/result.png", "figs/result_en.png")
        errors, _ = check.check_testfigs(testfigs_repo({"a": fig_case(**{"en/README.md": en,
                                                                        "en/figs/result_en.png": "png"})}))
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("en/README.md embeds ['result_en.png', 'setup.png'] from en/figs/, but README.md embeds "
                      "['result.png', 'setup.png']", errors[0])

    def test_the_script_names_each_figure(self):
        errors, _ = check.check_testfigs(testfigs_repo({"a": fig_case(**{"Fig.py": "F.save(fig, 'setup.png')\n"})}))
        self.assertEqual(errors, ["test/a/figs/result.png: no *.py of the case names result.png "
                                  "(the script that draws it) (developer.md §35.19)"])

    def test_missing_readmes(self):
        errors, _ = check.check_testfigs(testfigs_repo({"a": fig_case(**{"en/README.md": None})}))
        self.assertEqual(errors, ["test/a/en/README.md is missing (developer.md §35.19)"])

    def test_every_case_is_checked(self):
        # 調べないケースの一覧は置かない(developer.md §35.20)。以前の一覧のファイルが残っていても読まない
        root = testfigs_repo({"a": fig_case(), "b": {"README.md": "# b\n"}})
        write(root, "tools/consistency/testfigs_pending.txt", "b\n")
        errors, _ = check.check_testfigs(root)
        self.assertEqual(errors, ["test/b/en/README.md is missing (developer.md §35.19)"])


MATH_CLEAN = """\
# 数式

ブロックは次のとおりです。

```math
E = mc^2,\\qquad \\mathrm{sign}(x)
```

インラインは $`a_b = c`$ と $`x`$、ドル記号は \\$5、コードの `$HOME` と `$$` は数式でない。
<!-- コメントの中の $x$ も数えない -->

| 量 | 式 |
|---|---|
| 大きさ | $`\\lvert \\mathbf v\\rvert`$ |

文の中の $`|\\mathbf v|`$ はよい。

```sh
echo $PATH $$
  ```math
  x
  ```
```
"""


class MathTest(unittest.TestCase):
    def errors(self, files):
        return check.check_math(emphasis_repo(files))

    def test_clean(self):
        errors, notes = self.errors({"README.md": MATH_CLEAN, "docs/en/a.md": "$`x`$\n"})
        self.assertEqual(errors, [])
        self.assertTrue(notes[0].startswith("info: 2 Markdown file(s) checked"))

    def test_dollar_forms(self):
        errors, _ = self.errors({"a.md": "前\n\n$$E = mc^2$$\n\n値は $x$ で、\\$ はよい\n"})
        self.assertEqual(len(errors), 2, errors)          # 同じ行の同じ誤りは 1 回だけ報告する
        self.assertTrue(errors[0].startswith("a.md:3: $$ … $$ (GitHub reads the inside as Markdown first"))
        self.assertTrue(errors[1].startswith("a.md:5: a bare $ (GitHub reads $ … $ as Markdown first)"))
        self.assertTrue(errors[0].endswith("(developer.md §34.2)"))

    def test_inline_formula_on_one_line_and_closed(self):
        errors, _ = self.errors({"a.md": "式 $`a +\nb`$ と $`c` と\n"})
        self.assertEqual(errors, [
            "a.md:1: an inline formula $`…`$ spans lines; keep it on one line (developer.md §34.2)",
            "a.md:2: an inline formula $`… is not closed with `$ (developer.md §34.2)"])

    def test_indented_math_fence(self):
        src = "- 項目\n\n  ```math\n  x\n  ```\n\n- 次\n"
        errors, _ = self.errors({"a.md": src})
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("a.md:3: an indented ```math fence (inside a list item)"))

    def test_operatorname(self):
        errors, _ = self.errors({"a.md": "```math\n\\operatorname{sign}(x)\n```\n\n文 $`\\operatorname{erfc}`$\n"})
        self.assertEqual([e.split(":")[1] for e in errors], ["2", "5"])
        self.assertIn("write \\mathrm{…}", errors[0])

    def test_pipe_in_a_table_formula(self):
        errors, _ = self.errors({"a.md": "| a | b |\n|---|---|\n| x | $`|v|`$ と $`\\|v\\|`$ |\n"})
        self.assertEqual(errors, ["a.md:3: | in a formula splits the table cell; write \\lvert … \\rvert "
                                  "(\\Vert for a norm) (developer.md §34.2)"])

    def test_formula_in_a_heading(self):
        src = ("### 3.3 辺の有効重力 $`g_e`$(`correct_ge`)\n本文の $`g_e`$ はよい\n\n"
               "## コードの `` $`x`$ `` と \\$`x` は数式でない\n\n## θ は文字で書く\n\n```\n## $`x`$\n```\n")
        errors, _ = self.errors({"a.md": src})
        self.assertEqual(errors, ["a.md:1: a formula $`…`$ in a heading (GitHub keeps it in the heading's id and "
                                  "VS Code drops it, so a link to the heading works in only one of them); write the "
                                  "symbol as a letter (θ) or in words, and the formula in the body (developer.md §34.2)"])

    def test_internal_records_are_skipped(self):
        bad = "$x$ と $$y$$\n"
        errors, notes = self.errors({"docs/developer/001.md": bad, "docs/handoff/x.md": bad,
                                     "docs/foo_plan.md": bad, "docs/bar_design.md": bad, "docs/x/foo_plan.md": bad})
        self.assertEqual([e.split(":")[0] for e in errors], ["docs/x/foo_plan.md"] * 2)
        self.assertTrue(notes[0].startswith("info: 1 Markdown file(s) checked"))


DATES_JA = """\
# 章

今の挙動を現在形で書く。コードの `2026-11-05` と<!-- 2026-11-05 -->コメントは数えない。行をまたぐコードスパン `a
2026-11-05` も数えない。

```
save_version = 2026-11-05
```

| 名前 | 既定 | 説明 |
|---|---|---|
| a | 1/3 | 0 = 4 近傍(以前の既定) |

## 9. 結果が変わった変更(以前の版と比べるとき)

| 日付 | 変わったこと |
|---|---|
| 2026-11-05 | 既定を 1/3 に |

### 9.1 小節も表の節に含む

2026-11-04 の行の補足。

## 参考文献

[^1]: Doe, J. (2020): Title, published 2020-01-31.
"""

DATES_EN = """\
# Chapter

The current behaviour in the present tense; `2026-11-05` in code is not counted.

## Changes that altered results (for comparing with earlier versions)

| Date | What changed |
|---|---|
| 2026-11-05 | default to 1/3 |

## References

[^1]: Doe, J. (2020-01-31): Title.
"""


class DatesTest(unittest.TestCase):
    def test_clean(self):
        errors, notes = check.check_dates(emphasis_repo({
            "docs/users_guide/a.md": DATES_JA, "docs/en/users_guide/a.md": DATES_EN, "docs/users_guide.md": "# 目次\n",
            "docs/developer/001.md": "2026-11-05 の記録\n",          # ユーザーガイドの外は調べない
            "docs/users_guide/x/b.md": "2026-11-05\n",               # 章・解説のページの下のフォルダも調べない
            "README.md": "2026-11-05\n"}))
        self.assertEqual(errors, [])
        self.assertEqual(notes, ["info: 3 users-guide page(s) checked"])

    def test_dates_in_the_body_are_reported(self):
        src = ("# 章\n\n2026-11-05 から既定。\n\n| a | 1/3 | 0 = 4 近傍(2026-11-05 より前の既定) |\n\n"
               "## 9. 結果が変わった変更(以前の版と比べるとき)\n\n| 2026-11-05 | x |\n\n"
               "## 参考文献\n\n2026-11-03 の変更より前は\n")
        errors, _ = check.check_dates(emphasis_repo({"docs/en/users_guide.md": src}))
        self.assertEqual([e.split(": a date")[0] for e in errors],
                         ["docs/en/users_guide.md:3", "docs/en/users_guide.md:5", "docs/en/users_guide.md:13"])
        self.assertTrue(errors[0].endswith("(developer.md §35.36)"))

    def test_the_table_section_ends_at_the_same_or_a_shallower_heading(self):
        src = ("## 結果が変わった変更\n\n### 小節\n\n2026-11-05\n\n# 次の章\n\n2026-11-05\n\n"
               "### Changes that altered results (for comparing with earlier versions)\n\n2026-11-05\n\n"
               "#### 深い小節\n\n2026-11-05\n\n### 次\n\n2026-11-05\n")
        self.assertEqual(check.guide_date_lines(src), [9, 21])

    def test_headings_footnotes_and_fences(self):
        # 表の節の外の見出しの行の日付は報告する。脚注の定義の行は除くが、脚注を参照する本文の行は調べる。
        # 字下げしたフェンス(箇条の中)と ~~~ のフェンスの中は除く
        src = ("## 2026-11-05 の変更\n\n本文[^1] 2026-11-05\n\n[^1]: Doe (2020-01-31)\n\n"
               "- 項目\n\n  ```text\n  2026-11-05\n  ```\n\n~~~\n2026-11-05\n~~~\n")
        self.assertEqual(check.guide_date_lines(src), [1, 3])

    def test_only_whole_dates_count(self):
        self.assertEqual(check.guide_date_lines("id x2026-11-05、2026-11-0512、1826-11-05、2026-11\n"), [])
        self.assertEqual(check.guide_date_lines("(2026-11-05)と 1999-01-01。\n"), [1])


UC_JA = """\
# 用途集

[目次へ](../users_guide.md)

- 前置きの箇条は項目に数えない

## 分野A

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [現象a](#uc-a) | [章x](x.md)+[章y](y.md#節) | [ex1](../../examples/ex1/README.md)<br>[t1](../../test/t1/README.md) |
| [現象b](#uc-b) | [章x](x.md) | — |
| [現象c](#uc-c) | 未対応 | — |

**要点**

<a id="uc-a"></a>**現象a の長い名前**
- 箇条 1
  続きの行
- 箇条 2

<a id="uc-b"></a>**現象b**
- [現象a](#uc-a)と組み合わせる

<a id="uc-c"></a>**現象c**
- 予定なし

## 分野B

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [別の名前の現象a](#uc-a) | [章x](x.md) | [ex1](../../examples/ex1/README.md) |
| [現象d](#uc-d) | [章z](z.md) | — |

<a id="uc-d"></a>**現象d**
- d
"""

UC_EN = """\
# Use cases

## Field A

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Phenomenon a](#uc-a) | [Chapter x](x.md) + [Chapter y](y.md#section) | [ex1](../../../examples/ex1/en/README.md)<br>[t1](../../../test/t1/en/README.md) |
| [Phenomenon b](#uc-b) | [Chapter x](x.md) | — |
| [Phenomenon c](#uc-c) | Not supported | — |

<a id="uc-a"></a>**Phenomenon a**
- one
- two

<a id="uc-b"></a>**Phenomenon b**
- with [a](#uc-a)

<a id="uc-c"></a>**Phenomenon c**
- Not planned

## Field B

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Phenomenon a by another name](#uc-a) | [Chapter x](x.md) | [ex1](../../../examples/ex1/en/README.md) |
| [Phenomenon d](#uc-d) | [Chapter z](z.md) | — |

<a id="uc-d"></a>**Phenomenon d**
- d
"""

GUIDE_JA = """\
# ユーザーガイド

## やりたいことから引く

| やりたいこと | 使う章 |
|---|---|
| [現象a](users_guide/usecases.md#uc-a) | [章x](users_guide/x.md)+[章y](users_guide/y.md#節) |
| 作業 | [章z](users_guide/z.md) |

## 次の節
"""

GUIDE_EN = """\
# User's guide

## Finding features by task

| What you want to do | Chapters |
|---|---|
| [Phenomenon a](users_guide/usecases.md#uc-a) | [Chapter x](users_guide/x.md) + [Chapter y](users_guide/y.md#section) |
| A task | [Chapter z](users_guide/z.md) |
"""


def usecases_repo(ja=UC_JA, en=UC_EN, guide_ja=GUIDE_JA, guide_en=GUIDE_EN):
    root = Path(tempfile.mkdtemp())
    write(root, "docs/users_guide/usecases.md", ja)
    write(root, "docs/en/users_guide/usecases.md", en)
    write(root, "docs/users_guide.md", guide_ja)
    write(root, "docs/en/users_guide.md", guide_en)
    return root


def line_of(text, marker):
    """marker を含む最初の行の番号(1 始まり)"""
    return next(i for i, line in enumerate(text.split("\n"), 1) if marker in line)


class UsecasesTest(unittest.TestCase):
    JA = "docs/users_guide/usecases.md"

    def errors(self, **kw):
        return check.check_usecases(usecases_repo(**kw))[0]

    def test_clean(self):
        errors, notes = check.check_usecases(usecases_repo())
        self.assertEqual(errors, [])
        self.assertIn(f"info: {self.JA}: 5 rows (1 not supported), 4 key-point items linked", notes)

    def test_lengths_are_counted_as_displayed(self):
        lim = check.UC_LIMITS["ja"]
        ok = UC_JA.replace("[章x](x.md) | — |", "[" + "あ" * lim["chapters"] + "](x.md) | — |")
        self.assertEqual(self.errors(ja=ok), [])
        long_cell = UC_JA.replace("[章x](x.md) | — |", "[" + "あ" * (lim["chapters"] + 1) + "](x.md) | — |")
        errors = self.errors(ja=long_cell)
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith(f"{self.JA}:{line_of(UC_JA, '[現象b](#uc-b)')}: uc-b: the chapters "
                                             f"cell has {lim['chapters'] + 1} characters, over the limit of "
                                             f"{lim['chapters']}"))
        long_line = UC_JA.replace("[t1](", "[" + "t" * (lim["examples"] + 1) + "](")
        errors = self.errors(ja=long_line)
        self.assertEqual(len(errors), 1)
        self.assertIn("uc-a: a line of the examples cell has", errors[0])
        long_bullet = UC_JA.replace("- 箇条 2\n", "- " + "い" * (lim["bullet"] + 1) + "\n")
        errors = self.errors(ja=long_bullet)
        self.assertEqual(len(errors), 1)
        self.assertIn(f"usecases.md:{line_of(UC_JA, '- 箇条 2')}: uc-a: a bullet has", errors[0])

    def test_examples_one_per_line(self):
        inline = UC_JA.replace("[ex1](../../examples/ex1/README.md)<br>[t1]", "[ex1](../../examples/ex1/README.md)・[t1]")
        errors = self.errors(ja=inline, en=UC_EN.replace(")<br>[t1]", "), [t1]"))
        self.assertEqual(len(errors), 2)
        self.assertTrue(all("lists one link to an example or a test per line, separated by <br>" in e
                            for e in errors))
        prose = UC_JA.replace("| [章x](x.md) | — |", "| [章x](x.md) | (例題 ex1 を参照) |")
        self.assertTrue(any("uc-b: the examples cell lists one link" in e for e in self.errors(ja=prose)))
        self.assertEqual(self.errors(ja=UC_JA.replace(")<br>[t1]", ") <br/> [t1]")), [])

    def test_rows_and_items_correspond(self):
        errors = self.errors(ja=UC_JA.replace("| [現象b](#uc-b) |", "| [現象b](#uc-q) |"))
        self.assertTrue(any("#uc-q has no key-point item" in e for e in errors))
        self.assertTrue(any("the item uc-b is not linked from the table of its section" in e for e in errors))
        errors = self.errors(ja=UC_JA.replace('<a id="uc-b"></a>**現象b**', '<a id="uc-a"></a>**現象b**'))
        self.assertTrue(any("the item id uc-a is defined 2 times" in e for e in errors))
        errors = self.errors(ja=UC_JA.replace("[現象a](#uc-a)と", "[現象z](#uc-z)と"))
        self.assertEqual(errors, [f"{self.JA}:{line_of(UC_JA, '[現象a](#uc-a)と')}: the link #uc-z points to no item"])
        twice = UC_JA.replace("| [現象b](#uc-b) |", "| [現象b](#uc-a) |")
        self.assertTrue(any("#uc-a is linked from another row of this table too" in e for e in self.errors(ja=twice)))
        # 分野B の行が分野A の項目にリンクするのはよいが、項目は自分の節の行からもリンクされる
        only_b = UC_JA.replace("| [現象d](#uc-d) | [章z](z.md) | — |\n", "")
        self.assertTrue(any("the item uc-d is not linked from the table of its section" in e
                            for e in self.errors(ja=only_b)))

    def test_unsupported_rows(self):
        with_example = UC_JA.replace("| 未対応 | — |", "| 未対応 | [ex1](../../examples/ex1/README.md) |")
        self.assertTrue(any("uc-c: a phenomenon that is not supported has — as its examples" in e
                            for e in self.errors(ja=with_example)))
        lines = UC_JA.split("\n")
        b, c = line_of(UC_JA, "[現象b](#uc-b) |") - 1, line_of(UC_JA, "[現象c](#uc-c) |") - 1
        lines[b], lines[c] = lines[c], lines[b]
        en_lines = UC_EN.split("\n")
        eb, ec = line_of(UC_EN, "[Phenomenon b](#uc-b) |") - 1, line_of(UC_EN, "[Phenomenon c](#uc-c) |") - 1
        en_lines[eb], en_lines[ec] = en_lines[ec], en_lines[eb]
        errors = self.errors(ja="\n".join(lines), en="\n".join(en_lines))
        self.assertEqual(len(errors), 2)
        self.assertTrue(all("uc-b: put the rows marked" in e for e in errors))
        errors = self.errors(ja=UC_JA.replace("| 未対応 | — |", "| なし | — |"))
        self.assertTrue(any("uc-c: the chapters cell has no link to a chapter (or write '未対応'" in e for e in errors))

    def test_bullets_and_stray_lines(self):
        four = UC_JA.replace("- 箇条 2\n", "- 箇条 2\n- 3\n- 4\n")
        self.assertTrue(any("uc-a: 4 bullets; write 1 to 3" in e for e in self.errors(ja=four)))
        none = UC_JA.replace("<a id=\"uc-b\"></a>**現象b**\n- [現象a](#uc-a)と組み合わせる\n",
                             "<a id=\"uc-b\"></a>**現象b**\n\n文\n")
        self.assertTrue(any("uc-b: 0 bullets" in e for e in self.errors(ja=none)))
        prose = UC_JA.replace("- 箇条 2\n", "- 箇条 2\n段落の文\n")
        no = line_of(UC_JA, "- 箇条 2") + 1
        self.assertTrue(any(f":{no}: a key-point item holds only bullets" in e for e in self.errors(ja=prose)))
        heading = UC_JA.replace('<a id="uc-b"></a>**現象b**', '<a id="uc-b"></a>**現象b** の補足')
        self.assertTrue(any('an item line is <a id="uc-…"></a>**name** and nothing else' in e
                            for e in self.errors(ja=heading)))

    def test_header_and_cells(self):
        errors = self.errors(ja=UC_JA.replace("| 現象 | 使う章 | 例題・検証 |", "| 現象 | 使う機能 | 設定の要点 |", 1))
        self.assertTrue(any("the table header '| 現象 | 使う機能 | 設定の要点 |' is not" in e for e in errors))
        planned = UC_JA + "\n## 計画中\n\n| 現象 | 今できること | 予定 |\n|---|---|---|\n| 風 | なし | 足す |\n"
        self.assertTrue(any("the table header '| 現象 | 今できること | 予定 |' is not" in e
                            for e in self.errors(ja=planned)))
        errors = self.errors(ja=UC_JA.replace("| [現象b](#uc-b) |", "| 現象b |"))
        self.assertTrue(any("the phenomenon cell is one link [name](#uc-…)" in e for e in errors))
        errors = self.errors(ja=UC_JA.replace("| [章x](x.md) | — |", "| [章x](x.md) | — | 余分 |"))
        self.assertTrue(any("a row has 4 cells" in e for e in errors))

    def test_english_mirror_lists_the_same_rows_and_links(self):
        renamed = UC_EN.replace("| [Phenomenon a](#uc-a)", "| [Phenomenon A](#uc-a)")
        self.assertEqual(self.errors(en=renamed, guide_en=GUIDE_EN.replace("[Phenomenon a]", "[Phenomenon A]")), [])
        lines = UC_EN.split("\n")
        i = line_of(UC_EN, "| [Phenomenon a](#uc-a)") - 1
        lines[i], lines[i + 1] = lines[i + 1], lines[i]
        errors = self.errors(en="\n".join(lines))
        self.assertTrue(any("the rows differ from docs/users_guide/usecases.md from row 1" in e for e in errors))
        other = UC_EN.replace("examples/ex1/en/README.md)<br>", "examples/ex2/en/README.md)<br>")
        errors = self.errors(en=other)
        self.assertEqual(len(errors), 1)
        self.assertIn("uc-a: the chapters or examples it links to differ", errors[0])
        supported = UC_EN.replace("| Not supported | — |", "| [Chapter z](z.md) | — |")
        self.assertTrue(any("the rows differ from docs/users_guide/usecases.md from row 3" in e
                            for e in self.errors(en=supported)))

    def test_part_one_table(self):
        errors = self.errors(guide_ja=GUIDE_JA.replace("[現象a](users_guide", "[現象A](users_guide"))
        self.assertEqual(len(errors), 1)
        self.assertIn("uc-a: the name '現象A' differs from '現象a' / '別の名前の現象a'", errors[0])
        other_row = GUIDE_JA.replace("| [現象a](users_guide/usecases.md#uc-a) | [章x](users_guide/x.md)+[章y](users_guide/y.md#節) |",
                                     "| [別の名前の現象a](users_guide/usecases.md#uc-a) | [章x](users_guide/x.md) |")
        self.assertEqual(self.errors(guide_ja=other_row), [])
        errors = self.errors(guide_ja=GUIDE_JA.replace("+[章y](users_guide/y.md#節)", ""))
        self.assertEqual(len(errors), 1)
        self.assertIn("uc-a: the chapters differ from the row of the use-case page", errors[0])
        errors = self.errors(guide_ja=GUIDE_JA.replace("#uc-a)", "#uc-q)"))
        self.assertTrue(any("uc-q is not a supported row of docs/users_guide/usecases.md" in e for e in errors))
        self.assertTrue(any("the use-case rows of 'Finding features by task'" in e for e in errors))
        unsupported = GUIDE_JA.replace("[現象a](users_guide/usecases.md#uc-a)", "[現象c](users_guide/usecases.md#uc-c)")
        self.assertTrue(any("uc-c is not a supported row" in e for e in self.errors(guide_ja=unsupported)))
        many = GUIDE_JA.replace("| 作業 |", "| 作業 | [章z](users_guide/z.md) |\n| 作業 |" * check.GUIDE_TASK_ROWS, 1)
        self.assertTrue(any("rows, over 20" in e for e in self.errors(guide_ja=many)))
        errors = self.errors(guide_en=GUIDE_EN.replace("## Finding features by task", "## Other"))
        self.assertIn("docs/en/users_guide.md: the section '## Finding features by task' not found", errors)

    def test_missing_page(self):
        root = usecases_repo()
        (root / "docs" / "en" / "users_guide" / "usecases.md").unlink()
        errors, _ = check.check_usecases(root)
        self.assertEqual(errors, ["docs/en/users_guide/usecases.md: not found"])

    def test_resolve_links_and_mirror_key(self):
        self.assertEqual(check.resolve_links("[a](x.md#s)+[b](../c.md)・[d](#uc-d)", "docs/users_guide"),
                         "[a](docs/users_guide/x.md#s)+[b](docs/c.md)・[d](#uc-d)")
        self.assertEqual(check.mirror_key("docs/en/users_guide/x.md"), "docs/users_guide/x.md")
        self.assertEqual(check.mirror_key("examples/ex1/en/README.md"), "examples/ex1/README.md")
        self.assertEqual(check.mirror_key("bmi/README.en.md"), "bmi/README.md")
        self.assertEqual(check.visible("[章](a.md)+<strong>**b**</strong> `c`"), "章+b c")


VAL_JA = """\
# 検証の一覧

| 列 | 前置きの表は調べない |
|---|---|
| a | — |

## 分野ごとのまとめ

| 分野 | 解析解・理論 | 実験・現地観測 |
|---|---|---|
| [1. 分野A](#1-分野a) | ダム破壊 | 水路の実験 |
| [2. 分野B](#2-分野b) | 移流 | まだない |

## 1. 分野A

分野の要点。

### 解析解・理論と比べる

| 対象 | 比べる相手 | 合い方 | ケース |
|---|---|---|---|
| ダム破壊 | 解析解 | 1 % 以内 | [test/t1](../test/t1/README.md)<br>[e1](../examples/e1/README.md) |
| 段落ち | 理論 | 2 % 以内 | [benchmark/b1](../examples/benchmark/b1/README.md) |

### 実験・現地観測と比べる

| 対象 | 比べる相手 | 合う所 | 合わない所 | ケース |
|---|---|---|---|---|
| 水路の流れ | 実験 | 水深 | 先端が遅れる | [e1](../examples/e1/detail.md) |

### 理論とも計測とも比べていないもの

保存則や性質だけを確かめるケースです。

- [test/t2](../test/t2/README.md) — 水量が保たれる

## 2. 分野B

### 解析解・理論と比べる

| 対象 | 比べる相手 | 合い方 | ケース |
|---|---|---|---|
| 移流 | 解析解 | 一致 | [test/t1](../test/t1/README.md) |

### 実験・現地観測と比べる

まだありません。

### 理論とも計測とも比べていないもの

- [e2](../examples/e2/README.md) — 流域の洪水
"""

VAL_EN = """\
# Verification and validation

## Summary by field

| Field | Analytical solutions and theory | Experiments and field observations |
|---|---|---|
| [1. Field A](#1-field-a) | Dam break | Flume |
| [2. Field B](#2-field-b) | Advection | None yet |

## 1. Field A

### Compared with analytical solutions and theory

| Subject | Compared with | Agreement | Cases |
|---|---|---|---|
| Dam break | Analytical solution | Within 1 % | [test/t1](../../test/t1/en/README.md)<br>[e1](../../examples/e1/en/README.md) |
| Drop | Theory | Within 2 % | [benchmark/b1](../../examples/benchmark/b1/en/README.md) |

### Compared with experiments and field observations

| Subject | Compared with | What agrees | What does not agree | Cases |
|---|---|---|---|---|
| Flow in a flume | Experiment | Depth | The front lags | [e1](../../examples/e1/en/detail.md) |

### Compared with neither

- [test/t2](../../test/t2/en/README.md) — Water volume is conserved

## 2. Field B

### Compared with analytical solutions and theory

| Subject | Compared with | Agreement | Cases |
|---|---|---|---|
| Advection | Analytical solution | Equal | [test/t1](../../test/t1/en/README.md) |

### Compared with experiments and field observations

None yet.

### Compared with neither

- [e2](../../examples/e2/en/README.md) — Flood of a catchment
"""

VAL_CASES = ("test/t1", "test/t2", "examples/e1", "examples/e2", "examples/benchmark", "examples/benchmark/b1",
             "test/Scripts", "examples/List_samples")


def validation_repo(ja=VAL_JA, en=VAL_EN, extra=()):
    root = Path(tempfile.mkdtemp())
    write(root, "docs/validation.md", ja)
    write(root, "docs/en/validation.md", en)
    for case in (*VAL_CASES, *extra):
        write(root, f"{case}/README.md", "x")
        write(root, f"{case}/en/README.md", "x")
    write(root, "examples/e1/detail.md", "x")
    write(root, "examples/e1/en/detail.md", "x")
    write(root, "test/t1/data/README.md", "ケースの中のデータの説明はケースに数えない")
    (root / "test" / "no_readme").mkdir()
    return root


class ValidationTest(unittest.TestCase):
    JA, EN = "docs/validation.md", "docs/en/validation.md"

    def errors(self, **kw):
        return check.check_validation(validation_repo(**kw))[0]

    def one(self, marker, fragment, source=VAL_JA, **kw):
        """誤りが 1 つだけで、marker の行を指し、fragment を含む"""
        errors = self.errors(**kw)
        self.assertEqual(len(errors), 1, errors)
        rel = self.JA if source is VAL_JA else self.EN
        self.assertTrue(errors[0].startswith(f"{rel}:{line_of(source, marker)}: "), errors[0])
        self.assertIn(fragment, errors[0])
        self.assertIn("developer.md §215", errors[0])

    def test_clean(self):
        errors, notes = check.check_validation(validation_repo())
        self.assertEqual(errors, [])
        self.assertIn(f"info: {self.JA}: 2 fields, 3 rows compared with theory, 1 with experiments or observations, "
                      "2 cases compared with neither", notes)

    def test_real_repository_is_clean(self):
        errors, _ = check.check_validation(Path(check.__file__).resolve().parents[2])
        self.assertEqual(errors, [])

    def test_cases_to_cover(self):
        self.assertEqual(check.validation_cases(validation_repo()),
                         ["test/t1", "test/t2", "examples/benchmark/b1", "examples/e1", "examples/e2"])

    def test_missing_case(self):
        errors = self.errors(extra=("examples/new", "examples/benchmark/b2"))
        self.assertEqual([e.partition(" is missing. ")[0] for e in errors],
                         [f"{rel}: examples/{c}" for rel in (self.JA, self.EN) for c in ("benchmark/b2", "new")])
        self.assertIn("'理論とも計測とも比べていないもの' (developer.md §215)", errors[0])

    def test_table_and_list_exclude_each_other(self):
        twice = "- [test/t2](../test/t2/README.md) — 水量が保たれる\n"
        ja = VAL_JA.replace(twice, twice + "- [e1](../examples/e1/README.md) — もう 1 つ\n")
        en_item = "- [test/t2](../../test/t2/en/README.md) — Water volume is conserved\n"
        en = VAL_EN.replace(en_item, en_item + "- [e1](../../examples/e1/en/README.md) — another\n")
        errors = self.errors(ja=ja, en=en)
        self.assertEqual(len(errors), 2)
        self.assertIn(f"{self.JA}:{line_of(ja, 'もう 1 つ')}: examples/e1 is in a table (line "
                      f"{line_of(ja, '| ダム破壊 | 解析解 |')}) and also listed as", errors[0])
        errors = self.errors(ja=VAL_JA.replace(twice, twice * 2), en=VAL_EN.replace(en_item, en_item * 2))
        self.assertEqual(len(errors), 2)
        self.assertIn(f"test/t2 is already listed at line {line_of(VAL_JA, twice.strip())}", errors[0])

    def test_cells_are_filled_and_short(self):
        for blank in ("", "—", "なし"):
            self.one("| 水路の流れ |", "the cell '合わない所' is empty",
                     ja=VAL_JA.replace("| 先端が遅れる |", f"| {blank} |"))
        limit = check.VAL_LIMITS["ja"][1][3]
        link = "[測](https://example.org/)"      # リンクは表示の文字だけを数える
        self.assertEqual(self.errors(ja=VAL_JA.replace("先端が遅れる", link + "あ" * (limit - 1))), [])
        self.one("| 水路の流れ |", f"the cell '合わない所' has {limit + 1} visible characters, over the limit of {limit}",
                 ja=VAL_JA.replace("先端が遅れる", link + "あ" * limit))
        limit = check.VAL_LIMITS["en"][2]
        self.one("- [test/t2]", f"the description of test/t2 has {limit + 1} visible characters", source=VAL_EN,
                 en=VAL_EN.replace("Water volume is conserved", "x" * (limit + 1)))
        errors = self.errors(ja=VAL_JA.replace("| 段落ち | 理論 |", "| 段落ち |"))
        self.assertTrue(any("a row has 3 cells; this table has 4 columns" in e for e in errors))

    def test_links_to_the_cases(self):
        errors = self.errors(ja=VAL_JA.replace("README.md)<br>[e1]", "README.md)・[e1]"))
        self.assertTrue(errors[0].startswith(f"{self.JA}:{line_of(VAL_JA, '| ダム破壊 | 解析解 |')}: "))
        self.assertIn("is not one link [name](page of the case); list one link per line, separated by <br>", errors[0])
        self.one("| ダム破壊 | 解析解 |", "the link to test/t1 reads 't1'; write 'test/t1'",
                 ja=VAL_JA.replace("[test/t1](../test/t1/README.md)<br>", "[t1](../test/t1/README.md)<br>"))
        self.one("| 段落ち |", "../examples/benchmark/b1/x.md does not exist",
                 ja=VAL_JA.replace("benchmark/b1/README.md", "benchmark/b1/x.md"))
        self.one("| Drop |", "is not the English page of the case", source=VAL_EN,
                 en=VAL_EN.replace("benchmark/b1/en/README.md", "benchmark/b1/README.md"))
        errors = self.errors(ja=VAL_JA.replace("[benchmark/b1](../examples/benchmark/b1/README.md)",
                                               "[benchmark](../examples/benchmark/README.md)"))
        self.assertIn("../examples/benchmark/README.md is not a page of a test or example case", errors[0])

    def test_list_items(self):
        errors = self.errors(ja=VAL_JA.replace(" — 流域の洪水", ": 流域の洪水"))
        self.assertIn(f"{self.JA}:{line_of(VAL_JA, '流域の洪水')}: an item of '理論とも計測とも比べていないもの' is",
                      errors[0])
        self.assertTrue(any("examples/e2 is missing" in e for e in errors))

    def test_headings_of_a_field(self):
        self.one("## 2. 分野B", "'2. 分野B': nothing under '実験・現地観測と比べる'",
                 ja=VAL_JA.replace("まだありません。\n", ""))
        self.one("## 2. 分野B", "'2. 分野B' lacks the heading '実験・現地観測と比べる'",
                 ja=VAL_JA.replace("### 実験・現地観測と比べる\n\nまだありません。\n\n", ""))
        errors = self.errors(ja=VAL_JA.replace("### 実験・現地観測と比べる\n\nまだ", "### 実験と比べる\n\nまだ"))
        self.assertIn("the headings of a field are, once each and in this order, '解析解・理論と比べる', "
                      "'実験・現地観測と比べる', '理論とも計測とも比べていないもの'; found '実験と比べる'", errors[0])
        swapped = VAL_JA.replace("まだありません。\n", "まだありません。\n\n### 解析解・理論と比べる\n")
        self.assertTrue(any("once each and in this order" in e for e in self.errors(ja=swapped)))
        empty = VAL_JA.replace("- [e2](../examples/e2/README.md) — 流域の洪水\n", "").replace(
            "| 移流 | 解析解 | 一致 | [test/t1](../test/t1/README.md) |",
            "| 移流 | 解析解 | 一致 | [e2](../examples/e2/README.md) |")
        self.assertTrue(any("'2. 分野B': no case under '理論とも計測とも比べていないもの'; remove the heading" in e
                            for e in self.errors(ja=empty)))

    def test_table_headers(self):
        errors = self.errors(ja=VAL_JA.replace("| 合い方 |", "| 結果 |"))
        self.assertTrue(any("the table header '| 対象 | 比べる相手 | 結果 | ケース |' is not '| 対象 | 比べる相手 | 合い方 | "
                            "ケース |'" in e for e in errors))
        self.one("分野の要点。", "tables go under the first two headings of a field",
                 ja=VAL_JA.replace("分野の要点。\n", "| 余分 |\n|---|\n"))

    def test_summary_table_lists_the_fields(self):
        errors = self.errors(ja=VAL_JA.replace("| [2. 分野B](#2-分野b) | 移流 | まだない |\n", ""))
        self.assertEqual(len(errors), 1)
        self.assertIn("should list the numbered sections, one row each and in order", errors[0])

    def test_english_page_lists_the_same_cases_in_the_same_order(self):
        lines = VAL_EN.split("\n")
        i = line_of(VAL_EN, "| Dam break | Analytical solution |") - 1
        lines[i], lines[i + 1] = lines[i + 1], lines[i]
        self.one("| Dam break | Analytical solution |",
                 "'1. Field A', 'Compared with analytical solutions and theory': entry 1 should be test/t1, "
                 "examples/e1, as in docs/validation.md", source=VAL_EN, en="\n".join(lines))
        extra = "| Drop 2 | Theory | Equal | [benchmark/b1](../../examples/benchmark/b1/en/README.md) |\n"
        self.assertTrue(any("entry 3 should be nothing more" in e
                            for e in self.errors(en=VAL_EN.replace("| Drop |", extra + "| Drop |"))))
        cut = VAL_EN[:VAL_EN.index("## 2. Field B")].replace("| [2. Field B](#2-field-b) | Advection | None yet |\n", "")
        errors = self.errors(en=cut)
        self.assertTrue(any("1 numbered sections, while docs/validation.md has 2" in e for e in errors))
        self.assertTrue(any("examples/e2 is missing" in e for e in errors))

    def test_missing_page(self):
        root = validation_repo()
        (root / self.EN).unlink()
        self.assertEqual(check.check_validation(root)[0], [f"{self.EN}: not found"])


DEPS_MAKEFILE = """\
include ../make.inc
PAR_OBJ\t= m_parallel_$(MODE).o
LIBOBJS\t= m_a.o m_a_sub.o m_b.o \\
\t  m_c.o $(PAR_OBJ)
OBJS\t= main.o $(LIBOBJS)
MPIID\t:= _$(shell $(FRT) -show)
$(TARGET): $(OBJS)
\t$(FRT) -o $@ $(OBJS)
$(OBJS): $(MODESTAMP) ../make.inc
# コメントの行は読まない m_b.o: m_a.o
main.o: m_a.o
m_a.o: m_b.o \\
\tm_c.o $(PAR_OBJ)   # 行末のコメント
m_b.o:
m_a_sub.o: m_a.o m_c.o
$(PAR_OBJ):
.SUFFIXES: .o .f90
.f90.o:
\t$(FRT) -c $(FFLAGS) $<
"""

DEPS_SOURCES = {
    "main.f90": "program main\n  use m_a\n  call s()\nend program\n",
    "m_a.f90": """\
module m_a
  use, intrinsic :: iso_fortran_env, only : real64
  use M_B, only : x          ! 大文字と only
  use :: m_c
  use m_parallel
  use omp_lib                ! src にないモジュールは数えない
  implicit none
  logical :: use_x = .false.
  interface
    module subroutine s()
    end subroutine
  end interface
contains
  subroutine t()
    ! use m_comment は読まない
    print *, "stop; use m_string", &
        use_x; use_x = .true.
  end subroutine
end module m_a
""",
    "m_a_sub.f90": "submodule (m_a) m_a_sub\n  use m_c\ncontains\n  module procedure s\n  end procedure\nend submodule\n",
    "m_b.f90": "module m_b\n  integer :: x\nend module\n",
    "m_c.f90": "module m_c\nend module\n",
    "m_parallel_serial.f90": "module m_parallel\n  use omp_lib\nend module\n",
    "m_parallel_mpi.f90": "module m_parallel\n  use mpi_f08\nend module\n",
}


def deps_repo(makefile=DEPS_MAKEFILE, sources=None):
    root = Path(tempfile.mkdtemp())
    write(root, "src/Makefile", makefile)
    for name, body in {**DEPS_SOURCES, **(sources or {})}.items():
        if body is not None:
            write(root, f"src/{name}", body)
    return root


class DepsTest(unittest.TestCase):
    def errors(self, **kw):
        return check.check_deps(deps_repo(**kw))[0]

    def test_clean(self):
        errors, notes = check.check_deps(deps_repo())
        self.assertEqual(errors, [])
        # main → m_a、m_a → m_b・m_c・並列層、m_a_sub → m_a(親)・m_c
        self.assertTrue(any("7 source file(s), 5 dependency line target(s), 6 dependency(ies)" in n for n in notes))

    def test_real_repository_is_clean(self):
        errors, _ = check.check_deps(Path(__file__).resolve().parents[2])
        self.assertEqual(errors, [])

    def test_parsers(self):
        defined, parents, used = check.fortran_modules(DEPS_SOURCES["m_a.f90"])
        self.assertEqual((defined, parents), (["m_a"], []))
        self.assertEqual(used, {"m_b": 3, "m_c": 4, "m_parallel": 5, "omp_lib": 6})
        self.assertEqual(check.fortran_modules("submodule (m_a : m_a_sub) m_deep\nend submodule\n")[:2],
                         (["m_deep"], [("m_a_sub", 1)]))
        self.assertEqual(check.fortran_modules("use, non_intrinsic :: m_x; use m_y, only : z\n")[2], {"m_x": 1, "m_y": 1})
        self.assertEqual(check.fortran_code("a = 'it''s ! here' // \"x!\"  ! コメント"), "a =  //   ")
        self.assertEqual(check.makefile_rules(DEPS_MAKEFILE),
                         [("main.o", ["m_a.o"], 11), ("m_a.o", ["m_b.o", "m_c.o", "$(PAR_OBJ)"], 12), ("m_b.o", [], 14),
                          ("m_a_sub.o", ["m_a.o", "m_c.o"], 15), ("$(PAR_OBJ)", [], 16)])

    def test_missing_dependency(self):
        errors = self.errors(makefile=DEPS_MAKEFILE.replace("\tm_c.o $(PAR_OBJ)", "\t$(PAR_OBJ)"))
        self.assertEqual(len(errors), 1)
        self.assertIn("m_a.o must depend on m_c.o (src/m_a.f90:4 uses m_c;", errors[0])
        errors = self.errors(makefile=DEPS_MAKEFILE.replace("\tm_c.o $(PAR_OBJ)", "\tm_c.o"))
        self.assertEqual(len(errors), 1)
        self.assertIn("m_a.o must depend on $(PAR_OBJ) (src/m_a.f90:5 uses m_parallel;", errors[0])
        # 依存行そのものがない
        errors = self.errors(makefile=DEPS_MAKEFILE.replace("main.o: m_a.o\n", ""))
        self.assertEqual(len(errors), 1)
        self.assertIn("main.o must depend on m_a.o (src/main.f90:2 uses m_a;", errors[0])

    def test_submodule_depends_on_its_parent(self):
        errors = self.errors(makefile=DEPS_MAKEFILE.replace("m_a_sub.o: m_a.o m_c.o", "m_a_sub.o: m_c.o"))
        self.assertEqual(len(errors), 1)
        self.assertIn("m_a_sub.o must depend on m_a.o (src/m_a_sub.f90:1 is a submodule of m_a;", errors[0])

    def test_extra_dependency(self):
        errors = self.errors(makefile=DEPS_MAKEFILE.replace("m_a_sub.o: m_a.o m_c.o", "m_a_sub.o: m_a.o m_c.o m_b.o"))
        self.assertEqual(len(errors), 1)
        self.assertIn("src/Makefile:15: m_a_sub.o lists m_b.o, an object whose modules src/m_a_sub.f90 does not use",
                      errors[0])
        errors = self.errors(makefile=DEPS_MAKEFILE.replace("m_b.o:\n", "m_b.o: m_b.o $(PAR_OBJ)\n"))
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("m_b.o lists m_b.o, itself" in e for e in errors))
        self.assertTrue(any("m_b.o lists $(PAR_OBJ), an object whose modules src/m_b.f90 does not use" in e
                            for e in errors))

    def test_objects_without_source_and_other_tokens(self):
        errors = self.errors(makefile=DEPS_MAKEFILE + "m_gone.o: m_a.o\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("m_gone.o has a dependency line but src/m_gone.f90 does not exist", errors[0])
        errors = self.errors(makefile=DEPS_MAKEFILE.replace("m_b.o:\n", "m_b.o: m_gone.o m_c.f90\n"))
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("m_b.o lists m_gone.o but src/m_gone.f90 does not exist" in e for e in errors))
        self.assertTrue(any("m_b.o lists m_c.f90, which is not an object of src/*.f90" in e for e in errors))

    def test_parallel_layer(self):
        # 実装のどちらかが自前モジュールを use したら $(PAR_OBJ) の行に要る
        sources = {"m_parallel_mpi.f90": "module m_parallel\n  use mpi_f08\n  use m_c\nend module\n"}
        errors = self.errors(sources=sources)
        self.assertEqual(len(errors), 1)
        self.assertIn("$(PAR_OBJ) must depend on m_c.o (src/m_parallel_mpi.f90:3 uses m_c;", errors[0])
        self.assertEqual(self.errors(sources=sources, makefile=DEPS_MAKEFILE.replace("$(PAR_OBJ):\n", "$(PAR_OBJ): m_c.o\n")),
                         [])
        errors = self.errors(makefile=DEPS_MAKEFILE.replace("$(PAR_OBJ):\n", "$(PAR_OBJ): m_c.o\n"))
        self.assertEqual(len(errors), 1)
        self.assertIn("$(PAR_OBJ) lists m_c.o, an object whose modules src/m_parallel_*.f90 do not use", errors[0])
        # 並列層のオブジェクトを名前で書かない
        errors = self.errors(makefile=DEPS_MAKEFILE.replace("\tm_c.o $(PAR_OBJ)", "\tm_c.o m_parallel_serial.o"))
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("m_a.o lists m_parallel_serial.o; the parallel layer is written as $(PAR_OBJ)" in e
                            for e in errors))
        self.assertTrue(any("m_a.o must depend on $(PAR_OBJ)" in e for e in errors))
        errors = self.errors(makefile=DEPS_MAKEFILE + "m_parallel_mpi.o:\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("m_parallel_mpi.o has a dependency line; the parallel layer is written as $(PAR_OBJ)", errors[0])

    def test_module_defined_twice(self):
        errors = self.errors(sources={"m_d.f90": "module m_c\nend module\n"})
        self.assertTrue(any("module m_c is defined in 2 files (src/m_c.f90, src/m_d.f90)" in e for e in errors))

    def test_missing_makefile(self):
        root = deps_repo()
        (root / "src" / "Makefile").unlink()
        self.assertEqual(check.check_deps(root)[0], ["src/Makefile or src/*.f90 not found"])


OMP_SOURCE = """\
module m_a
contains
  subroutine s(a, n, m)
    real, intent(inout) :: a(:,:)
    integer, intent(in) :: n, m
    integer :: i, j, nth, cnt
    real :: t, tot
    tot = 0.0
    !$omp parallel do schedule(static) private(i, j, t) reduction(+: tot) &   ! 指示行のコメント
    !$omp   default(none) shared(a, n, &
    !$omp                        m)
    do j = 1, m
      do i = 1, n
        t = a(i,j)                       ! private への代入
        a(i,j) = 2.0 * t; tot = tot + t  ! 要素への代入と reduction
        if (t == 0.0) t = 1.0
        call sub(a = a, &
                 n = n)                  ! 継続行のキーワード引数は代入として読まない
      end do
    end do
    !$omp end parallel do
    nth = 0
    cnt = 0
    !$omp parallel default(none) shared(nth, cnt, n)
    !$omp critical
    nth = nth + 1
    !$omp end critical
    !$omp atomic
    cnt = cnt + n
    !$omp end parallel
    n_outside = 1                        ! 構文の外の代入は読まない
  end subroutine
  subroutine sub(a, n)
    real, intent(inout) :: a(:,:)
    integer, intent(in) :: n
  end subroutine
end module
"""


def omp_repo(sources=None):
    root = Path(tempfile.mkdtemp())
    for name, body in {"src/m_a.f90": OMP_SOURCE, **(sources or {})}.items():
        write(root, name, body)
    return root


class OmpTest(unittest.TestCase):
    def errors(self, source, **kw):
        with mock.patch.dict(check.OMP_SHARED_WRITE_PENDING, kw.get("pending", {}), clear=True):
            return check.check_omp(omp_repo({"src/m_a.f90": source}))[0]

    def test_clean(self):
        with mock.patch.dict(check.OMP_SHARED_WRITE_PENDING, {}, clear=True):
            errors, notes = check.check_omp(omp_repo())
        self.assertEqual(errors, [])
        self.assertEqual(notes, ["info: 2 parallel construct(s) in 1 file(s)",
                                 "info: 1 shared scalar argument(s) of calls in the constructs checked against "
                                 "2 procedure definition(s)"])

    def test_real_repository_is_clean(self):
        errors, _ = check.check_omp(Path(__file__).resolve().parents[2])
        self.assertEqual(errors, [])

    def test_directives(self):
        lines = OMP_SOURCE.split("\n")
        self.assertEqual(check.omp_directives(lines),
                         [(9, 11, "parallel do schedule(static) private(i, j, t) reduction(+: tot) "
                                  "default(none) shared(a, n, m)"),
                          (21, 21, "end parallel do"), (24, 24, "parallel default(none) shared(nth, cnt, n)"),
                          (25, 25, "critical"), (27, 27, "end critical"), (28, 28, "atomic"), (30, 30, "end parallel")])
        # 行頭の & と、指示行でない !$ の行
        self.assertEqual(check.omp_directives(["!$OMP PARALLEL  DO &", "  !$omp& private(i)", "!$ x = 1", "!$ompx"]),
                         [(1, 2, "parallel do private(i)")])
        self.assertEqual(check.omp_written("  x = 1"), ("x", "assigned"))
        self.assertEqual(check.omp_written("p => q"), ("p", "assigned"))
        self.assertEqual(check.omp_written("if (a(i) > f(1, 2)) X = 1"), ("x", "assigned"))
        self.assertEqual(check.omp_written("10 do 20 k = 1, n"), ("k", "a DO variable"))
        self.assertEqual(check.omp_written("outer: do k = 1, n"), ("k", "a DO variable"))
        for stmt in ("x(i) = 1", "x%c = 1", "if (x == 1) then", "call f(x = 1)", "do while (x == 1)", "x == y", ""):
            self.assertIsNone(check.omp_written(stmt), stmt)

    def test_missing_default_none(self):
        errors = self.errors(OMP_SOURCE.replace("    !$omp   default(none) shared(a, n, &\n", "    !$omp   shared(a, n, &\n"))
        self.assertEqual(len(errors), 1)
        self.assertIn("src/m_a.f90:9: `!$omp parallel do` without default(none)", errors[0])
        errors = self.errors(OMP_SOURCE.replace("parallel default(none) shared(nth, cnt, n)", "parallel"))
        self.assertEqual(len(errors), 1)
        self.assertIn("src/m_a.f90:24: `!$omp parallel` without default(none)", errors[0])
        # default(shared) は default(none) でない
        errors = self.errors(OMP_SOURCE.replace("parallel default(none) shared(nth, cnt, n)", "parallel default(shared)"))
        self.assertEqual(len(errors), 1)

    def test_unclosed_and_nested(self):
        errors = self.errors(OMP_SOURCE.replace("    !$omp end parallel do\n", ""))
        self.assertEqual(len(errors), 1)
        self.assertIn("src/m_a.f90:9: the parallel construct is not closed", errors[0])
        errors = self.errors(OMP_SOURCE.replace("    !$omp end parallel\n", ""))
        self.assertEqual(len(errors), 1)
        self.assertIn("src/m_a.f90:24: the parallel construct is not closed", errors[0])
        errors = self.errors(OMP_SOURCE + "!$omp end parallel\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("src/m_a.f90:38: `!$omp end parallel` has no `!$omp parallel` before it", errors[0])

    def test_write_to_shared(self):
        # private から外して shared に載せた作業変数
        bad = OMP_SOURCE.replace("private(i, j, t)", "private(i, j)").replace("shared(a, n, &", "shared(a, t, n, &")
        errors = self.errors(bad)
        self.assertEqual(len(errors), 2)
        self.assertIn("src/m_a.f90:14: `t` is listed in shared(...) of the parallel construct at line 9 and is "
                      "assigned here", errors[0])
        self.assertIn("src/m_a.f90:16: `t` is listed in shared(...)", errors[1])       # if (…) t = …
        # `;` の後の文、DO 変数
        bad = OMP_SOURCE.replace("reduction(+: tot) &", "&").replace("shared(a, n, &", "shared(a, tot, i, n, &") \
                        .replace("private(i, j, t)", "private(j, t)")
        errors = self.errors(bad)
        self.assertEqual(len(errors), 2)
        self.assertIn("src/m_a.f90:13: `i` is listed in shared(...) of the parallel construct at line 9 and is "
                      "a DO variable here", errors[0])
        self.assertIn("src/m_a.f90:15: `tot` is listed in shared(...)", errors[1])
        # critical の外、atomic のない代入
        errors = self.errors(OMP_SOURCE.replace("    !$omp critical\n", "").replace("    !$omp end critical\n", ""))
        self.assertEqual(len(errors), 1)
        self.assertIn("src/m_a.f90:25: `nth` is listed in shared(...) of the parallel construct at line 24", errors[0])
        errors = self.errors(OMP_SOURCE.replace("    !$omp atomic\n", ""))
        self.assertEqual(len(errors), 1)
        self.assertIn("src/m_a.f90:28: `cnt` is listed in shared(...)", errors[0])
        # 条件付きコンパイルの行 `!$ 文` もコードとして読む
        errors = self.errors(OMP_SOURCE.replace("    !$omp atomic\n    cnt = cnt + n\n", "    !$ cnt = cnt + n\n"))
        self.assertEqual(len(errors), 1)
        self.assertIn("src/m_a.f90:28: `cnt` is listed in shared(...)", errors[0])

    def test_pending_list_only_shrinks(self):
        bad = OMP_SOURCE.replace("    !$omp atomic\n", "")
        self.assertEqual(self.errors(bad, pending={"src/m_a.f90": {"cnt"}}), [])
        with mock.patch.dict(check.OMP_SHARED_WRITE_PENDING, {"src/m_a.f90": {"cnt"}}, clear=True):
            notes = check.check_omp(omp_repo({"src/m_a.f90": bad}))[1]
        self.assertTrue(any("1 known write(s) to a shared variable not reported" in n and "src/m_a.f90: cnt" in n
                            for n in notes))
        # 直した後も一覧に残っていたら報告する
        errors = self.errors(OMP_SOURCE, pending={"src/m_a.f90": {"cnt"}})
        self.assertEqual(len(errors), 1)
        self.assertIn("`cnt` is in OMP_SHARED_WRITE_PENDING but the construct no longer writes it", errors[0])
        errors = self.errors(OMP_SOURCE, pending={"src/m_gone.f90": {"x"}})
        self.assertEqual(len(errors), 1)
        self.assertIn("src/m_gone.f90 is in OMP_SHARED_WRITE_PENDING but has no OpenMP directive", errors[0])

    def test_other_directories_and_missing_src(self):
        with mock.patch.dict(check.OMP_SHARED_WRITE_PENDING, {}, clear=True):
            errors = check.check_omp(omp_repo({"utils/x/tool.f90": "!$omp parallel do\ndo i = 1, 2\nend do\n"
                                                                    "!$omp end parallel do\n"}))[0]
            self.assertEqual(len(errors), 1)
            self.assertIn("utils/x/tool.f90:1: `!$omp parallel do` without default(none)", errors[0])
            self.assertEqual(check.check_omp(Path(tempfile.mkdtemp()))[0], ["src/ not found"])


OMP_ARGS_SOURCE = """\
module m_b
  use m_c
  implicit none
  type :: t_obj
    procedure(get_iface), pointer, nopass :: get => null()
  contains
    procedure :: put => obj_put
    procedure, nopass :: tick => obj_tick
    generic :: add => put
  end type
  interface pick
    module procedure pick_r, pick_i
  end interface
  abstract interface
    subroutine get_iface(x, y)
      real, intent(in) :: x
      real, intent(out) :: y
    end subroutine
  end interface
  real :: modv
contains
  subroutine obj_put(self, v)
    class(t_obj), intent(inout) :: self
    real, intent(inout) :: v
  end subroutine
  subroutine obj_tick(v)
    real, intent(in) :: v
  end subroutine
  subroutine pick_r(v)
    real, intent(out) :: v
  end subroutine
  subroutine pick_i(k)
    integer, intent(in) :: k
  end subroutine
  real function grab(v, w)
    real, intent(in) :: v
    real, intent(inout) :: w
    grab = v
  end function
  subroutine out3(a, b, c)
    real, intent(in) :: a
    real, value :: b
    real :: c
  end subroutine
  subroutine s(o, a, n)
    type(t_obj), intent(inout) :: o
    real, intent(inout) :: a(:)
    integer, intent(in) :: n
    integer :: i
    real :: x, y, z
    !$omp parallel do default(none) private(i) &
    !$omp   shared(o, a, n, x, y, z, modv, cv)
    do i = 1, n
      call out3(x, y, z)                 ! L_POS
      call out3(c = x, a = y, &
                b = z)                   ! L_KW (継続行)
      call o%put(y)                      ! L_BIND
      call o%add(z)                      ! L_GENBIND
      call o%tick(x)                     ! nopass の intent(in)
      call o%get(x, z)                   ! L_PTR
      call pick(x)                       ! L_GENERIC
      a(i) = grab(x, y) + a(i)           ! L_FUNC
      if (n > 0) call random_number(z)   ! L_INTRINSIC
      call omp_set_lock(n)               ! OpenMP の実行時の手続きは数えない
      call out3(a(i), x, modv)           ! L_MODVAR
      call out3(x, x, cv)                ! L_USED
      call obj_put(o, a)                 ! 派生型・配列は数えない
    end do
    !$omp end parallel do
  end subroutine
end module
"""

OMP_ARGS_USED = """\
module m_c
  implicit none
  real :: cv
end module
"""


def line_of(source: str, marker: str) -> int:
    return next(no for no, line in enumerate(source.split("\n"), 1) if marker in line)


class OmpArgumentTest(unittest.TestCase):
    def hits(self, sources):
        with mock.patch.dict(check.OMP_SHARED_WRITE_PENDING, {}, clear=True):
            errors = check.check_omp(omp_repo(sources))[0]
        return errors, [(int(m.group(1)), m.group(2)) for e in errors
                        for m in [re.match(r"src/m_b\.f90:(\d+): `(\w+)` is listed in shared", e)] if m]

    def test_writes_to_shared_scalars(self):
        errors, hits = self.hits({"src/m_b.f90": OMP_ARGS_SOURCE, "src/m_c.f90": OMP_ARGS_USED})
        src = OMP_ARGS_SOURCE
        self.assertEqual(hits, [(line_of(src, "L_POS"), "z"), (line_of(src, "L_KW") - 1, "x"),
                                (line_of(src, "L_BIND"), "y"), (line_of(src, "L_GENBIND"), "z"),
                                (line_of(src, "L_PTR"), "z"), (line_of(src, "L_GENERIC"), "x"),
                                (line_of(src, "L_FUNC"), "y"), (line_of(src, "L_INTRINSIC"), "z"),
                                (line_of(src, "L_MODVAR"), "modv"), (line_of(src, "L_USED"), "cv")])
        self.assertIn("is an argument of `out3` here, and `out3` receives it as `c` (no intent), so every thread "
                      "may write the same variable (a data race). List it in private (developer.md §8.1・§8.2)",
                      errors[0])
        self.assertIn("`obj_put` receives it as `v` (intent(inout))", errors[2])     # 渡す実体 self を除いて数える
        self.assertIn("`get_iface` receives it as `y` (intent(out))", errors[4])     # 手続きポインタの成分の型
        self.assertIn("`pick_r` receives it as `v` (intent(out))", errors[5])        # 総称名の個別の手続き
        self.assertIn("the intrinsic `random_number` writes its argument `harvest`, so every thread may write the "
                      "same variable", errors[7])

    def test_reads_are_clean(self):
        src = OMP_ARGS_SOURCE
        for marker in ("L_POS", "L_KW", "L_BIND", "L_GENBIND", "L_PTR", "L_GENERIC", "L_FUNC", "L_INTRINSIC",
                       "L_MODVAR", "L_USED"):
            src = "\n".join(line for line in src.split("\n") if marker not in line)
        src = src.replace("      call out3(c = x, a = y, &\n", "")
        errors, hits = self.hits({"src/m_b.f90": src, "src/m_c.f90": OMP_ARGS_USED})
        self.assertEqual(errors, [])

    def test_private_and_critical_are_clean(self):
        src = OMP_ARGS_SOURCE.replace("private(i)", "private(i, x, y, z)").replace("shared(o, a, n, x, y, z,", "shared(o, a, n,")
        errors, _ = self.hits({"src/m_b.f90": src, "src/m_c.f90": OMP_ARGS_USED})
        self.assertEqual([e for e in errors if "modv" not in e and "`cv`" not in e], [])
        guarded = OMP_ARGS_SOURCE.replace("      call pick(x)                       ! L_GENERIC\n",
                                          "      !$omp critical\n      call pick(x)\n      !$omp end critical\n")
        _, hits = self.hits({"src/m_b.f90": guarded, "src/m_c.f90": OMP_ARGS_USED})
        self.assertNotIn("x", [name for no, name in hits if no == line_of(guarded, "call pick(x)")])

    def test_unknown_definition_or_declaration(self):
        src = OMP_ARGS_SOURCE.replace("      call omp_set_lock(n)", "      call ext_sub(x)\n      call omp_set_lock(n)")
        errors, _ = self.hits({"src/m_b.f90": src, "src/m_c.f90": OMP_ARGS_USED})
        self.assertTrue(any(f"src/m_b.f90:{line_of(src, 'ext_sub')}: `x` is listed in shared(...)" in e and
                            "cannot find the definition of `ext_sub`" in e for e in errors))
        # use するモジュールのファイルがなければ、cv の宣言が分からない(受ける仮引数が書くときだけ報告する)
        errors, _ = self.hits({"src/m_b.f90": OMP_ARGS_SOURCE})
        self.assertTrue(any(f"src/m_b.f90:{line_of(OMP_ARGS_SOURCE, 'L_USED')}: `cv` is listed" in e and
                            "cannot find the declaration of `cv`" in e for e in errors))
        read_only = OMP_ARGS_SOURCE.replace("call out3(x, x, cv)", "call out3(cv, x, z)")
        errors, _ = self.hits({"src/m_b.f90": read_only})
        self.assertFalse(any("`cv`" in e for e in errors))

    def test_procedure_arguments_and_arrays(self):
        src = """\
module m_d
  implicit none
  abstract interface
    subroutine cb_iface(v)
      real, intent(out) :: v
    end subroutine
  end interface
contains
  real function twice(w)
    real, intent(inout) :: w
    twice = 2.0 * w
  end function
  subroutine s(cb, n)
    procedure(cb_iface) :: cb
    integer, intent(in) :: n
    integer :: i
    real :: x, y, twice(10)
    !$omp parallel do default(none) private(i, y) shared(n, x, cb)
    do i = 1, n
      call cb(x)
      y = twice(n) + x
    end do
    !$omp end parallel do
  end subroutine
end module
"""
        with mock.patch.dict(check.OMP_SHARED_WRITE_PENDING, {}, clear=True):
            errors = check.check_omp(omp_repo({"src/m_d.f90": src}))[0]
        self.assertEqual(len(errors), 1, errors)               # 手続きの仮引数の型で引く。twice(n) は配列の参照
        self.assertIn(f"src/m_d.f90:{line_of(src, 'call cb(x)')}: `x` is listed in shared(...)", errors[0])
        self.assertIn("`cb_iface` receives it as `v` (intent(out))", errors[0])

    def test_statement_reader(self):
        lines = ["  call f(a, &   ! コメント", "    & 'x, y', b); c = 1", "!$omp parallel", "!$ call g(d)", "", "x = 'a!b'"]
        self.assertEqual(check.numbered_statements(lines),
                         [(1, "call f(a, , b)"), (1, "c = 1"), (4, "call g(d)"), (6, "x =")])
        self.assertEqual(check.omp_references("call x%a(i)%p(u, v(1, 2))", set()), [("x%a(i)%p", "u, v(1, 2)")])
        self.assertEqual(check.omp_references("call x%a(i)%p", set()), [("x%a(i)%p", "")])
        self.assertEqual(check.omp_references("if (f(1) > 0) call q(u)", set()), [("q", "u")])
        self.assertEqual(check.omp_references("y = 2*g(u, h(v)) + z%k(w)", {"g", "%k"}),
                         [("g", "u, h(v)"), ("z%k", "w")])
        self.assertEqual(check.omp_references("call f(a(1)%b%k(w), 1)", {"%k"}),
                         [("f", "a(1)%b%k(w), 1"), ("a(1)%b%k", "w")])


PAGE_JA = """\
# 章

[ユーザーガイド目次へ](../users_guide.md)

導入の段落。

**目次**

- [とりあえず動かしてみる(最小入力)](#とりあえず動かしてみる最小入力)
1. [基礎式: 鋭利界面と Ghyben–Herzberg の関係](#1-基礎式-鋭利界面と-ghybenherzberg-の関係)
2. [文字列での時間指定(`*_c`)](#2-文字列での時間指定_c)
3. [出力](#3-出力)
- [出力](#出力-1)

## とりあえず動かしてみる(最小入力)

```text
## コードブロックの中は見出しでない
```

### 出力

## 1. 基礎式: 鋭利界面と Ghyben–Herzberg の関係

## 2. 文字列での時間指定(`*_c`)

## 3. 出力

## 出力

## 参考文献
"""

PAGE_EN = """\
# Chapter

> English mirror of docs/users_guide/a.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

**Contents**

1. [What "shallow water" means -- depth](#1-what-shallow-water-means----depth)
2. [Overall configuration (&list_gwflow)](#2-overall-configuration-list_gwflow)

## 1. What "shallow water" means -- depth

## 2. Overall configuration (&list_gwflow)

## References
"""


def pagetoc_errors(files):
    return check.check_pagetoc(emphasis_repo(files))


class PagetocTest(unittest.TestCase):
    def test_clean(self):
        errors, notes = pagetoc_errors({
            "docs/users_guide/a.md": PAGE_JA, "docs/en/users_guide/a.md": PAGE_EN,
            "examples/x/README.md": PAGE_JA, "examples/x/en/README.md": PAGE_EN, "examples/x/sub.md": PAGE_JA,
            "test/x/README.md": PAGE_JA, "tutorials/x/en/README.md": PAGE_EN,
            "examples/g/x/README.md": PAGE_JA, "examples/g/x/en/README.md": PAGE_EN,  # examples/benchmark/<ケース>/ の形
            "docs/users_guide/short.md": "# 短い\n\n## 1. だけ\n\n## 参考文献\n",   # 載せる見出しが 1 つなら目次は要らない
            "docs/users_guide.md": "# 目次\n\n## 第I部\n\n## 第II部\n",          # ユーザーガイドの目次は調べない
            "examples/README.md": "# 例題\n\n## 浅水流\n\n## 土砂\n",            # 一覧のページは調べない
            "test/README.en.md": "# Tests\n\n## A\n\n## B\n",
            "tutorials/en/README.md": "# Tutorials\n\n## A\n\n## B\n",
            "docs/a.md": PAGE_JA, "docs/en/a.md": PAGE_EN,                       # docs 直下の文書
            "docs/developer.md": "# 開発記録\n\n## 全節\n\n## 索引\n",          # 目次のページと作業記録は調べない
            "docs/x_plan.md": "# 計画\n\n## 1. a\n\n## 2. b\n",
            "docs/developer/001.md": "## 1. a\n\n## 2. b\n",
            "src/notes.md": "# x\n\n## a\n\n## b\n"})                       # 範囲の外
        self.assertEqual(errors, [])
        self.assertEqual(notes, ["info: 11 page(s) with a table of contents checked (users guide, docs, examples, tests, "
                                 "tutorials)"])

    def test_docs_pages(self):
        no_toc = "# x\n\n導入。\n\n## 1. A\n\n## 2. B\n"
        errors, notes = pagetoc_errors({
            "docs/install.md": no_toc, "docs/en/install.md": no_toc,      # docs 直下の文書と英語版は調べる
            "docs/users_guide.md": no_toc, "docs/en/users_guide.md": no_toc, "docs/developer.md": no_toc,
            "docs/en/developer.md": no_toc, "docs/handoff.md": no_toc,   # 目次のページ
            "docs/handoff_gwflow_tani.md": no_toc, "docs/csdms_registration.md": no_toc,
            "docs/x_plan.md": no_toc, "docs/x_design.md": no_toc,         # 内部の作業記録
            "docs/handoff/00y.md": no_toc})
        self.assertEqual(len(errors), 2)
        self.assertIn("docs/en/install.md: no table of contents", errors[0])
        self.assertIn("write **Contents**, a blank line", errors[0])
        self.assertIn("docs/install.md: no table of contents. Before the first ## heading (line 5)", errors[1])
        self.assertIn("write **目次**, a blank line", errors[1])
        self.assertEqual(notes, ["info: 2 page(s) with a table of contents checked (users guide, docs, examples, tests, "
                                 "tutorials)"])

    def test_case_pages(self):
        errors, _ = pagetoc_errors({"examples/x/en/README.md": PAGE_JA,            # 英語版の目次は **Contents**
                                    "test/x/README.md": "# T\n\n導入。\n\n## 構成\n\n## 結果\n",
                                    # examples/benchmark/<ケース>/ のような深いフォルダーのページも調べる
                                    "examples/g/y/README.md": "# Y\n\n導入。\n\n## 設定\n\n## 結果\n",
                                    "test/x/data/README.md": "# データ\n\n## 形式\n"})   # 載せる見出しが 1 つ
        self.assertEqual(len(errors), 3)
        self.assertIn("examples/g/y/README.md: no table of contents. Before the first ## heading (line 5)", errors[0])
        self.assertIn("starting with '- [設定](#設定)'", errors[0])
        self.assertIn("examples/x/en/README.md: no table of contents", errors[1])
        self.assertIn("write **Contents**, a blank line", errors[1])
        self.assertIn("test/x/README.md: no table of contents. Before the first ## heading (line 5)", errors[2])
        self.assertIn("starting with '- [構成](#構成)'", errors[2])

    def test_slug_and_lines(self):
        self.assertEqual(check.github_slug("1. 基礎式: 鋭利界面と Ghyben–Herzberg の関係"),
                         "1-基礎式-鋭利界面と-ghybenherzberg-の関係")
        self.assertEqual(check.github_slug("地表と地下のやり取り(f_salt_exch)"), "地表と地下のやり取りf_salt_exch")
        self.assertEqual(check.github_slug("[リンク](x.md)と `code` と <b>タグ</b>"), "リンクと-code-と-タグ")
        # その他の数字(No: ①・²・³・½)は GitHub と同じく消える。10 進の数字と _ は残る
        self.assertEqual(check.github_slug("① まずはインストールなしで試す(5分)"), "-まずはインストールなしで試す5分")
        self.assertEqual(check.github_slug("湛水量 1820 万 m³ と m² の ½"), "湛水量-1820-万-m-と-m-の-")
        self.assertEqual(check.github_slug("補足: 正体 — 格子"), "補足-正体--格子")
        self.assertEqual(check.pagetoc_lines("## 1. A\n\n## 参考文献\n\n## B\n\n### C\n"),
                         ["1. [A](#1-a)", "- [B](#b)"])

    def test_missing_toc(self):
        errors, _ = pagetoc_errors({"docs/users_guide/a.md": "# 章\n\n導入。\n\n## 1. A\n\n## 2. B\n"})
        self.assertEqual(len(errors), 1)
        self.assertIn("docs/users_guide/a.md: no table of contents. Before the first ## heading (line 5)", errors[0])
        self.assertIn("starting with '1. [A](#1-a)'", errors[0])

    def test_wrong_missing_and_extra_lines(self):
        wrong = PAGE_EN.replace("(#2-overall-configuration-list_gwflow)", "(#2-overall-configuration)")
        errors, _ = pagetoc_errors({"docs/en/users_guide/a.md": wrong})
        self.assertEqual(len(errors), 1)
        self.assertIn("docs/en/users_guide/a.md:10: the table of contents should read "
                      "'2. [Overall configuration (&list_gwflow)](#2-overall-configuration-list_gwflow)' here", errors[0])
        missing = PAGE_EN.replace("2. [Overall configuration (&list_gwflow)](#2-overall-configuration-list_gwflow)\n", "")
        errors, _ = pagetoc_errors({"docs/en/users_guide/a.md": missing})
        self.assertEqual(len(errors), 1)
        self.assertIn("docs/en/users_guide/a.md:7: the table of contents lacks '2. [Overall", errors[0])
        extra = PAGE_EN.replace("list_gwflow)\n\n## 1.", "list_gwflow)\n3. [Gone](#3-gone)\n\n## 1.")
        errors, _ = pagetoc_errors({"docs/en/users_guide/a.md": extra})
        self.assertEqual(len(errors), 1)
        self.assertIn("docs/en/users_guide/a.md:11: '3. [Gone](#3-gone)' is not a ## heading of the page", errors[0])

    def test_place_count_and_blank_line(self):
        late = "# 章\n\n## 1. A\n\n**目次**\n\n1. [A](#1-a)\n2. [B](#2-b)\n\n## 2. B\n"
        errors, _ = pagetoc_errors({"docs/users_guide/a.md": late})
        self.assertEqual(errors, ["docs/users_guide/a.md:5: the table of contents comes after the first ## heading "
                                  "(line 3); put it before (developer.md §174)"])
        twice = "# 章\n\n**目次**\n\n1. [A](#1-a)\n2. [B](#2-b)\n\n**目次**\n\n## 1. A\n\n## 2. B\n"
        errors, _ = pagetoc_errors({"docs/users_guide/a.md": twice})
        self.assertEqual(len(errors), 1)
        self.assertIn("docs/users_guide/a.md:8: a second **目次**", errors[0])
        tight = "# 章\n\n**目次**\n1. [A](#1-a)\n2. [B](#2-b)\n\n## 1. A\n\n## 2. B\n"
        errors, _ = pagetoc_errors({"docs/users_guide/a.md": tight})
        self.assertEqual(errors, ["docs/users_guide/a.md:3: write a blank line after **目次** (developer.md §174)"])


ANCHOR_FILES = {
    "docs/users_guide/a.md": "# A\n\n<a id=\"custom\"></a>\n\n## 1. 出力・確認\n\n## 出力\n\n## 出力\n",
    "docs/users_guide/b.md": (
        "# B\n\n[同じページ](#上) [別のページ](a.md#1-出力確認) [2 つ目の同じ見出し](a.md#出力-1)\n"
        "[a id](a.md#custom) [符号化](a.md#%E5%87%BA%E5%8A%9B) [外部](https://example.com/x#y) [図](fig.svg#z)\n"
        "`[コードスパン](a.md#none)` <!-- [コメント](a.md#none) -->\n\n```text\n[コードブロック](a.md#none)\n```\n\n"
        "## 上\n"),
    "docs/users_guide/fig.svg": "<svg/>\n",
    "docs/developer/001.md": "[内部の記録は調べない](../users_guide/a.md#none)\n",
}


class AnchorsTest(unittest.TestCase):
    def test_clean(self):
        errors, notes = check.check_anchors(emphasis_repo(ANCHOR_FILES))
        self.assertEqual(errors, [])
        self.assertTrue(notes[0].startswith("info: 5 link(s) to a heading or <a id> checked in 2 Markdown file(s)"))

    def test_missing_anchor_and_file(self):
        files = dict(ANCHOR_FILES)
        files["docs/en/x.md"] = ("# X\n\n[ずれた](../users_guide/a.md#1-出力)\n\n"
                                 "[ない](../users_guide/none.md#a) [外へ](../../../x.md#a) [同じページ](#nothing-like-it)\n")
        errors, _ = check.check_anchors(emphasis_repo(files))
        self.assertEqual(len(errors), 4)
        self.assertEqual(errors[0], "docs/en/x.md:3: #1-出力 names no heading or <a id> in docs/users_guide/a.md "
                                    "(closest: #1-出力確認). Change the link when a heading is renamed "
                                    "(developer.md §174)")
        self.assertEqual(errors[1], "docs/en/x.md:5: the link ../users_guide/none.md#a points to a file that does "
                                    "not exist")
        self.assertEqual(errors[2], "docs/en/x.md:5: the link ../../../x.md#a points to a file that does not exist")
        self.assertTrue(errors[3].startswith("docs/en/x.md:5: #nothing-like-it names no heading or <a id> in "
                                             "docs/en/x.md. Change"))


TABLES_CLEAN = """\
# 表

| 名前 | 値 | 説明 |
|:---|---:|:---:|
| a | 1 | 絶対値 \\|r\\| と、コード `p\\|q` |
| b | | 空のセル |

- 箇条の中の表:

  | x | y |
  |---|---|
  | 1 | 2 |

> | 引用の中 | 表 |
> |---|---|
> | 1 | 2 |

```
| コードブロックの中は | 読まない |
|---|
| 1 | 2 | 3 |
```

先頭と末尾の | のない表:

x | y
--|--
1 | 2

区切りの行だけ(表でない)
---
"""


class TablesTest(unittest.TestCase):
    def test_clean(self):
        errors, notes = check.check_tables(emphasis_repo({"a.md": TABLES_CLEAN, "docs/en/b.md": "text\n"}))
        self.assertEqual(errors, [])
        self.assertEqual(notes, ["info: 4 table(s) in 2 Markdown file(s) checked"])

    def test_table_cells(self):
        self.assertEqual(check.table_cells("| a \\| b | `c|d` |"), ["a \\| b", "`c", "d`"])
        self.assertEqual(check.table_cells("a | b"), ["a", "b"])
        self.assertEqual(check.table_cells("| a | b \\|"), ["a", "b \\|"])
        self.assertEqual(check.table_cells("  > | a | |"), ["a", ""])

    def test_stray_pipe_in_a_row(self):
        src = "| a | b |\n|---|---|\n| |r| の上限 | 1 |\n| `p|q` | 2 |\n| $`|v|`$ | 3 |\n"
        errors, _ = check.check_tables(emphasis_repo({"a.md": src}))
        self.assertEqual([e.split(": the")[0] for e in errors], ["a.md:3", "a.md:4", "a.md:5"])
        self.assertTrue(errors[0].startswith("a.md:3: the table row has 4 cells but the delimiter row has 2; the cells "
                                             "beyond it are not shown. A | not preceded by \\ splits a cell"))
        self.assertTrue(errors[0].endswith("write \\| (\\lvert … \\rvert in a formula) or reword (developer.md §178)"))

    def test_header_row(self):
        src = "| ラン | max|ΔS|·A |\n|---|---|\n| 1 | 2 |\n"
        errors, _ = check.check_tables(emphasis_repo({"a.md": src}))
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("a.md:1: the header row of the table has 4 cells but the delimiter row "
                                             "under it has 2, so the table is not rendered."))

    def test_missing_cell(self):
        errors, _ = check.check_tables(emphasis_repo({"a.md": "| a | b | c |\n|---|---|---|\n| 1 | 2 |\n"}))
        self.assertEqual(errors, ["a.md:3: the table row has 2 cells but the delimiter row has 3; write every cell "
                                  "(an empty one as | |) (developer.md §178)"])

    def test_internal_records_and_nested_tables_are_checked(self):
        bad_row = "| a | b |\n|---|---|\n| 1 | 2 | 3 |\n"
        errors, _ = check.check_tables(emphasis_repo({
            "docs/developer/001.md": bad_row, "docs/foo_plan.md": bad_row,
            "c.md": "- 項目\n\n  | a | b |\n  |---|---|\n  | 1 | 2 | 3 |\n"}))
        self.assertEqual([e.split(": the")[0] for e in errors], ["c.md:5", "docs/developer/001.md:3",
                                                                  "docs/foo_plan.md:3"])

    def test_blank_line_after_a_table(self):
        src = ("| a | b |\n|---|---|\n| 1 | 2 |\n続けた文は表の行になる\n\n"          # 1-4: 文が続く
               "| c | d |\n|---|---|\n| 3 | 4 |\n- 箇条でも空行を置く\n\n"            # 6-9
               "> | e | f |\n> |---|---|\n> | 5 | 6 |\n>\n> 引用の中は > だけの行でよい\n\n"
               "| g | h |\n|---|---|\n| 7 | 8 |\n```\nコード\n```\n\n"               # 17-20: フェンスが続く
               "| i | j |\n|---|---|\n| 9 | 0 |")                                     # ファイルの終わりで終わる
        count, issues = check.table_issues(src)
        self.assertEqual(count, 5)
        self.assertEqual(issues, [(4, 0, 2, "after"), (9, 0, 2, "after"), (20, 0, 2, "after")])
        errors, _ = check.check_tables(emphasis_repo({"a.md": src}))
        self.assertEqual(errors[0], "a.md:4: no blank line between the table and this line; GitHub takes a text line "
                                    "here into the table as a row. Put a blank line after every table "
                                    "(developer.md §178)")

    def test_a_continued_line_with_pipes_is_read_as_a_row(self):
        # 空行なしで続けた | を含む行は、GFM と同じく表の行として数える
        count, issues = check.table_issues("| a | b |\n|---|---|\n| 1 | 2 |\n続けた文 | x | y | z\n")
        self.assertEqual((count, issues), (1, [(4, 4, 2, "row")]))



ASCII_SOURCE = """\
module m_a
  ! 日本語のコメントはよい
  implicit none
contains
  subroutine s(x)
    real :: x
    character(len=64) :: msg
    msg = 'don''t ! not a comment'          ! 文字定数の後のコメント(日本語)
    msg = "a ""quoted"" word"               ! 引用符の二重書き
    call par_warn("ok: a long message that continues &
                  &on the next line")      ! 文字定数の継続
    !$omp parallel do default(none) shared(x)  ! 指示の後のコメント
    !$omp end parallel do
  end subroutine
end module
"""


def ascii_repo(sources=None):
    root = Path(tempfile.mkdtemp())
    for name, body in {"src/m_a.f90": ASCII_SOURCE, **(sources or {})}.items():
        write(root, name, body)
    return root


class FootnotesTest(unittest.TestCase):
    def test_clean(self):
        src = ("語[^a] (空白を置いた括弧)と、括弧書きの後ろ(ここ)[^b]、続けた脚注[^a][^b]。\n\n"
               "[^a]: 定義の (括弧) はよい\n[^b]: 定義\n")
        errors, notes = check.check_footnotes(emphasis_repo({"a.md": src, "docs/en/b.md": "text[^x] (y)\n"}))
        self.assertEqual(errors, [])
        self.assertEqual(notes, ["info: 2 Markdown file(s) checked"])

    def test_footnote_followed_by_parenthesis(self):
        src = "前の行\n\n漸近値 $`2a`$[^g74](完全非線形理論[^el06]では $`2.01a`$)を越える\n"
        errors, _ = check.check_footnotes(emphasis_repo({"docs/developer/001.md": src}))
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("docs/developer/001.md:3: the footnote [^g74] is followed by '(' "
                                             "with no space;"))
        self.assertTrue(errors[0].endswith("(developer.md §34.2, §34.22)"))

    def test_code_comments_escapes_and_line_breaks_are_skipped(self):
        src = ("`[^a](x)` はコードスパン\n\n```\n[^a](x)\n```\n\n<!-- [^a](x) -->\n\n\\[^a](x) は脚注でない\n\n"
               "全角の括弧[^a]（x)はリンクにならない\n\n脚注の後で改行[^a]\n(次の行の括弧)\n")
        self.assertEqual(check.footnote_paren_issues(src), [])

    def test_positions(self):
        src = "a\n\nb[^k1](x) と c[^k2][^k3](y z)\n"
        issues = check.footnote_paren_issues(src)
        self.assertEqual([ref for _, ref in issues], ["[^k1]", "[^k3]"])
        self.assertEqual([src[p:p + len(r)] for p, r in issues], ["[^k1]", "[^k3]"])


class AsciiTest(unittest.TestCase):
    def found(self, source):
        return check.fortran_nonascii(source)

    def test_clean(self):
        errors, notes = check.check_ascii(ascii_repo())
        self.assertEqual(errors, [])
        self.assertEqual(notes, ["info: 1 Fortran source file(s) checked"])
        self.assertEqual(self.found(ASCII_SOURCE), [])

    def test_real_repository_is_clean(self):
        errors, _ = check.check_ascii(Path(__file__).resolve().parents[2])
        self.assertEqual(errors, [])

    def test_character_constant(self):
        errors, _ = check.check_ascii(ascii_repo({"src/m_a.f90": 'call par_stop("x: 値が負です")\n'}))
        self.assertEqual(errors, ["src/m_a.f90:1: non-ASCII character '値' (U+5024) in a character constant; run-time "
                                  "messages and other strings are ASCII only, and only comments may be written in "
                                  "Japanese (developer.md §4.1)"])
        # 1 行に 1 つ。記号(§・—)も数える
        self.assertEqual(self.found("msg = '§1' // '—'\n"), [(1, "§", True)])

    def test_bang_and_doubled_quotes(self):
        # 文字定数の中の ! はコメントの始まりでない
        self.assertEqual(self.found("msg = 'a ! 日本'\n"), [(1, "日", True)])
        self.assertEqual(self.found("msg = 'a ! b' ! 日本\n"), [])
        # '' と "" は引用符そのもの(文字定数は閉じない)
        self.assertEqual(self.found("msg = 'it''s 日本'\n"), [(1, "日", True)])
        self.assertEqual(self.found('msg = "say ""hi"" 日本"\n'), [(1, "日", True)])
        self.assertEqual(self.found("msg = 'it''s' ! 日本\n"), [])
        # もう一方の引用符は文字
        self.assertEqual(self.found("msg = \"don't\" ! 日本\n"), [])

    def test_continued_constant(self):
        src = 'call f("abc &\n   &日本")\n'
        self.assertEqual(self.found(src), [(2, "日", True)])
        # 継続の間のコメント行は読まない。行頭の & がなければ行頭から続く
        self.assertEqual(self.found('call f("abc &\n! コメント\n\n   &def")  ! 日本\n'), [])
        self.assertEqual(self.found('call f("abc &\n日本")\n'), [(2, "日", True)])
        # 文字定数の外で続けた行は、ふつうの文として読む
        self.assertEqual(self.found("call f(a, &   ! 日本\n       & b)  ! 日本\n"), [])
        # 行末で閉じない文字定数(継続の & がない)はその行で終える
        self.assertEqual(self.found('x = "abc\n! 日本\n'), [])

    def test_outside_constants(self):
        errors, _ = check.check_ascii(ascii_repo({"src/m_a.f90": "x = 1 \uff0b 2\n"}))
        self.assertEqual(len(errors), 1)
        self.assertIn("src/m_a.f90:1: non-ASCII character '\uff0b' (U+FF0B) outside comments and character constants",
                      errors[0])
        # !$ の行(条件付きコンパイル)は文として読み、OpenMP の指示の後のコメントは読まない
        self.assertEqual(self.found('!$ print *, "日本"\n'), [(1, "日", True)])
        self.assertEqual(self.found("!$omp parallel ! 日本\n"), [])
        self.assertEqual(self.found("!!$ print *, '日本'\n"), [])

    def test_all_directories_and_errors(self):
        errors, notes = check.check_ascii(ascii_repo({"utils/x/tool.f90": "print *, 'ツール'\n",
                                                      "test/c/prog.F90": "print *, 'テスト'\n"}))
        self.assertEqual([e.split(": non")[0] for e in errors], ["test/c/prog.F90:1", "utils/x/tool.f90:1"])
        self.assertEqual(notes, ["info: 3 Fortran source file(s) checked"])
        root = ascii_repo()
        (root / "src/m_b.f90").write_bytes("! 日本語\n".encode("shift_jis"))
        self.assertEqual(check.check_ascii(root)[0], ["src/m_b.f90: not UTF-8 text"])
        self.assertEqual(check.check_ascii(Path(tempfile.mkdtemp()))[0], ["no Fortran source (*.f90) found"])


def console_repo(files):
    root = Path(tempfile.mkdtemp())
    for name, body in files.items():
        write(root, name, body)
    return root


class ConsoleTest(unittest.TestCase):
    def py(self, source):
        return [(line, ch) for line, ch, _ in check.py_console_texts(source)]

    def sh(self, source):
        return [(line, ch) for line, ch, _ in check.sh_console_texts(source)]

    def test_real_repository_is_clean(self):
        errors, _ = check.check_console(Path(__file__).resolve().parents[2])
        self.assertEqual(errors, [])

    def test_report(self):
        root = console_repo({"test/c/Check.py": '"""検定(docstring は日本語でよい)"""\nprint("判定: OK")  # 日本語のコメント\n',
                             "test/c/Run.sh": '#!/bin/bash\n# 日本語のコメント\necho "計算を始めます"\n',
                             "test/c/Fig.py": "print('ok')\n"})
        errors, notes = check.check_console(root)
        self.assertEqual(errors, [
            "test/c/Check.py:2: Japanese character '判' (U+5224) in text that reaches the console via print (line 2); "
            "script output is English only (comments, and docstrings that are not printed, may be Japanese), and a "
            "print or command whose stdout the caller writes to a file is marked '# stdout=file' (developer.md §4.7)",
            "test/c/Run.sh:3: Japanese character '計' (U+8A08) in text that reaches the console via shell; script "
            "output is English only (comments, and docstrings that are not printed, may be Japanese), and a print or "
            "command whose stdout the caller writes to a file is marked '# stdout=file' (developer.md §4.7)"])
        self.assertEqual(notes, ["info: 3 script(s) checked"])

    def test_unreadable(self):
        root = console_repo({"a.py": "print('ok'\n", "b.py": "print('ok')\n"})
        (root / "c.sh").write_bytes("echo 日本\n".encode("shift_jis"))
        errors, _ = check.check_console(root)
        self.assertEqual([e.split(" (")[0] for e in errors], ["a.py:1: does not parse as Python 3", "c.sh: not UTF-8 text"])

    def test_japanese_only(self):
        # 記号(°・Δ・³・±・×・—・→)はよい。仮名・漢字・CJK の句読点・全角形は日本語
        self.assertEqual(self.py("print('dh = 1 m³ ± 0.1 °C × 2 — Δ → ①')\n"), [])
        self.assertEqual(self.py("print('(note)')\nprint('\\uff08note\\uff09')\nprint('a\\u3001b')\n"),
                         [(2, "\uff08"), (3, "\u3001")])

    def test_display_calls(self):
        src = ("import sys, argparse, warnings\n"
               "print('表示')\n"
               "sys.stderr.write('表示')\n"
               "sys.exit('終了')\n"
               "warnings.warn('警告')\n"
               "raise ValueError('誤り')\n"
               "assert x, '誤り'\n"
               "ap = argparse.ArgumentParser(description='説明')\n"
               "ap.add_argument('--x', help='説明')\n"
               "ap.error('誤り')\n"
               "input('入力')\n")
        self.assertEqual([line for line, _ in self.py(src)], list(range(2, 12)))

    def test_not_console(self):
        src = ('"""モジュールの説明"""\n'
               "import argparse\n"
               "ap = argparse.ArgumentParser(description=USAGE)     # 表示しない docstring は読まない\n"
               "def f():\n"
               '    """関数の説明"""\n'
               "    return 1\n"
               "ax.set_title('水深')                  # 図の文字\n"
               "with open('a.txt', 'w') as fp:\n"
               "    print('ファイルの中身', file=fp)    # ファイルに書く\n"
               "    fp.write('ファイル')\n"
               "if name == '水深':                    # 比較の中\n"
               "    print(d['水深'])                   # 添字の中\n"
               "print(x)  # 日本語のコメント\n")
        self.assertEqual(self.py(src), [])
        self.assertEqual(self.py("import sys\nprint('表示', file=sys.stderr)\n"), [(2, "表")])

    def test_docstring_as_usage(self):
        # 使い方の表示に使う docstring(__doc__)は表示として読む。報告は docstring の行
        for use in ("print(__doc__)", "raise SystemExit(__doc__)", "sys.exit(__doc__)",
                    "argparse.ArgumentParser(description=__doc__)",
                    "argparse.ArgumentParser(description=__doc__.splitlines()[0])",
                    "argparse.ArgumentParser(description=__doc__.split('\\n')[0])",
                    "u = __doc__.strip()\nprint(u)"):
            with self.subTest(use=use):
                src = '#!/usr/bin/env python3\n"""使い方"""\nimport argparse, sys\n' + use + "\n"
                self.assertEqual(self.py(src), [(2, "使")])
        self.assertEqual(self.py('"""usage"""\nprint(__doc__)\n'), [])
        self.assertEqual(self.py("print(__doc__)\n"), [])                    # docstring がない
        self.assertEqual(self.py('x = 1\n"""文"""\nprint(__doc__)\n'), [])  # 先頭でない文字列は docstring でない

    def test_stdout_file_marker(self):
        src = ("print('param = 1  ! 説明')  # stdout=file\n"
               "print('パラメータを書いた')\n"
               "sys.stdout.write('データ')  # stdout=file 呼び出し側が param.txt に書く\n")
        self.assertEqual(self.py(src), [(2, "パ")])

    def test_follow_names_and_calls(self):
        src = ("msg = '結果'\n"                                  # 1 変数
               "print(msg)\n"
               "def show(label, x):\n"                             # 3 引数: 呼び出し側の定数
               "    print(label, x)\n"
               "show('水深', 1)\n"
               "show(label='流量', x=2)\n"
               "def name():\n"
               "    return '名前'\n"                               # 8 戻り値
               "print(name())\n"
               "lines = []\n"
               "lines.append('行')\n"                              # 11 リストの要素
               "print('\\n'.join(lines))\n"
               "for k, v in {'キー': '値'}.items():\n"             # 13 for の変数
               "    print(v)\n"
               "print('{} 個'.format(3))\n")                       # 15 書式
        self.assertEqual([line for line, _ in self.py(src)], [1, 5, 6, 8, 11, 13, 15])

    def test_paths(self):
        # 添字の道筋: 組の 2 番目(英語)だけを表示するなら、1 番目(日本語。図に使う)は読まない
        src = ("NAMES = {'h': ('水深', 'depth'), 'q': ('流量', 'discharge')}\n"
               "for k in NAMES:\n"
               "    print(NAMES[k][1])\n")
        self.assertEqual(self.py(src), [])
        self.assertEqual(self.py(src.replace("[1]", "[0]")), [(1, "水")])
        self.assertEqual(self.py("pairs = [('水深', 'depth')]\nfor ja, en in pairs:\n    print(en)\n"), [])
        self.assertEqual(self.py("pairs = [('水深', 'depth')]\nfor ja, en in pairs:\n    print(ja)\n"), [(1, "水")])
        # 名前だけの呼び出しは関数に、属性の呼び出しはメソッドに結びつける
        src = ("def write(s):\n    print(s)\nopen('a', 'w').write('ファイル')\nwrite('表示')\n")
        self.assertEqual(self.py(src), [(4, "表")])

    def test_shell(self):
        src = ("#!/bin/bash\n"
               "# 日本語のコメント\n"
               'echo "計算を始めます"\n'                            # 3
               'echo "ファイルへ" > log.txt\n'
               'echo "追記" >> "$log"\n'
               'echo "標準エラー" >&2\n'                            # 6
               'echo "捨てない" 2>/dev/null\n'                      # 7
               'echo "分岐" | tee log.txt\n'                        # 8
               'echo "加工" | sed "s/a/b/" > out.txt\n'
               "sed -i 's/a/日本/' param.txt\n"
               '[ -f a ] || { echo "ない"; exit 1; }\n'             # 11
               'echo "a#b 日本"  # 引用符の中の # はコメントでない\n'  # 12
               "printf '日本\\n'  # stdout=file\n"
               "case $x in\n"
               "  a) sed -i 's/x/日本/' p.txt ;;\n"
               "esac\n"
               "run \\\n"
               '  "続けた行"\n')                                   # 18
        self.assertEqual([line for line, _ in self.sh(src)], [3, 6, 7, 8, 11, 12, 18])

    def test_heredocs(self):
        src = ("cat <<EOF\n"
               "表示\n"                                             # 2
               "EOF\n"
               "cat > param.txt <<EOF\n"
               "ファイル\n"
               "EOF\n"
               "python3 - \"$d\" <<'EOF'\n"
               "# コメント\n"
               "print('結果')\n"                                    # 9
               "open('a', 'w').write('ファイル')\n"
               "EOF\n")
        found = check.sh_console_texts(src)
        self.assertEqual([(line, ch) for line, ch, _ in found], [(2, "表"), (9, "結")])
        self.assertEqual(found[1][2], "print (line 9) in a Python heredoc")


COUNT_JA = "解説付きの例題が約 20 題あり、"
COUNT_EN = "there are about 20 explained examples, each"


def counts_repo(n, ja=COUNT_JA, en=COUNT_EN):
    """例題 n 個と、数えないもの(設定の見本・README のないディレクトリ・例題の中のページ・一覧)を持つ作業ディレクトリ"""
    root = Path(tempfile.mkdtemp())
    pages = [f"e{k:02d}/README.md" for k in range(n)]
    for page in pages + ["List_samples/README.md", "no_readme/param.txt", "e00/en/README.md", "e00/test1/README.md",
                         "README.md", "README.en.md"]:
        write(root, f"examples/{page}", "x\n")
    write(root, "README.ja.md", f"# t\n\n- **例題** — 洪水から\n  {ja}どれも\n")
    write(root, "README.md", f"# t\n\n- **Examples** — from floods,\n  {en} of\n")
    return root


class CountsTest(unittest.TestCase):
    def test_number_rounded_to_the_nearest_ten_passes(self):
        for n in (15, 20, 24):
            errors, notes = check.check_counts(counts_repo(n))
            self.assertEqual(errors, [], n)
            self.assertEqual(notes, [f"info: {n} example(s); the READMEs must say about 20"])

    def test_number_that_no_longer_rounds_is_reported_with_line(self):
        for n, want in ((25, 30), (14, 10)):
            errors, _ = check.check_counts(counts_repo(n))
            self.assertEqual(len(errors), 2, n)
            for rel, e in zip(("README.ja.md", "README.md"), errors):
                self.assertTrue(e.startswith(f"{rel}:4: says about 20 examples, but examples/ has {n}; write {want} "), e)

    def test_one_language_left_behind(self):
        errors, _ = check.check_counts(counts_repo(25, ja="解説付きの例題が約 30 題あり、"))
        self.assertEqual([e.split(":")[0] for e in errors], ["README.md"])

    def test_sentence_may_be_wrapped(self):
        root = counts_repo(25, ja="解説付きの例題が約\n  30 題あり、", en="there are about 20\n  explained examples, each")
        errors, _ = check.check_counts(root)
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("README.md:4: says about 20 examples"), errors[0])

    def test_reworded_sentence_and_missing_file(self):
        root = counts_repo(20, ja="例題が多数あり、")
        (root / "README.md").unlink()
        errors, _ = check.check_counts(root)
        self.assertEqual(len(errors), 2)
        self.assertTrue(errors[0].startswith("README.ja.md: the sentence that gives the number of examples was not found"))
        self.assertEqual(errors[1], "README.md: not found")


NML_READER = """\
module list_a
  use m_nmlfile, only : nmlfile_open
contains
subroutine list_a_read(fn)
  namelist /list_a/ aa
  call nmlfile_open(un, fn, "list_a")
  read(un, nml=list_a, iostat=ios, iomsg=iom)
end subroutine
end module
"""


class NmlfileTest(unittest.TestCase):
    def errors(self, name, body):
        root = Path(tempfile.mkdtemp())
        write(root, name, body)
        return check.check_nmlfile(root)

    def test_reader_that_uses_the_module_passes(self):
        self.assertEqual(self.errors("src/list_a.f90", NML_READER), ([], ["info: 1 source file(s) read a settings file"]))

    def test_plain_open_is_reported_with_line(self):
        body = NML_READER.replace("  use m_nmlfile, only : nmlfile_open\n", "  ! use m_nmlfile\n") \
                         .replace("read(un, nml=list_a,", "READ (un, &\n    & NML = list_a,")
        for name in ("src/list_a.f90", "utils/a/a.f90", "bmi/a.f90"):
            errors, _ = self.errors(name, body)
            self.assertEqual(len(errors), 1, name)
            self.assertTrue(errors[0].startswith(f"{name}:7: reads the namelist list_a but does not use m_nmlfile"), errors)

    def test_plain_open_in_another_procedure_of_a_list_module_is_reported(self):
        body = NML_READER.replace("end module\n", "subroutine peek(fn)\n  ! open(un, file=fn)\n"
                                  "  OPEN (newunit=un, file=fn, &\n    status='old')\n  call edge(un)\n"
                                  "end subroutine\nend module\n")
        errors, _ = self.errors("src/list_a.f90", body)
        self.assertEqual(len(errors), 1, errors)
        self.assertTrue(errors[0].startswith("src/list_a.f90:11: opens a settings file with a plain open"), errors)
        self.assertEqual(self.errors("src/m_a.f90", body)[0], [])      # 再開データなども開くモジュールは対象外

    def test_own_header_comments_strings_and_test_programs_are_not_counted(self):
        header = NML_READER.replace("  use m_nmlfile, only : nmlfile_open\n", "") + "write(un, nml=list_a)\n"
        self.assertEqual(self.errors("src/m_state.f90", header)[0], [])
        quoted = "print *, 'read(un, nml=list_a)'   ! read(un, nml=list_a)\nend\n"
        self.assertEqual(self.errors("src/m_a.f90", quoted), ([], ["info: 0 source file(s) read a settings file"]))
        self.assertEqual(self.errors("test/a/a.f90", NML_READER.replace("  use m_nmlfile, only : nmlfile_open\n", ""))[0], [])

    def test_read_without_iomsg_is_reported(self):
        errors, _ = self.errors("src/list_a.f90", NML_READER.replace(", iomsg=iom", ""))
        self.assertEqual(len(errors), 1, errors)
        self.assertTrue(errors[0].startswith("src/list_a.f90:7: reads the namelist list_a without iomsg"), errors)

    def table(self, rows, reader=NML_READER.replace("(un, fn,", "(un, p%fn_a,")):
        """表の行と、読む所を 1 つ(list_a を fn_a のファイルから)持つリポジトリの報告"""
        root = Path(tempfile.mkdtemp())
        write(root, "src/m_nmlfile.f90", "module m_nmlfile\n" + "".join(f"  {r}, &\n" for r in rows) + "end module\n")
        write(root, "src/m_sysparam.f90", "namelist /list_sysparam/ dt, &   ! fn_z\n    fn_a, fn_b\n")
        write(root, "src/list_a.f90", reader)
        return check.check_nmlfile(root)

    def test_table_of_the_groups(self):
        old = 't_group("list_boundary", "fn_b")'                       # 前の版の名前は、読む所がなくてよい
        good = 't_group("list_a", "fn_a")'
        self.assertEqual(self.table([good, old]),
                         ([], ["info: 1 source file(s) read a settings file", "info: 2 group name(s) in the table of src/m_nmlfile.f90"]))
        for rows, want in (([old], "src/list_a.f90:7: reads the namelist list_a, but the table"),
                           ([good, 't_group("list_b", "fn_b")'], "src/m_nmlfile.f90:3: nothing reads the group list_b"),
                           (['t_group("list_a", "fn_b")'], 'src/m_nmlfile.f90:2: list_a has "fn_b", but src/list_a.f90:7 reads it'),
                           (['t_group("list_a", "")'], 'src/m_nmlfile.f90:2: list_a has "", but src/list_a.f90:7 reads it'),
                           ([good, 't_group("list_boundary", "fn_z")'], "src/m_nmlfile.f90:3: fn_z is not a variable of")):
            errors, _ = self.table(rows)
            self.assertEqual(len(errors), 1, errors)
            self.assertTrue(errors[0].startswith(want), errors)

    def test_group_read_from_a_file_that_is_not_named_by_a_fn_variable(self):
        errors, _ = self.table(['t_group("list_a", "")'], NML_READER)      # utils の設定ファイルなど
        self.assertEqual(errors, [])

    def test_real_repository_is_clean(self):
        errors, notes = check.check_nmlfile(Path(__file__).resolve().parents[2])
        self.assertEqual(errors, [])
        self.assertGreater(int(re.search(r"\d+", notes[0]).group()), 40)
        self.assertGreater(int(re.search(r"\d+", notes[1]).group()), 50)


GLOSS_JA = """\
# 用語集

## 1. 格子

| 用語 | 英語 | 意味 | くわしいページ | ほかの言い方 |
|---|---|---|---|---|
| セル | cell | 小さな区画 | [クーラン数](a.md) | 同じ意味: メッシュ。使わない: マス目 |
| 格子幅 | grid spacing | セルの一辺の長さ | [クーラン数](a.md) | 同じ意味: セル幅(幅を数えるとき)。使わない: 格子間隔、格子の幅 |
| 移動限界水深 | threshold depth | 動かないとみなす水深 | [格子](a.md) | 使わない: 限界水深(`dd`) |

## 2. 流れ

| 用語 | 英語 | 意味 | くわしいページ | ほかの言い方 |
|---|---|---|---|---|
| 限界流、限界水深 | critical flow, critical depth | フルード数が 1 の流れ | [越流](a.md) | |
| 河道セル | channel cell | 川として扱うセル | [地理情報](a.md) | 使わない: 川のセル |

## 3. 文書を書く人へ

- 表のない節。
"""
GLOSS_EN = """\
# Glossary

## 1. Grid

| Term | Japanese | Meaning | Page | Other names |
|---|---|---|---|---|
| cell | セル | A small piece | [Courant](a.md) | also: mesh |
| grid spacing | 格子幅 | The side of a cell | [Courant](a.md) | also: cell size |
| threshold depth | 移動限界水深 | The depth below which water is taken not to move | [Grid](a.md) | avoid: threshold depth of movement |

## 2. Flow

| Term | Japanese | Meaning | Page | Other names |
|---|---|---|---|---|
| critical flow, critical depth | 限界流、限界水深 | Froude number 1 | [Overflow](a.md) | |
| channel cell | 河道セル | A cell treated as river | [Geography](a.md) | avoid: river cell |

## 3. For writers

- A section without a table.
"""


def glossary_repo(files=None, ja=GLOSS_JA, en=GLOSS_EN):
    root = Path(tempfile.mkdtemp())
    write(root, "docs/glossary.md", ja)
    write(root, "docs/en/glossary.md", en)
    for name, body in (files or {}).items():
        write(root, name, body)
    return root


class GlossaryTest(unittest.TestCase):
    def errors(self, files=None, **pages):
        return check.check_glossary(glossary_repo(files, **pages))[0]

    def test_matching_pages_pass(self):
        errors, notes = check.check_glossary(glossary_repo({"docs/a.md": "格子幅は 10 m。\n"}))
        self.assertEqual(errors, [])
        self.assertEqual(notes, ["info: 5 row(s) in each version; 7 word(s) not to use searched in 1 file(s)"])

    def test_missing_page(self):
        root = glossary_repo()
        (root / "docs/en/glossary.md").unlink()
        self.assertEqual(check.check_glossary(root)[0], ["docs/en/glossary.md: not found"])

    def test_rows_of_the_two_versions(self):
        row = "| cell | セル | A small piece | [Courant](a.md) | also: mesh |\n"
        errors = self.errors(en=GLOSS_EN.replace(row, ""))             # 1 行足りない: 節ごとに最初の 1 つだけ
        self.assertEqual(len(errors), 1, errors)
        self.assertTrue(errors[0].startswith("docs/en/glossary.md:7: the row | grid spacing | 格子幅 | does not match "
                                             "| セル | cell | at docs/glossary.md:7"), errors)
        last = "| channel cell | 河道セル | A cell treated as river | [Geography](a.md) | avoid: river cell |\n"
        errors = self.errors(en=GLOSS_EN.replace(last, ""))            # 末尾の 1 行がない
        self.assertEqual(len(errors), 1, errors)
        self.assertIn('1 row(s) in "2. Flow", but "2. 流れ" of docs/glossary.md has 2', errors[0])
        errors = self.errors(en=GLOSS_EN.replace("| cell | セル |", "| cells | セル |"))      # 対訳が違う
        self.assertTrue(errors[0].startswith("docs/en/glossary.md:7: the row | cells | セル | does not match"), errors)

    def test_form_of_the_tables(self):
        for old, new, want in (
                ("| 小さな区画 |", "| |", "docs/glossary.md:7: the cell 意味 is empty"),
                ("小さな区画", "あ" * 81, "docs/glossary.md:7: the meaning has 81 characters (limit 80)"),
                ("| 意味 | くわしいページ |", "| くわしいページ | 意味 |", "docs/glossary.md:5: the header row must be"),
                ("| 河道セル | channel cell |", "| 河道セル | channel cell | x |", "docs/glossary.md:16: the row has 6 cells"),
                ("| 河道セル |", "| セル |", "docs/glossary.md:16: セル is already a term in line 7")):
            errors = self.errors(ja=GLOSS_JA.replace(old, new, 1))
            self.assertTrue(any(e.startswith(want) for e in errors), (want, errors))

    def test_word_not_to_use_that_is_also_a_term(self):
        errors = self.errors(ja=GLOSS_JA.replace("使わない: 川のセル", "使わない: 格子幅"))
        self.assertTrue(errors[0].startswith("docs/glossary.md:16: 格子幅 is listed as a word not to use, but"), errors)

    def test_words_found_in_every_kind_of_file(self):
        files = {"docs/a.md": "# a\n\n格子間隔は 10 m。\n", "examples/x/param.txt": "&list_a\n  dx = 1.0 ! 格子の幅 (m)\n/\n",
                 "examples/x/plot.py": "x = 1\nlabel = ('川のセル', 'River cells')\n",
                 "examples/x/figs/a.svg": '<svg>\n<path d="M0"/>\n<text x="1">マス目</text>\n<!-- 格子間隔 -->\n</svg>\n'}
        found = [e.split(" is a word")[0] for e in self.errors(files)]
        self.assertEqual(found, ['docs/a.md:3: "格子間隔"', 'examples/x/figs/a.svg:3: "マス目"',
                                 'examples/x/figs/a.svg:4: "格子間隔"', 'examples/x/param.txt:2: "格子の幅"',
                                 'examples/x/plot.py:2: "川のセル"', 'examples/x/plot.py:2: "river cell"'])
        self.assertIn('write "格子幅" (docs/glossary.md; developer.md §280)', self.errors(files)[0])

    def test_wrapped_words(self):
        files = {"docs/a.md": "水は 1 つの格子間\n隔を進む。\n\n> The threshold depth\n> of movement is 1 mm.\n",
                 "a/p.txt": "! 川の\n!   セルの水深\n"}
        self.assertEqual([e.split(" is a word")[0] for e in self.errors(files)],
                         ['a/p.txt:1: "川のセル"', 'docs/a.md:1: "格子間隔"', 'docs/a.md:4: "threshold depth of movement"'])

    def test_words_joined_by_a_hyphen(self):
        errors = self.errors({"docs/a.md": "Distance from the river-cell centre.\n"})
        self.assertEqual([e.split(" is a word")[0] for e in errors], ['docs/a.md:1: "river cell"'])

    def test_line_breaks_written_in_a_string(self):                     # 図のラベルの \n
        errors = self.errors({"a/Fig.py": "x = 1\nlabel = T('中心は川の\\nセル', 'integrated from the\\nriver-cell centre')\n"})
        self.assertEqual([e.split(" is a word")[0] for e in errors], ['a/Fig.py:2: "川のセル"', 'a/Fig.py:2: "river cell"'])

    def test_places_that_are_not_counted(self):
        for body in ("格子幅(格子間隔とも呼ぶ)。", "小さなマス目(**セル**)に分ける。", "A channel cell (river cell) is wet.",
                     "堰の限界水深は 0.4 m。", "移動限界水深 `dd` を下げる。", "本川のセルと支川のセル。",
                     "The number of main-river cells.", "[^a]: 山田 (2000): 格子間隔の影響. 論文集, 1.",
                     "[図](figs/格子間隔.svg) と https://example.org/格子間隔"):
            self.assertEqual(self.errors({"docs/a.md": body + "\n"}), [], body)

    def test_word_with_a_code_needs_it_in_the_same_line(self):
        for body, n in (("限界水深 `dd` を下げる。", 1), ("dd = 0.001 ! 限界水深 (m)", 1), ("限界水深 add", 0), ("限界水深\n\n`dd`", 0)):
            self.assertEqual(len(self.errors({"docs/a.md": body + "\n"})), n, body)

    def test_fortran_source(self):                                      # コメントと表示の文。コードの DD は dd と同じ
        files = {"src/m_a.f90": "real :: d  ! 格子間隔の\n!   逆数\nIF (D(I,J) .GT. DD) THEN ! 限界水深\nhc = 1.0 ! 堰の限界水深\n",
                 "utils/b/b.f90": "print *, \"Number of river cells =\", n\n", "docs/a.md": "限界水深 DD\n"}
        self.assertEqual([e.split(" is a word")[0] for e in self.errors(files)],
                         ['src/m_a.f90:1: "格子間隔"', 'src/m_a.f90:3: "限界水深"', 'utils/b/b.f90:1: "river cell"'])

    def test_files_that_are_not_searched(self):
        names = ("docs/developer/001.md", "docs/developer.md", "docs/handoff/00a.md", "docs/a_plan.md", "utils/a/Run.sh",
                 "tools/a/a.py", "test/a/reference/param.txt", "CLAUDE.md")
        self.assertEqual(self.errors({n: "格子間隔\n" for n in names}), [])

    def test_real_repository_is_clean(self):
        errors, notes = check.check_glossary(Path(__file__).resolve().parents[2])
        self.assertEqual(errors, [])
        self.assertGreater(int(re.search(r"\d+", notes[0]).group()), 200)


if __name__ == "__main__":
    unittest.main()
