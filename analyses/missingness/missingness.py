"""300 会話それぞれの投票行列（参加者 × 意見）が、どれだけ空いているかを数える。

使い方（repo の根で）: python3 analyses/missingness/missingness.py
読むもの: clean/reports.csv（残した 300 会話）、clean/comments.csv（意見のモデレーション）、votes/<会話の番号>.csv.gz
書くもの: analyses/missingness/results/missingness.csv（会話ごと）、analyses/missingness/results/summary.md

行列の定義: 行 = 1 票以上入れた参加者、列 = 1 票以上入った意見のうち、主催者が却下していない意見（moderated が -1 でない）。
同じ人が同じ意見に複数回投票したら最後の 1 票だけ数える。
- missing    : 票の無いマスの割合（パス = 0 は回答ありとして数える）
- missing_ad : 賛成か反対の無いマスの割合（パスも欠損として数える）
参考に、列の取り方を変えた値も出す。
- missing_incl_rejected : 却下した意見も列に入れたとき（2026-12-20 より前の数え方）
- missing_approved      : 承認した意見（moderated = 1）だけを列にしたとき

却下した意見を外す理由（2026-12-20 に改めた）：却下した意見は参加者に
表示されなくなるので、そのマスが空くのは参加者が答えなかったからではない。却下の前に入った票があると、前の数え方では
その意見が列に入り、ほとんど空の列として欠損率を押し上げていた（300 会話の列の 38% が却下した意見）。
未判定（moderated = 0）の意見は残す。厳しいモデレーションの会話では表示されなかったかもしれないが、会話ごとの設定は分からない。
"""
import collections
import csv
import gzip
import io
import os
import statistics

csv.field_size_limit(10**9)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
OUT = os.path.join(HERE, "results")


def matrix(pairs, keep):
    ps = {k: v for k, v in pairs.items() if keep(k[1])}
    voters = {v for v, _ in ps}
    comments = {c for _, c in ps}
    cells = len(voters) * len(comments)
    ad = sum(1 for _, v in ps.values() if v in (1, -1))
    per_voter = collections.Counter(v for v, _ in ps)
    return dict(voters=len(voters), comments=len(comments), cells=cells, filled=len(ps),
                voter_median=statistics.median(per_voter.values()) if per_voter else None,
                missing=1 - len(ps) / cells if cells else None, missing_ad=1 - ad / cells if cells else None)


def stats(path, mod):
    pairs = {}
    rows = csv.DictReader(io.StringIO(gzip.open(path).read().decode("utf-8", errors="replace")))
    for i, r in enumerate(rows):
        key = (r["voter-id"], r["comment-id"])
        t = (int(float(r["timestamp"] or 0)), i)
        if key not in pairs or t >= pairs[key][0]:
            pairs[key] = (t, int(float(r["vote"])))
    main = matrix(pairs, lambda c: mod.get(c) != "-1")
    main["participants"] = len({v for v, _ in pairs})  # 会話を大きさで分けるときは、この人数（列を絞る前）を使う
    main["rejected_with_votes"] = len({c for _, c in pairs if mod.get(c) == "-1"})
    main["missing_incl_rejected"] = matrix(pairs, lambda c: True)["missing"]
    main["missing_approved"] = matrix(pairs, lambda c: mod.get(c) == "1")["missing"]
    return main


def quart(xs):
    xs = sorted(xs)
    q = statistics.quantiles(xs, n=4, method="inclusive")
    return [xs[0], q[0], q[1], q[2], xs[-1]]


def main():
    os.makedirs(OUT, exist_ok=True)
    reps = [r for r in csv.DictReader(open(os.path.join(ROOT, "clean", "reports.csv"), encoding="utf-8")) if r["kept"] == "1"]
    mod = {}
    for c in csv.DictReader(open(os.path.join(ROOT, "clean", "comments.csv"), encoding="utf-8")):
        mod.setdefault(c["conversation"], {})[c["comment_id"]] = c["moderated"]
    rows = []
    for r in reps:
        s = stats(os.path.join(ROOT, "votes", r["conversation"] + ".csv.gz"), mod.get(r["conversation"], {}))
        rows.append(dict(conversation=r["conversation"], report_id=r["report_id"], source=r["source"], **s))
    cols = ["conversation", "report_id", "source", "participants", "voters", "comments", "cells", "filled", "missing", "missing_ad",
            "rejected_with_votes", "missing_incl_rejected", "missing_approved"]
    with open(os.path.join(OUT, "missingness.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for x in rows:
            w.writerow({c: (round(x[c], 6) if isinstance(x[c], float) else ("" if x[c] is None else x[c])) for c in cols})
    L = ["# 投票行列の欠損率（300 会話、2026-11-19 の時点の票）", "",
         "会話ごとの欠損率を並べた四分位。列は、票の入った意見のうち主催者が却下していない意見。「全マス合算」は全会話のマスを足し合わせた割合。", "",
         "| 範囲 | 会話 | 最小 | Q1 | 中央値 | Q3 | 最大 | 全マス合算 | パスも欠損に数えたときの中央値 | 却下した意見も入れたときの中央値 | 承認した意見だけのときの中央値 |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for label, rs in (("全部", rows), ("参加者 100 人以上", [x for x in rows if x["participants"] >= 100]),
                      ("参加者 1,000 人以上", [x for x in rows if x["participants"] >= 1000])):
        inc = statistics.median(x["missing_incl_rejected"] for x in rs)  # 前の数え方は、却下の意見だけの会話も入れた全部で
        rs = [x for x in rs if x["cells"]]
        m = quart([x["missing"] for x in rs])
        pooled = 1 - sum(x["filled"] for x in rs) / sum(x["cells"] for x in rs)
        ad = statistics.median(x["missing_ad"] for x in rs)
        ap = statistics.median(x["missing_approved"] for x in rs if x["missing_approved"] is not None)
        L.append(f"| {label} | {len(rs)} | " + " | ".join(f"{v:.1%}" for v in m) + f" | {pooled:.1%} | {ad:.1%} | {inc:.1%} | {ap:.1%} |")
    L += ["", f"列から外した却下の意見（票の入ったもの）：{sum(x['rejected_with_votes'] for x in rows):,}（{sum(1 for x in rows if x['rejected_with_votes'])} 会話）。"
          "却下の意見だけに投票した会話は、行列が作れないので数えていない。"]
    big = [x for x in rows if x["participants"] >= 1000 and x["cells"]]
    L += ["", f"参加者 1,000 人以上の {len(big)} 会話について（列は上と同じ、却下していない意見）：", "",
          f"- 意見の数の、会話ごとの中央値：{statistics.median(x['comments'] for x in big):g}",
          f"- 1 人あたりの票の平均（埋まったマス ÷ 参加者）の、会話ごとの中央値：{statistics.median(x['filled'] / x['voters'] for x in big):.1f}",
          f"- 1 人あたりの票の中央値（真ん中の人）の、会話ごとの中央値：{statistics.median(x['voter_median'] for x in big):g}"]
    open(os.path.join(OUT, "summary.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
