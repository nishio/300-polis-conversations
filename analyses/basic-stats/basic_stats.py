"""300 会話の基本の数：参加の偏り、票の中身、モデレーションと主催者、Polis のグループと時間。LLM は使わない。

使い方（repo の根で）: python3 analyses/basic-stats/basic_stats.py
読むもの: clean/reports.csv（残した 300 会話）、clean/comments.csv（意見ごとの印）、votes/<会話の番号>.csv.gz、groups.csv
書くもの: analyses/basic-stats/results/per_conversation.csv（会話ごと）、analyses/basic-stats/results/summary.md

数え方：
- 票：votes の行。同じ人が同じ意見に複数回投票したら、「マス」（人 × 意見）としては最後の 1 票を数える。
- 参加者：1 票以上入れた人。主催者（clean/reports.csv の owner_author_id）も含む。
- 会話の開始：主催者以外の最初の票（clean/reports.csv の launch_utc）。
- 会話ごとの値を出し、会話をまたいでは中央値と四分位（会話の重みは同じ）。「全体」と書いたものは全会話の票を足した値。
"""
import collections
import csv
import gzip
import io
import os
import statistics
from datetime import datetime, timezone

csv.field_size_limit(10**9)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
OUT = os.path.join(HERE, "results")
DAY = 86400


def ts(x):
    t = int(float(x))
    return t // 1000 if t > 10**11 else t  # openData の書き出しはミリ秒


def iso(s):
    return int(datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()) if s else None


def q(xs):
    xs = sorted(xs)
    if len(xs) < 2:
        return xs * 3
    a = statistics.quantiles(xs, n=4, method="inclusive")
    return [a[0], a[1], a[2]]


def pct(x):
    return f"{100 * x:.1f}%"


