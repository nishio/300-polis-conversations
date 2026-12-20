"""公開 Polis の書き出しから、会話の重複を除き、文に主催者・種の印を付けた表を作る。

usage: python3 -I scripts/build_clean.py [root] [outdir]
  root   の既定は ~/polis-open-data（raw/ がある所）
  outdir の既定はこのスクリプトの隣の ../clean

出すもの（outdir）：
  reports.csv   取れた書き出し 1 つにつき 1 行。どれを残し、どれをなぜ外したか
  comments.csv  残した会話の文 1 つにつき 1 行。主催者・公開前・種の印（本文は raw にある。本文の sha1 だけ置く）
                先頭の statement_id（polis:<会話の番号>:<文の番号>）が文の ID。
  clones.csv    会話の番号は違うが文が重なる会話の組（共有 20 文以上、または共有 5 文以上で Jaccard 0.2 以上か小さいほうの 3 割以上。参考）

決まり（2026-12-03）：
  - 会話の番号は summary.csv の url の末尾。同じ番号の書き出しが複数あれば、
    票（votes.csv の行）が最も多いものを残す。同じなら参加者、それも同じなら pol.is を先に。
  - 主催者 = 時刻が最も早い文の author-id（326 件のうち 324 件で 0）。
  - 公開 = 主催者以外の最初の票の時刻。それより前に作られた文が「公開前」。
  - 種（seed）= 主催者の文、かつ公開前。主催者が公開後に足した文は「主催者・公開後」として分ける
    （参加者の投稿を主催者が書き直した・取り込んだ文が混じるため、種とは呼ばない）。
"""
import collections
import csv
import hashlib
import os
import re
import sys
import unicodedata

csv.field_size_limit(10**9)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/polis-open-data")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "clean")
CATALOG = os.path.join(HERE, "..", "catalog.csv")


def ts(x):
    """書き出しによって秒とミリ秒が混じるので秒にそろえる。"""
    x = float(x)
    return x / 1000 if x > 1e11 else x


def norm(s):
    s = unicodedata.normalize("NFKC", s or "").lower()
    return re.sub(r"\s+", " ", s).strip()


def read_summary(p):
    s = {}
    if os.path.exists(p):
        with open(p, encoding="utf-8", errors="replace") as f:
            for row in csv.reader(f):
                if len(row) >= 2:
                    s[row[0]] = row[1]
    return s


def load(src, rid):
    d = os.path.join(ROOT, "raw", "pol.is" if src == "pol.is" else "compdemocracy-openData", rid)
    summ = read_summary(os.path.join(d, "summary.csv"))
    with open(os.path.join(d, "comments.csv"), encoding="utf-8", errors="replace", newline="") as f:
        com = list(csv.DictReader(f))
    com.sort(key=lambda c: ts(c["timestamp"]))
    owner = com[0]["author-id"] if com else ""
    nvotes, voters, first_other, last = 0, set(), None, None
    with open(os.path.join(d, "votes.csv"), encoding="utf-8", errors="replace", newline="") as f:
        for v in csv.DictReader(f):
            nvotes += 1
            voters.add(v["voter-id"])
            t = ts(v["timestamp"])
            last = t if last is None or t > last else last
            if v["voter-id"] != owner and (first_other is None or t < first_other):
                first_other = t
    conv = summ.get("url", "").rstrip("/").split("/")[-1]
    return dict(dir=d, summ=summ, com=com, owner=owner, nvotes=nvotes, nvoters=len(voters),
                launch=first_other, last=last, conv=conv)


