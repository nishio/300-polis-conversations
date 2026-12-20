"""この repo の公開データ（votes/・groups.csv・statements.csv・clean/）から、Polis の書き出しと同じ並びの
会話ごとのフォルダを作る。Polis の書き出しを読む既存の道具に、そのまま渡せる。

usage: python3 scripts/materialize.py OUT
  OUT/pol.is/<レポートID>/ と OUT/compdemocracy-openData/<事例の名前>/ に、次の 3 つを書く。
    votes.csv              votes/<会話の番号>.csv.gz を展開したもの（取ったときのまま）
    comments.csv           timestamp, datetime, comment-id, author-id, agrees, disagrees, moderated, comment-body。
                           行は元の書き出しと同じ順（statements.csv の順）。本文は承認された文だけ（ほかは空）。
                           agrees・disagrees は votes の全部の行で数えた数（Polis の書き出しと同じ数え方）
    participant-votes.csv  participant, group-id, n-comments, n-votes, n-agree, n-disagree と、文ごとの列
                           （openData の会話は participants-votes.csv）。行は groups.csv の順、列は文の番号の順。
                           セルは votes の最後の票（同じ時刻なら後の行）。group-id は groups.csv のもの

元の書き出しとの違い：
  - participant-votes.csv のセルは、Polis の書き出しでは投票し直しの組でどちらの票が載るかが一定しない。
    ここでは最後の票にそろえる（2026-12-19 に数えると、300 会話のうち 82 会話で数セルずつ違った）。
  - 却下・未判定の文の本文は空。
"""
import collections
import csv
import gzip
import io
import os
import sys
from datetime import datetime, timezone

csv.field_size_limit(10**9)
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, ".."))


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    out = sys.argv[1]
    reps = [r for r in csv.DictReader(open(os.path.join(BASE, "clean", "reports.csv"), encoding="utf-8")) if r["kept"] == "1"]
    meta = {(r["report_id"], r["comment_id"]): r for r in csv.DictReader(open(os.path.join(BASE, "clean", "comments.csv"), encoding="utf-8"))}
    stm = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(BASE, "statements.csv"), encoding="utf-8")):
        stm[r["report_id"]].append(r)
    grp = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(BASE, "groups.csv"), encoding="utf-8")):
        grp[r["report_id"]].append((r["participant"], r["group_id"]))
    for i, rep in enumerate(reps, 1):
        rid, src = rep["report_id"], rep["source"]
        d = os.path.join(out, "pol.is" if src == "pol.is" else "compdemocracy-openData", rid)
        os.makedirs(d, exist_ok=True)
        raw = gzip.open(os.path.join(BASE, "votes", rep["conversation"] + ".csv.gz")).read()
        open(os.path.join(d, "votes.csv"), "wb").write(raw)
        rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8", errors="replace"))))
        last, agrees, disagrees = {}, collections.Counter(), collections.Counter()
        for j, v in enumerate(rows):
            k = (v["voter-id"], v["comment-id"])
            t = (int(v["timestamp"]), j)
            if k not in last or t >= last[k][0]:
                last[k] = (t, v["vote"])
            if v["vote"] == "1":
                agrees[v["comment-id"]] += 1
            elif v["vote"] == "-1":
                disagrees[v["comment-id"]] += 1
        st = stm[rid]
        authored = collections.Counter(meta[(rid, s["comment_id"])]["author_id"] for s in st)
        with open(os.path.join(d, "comments.csv"), "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["timestamp", "datetime", "comment-id", "author-id", "agrees", "disagrees", "moderated", "comment-body"])
            for s in st:
                m = meta[(rid, s["comment_id"])]
                t = datetime.strptime(m["created_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                w.writerow([int(t.timestamp()), m["created_utc"], s["comment_id"], m["author_id"],
                            agrees[s["comment_id"]], disagrees[s["comment_id"]], s["moderated"], s["body"]])
        cols = sorted((s["comment_id"] for s in st), key=int)
        name = "participant-votes.csv" if src == "pol.is" else "participants-votes.csv"
        with open(os.path.join(d, name), "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["participant", "group-id", "n-comments", "n-votes", "n-agree", "n-disagree"] + cols)
            for pid, g in grp[rid]:
                cells = [last[(pid, c)][1] if (pid, c) in last else "" for c in cols]
                w.writerow([pid, g, authored[pid], sum(1 for x in cells if x != ""), cells.count("1"), cells.count("-1")] + cells)
        print(f"{i}/{len(reps)} {rid}", file=sys.stderr)
    print(f"{len(reps)} 会話を {out} に書いた")


if __name__ == "__main__":
    main()
