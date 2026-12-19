#!/bin/bash
# =====================================================================
# 回帰テスト: reference の作成・比較
#   計算結果ディレクトリ($resdir)内のファイルを ./reference と比較する。
#
#   使い方(各テストディレクトリの Run スクリプトから、実行成功後に):
#     ../Scripts/Compare_ref.sh Log.txt        result/Log.txt を比較(なければ作成)
#     ../Scripts/Compare_ref.sh -u Log.txt     reference を今回の結果で更新
#     ULP=1 ../Scripts/Compare_ref.sh Log.txt  最終表示桁1つ分まで許容
#
#   ファイル名はベース名で指定する(resdir 内のパスとして解釈される)。
#   カレントディレクトリの param.txt が reference と不一致の場合は
#   比較不能として報告する。
#
#   reference は、既定のビルド(make.inc の OPT = strict。浮動小数点の値を変える
#   最適化を使わない)の逐次の結果で作ってある(gfortran 13.3、glibc 2.39、FMA を
#   持つ x86-64 の Linux)。strict の結果は、式を変えないコードの書き換え・
#   最適化の段階(-Og と -O3)・-march の指定・gfortran の版(13.3・14.2・15.2)・
#   スレッド数によらず同じ値になることを確かめてあるので、既定の照合は完全一致
#   (許容 0・全列)である。MPI の結果も、同じ逐次の reference と完全一致で照合する
#   (確かめた範囲は developer.md §169)。
#   数学ライブラリ(libm)の実装には依る。glibc 2.43 は erf・erfc・gamma 関数の
#   最終ビットが glibc 2.39 と違い(vzcol・vzzone の Log.txt が 1 量子違う)、FMA を
#   持たない CPU では glibc が数学関数の別の実装を選ぶ。別のコンパイラ(flang など)
#   でも最終桁が変わり得る(そのときは下の環境変数の許容で見比べる)。
#   直近のビルドが OPT = fast(-Ofast)のときは、結果の最終桁がコードの形・
#   コンパイラの版・CPU で変わるので、reference と照合せず(SKIP を表示して
#   戻り値 0)、reference の作成・更新もしない(更新 -u は戻り値 2 で断る)。
#   直近のビルドの OPT は src のスタンプ .mode_<MODE>_<MPIID>_<PREC>_<OPT> の末尾から
#   読む(スタンプは直近のビルドのものが 1 つだけある。スタンプがないときは
#   分からないので、照合・作成・更新をこれまでどおり行う)。
#
#   環境変数:
#     RESDIR : 計算結果ディレクトリ (既定 result。param の dir_result に合わせる)
#     許容誤差 = ATOL + RTOL*max(|a|,|b|) + ULP*量子
#     RTOL : 相対許容誤差 (既定 0)
#     ATOL : 絶対許容誤差 (既定 0)
#     ULP  : 印字の最終桁を単位とした許容誤差 (既定 0)
#            量子は各数値の表示形式から自動決定する
#            (例: 12.1298 → 1e-4, 0.0050462962963 → 1e-13, 98.6 → 0.1)
#            差を量子の整数個に丸めて比較し、「ULP 個以内(ちょうど
#            ULP 個を含む)は一致、超えたら不一致」と判定する。
#            (判定式: d <= ATOL + RTOL*max(|a|,|b|) または 量子数 <= ULP)
#            数値トークンは末尾の % と CSV の区切りカンマを除いて判定する
#            (wq.csv のような "値," の並びも数値として許容誤差が効く)
#     SKIPCOLS : 比較から除外する列番号(空白区切りトークンの番号)。
#            カンマ区切りで複数指定可 (例: SKIPCOLS=4 → Log の Runge 列を除外)
#     許容と列の除外は、各ケースの Run スクリプトでは設定しない。別のコンパイラ
#     (数学関数の実装が違う)の結果を見比べるときなどに、実行時に環境変数で
#     与える(例: ULP=1 SKIPCOLS=4 ./Run.sh)
#
#   戻り値: 0=PASS・reference 作成/更新・fast のビルドの SKIP, 1=FAIL, 2=比較不能
# =====================================================================
refdir=reference
resdir=${RESDIR:-result}
param=param.txt

update=0
if [ "$1" = "-u" ]; then
    update=1
    shift
fi