def iso(t):
    import datetime
    return "" if t is None else datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    os.makedirs(OUT, exist_ok=True)
    cat = [r for r in csv.DictReader(open(CATALOG, encoding="utf-8")) if r["status"] == "ok"]
    data = {}
    for r in cat:
        x = load(r["source"], r["report_id"])
        x.update(source=r["source"], rid=r["report_id"], lang=r.get("lang", ""), topic=x["summ"].get("topic", ""))
        data[r["report_id"]] = x
        print(f"read {len(data)}/{len(cat)} {r['report_id']}", file=sys.stderr)

    # 1. 同じ会話の番号の書き出しを 1 つにする
    by_conv = collections.defaultdict(list)
    for rid, x in data.items():
        by_conv[x["conv"] or ("?" + rid)].append(rid)
    keep, dup_of = {}, {}
    for conv, rids in by_conv.items():
        rids.sort(key=lambda r: (-data[r]["nvotes"], -data[r]["nvoters"], data[r]["source"] != "pol.is", r))
        keep[conv] = rids[0]
        for r in rids[1:]:
            dup_of[r] = rids[0]

    # 2. 番号は違うが文がほぼ同じ会話（参考）
    sets = {conv: {norm(c["comment-body"]) for c in data[rid]["com"]} - {""} for conv, rid in keep.items()}
    clones = []
    convs = sorted(sets)
    inv = collections.defaultdict(set)
    for conv in convs:
        for t in sets[conv]:
            inv[t].add(conv)
    shared = collections.Counter()
    for t, cs in inv.items():
        cs = sorted(cs)
        if len(cs) > 20:  # 「同意する」のような短い定型文で組が爆発しないように
            continue
        for i in range(len(cs)):
            for j in range(i + 1, len(cs)):
                shared[(cs[i], cs[j])] += 1
    for (a, b), n in shared.items():
        ja = n / len(sets[a] | sets[b])
        if n >= 20 or (n >= 5 and (ja >= 0.2 or n / min(len(sets[a]), len(sets[b])) >= 0.3)):
            clones.append(dict(conv_a=a, report_a=keep[a], comments_a=len(sets[a]), votes_a=data[keep[a]]["nvotes"],
                               topic_a=data[keep[a]]["topic"][:80],
                               conv_b=b, report_b=keep[b], comments_b=len(sets[b]), votes_b=data[keep[b]]["nvotes"],
                               topic_b=data[keep[b]]["topic"][:80],
                               shared=n, jaccard=round(ja, 3),
                               share_of_smaller=round(n / min(len(sets[a]), len(sets[b])), 3)))
    clones.sort(key=lambda c: (-c["jaccard"], c["conv_a"], c["conv_b"]))  # 同点の並びを固定（集合の並びは走らせるたびに変わる）

    # 3. 書き出しの一覧
    with open(os.path.join(OUT, "reports.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["report_id", "source", "conversation", "kept", "duplicate_of", "topic", "lang",
                    "participants_voting", "comments", "votes", "launch_utc", "last_vote_utc", "owner_author_id"])
        for rid, x in sorted(data.items(), key=lambda kv: (kv[1]["conv"], kv[0])):
            w.writerow([rid, x["source"], x["conv"], int(rid not in dup_of), dup_of.get(rid, ""), x["topic"], x["lang"],
                        x["nvoters"], len(x["com"]), x["nvotes"], iso(x["launch"]), iso(x["last"]), x["owner"]])

    # 4. 残した会話の文と印
    with open(os.path.join(OUT, "comments.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["statement_id", "conversation", "report_id", "comment_id", "author_id", "created_utc", "moderated",
                    "by_owner", "pre_launch", "seed", "owner_post_launch", "body_sha1"])
        for conv, rid in sorted(keep.items()):
            x = data[rid]
            for c in x["com"]:
                t = ts(c["timestamp"])
                by_owner = c["author-id"] == x["owner"]
                pre = x["launch"] is None or t < x["launch"]
                w.writerow([f"polis:{conv}:{c['comment-id']}", conv, rid, c["comment-id"], c["author-id"], iso(t), c.get("moderated", ""),
                            int(by_owner), int(pre), int(by_owner and pre), int(by_owner and not pre),
                            hashlib.sha1(norm(c["comment-body"]).encode()).hexdigest()[:16]])

    with open(os.path.join(OUT, "clones.csv"), "w", newline="", encoding="utf-8") as f:
        cols = ["conv_a", "report_a", "comments_a", "votes_a", "topic_a", "conv_b", "report_b", "comments_b",
                "votes_b", "topic_b", "shared", "jaccard", "share_of_smaller"]
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(clones)

    print(f"reports {len(data)}  conversations {len(keep)}  dropped as same conversation {len(dup_of)}  "
          f"overlapping pairs {len(clones)}")


if __name__ == "__main__":
    main()
