"""raw/ 以下の Polis エクスポートを数え、会話ごとの一覧 (catalog.csv) と合計を出す。

usage: python3 -I scripts/summarize.py [root]   (root の既定は ~/polis-open-data)
"""
import collections
import csv
import glob
import os
import re
import sys

csv.field_size_limit(10**9)
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/polis-open-data")


def read_summary(p):
    s = {}
    with open(p, encoding="utf-8", errors="replace") as f:
        for row in csv.reader(f):
            if len(row) >= 2:
                s[row[0]] = row[1]
    return s


def count_rows(p):
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8", errors="replace", newline="") as f:
        return max(sum(1 for _ in csv.reader(f)) - 1, 0)


def script_of(text):
    """1 つの文の文字の種類。かなが 1 字でもあれば ja（・ー は中国語にも出るので数えない）、ハングルなら ko、漢字なら zh。"""
    if re.search(r"[ぁ-ゖァ-ヺ]", text):
        return "ja"
    if re.search(r"[가-힯]", text):
        return "ko"
    if re.search(r"[一-鿿]", text):
        return "zh"
    return ""


def lang_guess(topic, comments_path):
    """意見ごとの文字の種類で、いちばん多いもの（ja・zh・ko、それ以外は空）。意見が無ければ題で決める。
    2026-12-20 に改めた。前は題と最初の約 200 件の意見をつないで、かなが 1 字でもあれば ja としていたので、
    英語の会話に日本語・韓国語の意見が数件あると ja・ko になっていた。"""
    c = collections.Counter()
    if os.path.exists(comments_path):
        with open(comments_path, encoding="utf-8", errors="replace", newline="") as f:
            for row in csv.DictReader(f):
                b = (row.get("comment-body") or row.get("txt") or "").strip()
                if b:
                    c[script_of(b)] += 1
    if not c:
        return script_of(topic)
    return c.most_common(1)[0][0]


def comment_text(p, n=200):
    if not os.path.exists(p):
        return ""
    out = []
    with open(p, encoding="utf-8", errors="replace", newline="") as f:
        for i, row in enumerate(csv.DictReader(f)):
            out.append(row.get("comment-body") or row.get("txt") or "")
            if i >= n:
                break
    return " ".join(out)


rows = []
for d in sorted(glob.glob(os.path.join(ROOT, "raw", "pol.is", "r*"))):
    rid = os.path.basename(d)
    sp = os.path.join(d, "summary.csv")
    if not os.path.exists(sp):
        rows.append(dict(source="pol.is", report_id=rid, status="no-summary"))
        continue
    s = read_summary(sp)
    files = {f: os.path.exists(os.path.join(d, f)) for f in ("comments.csv", "votes.csv", "participant-votes.csv")}
    topic = s.get("topic", "")
    rows.append(dict(
        source="pol.is", report_id=rid, status="ok" if all(files.values()) else "partial",
        conversation=s.get("url", "").rstrip("/").split("/")[-1], topic=topic,
        voters=int(s.get("voters") or 0), comments=int(s.get("comments") or 0),
        votes=count_rows(os.path.join(d, "votes.csv")),
        matrix_rows=count_rows(os.path.join(d, "participant-votes.csv")),
        lang=lang_guess(topic, os.path.join(d, "comments.csv")),
    ))

for d in sorted(glob.glob(os.path.join(ROOT, "raw", "compdemocracy-openData", "*/"))):
    name = os.path.basename(d.rstrip("/"))
    s = read_summary(os.path.join(d, "summary.csv")) if os.path.exists(os.path.join(d, "summary.csv")) else {}
    rows.append(dict(
        source="openData", report_id=name, status="ok",
        conversation=s.get("url", "").rstrip("/").split("/")[-1], topic=s.get("topic", ""),
        voters=int(s.get("voters") or 0), comments=int(s.get("comments") or 0),
        votes=count_rows(os.path.join(d, "votes.csv")),
        matrix_rows=count_rows(os.path.join(d, "participant-votes.csv")),
        lang=lang_guess(s.get("topic", ""), os.path.join(d, "comments.csv")),
    ))

cols = ["source", "report_id", "status", "conversation", "topic", "voters", "comments", "votes", "matrix_rows", "lang"]
with open(os.path.join(ROOT, "catalog.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in cols})

ok = [r for r in rows if r["status"] in ("ok", "partial")]
polis = [r for r in ok if r["source"] == "pol.is"]
od = [r for r in ok if r["source"] == "openData"]
print("pol.is reports:", len([r for r in rows if r["source"] == "pol.is"]), "with summary:", len(polis),
      "complete:", sum(r["status"] == "ok" for r in polis))
# 1 会話に複数のレポートがあることがあるので、会話で重複を除く（票の多い方を残す）
best = {}
for r in polis:
    k = r["conversation"] or r["report_id"]
    if k not in best or (r["votes"] or 0) > (best[k]["votes"] or 0):
        best[k] = r
uniq = list(best.values())
od_convs = {r["conversation"] for r in od if r["conversation"]}
overlap = [r for r in uniq if r["conversation"] in od_convs]
print("pol.is unique conversations:", len(uniq), "overlap with openData:", len(overlap))
for label, rs in (("pol.is (uniq)", uniq), ("pol.is not in openData", [r for r in uniq if r["conversation"] not in od_convs]), ("openData", od)):
    print(f"{label}: convs={len(rs)} voters={sum(r['voters'] for r in rs)} votes={sum(r['votes'] or 0 for r in rs)} comments={sum(r['comments'] for r in rs)}")
for t in (100, 1000, 10000):
    print(f"  pol.is uniq with voters>={t}: {sum(1 for r in uniq if r['voters'] >= t)}")
print("lang:", {l: sum(1 for r in uniq if r["lang"] == l) for l in ("ja", "zh", "ko")})
print("top 15 by votes:")
for r in sorted(uniq, key=lambda r: -(r["votes"] or 0))[:15]:
    print(f"  {r['votes']:>9} votes {r['voters']:>6} voters  {r['lang'] or '-':2} {r['topic'][:60]}")
print("ja:")
for r in sorted([r for r in uniq if r["lang"] == "ja"], key=lambda r: -(r["votes"] or 0)):
    print(f"  {r['votes']:>9} votes {r['voters']:>6} voters  {r['report_id']} {r['topic'][:60]}")