if [ $# -lt 1 ]; then
    echo "usage: Compare_ref.sh [-u] file1 [file2 ...]" >&2
    exit 2
fi

# --- 対象ファイルの存在確認 ---
for f in "$@"; do
    if [ ! -e "$resdir/$f" ]; then
        echo "ERROR: $resdir/$f not found (do dir_result and RESDIR match?)" >&2
        exit 2
    fi
done

# --- 直近のビルドの最適化(make.inc の OPT)。src のスタンプの末尾から読む ---
#   (fast・strict 以外 = スタンプがない・OPT を持たない古い形式のときは空)
build_opt=
stamp=$(ls ../../src/.mode_* 2>/dev/null | head -n 1)
case ${stamp##*_} in
    fast|strict) build_opt=${stamp##*_} ;;
esac

# --- reference の作成(作成・更新の共通処理) ---
make_reference() {
    mkdir -p "$refdir"
    cp -p "$param" "$refdir"/
    for f in "$@"; do
        cp -p "$resdir/$f" "$refdir"/
    done

    # 環境記録(比較対象ではないので env/ に分離)
    local envdir=$refdir/env
    mkdir -p "$envdir"
    cp -p ./Screen.log "$envdir"/ 2>/dev/null
    cp -p ../../make.inc "$envdir"/ 2>/dev/null
    # 実行ファイル: Run_case.sh が ENCFLOW_EXE で伝える。直接呼ばれた
    # 場合は存在するリンクから推定する(共存時は encflow を優先)
    local exe=${ENCFLOW_EXE:-}
    if [ -z "$exe" ]; then
        local c
        for c in ./encflow ./encflow_mpi ./a.out; do
            if [ -e "$c" ]; then exe=$c; break; fi
        done
    fi
    {
        echo "date      : $(date '+%Y-%m-%d %H:%M:%S')"
        echo "host      : $(hostname)"
        echo "user      : $USER"
        echo "pwd       : $PWD"
        echo "exe       : $(readlink -f "$exe" 2>/dev/null)"
        echo "mode      : $(ls ../../src/.mode_* 2>/dev/null | sed 's/.*\.mode_//')"
        echo "modules   : ${LOADEDMODULES:-(no modules)}"
        ldd "$(readlink -f "$exe")" 2>/dev/null | grep -iE 'mpi|gfortran|ifcore|nvf' \
            | sed 's/^/lib       : /'
    } > "$envdir/BUILDINFO.txt"
}

# --- fast のビルド: reference と照合しない・作らない・更新しない ---
if [ "$build_opt" = fast ]; then
    if [ $update -eq 1 ]; then
        echo "ERROR: the latest build is OPT=fast; the reference is not updated from its results" >&2
        echo "  (references are made with the default build: cd ../../src && make OPT=strict install)" >&2
        exit 2
    fi
    echo "=== SKIP: the latest build is OPT=fast; its results are not compared with the reference ==="
    echo "    (references are made with the default build, OPT=strict; no reference is created either)"
    exit 0
fi

# --- 更新モード ---
if [ $update -eq 1 ]; then
    rm -rf "$refdir"
    make_reference "$@"
    echo "=== REFERENCE UPDATED: current results saved as the new reference ==="
    echo "    (verify the results by plotting etc. before trusting them)"
    exit 0
fi

# --- 初回: reference 作成 ---
if [ ! -d "$refdir" ]; then
    make_reference "$@"
    echo "=== REFERENCE CREATED: no reference existed; current results saved as the reference ==="
    echo "    (nothing was compared this first time; be sure to verify the results)"
    exit 0
fi

# --- param.txt の一致確認(! コメントと空白を正規化して比較) ---
norm_param() {
    sed -e 's/!.*//' -e 's/[[:space:]]\{1,\}/ /g' -e 's/^ //' -e 's/ $//' "$1" \
    | grep -v '^$'
}
if ! diff <(norm_param "$param") <(norm_param "$refdir/$param") > /dev/null 2>&1; then
    echo "=== SKIP: param.txt differs from the reference; cannot compare ==="
    echo "    if the change is intended, update the reference with ./Run.sh -u"
    exit 2
fi

# --- ファイルごとの比較 ---
if [ -n "$SKIPCOLS" ]; then
    echo "      (column(s) $SKIPCOLS excluded from comparison)"
fi
status=0
for f in "$@"; do
    cf=$resdir/$f
    rf=$refdir/$(basename "$f")
    if [ ! -e "$rf" ]; then
        echo "FAIL: $f (not present in the reference)"
        status=1
        continue
    fi

    if cmp -s "$cf" "$rf"; then
        echo "PASS: $cf (identical)"
        continue
    fi

    # 完全一致でない場合: トークン単位の数値比較(許容誤差付き)
    awk -v rtol="${RTOL:-0}" -v atol="${ATOL:-0}" -v ulp="${ULP:-0}" \
        -v skipcols="${SKIPCOLS:-}" '
        BEGIN {
            nsk = split(skipcols, sk, ",")
            for (m = 1; m <= nsk; m++) {
                c = sk[m] + 0
                if (c > 0) skipset[c] = 1
            }
        }
        function abs(x) { return x < 0 ? -x : x }
        function isnum(s) {
            return (s ~ /^[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eEdD][+-]?[0-9]+)?$/)
        }
        # 印字表現から「最終表示桁1つ分」の大きさ(量子)を求める
        #   12.1298 → 1e-4,  148225 → 1,  1.23e-05 → 1e-07(小数2桁+指数-5)
        function tokquantum(s,   t, epos, mant, ex, d) {
            t = s
            gsub(/[dD]/, "e", t)
            epos = index(t, "e")
            ex = 0
            mant = t
            if (epos > 0) {
                ex = substr(t, epos + 1) + 0
                mant = substr(t, 1, epos - 1)
            }
            d = 0
            if (index(mant, ".") > 0) d = length(mant) - index(mant, ".")
            return 10^(ex - d)
        }
        NR == FNR {
            nref_tok[FNR] = split($0, t)
            for (i = 1; i <= nref_tok[FNR]; i++) ref[FNR, i] = t[i]
            nref = FNR
            next
        }
        {
            ncur = FNR
            n = split($0, t)
            if (FNR > nref || n != nref_tok[FNR]) {
                nbad++
                if (msg == "") msg = "row " FNR ": row or column count mismatch"
                next
            }
            for (i = 1; i <= n; i++) {
                if (i in skipset) continue
                a = ref[FNR, i]; b = t[i]
                ga = a; gb = b
                # 末尾の % と CSV の区切りカンマは数値判定の前に除く
                # (wq.csv の "5.6583419E+01," が文字列比較に落ちて
                #  RTOL/ULP の許容が効かなくなるのを防ぐ)
                sub(/%$/, "", ga); sub(/%$/, "", gb)
                sub(/,$/, "", ga); sub(/,$/, "", gb)
                if (isnum(ga) && isnum(gb)) {
                    qa = tokquantum(ga); qb = tokquantum(gb)
                    q = (qa < qb ? qa : qb)   # 表示桁数が違えば細かい方を採用
                    gsub(/[dD]/, "e", ga); gsub(/[dD]/, "e", gb)
                    x = ga + 0; y = gb + 0
                    d = abs(x - y)
                    s = (abs(x) > abs(y) ? abs(x) : abs(y))
                    # 差を「最終表示桁いくつ分か」の整数 nq に量子化する。
                    # 印字値どうしの差は量子の整数倍なので、丸めによって
                    # 二進化誤差が排除され、nq == ULP の境界をちょうどで
                    # 判定できる(nq <= ULP は一致、超えたら不一致)
                    nq = int(d / q + 0.5)
                    if (d > atol + rtol * s && nq > ulp) {
                        nbad++
                        rd = (s > 0 ? d / s : 0)
                        if (rd >= maxrd) {
                            maxrd = rd
                            msg = "row " FNR " col " i ": " a " vs " b " (diff " nq " quanta)"
                        }
                    } else if (d > 0) {
                        nflip++    # 許容内の微小差(最終桁ズレ等)を数える
                    }
                } else if (a != b) {
                    nbad++
                    if (msg == "") msg = "row " FNR " col " i ": \"" a "\" vs \"" b "\""
                }
            }
        }
        END {
            if (ncur != nref) {
                nbad++
                if (msg == "") msg = "row count mismatch (ref:" nref " vs now:" ncur ")"
            }
            if (nbad > 0) {
                printf("      %d mismatches, max relative difference %.3e (%s)\n", nbad, maxrd, msg)
                if (nflip > 0) printf("      (plus %d small differences within tolerance)\n", nflip)
                exit 1
            }
            if (nflip > 0) printf("      %d small differences within tolerance (ULP=%s RTOL=%s ATOL=%s)\n", nflip, ulp, rtol, atol)
            exit 0
        }
    ' "$rf" "$cf"

    if [ $? -eq 0 ]; then
        echo "PASS: $cf (within tolerance)"
    else
        echo "FAIL: $cf"
        status=1
    fi
done

if [ $status -eq 0 ]; then
    echo "=== regression test PASS ==="
else
    echo "=== regression test FAIL: if the change is intended, update the reference with ./Run.sh -u ==="
    echo "    (the reference holds the results of the default build, OPT=strict, with gfortran on x86-64 Linux;"
    echo "     another compiler, math library or CPU type can change the last digits: see docs/install.md)"
fi
exit $status
