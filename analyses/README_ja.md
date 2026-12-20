# 分析

[English](README.md)

README の「分かったこと」を出した分析です。どれも、この repo の公開データ（`votes/`・`groups.csv`・`clean/`）だけから、1 分ほどで走ります。`histograms.py` だけは matplotlib が要り、ほかは標準の Python だけで走ります。LLM は使っていません。

| フォルダ | 中身 |
|---|---|
| `basic-stats/` | 参加の偏り、票の中身、モデレーションと主催者、Polis のグループと時間 |
| `missingness/` | 投票の行列はどれだけ空いているか |

数はすべて 2026-11-19 に取った時点の票から出しています。
