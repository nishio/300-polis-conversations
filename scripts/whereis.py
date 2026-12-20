"""文・会話・書き出しの ID から、どこから取ったかをたどり、手元の生データが取ったときと同じかを確かめる。

ID の形：
  文     polis:<会話の番号>:<文の番号>   例 polis:7pypjyefxw:32
  会話   polis:<会話の番号>               例 polis:7pypjyefxw
  書き出し  レポートの ID（pol.is）か openData の事例の名前   例 r3p4ryckema3wfitndk6m

usage:
  python3 -I scripts/whereis.py <ID>...            ID ごとに、出どころ（見つけた経路・URL・取った時刻・ライセンス）と、
                                                   生データの sha256・本文の sha1 が台帳と合うかを出す
  python3 -I scripts/whereis.py --verify           残した書き出しすべてで、生データの sha256 と文の本文の sha1 を台帳と照合する
  python3 -I scripts/whereis.py --check FILE.csv…  実験のデータ表の statement_id がすべて台帳に引けるか、
                                                   同じ行の conversation・comment_id・report_id と食い違わないかを確かめる
生データの置き場は環境変数 POLIS_ROOT（既定 ~/polis-open-data。raw/ がある所）。
"""
import csv
import hashlib
import os
import re
import sys
import unicodedata

csv.field_size_limit(10**9)
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..")
ROOT = os.environ.get("POLIS_ROOT", os.path.expanduser("~/polis-open-data"))
FILES = (("summary", "summary.csv"), ("comments", "comments.csv"), ("votes", "votes.csv"), ("participant_votes", None))
SID = re.compile(r"^polis:([0-9a-z]+):(\d+)$")
CID = re.compile(r"^polis:([0-9a-z]+)$")


def table(name):
    return list(csv.DictReader(open(os.path.join(BASE, name), encoding="utf-8")))


def raw_dir(src):
    return os.path.join(ROOT, "raw", "pol.is" if src["source"] == "pol.is" else "compdemocracy-openData", src["report_id"])


def raw_name(src, key, fname):
    if fname:
        return fname
    return "participant-votes.csv" if src["source"] == "pol.is" else "participants-votes.csv"


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def norm(s):
    """build_clean.py の norm と同じ。"""
    s = unicodedata.normalize("NFKC", s or "").lower()
    return re.sub(r"\s+", " ", s).strip()


def bodies(src):
    p = os.path.join(raw_dir(src), "comments.csv")
    return {c["comment-id"]: c["comment-body"] for c in
            csv.DictReader(open(p, encoding="utf-8", errors="replace", newline=""))}


def check_files(src):
    """[(ファイル名, 'ok'|'違う'|'無い')]"""
    out = []
    for key, fname in FILES:
        name = raw_name(src, key, fname)
        p = os.path.join(raw_dir(src), name)
        want = src[f"sha256_{key}"]
        if not os.path.exists(p):
            out.append((name, "無い"))
        else:
            out.append((name, "ok" if sha256(p) == want else "違う"))
    return out


def show_export(src, sources):
    print(f"  書き出し      {src['report_id']}（{src['source']}）{'残した' if src['kept'] == '1' else '外した：' + (src['duplicate_of'] and src['duplicate_of'] + ' と同じ会話' or '取れなかった')}")
    print(f"  レポート      {src['report_url'] or '—'}")
    print(f"  取った所      {src['export_url']}")
    print(f"  取った時刻    {src['fetched_at']}（{src['fetch_method']}）")
    print(f"  見つけた経路  {src['discovered_via']}（Wayback 初出 {src['wayback_first'] or '—'}、Common Crawl 初出 {src['commoncrawl_first'] or '—'}）")
    print(f"  ライセンス    {src['license']}（{src['license_basis'][:120]}）")
    if src["attribution"]:
        print(f"  帰属表示      {src['attribution']}")
    if os.path.isdir(raw_dir(src)):
        print(f"  生データ      {raw_dir(src)}")
        print("  sha256 照合   " + "、".join(f"{n} {s}" for n, s in check_files(src)))
    else:
        print(f"  生データ      {raw_dir(src)} が無い（POLIS_ROOT を確かめる）")
    others = [s for s in sources if s["conversation"] == src["conversation"] and s["report_id"] != src["report_id"]]
    if others:
        print("  同じ会話の別の書き出し  " + "、".join(f"{s['report_id']}（{s['source']}）" for s in others))


