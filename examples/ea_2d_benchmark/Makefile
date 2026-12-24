# ENCflow/examples/ea_2d_benchmark/Makefile: 9 つのテスト(test1/〜test8b/)をまとめて動かす
#   1 つのテストだけなら、そのディレクトリで make(各テストの README。規則は case.mk)
#   make          Test 1〜7 の入力と設定を作る
#   make run      Test 1〜6 を計算する(1 時間 40 分ほど)
#   make run7     Test 7(川と氾濫原。72 時間分)を計算する(4 時間ほど)
#   make run8     Test 8A・8B(市街地)の公開データを取り寄せ(fetch_test8.py。初回だけ。ネットワークが要る)、計算する(2 時間ほど)
#   make sens     Test 1〜7 の感度のケースを計算する(3 時間ほど)
#   make sens8    Test 8A・8B の感度のケースを計算する(1 時間 20 分ほど)
#   make figs     計算の終わったテストの図と、このページの図(plot_overview.py。すべてのテストが終わっているとき)
#   make tables   計算の終わったテストの数表(英語)と、このページの表の値
#   make clean    リンクと生成物を削除する(取り寄せた data_test8/ は残す)
# 時間は、4 コアの計算機で 2 スレッドを使ったときの目安。スレッド数は OMP_NUM_THREADS で指定する
# data_ea2013/ は英国環境庁の公開データと報告書の図から作ったデータ(extract_inputs.py。README の「データの出典と利用条件」)

T16	= test1 test2 test3 test4 test5 test6
T8	= test8a test8b

define EACH
@for d in $(1); do $(MAKE) --no-print-directory -C $$d $(2) || exit 1; done
endef

# 既定の計算が終わっているテストだけで動かす
define DONE
@for d in $(T16) test7 $(T8); do \
    if [ -e $$d/result/H9999.bil ] || [ -e $$d/result_6a/H9999.bil ]; then $(MAKE) --no-print-directory -C $$d $(1) || exit 1; \
    else echo "$$d: not computed yet"; fi; \
done
endef

all:
	$(call EACH,$(T16) test7,all)

run:
	$(call EACH,$(T16),run)

run7:
	$(call EACH,test7,run)

run8:
	$(call EACH,$(T8),run)

sens:
	$(call EACH,$(T16) test7,sens)

sens8:
	$(call EACH,$(T8),sens)

figs:
	$(call DONE,figs)
	python3 plot_overview.py
	python3 plot_overview.py en

tables:
	$(call DONE,tables)
	@python3 plot_overview.py tables

install: all

clean:
	$(call EACH,$(T16) test7 $(T8),clean)
	rm -rf __pycache__

.PHONY: all run run7 run8 sens sens8 figs tables install clean
