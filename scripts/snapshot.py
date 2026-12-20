"""取り直した pol.is の書き出しが、台帳（sources.csv）に記録した写しと同じかを確かめ、違えば写しの時点に切り戻す。

なぜ要るか：pol.is の書き出しは取った時点の中身で、会話が開いていれば、あとから取り直すと票と文が増えている。
行の順も書き出しごとに違うので、ファイルの sha256 では「増えた分を除けば同じ」を確かめられない。
そこで台帳に、写しの最後の票と最後の文の時刻と、行の順に依らない中身の指紋を置き（provenance.py がこの
モジュールの fingerprints() で作る）、取り直した書き出しをその時刻で切って指紋を比べる。

usage:
  python3 -I scripts/snapshot.py check [DIR] [--always-cut]
      DIR は <レポートID>/ が並ぶ所（既定 ~/polis-open-data/raw/pol.is）。書き出しごとに 1 行：
        same      4 つのファイルの sha256 が台帳と同じ
        restored  sha256 は違うが、切り戻すと票・文・行列・グループの指紋が台帳と同じ
        differs   切り戻しても合わない（何が合わないかを並べる）
      --always-cut は sha256 が同じでも切り戻しを通す（切り戻しの決まりの点検用）。differs があれば終了コード 1
  python3 -I scripts/snapshot.py cut DIR OUT
      切り戻した書き出しを OUT/<レポートID>/ に書く（same のものはそのまま写す）

切り戻しの決まり（2026-12-18、pol.is の 306 の書き出しすべてで、元のファイルと合うことを確かめた）：
  votes.csv              時刻が写しの最後の票以前の行だけ残す
  comments.csv           時刻が写しの最後の文以前の行だけ残す。agrees・disagrees は残した票の行の +1・−1 の数
                         （投票し直しも 1 行ずつ数える）、importance は important が 0 でない行の数
  participant-votes.csv  行は残した票に出てくる投票者、列は残した文。セルは取り直した値のまま。ただし写しの
                         あとに票が入った（投票者, 文）の組は、残した票のうち最後のものに戻す（無ければ空）。
                         n-votes は埋まったセルの数、n-agree・n-disagree は 1・−1 のセルの数、n-comments は
                         その人が書いた文の数。group-id は取り直した値のまま
  summary.csv            取り直したものをそのまま写す（数は取り直した時点のもの）
戻せないもの：Polis がグループを計算し直していれば group-id、主催者がモデレーションを変えていれば moderated。
どちらも指紋が合わなくなるので differs に出る。
もう 1 つ：同じ人が同じ文に 2 度以上投票した組では、participant-votes.csv のセルにどちらの票が載るかが書き出しごとに
変わる（2026-12-18 に取り直した r3nubzxvjara8ccesdsau で 35 セル。最後の票とは限らない）。これは切り戻しでは
直せないので、その組のセルと n-agree・n-disagree を除いた指紋（fp_participant_votes_single）が合えば restored とし、
何セル違うかを添える。数を出すときは participant-votes.csv のセルではなく votes.csv の最後の票を使うこと。
"""
import collections
import csv
import hashlib
import os
import shutil
import sys

csv.field_size_limit(10**9)
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..")
FILES = ("summary.csv", "comments.csv", "votes.csv", "participant-votes.csv")
SHA_COL = {"summary.csv": "sha256_summary", "comments.csv": "sha256_comments", "votes.csv": "sha256_votes",
           "participant-votes.csv": "sha256_participant_votes"}
VH = ["timestamp", "datetime", "comment-id", "voter-id", "vote", "important"]
CH = ["timestamp", "datetime", "comment-id", "author-id", "agrees", "disagrees", "moderated", "importance", "comment-body"]
PH = ["participant", "group-id", "n-comments", "n-votes", "n-agree", "n-disagree"]
FP_COLS = ["snapshot_votes_last_ts", "snapshot_comments_last_ts", "fp_votes", "fp_statements", "fp_comments",
           "fp_groups", "fp_participant_votes", "fp_participant_votes_single"]


def rows(p):
    with open(p, encoding="utf-8", errors="replace", newline="") as f:
        return list(csv.reader(f))


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _h(lines):
    h = hashlib.sha256()
    for s in lines:
        h.update(s.encode("utf-8"))
        h.update(b"\x1e")
    return h.hexdigest()


def load(d):
    """書き出し 1 つを読む。列の並びが今の書き出しの形（polis-export/1）でなければ None。"""
    v, c, p = rows(os.path.join(d, "votes.csv")), rows(os.path.join(d, "comments.csv")), rows(os.path.join(d, "participant-votes.csv"))
    if not v or not c or not p or v[0] != VH or c[0] != CH or p[0][:6] != PH:
        return None
    return {"votes": v[1:], "comments": c[1:], "pv_cols": p[0][6:], "pv": p[1:]}