def main():
    os.makedirs(OUT, exist_ok=True)
    reps = [r for r in csv.DictReader(open(os.path.join(ROOT, "clean", "reports.csv"), encoding="utf-8")) if r["kept"] == "1"]
    stm = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(ROOT, "clean", "comments.csv"), encoding="utf-8")):
        stm[r["report_id"]].append(r)
    grp = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(ROOT, "groups.csv"), encoding="utf-8")):
        grp[r["report_id"]].append(r["group_id"])

    rows = []
    tot = collections.Counter()
    all_votes_per_person = []
    seed_vs = collections.defaultdict(lambda: collections.Counter())
    for rep in reps:
        rid = rep["report_id"]
        raw = gzip.open(os.path.join(ROOT, "votes", rep["conversation"] + ".csv.gz")).read().decode("utf-8", errors="replace")
        last, first, nrows = {}, {}, collections.Counter()
        times = []
        for i, v in enumerate(csv.DictReader(io.StringIO(raw))):
            k = (v["voter-id"], v["comment-id"])
            t = ts(v["timestamp"])
            nrows[k] += 1
            times.append(t)
            if k not in last or (t, i) >= last[k][0]:
                last[k] = ((t, i), int(float(v["vote"])))
            if k not in first or (t, i) < first[k][0]:
                first[k] = ((t, i), int(float(v["vote"])))
        vals = collections.Counter(x[1] for x in last.values())
        per_person = collections.Counter(p for p, _ in last)
        counts = sorted(per_person.values(), reverse=True)
        n = len(counts)
        top10 = sum(counts[:max(1, round(n * 0.1))]) / sum(counts)
        revoted = sum(1 for c in nrows.values() if c > 1)
        changed = sum(1 for k, c in nrows.items() if c > 1 and first[k][1] != last[k][1])  # 最初と最後の票が違う組
        within60 = sum(1 for k, c in nrows.items() if c > 1 and last[k][0][0] - first[k][0][0] < 60)  # 1 分以内に重なった組
        # 意見：モデレーションと主催者
        st = stm[rid]
        mod = collections.Counter(s["moderated"] for s in st)
        seeds = [s for s in st if s["seed"] == "1"]
        by_stmt = collections.defaultdict(collections.Counter)
        for (p, c), (_, vv) in last.items():
            by_stmt[c][vv] += 1
        for s in st:
            kind = "seed" if s["seed"] == "1" else ("owner_post_launch" if s["owner_post_launch"] == "1" else "participant")
            b = by_stmt.get(s["comment_id"], collections.Counter())
            seed_vs[kind]["statements"] += 1
            seed_vs[kind]["rejected"] += s["moderated"] == "-1"
            seed_vs[kind]["votes"] += sum(b.values())
            seed_vs[kind]["agree"] += b[1]
            seed_vs[kind]["disagree"] += b[-1]
            seed_vs[kind]["pass"] += b[0]
        authors = {s["author_id"] for s in st}
        # Polis のグループ
        g = grp[rid]
        gc = collections.Counter(x for x in g if x != "")
        assigned = sum(gc.values())
        # 時間
        launch = iso(rep["launch_utc"])
        times.sort()
        def day_at(frac):
            if not launch or not times:
                return None
            return max(0.0, (times[min(len(times) - 1, int(frac * len(times)))] - launch) / DAY)
        row = dict(
            conversation=rep["conversation"], report_id=rid, source=rep["source"],
            participants=n, statements=len(st), statements_not_rejected=len(st) - mod["-1"], vote_rows=sum(nrows.values()), cells=len(last),
            votes_per_participant_median=statistics.median(counts) if counts else 0,
            share_participants_lt7=sum(1 for c in counts if c < 7) / n if n else None,
            share_votes_top10pct=top10,
            share_authors=len(authors & set(per_person)) / n if n else None,
            agree=vals[1] / len(last), disagree=vals[-1] / len(last), pass_=vals[0] / len(last),
            share_pairs_revoted=revoted / len(nrows) if nrows else None,
            share_pairs_changed=changed / len(nrows) if nrows else None,
            approved=mod["1"] / len(st), rejected=mod["-1"] / len(st), unmoderated=mod["0"] / len(st),
            seed_statements=len(seeds), share_seed=len(seeds) / len(st),
            polis_groups=len(gc), share_assigned=assigned / len(g) if g else None,
            largest_group_share=max(gc.values()) / assigned if assigned else None,
            days_to_50pct_votes=day_at(0.5), days_to_90pct_votes=day_at(0.9),
            days_active=(iso(rep["last_vote_utc"]) - launch) / DAY if launch and rep["last_vote_utc"] else None,
            launch_year=rep["launch_utc"][:4] or "不明",
        )
        rows.append(row)
        tot["cells"] += len(last)
        for k in (1, -1, 0):
            tot[k] += vals[k]
        tot["pairs"] += len(nrows)
        tot["revoted"] += revoted
        tot["changed"] += changed
        tot["within60"] += within60
        tot["vote_rows"] += sum(nrows.values())
        tot["statements"] += len(st)
        for k in ("1", "-1", "0"):
            tot["mod" + k] += mod[k]
        all_votes_per_person += counts

    cols = list(rows[0])
    with open(os.path.join(OUT, "per_conversation.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()})

    def dist(key, fmt=pct, rs=rows):
        xs = [r[key] for r in rs if r[key] is not None]
        a = q(xs)
        return f"{fmt(a[1])}（{fmt(a[0])}〜{fmt(a[2])}）"

    num = lambda x: f"{x:,.1f}".rstrip("0").rstrip(".")  # 62.5 は 62.5、128.0 は 128
    one = lambda x: f"{x:.1f}"
    L = ["# 300 会話の基本の数（2026-11-19 の時点の票）", "",
         "会話ごとの値の中央値と、括弧の中は四分位（Q1〜Q3）。会話の重みは同じ。会話ごとの値は `per_conversation.csv`。", ""]
    # 1 参加の偏り
    allc = sorted(all_votes_per_person, reverse=True)
    top10_all = sum(allc[:round(len(allc) * 0.1)]) / sum(allc)
    L += ["## 1. 参加の偏り", "",
          "| | 中央値（Q1〜Q3） |", "|---|---|",
          f"| 参加者（1 票以上） | {dist('participants', num)} |",
          f"| 意見 | {dist('statements', num)} |",
          f"| 却下されていない意見（参加者に表示されうる意見） | {dist('statements_not_rejected', num)} |",
          f"| 1 人あたりの票（マス） | {dist('votes_per_participant_median', one)} |",
          f"| 7 票未満の参加者の割合 | {dist('share_participants_lt7')} |",
          f"| 票の多い上位 10% の人が入れた票の割合 | {dist('share_votes_top10pct')} |",
          f"| 意見を投稿した人の割合（参加者のうち） | {dist('share_authors')} |", "",
          f"全会話の参加者を足すと {len(allc):,} 人（同じ人が複数の会話にいても別に数える）。そのうち票の多い上位 10% が、全部のマスの {pct(top10_all)} を入れている。"
          f" 1 人あたりの票の中央値は {statistics.median(allc):.0f}。", ""]
    # 2 票の中身
    L += ["## 2. 票の中身", "",
          "| | 全体 | 会話ごとの中央値（Q1〜Q3） |", "|---|---|---|",
          f"| 賛成 | {pct(tot[1] / tot['cells'])} | {dist('agree')} |",
          f"| 反対 | {pct(tot[-1] / tot['cells'])} | {dist('disagree')} |",
          f"| パス | {pct(tot[0] / tot['cells'])} | {dist('pass_')} |",
          f"| 同じ意見に 2 度以上投票した（人, 意見）の組 | {pct(tot['revoted'] / tot['pairs'])} | {dist('share_pairs_revoted')} |",
          f"| 最初と最後の票が違う（人, 意見）の組 | {pct(tot['changed'] / tot['pairs'])} | {dist('share_pairs_changed')} |", "",
          f"2 度以上投票した組は {tot['revoted']:,} 組、そのうち最初と最後の票が違う組は {tot['changed']:,} 組（マスの {100 * tot['changed'] / tot['pairs']:.2f}%）。2 度以上投票した組の {pct(1 - tot['changed'] / tot['revoted'])} は最初と最後の票が同じで、{pct(tot['within60'] / tot['revoted'])} は最初の票から 1 分以内に重なっている。", "",
          f"マス（人 × 意見、最後の票）は {tot['cells']:,}、votes の行は {tot['vote_rows']:,}。", ""]
    # 3 モデレーションと主催者
    L += ["## 3. モデレーションと主催者", "",
          "| | 全体 | 会話ごとの中央値（Q1〜Q3） |", "|---|---|---|",
          f"| 承認（moderated = 1） | {pct(tot['mod1'] / tot['statements'])} | {dist('approved')} |",
          f"| 却下（−1） | {pct(tot['mod-1'] / tot['statements'])} | {dist('rejected')} |",
          f"| 未判定（0） | {pct(tot['mod0'] / tot['statements'])} | {dist('unmoderated')} |",
          f"| 主催者が公開前に置いた意見（種） | {pct(sum(r['seed_statements'] for r in rows) / tot['statements'])} | {dist('share_seed')} |", "",
          f"却下が 1 つも無い会話：{sum(1 for r in rows if r['rejected'] == 0)}。却下が半分以上の会話：{sum(1 for r in rows if r['rejected'] >= 0.5)}。"
          f" 却下された意見の数の多い上位 5 会話が、却下された意見全体の {pct(sum(sorted((r['rejected'] * r['statements'] for r in rows), reverse=True)[:5]) / tot['mod-1'])} を占める。", "",
          "投稿者で分けた意見（全会話を足した値）：", "",
          "| 投稿者 | 意見 | 却下の割合 | 1 件あたりの票 | 賛成 | 反対 | パス |", "|---|---:|---:|---:|---:|---:|---:|"]
    names = {"seed": "主催者（公開前に置いた種）", "owner_post_launch": "主催者（公開後に足した意見）", "participant": "参加者"}
    for k in ("seed", "owner_post_launch", "participant"):
        c = seed_vs[k]
        L.append(f"| {names[k]} | {c['statements']:,} | {pct(c['rejected'] / c['statements'])} | {c['votes'] / c['statements']:.1f} | "
                 f"{pct(c['agree'] / c['votes'])} | {pct(c['disagree'] / c['votes'])} | {pct(c['pass'] / c['votes'])} |")
    L.append("")
    # 4 グループと時間
    gn = collections.Counter(r["polis_groups"] for r in rows)
    L += ["## 4. Polis のグループと時間", "",
          "Polis が付けたグループの数（`groups.csv`、2026-11-19 の時点）：", "",
          "| グループの数 | " + " | ".join(str(k) for k in sorted(gn)) + " |",
          "|---|" + "---:|" * len(gn),
          "| 会話 | " + " | ".join(str(gn[k]) for k in sorted(gn)) + " |", "",
          "| | 中央値（Q1〜Q3） |", "|---|---|",
          f"| グループに入った参加者の割合 | {dist('share_assigned')} |",
          f"| いちばん大きいグループの割合（グループに入った人のうち） | {dist('largest_group_share', rs=[r for r in rows if r['polis_groups'] >= 2])} |",
          f"| 開始から票の半分が集まるまで（日） | {dist('days_to_50pct_votes', one)} |",
          f"| 開始から票の 9 割が集まるまで（日） | {dist('days_to_90pct_votes', one)} |",
          f"| 開始から最後の票まで（日） | {dist('days_active', one)} |", "",
          "会話の開始の年（主催者以外の最初の票）：" + "、".join(f"{y} 年 {c}" if y != "不明" else f"不明 {c}" for y, c in sorted(collections.Counter(r['launch_year'] for r in rows).items())), ""]
    open(os.path.join(OUT, "summary.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