def lookup(ids):
    sources = table("sources.csv")
    by_rid = {s["report_id"]: s for s in sources}
    kept = {s["conversation"]: s for s in sources if s["kept"] == "1"}
    stm = {}
    want = {SID.match(i).groups() for i in ids if SID.match(i)}
    if want:
        for r in csv.DictReader(open(os.path.join(BASE, "clean", "comments.csv"), encoding="utf-8")):
            if (r["conversation"], r["comment_id"]) in want:
                stm[r["statement_id"]] = r
    bad = 0
    for i in ids:
        print(i)
        if SID.match(i):
            r = stm.get(i)
            if not r:
                print("  台帳（clean/comments.csv）に無い")
                bad += 1
                continue
            src = by_rid[r["report_id"]]
            print(f"  文            会話 {r['conversation']} の {r['comment_id']} 番。書いた人の番号 {r['author_id']}、{r['created_utc']}、"
                  f"モデレーション {r['moderated']}、種 {r['seed']}")
            if os.path.isdir(raw_dir(src)):
                b = bodies(src).get(r["comment_id"])
                print(f"  本文          {(b or '').replace(chr(10), ' ')[:200]}")
                if not r["body_sha1"]:  # 公開の写しは、承認していない文の sha1 を置かない
                    print("  本文の sha1   台帳に無い（承認していない文）")
                else:
                    ok = b is not None and hashlib.sha1(norm(b).encode()).hexdigest()[:16] == r["body_sha1"]
                    print(f"  本文の sha1   {'台帳と合う' if ok else '台帳と違う'}")
                    bad += not ok
            show_export(src, sources)
        elif CID.match(i):
            c = CID.match(i).group(1)
            if c not in kept:
                print("  残した会話に無い")
                bad += 1
                continue
            print(f"  会話          {kept[c]['topic']}（{kept[c]['conversation_url']}）")
            show_export(kept[c], sources)
        elif i in by_rid:
            show_export(by_rid[i], sources)
        else:
            print("  ID の形が分からない（polis:<会話>:<文>、polis:<会話>、レポートの ID のどれか）")
            bad += 1
    return bad


def verify():
    sources = table("sources.csv")
    kept = [s for s in sources if s["kept"] == "1"]
    com = {}
    for r in csv.DictReader(open(os.path.join(BASE, "clean", "comments.csv"), encoding="utf-8")):
        com.setdefault(r["report_id"], []).append(r)
    bad_files, bad_bodies, n = [], [], 0
    for k, s in enumerate(kept, 1):
        for name, st in check_files(s):
            if st != "ok":
                bad_files.append((s["report_id"], name, st))
        b = bodies(s)
        for r in com.get(s["report_id"], []):
            if not r["body_sha1"]:  # 公開の写しは、承認していない文の sha1 を置かない
                continue
            n += 1
            if hashlib.sha1(norm(b.get(r["comment_id"], "")).encode()).hexdigest()[:16] != r["body_sha1"]:
                bad_bodies.append(r["statement_id"])
        print(f"\r{k}/{len(kept)}", end="", file=sys.stderr)
    print(file=sys.stderr)
    print(f"残した書き出し {len(kept)}：生データ {len(kept) * len(FILES)} ファイルのうち sha256 が合わない・無い {len(bad_files)}")
    for x in bad_files[:20]:
        print("  ", *x)
    print(f"文 {n}：本文の sha1 が台帳と合わない {len(bad_bodies)}")
    for x in bad_bodies[:20]:
        print("  ", x)
    return len(bad_files) + len(bad_bodies)


def check(paths):
    com = {r["statement_id"]: r for r in csv.DictReader(open(os.path.join(BASE, "clean", "comments.csv"), encoding="utf-8"))}
    bad = 0
    for p in paths:
        rows = list(csv.DictReader(open(p, encoding="utf-8")))
        if not rows or "statement_id" not in rows[0]:
            print(f"{p}：statement_id の列が無い")
            bad += 1
            continue
        miss = [r["statement_id"] for r in rows if r["statement_id"] not in com]
        diff = [r["statement_id"] for r in rows if r["statement_id"] in com
                and any(c in r and r[c] != com[r["statement_id"]][c] for c in ("conversation", "comment_id", "report_id"))]
        uniq = len({r["statement_id"] for r in rows})
        print(f"{p}：{len(rows)} 行・{uniq} 文。台帳に無い {len(miss)}、会話・文・書き出しの列と食い違う {len(diff)}")
        for x in (miss + diff)[:10]:
            print("  ", x)
        bad += len(miss) + len(diff)
    return bad


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        sys.exit(2)
    if a[0] == "--verify":
        sys.exit(1 if verify() else 0)
    if a[0] == "--check":
        sys.exit(1 if check(a[1:]) else 0)
    sys.exit(1 if lookup(a) else 0)