def fingerprints(x):
    """行の順に依らない中身の指紋。x は load() か cut() の結果。"""
    v, c = x["votes"], x["comments"]
    return {
        "snapshot_votes_last_ts": str(max(int(r[0]) for r in v)) if v else "",
        "snapshot_comments_last_ts": str(max(int(r[0]) for r in c)) if c else "",
        # 票：時刻・文・投票者・票・important（datetime は時刻の書き直しなので入れない）
        "fp_votes": _h(sorted(",".join((r[0], r[2], r[3], r[4], r[5])) for r in v)),
        # 文の集まり：文の番号と本文だけ（モデレーションや票の数が変わっても同じ）
        "fp_statements": _h("\x1f".join((r[2], r[8])) for r in sorted(c, key=lambda r: int(r[2]))),
        # comments.csv の全部の列
        "fp_comments": _h("\x1f".join(r) for r in sorted(c, key=lambda r: int(r[2]))),
        # 投票者ごとのグループ
        "fp_groups": _h(",".join((r[0], r[1])) for r in sorted(x["pv"], key=lambda r: int(r[0]))),
        # participant-votes.csv の全部（列の見出しとセル）
        "fp_participant_votes": _h([",".join(x["pv_cols"])] + [",".join(r) for r in sorted(x["pv"], key=lambda r: int(r[0]))]),
        # 同じ：ただし投票し直しのあった（投票者, 文）のセルと n-agree・n-disagree を除く。
        # pol.is は投票し直しの組でどちらの票をセルに載せるかが書き出しごとに変わる（2026-12-18 に取り直して見た）
        "fp_participant_votes_single": _single(x),
    }


def _single(x):
    n = collections.Counter((r[3], r[2]) for r in x["votes"])
    cols = x["pv_cols"]
    out = [",".join(cols)]
    for r in sorted(x["pv"], key=lambda r: int(r[0])):
        cells = ["*" if n[(r[0], c)] > 1 else r[6 + j] for j, c in enumerate(cols)]
        out.append(",".join([r[0], r[1], r[2], r[3]] + cells))
    return _h(out)


def revoted_cells(a, b):
    """a と b（同じ列）で値が違うセルのうち、投票し直しの組のものの数。"""
    n = collections.Counter((r[3], r[2]) for r in a["votes"])
    bb = {r[0]: r for r in b["pv"]}
    k = 0
    for r in a["pv"]:
        o = bb.get(r[0])
        if o is None:
            continue
        for j, c in enumerate(a["pv_cols"]):
            if n[(r[0], c)] > 1 and r[6 + j] != o[6 + j]:
                k += 1
    return k


def cut(x, votes_last_ts, comments_last_ts):
    """取り直した書き出し x を、写しの最後の票・最後の文の時刻で切り戻す。戻り値は (切り戻したもの, 気づいたことの一覧)。"""
    notes = []
    tv = int(votes_last_ts) if votes_last_ts != "" else None
    tc = int(comments_last_ts) if comments_last_ts != "" else None
    keep_v = [r for r in x["votes"] if tv is not None and int(r[0]) <= tv]
    late_v = [r for r in x["votes"] if tv is None or int(r[0]) > tv]
    keep_c = [r for r in x["comments"] if tc is not None and int(r[0]) <= tc]
    cids = sorted({r[2] for r in keep_c}, key=int)
    cidset = set(cids)
    ag, dg, im = collections.Counter(), collections.Counter(), collections.Counter()
    for r in keep_v:
        if r[4] == "1":
            ag[r[2]] += 1
        elif r[4] == "-1":
            dg[r[2]] += 1
        if r[5] not in ("0", ""):
            im[r[2]] += 1
    if any(r[2] not in cidset for r in keep_v):
        notes.append("votes on statements outside the snapshot")
    comments = [r[:4] + [str(ag[r[2]]), str(dg[r[2]]), r[6], str(im[r[2]]), r[8]] for r in keep_c]
    touched = collections.defaultdict(set)  # 写しのあとに票が入った（投票者 → 文）
    for r in late_v:
        touched[r[3]].add(r[2])
    last = {}
    for i, r in enumerate(keep_v):
        if r[2] in touched.get(r[3], ()):
            k = (r[3], r[2])
            if k not in last or (int(r[0]), i) >= last[k][:2]:
                last[k] = (int(r[0]), i, r[4])
    col = {c: j for j, c in enumerate(x["pv_cols"])}
    byp = {r[0]: r for r in x["pv"]}
    authored = collections.Counter(r[3] for r in keep_c)
    pv = []
    for pid in sorted({r[3] for r in keep_v}, key=int):
        src = byp.get(pid)
        if src is None:
            notes.append(f"voter {pid} has no row in participant-votes.csv")
            continue
        cells = {c: (src[6 + col[c]] if c in col else "") for c in cids}
        for c in touched.get(pid, ()):
            if c in cells:
                cells[c] = last[(pid, c)][2] if (pid, c) in last else ""
        vals = [cells[c] for c in cids]
        pv.append([pid, src[1], str(authored[pid]), str(sum(1 for z in vals if z != "")),
                   str(vals.count("1")), str(vals.count("-1"))] + vals)
    return {"votes": keep_v, "comments": comments, "pv_cols": cids, "pv": pv}, notes


def ledger():
    src = {}
    for r in csv.DictReader(open(os.path.join(BASE, "sources.csv"), encoding="utf-8")):
        if r["source"] == "pol.is" and r.get("fp_votes"):
            src[r["report_id"]] = r
    return src


def examine(d, led, always_cut=False):
    """戻り値は (状態, 説明, 切り戻したもの または None)。"""
    if not all(os.path.exists(os.path.join(d, f)) for f in FILES):
        return "missing", "files missing", None
    if not always_cut and all(sha_file(os.path.join(d, f)) == led[SHA_COL[f]] for f in FILES):
        return "same", "", None
    x = load(d)
    if x is None:
        return "differs", "not in the polis-export/1 column layout", None
    y, notes = cut(x, led["snapshot_votes_last_ts"], led["snapshot_comments_last_ts"])
    fp = fingerprints(y)
    bad = [k for k in FP_COLS[2:] if fp[k] != led[k]] + notes
    added = f"+{len(x['votes']) - len(y['votes'])} votes, +{len(x['comments']) - len(y['comments'])} statements, +{len(x['pv']) - len(y['pv'])} voters after the snapshot"
    if bad == ["fp_participant_votes"]:
        # 投票し直しの組のセルだけが違う。台帳の写しが手元にあれば何セルかを数える
        orig = os.path.join(os.path.expanduser("~/polis-open-data/raw/pol.is"), os.path.basename(d.rstrip("/")))
        k = ""
        if os.path.realpath(orig) != os.path.realpath(d) and os.path.exists(os.path.join(orig, "votes.csv")):
            o = load(orig)
            k = f" {revoted_cells(y, o)}" if o else ""
        return "restored", added + f"; participant-votes.csv:{k} cells of re-voted (voter, statement) pairs show a different one of the votes", y
    if bad:
        return "differs", added + "; not matching: " + ", ".join(bad), y
    return "restored", added, y


def write(y, src_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(os.path.join(src_dir, "summary.csv"), os.path.join(out_dir, "summary.csv"))
    for name, head, body in (("votes.csv", VH, y["votes"]), ("comments.csv", CH, y["comments"]),
                             ("participant-votes.csv", PH + y["pv_cols"], y["pv"])):
        with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(head)
            w.writerows(body)


def main():
    a = [z for z in sys.argv[1:] if not z.startswith("--")]
    always = "--always-cut" in sys.argv
    if not a or a[0] not in ("check", "cut") or (a[0] == "cut" and len(a) != 3):
        print(__doc__)
        sys.exit(2)
    d0 = a[1] if len(a) > 1 else os.path.expanduser("~/polis-open-data/raw/pol.is")
    out = a[2] if a[0] == "cut" else None
    if out and os.path.exists(out) and os.listdir(out):
        sys.exit(f"{out} は空でない。空の場所を指定する")
    led = ledger()
    if not led:
        sys.exit("sources.csv に指紋の列（fp_votes など）が無い。provenance.py を走らせる")
    count = collections.Counter()
    for rid in sorted(os.listdir(d0)):
        d = os.path.join(d0, rid)
        if not os.path.isdir(d):
            continue
        if rid not in led:
            count["not in ledger"] += 1
            continue
        st, msg, y = examine(d, led[rid], always)
        count[st] += 1
        if st != "same":
            print(f"{rid}\t{st}\t{msg}")
        if out and st in ("same", "restored", "differs"):
            if y is None:
                shutil.copytree(d, os.path.join(out, rid))
            else:
                write(y, d, os.path.join(out, rid))
    print("  ".join(f"{k} {v}" for k, v in sorted(count.items())))
    sys.exit(1 if count["differs"] or count["missing"] else 0)


if __name__ == "__main__":
    main()
