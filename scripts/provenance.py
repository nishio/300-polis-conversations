"""書き出し 1 つにつき 1 行の出典の表（sources.csv）と、その説明（sources.schema.json）を作る。

usage: python3 -I scripts/provenance.py [root]   (root の既定は ~/polis-open-data。raw/ がある所)

各書き出しについて：
  - どの経路でレポートの ID を見つけたか（Wayback の CDX、Wayback の pol.is 全ホスト、GitHub のコード検索、
    Common Crawl の索引、手元のメモ、openData の配布）。経路ごとに、最も早い記録の時刻や見つかった場所。
    GitHub は、公開の repo で見つかったものだけを数える（lists/…hits.tsv の public = 1 の行。公開の写しの hits.tsv は
    公開の repo の行だけで、public の列は無い）。
    公開でない repo でしか見つからなかったものは「手元のメモ」に入れる。
  - 取った時刻（summary.csv の更新時刻。取得の記録は残していないので代わり）と、取った URL。
  - 会話の番号・題・URL、clean/reports.csv での扱い（残したか、何の重複か）。
  - ライセンスについて分かっていること（2026-12-03 に確かめた。下の LICENSE_NOTE）。
  - 元の CSV それぞれの sha256（同じものを取り直せたか確かめるため）。
  - pol.is の書き出しには、写しの最後の票・最後の文の時刻と、行の順に依らない中身の指紋（snapshot.py）。
    あとから取り直して票や文が増えていても、その時刻で切って同じ中身かを確かめられる。
"""
import csv
import glob
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

csv.field_size_limit(10**9)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import snapshot  # noqa: E402

BASE = os.path.join(HERE, "..")
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/polis-open-data")
L = os.path.join(BASE, "lists")
RID = re.compile(r"\br[0-9a-z]{18,22}\b")

OPENDATA_CASE = {  # openData の README の「Individual case study URLs」と書き出しの名前の対応
    "15-per-hour-seattle": "https://compdemocracy.org/case-studies/2014-seattle-15-per-hour",
    "american-assembly.bowling-green": "https://compdemocracy.org/case-studies/2018-kentucky",
    "bg2050-volunteers": "",
    "austria-climate": "https://compdemocracy.org/case-studies/2022-Austria-Klimarat",
    "brexit-consensus": "https://compdemocracy.org/case-studies/2017-brexit-consensus",
    "canadian-electoral-reform": "https://compdemocracy.org/case-studies/2016-canadian-electoral-reform",
    "football-concussions": "https://compdemocracy.org/case-studies/2015-football-concussions",
    "london.youth.policing": "https://compdemocracy.org/case-studies/2022-london-youth-policing",
    "march-on.operation-marchin-orders": "https://compdemocracy.org/case-studies/2018-march-on",
    "scoop-hivemind.affordable-housing": "https://compdemocracy.org/case-studies/2017-scoop-hivemind-affordable-housing",
    "scoop-hivemind.biodiversity": "https://compdemocracy.org/case-studies/2019-scoop-hivemind-biodiversity",
    "scoop-hivemind.freshwater": "https://compdemocracy.org/case-studies/2017-scoop-hivemind-freshwater",
    "scoop-hivemind.taxes": "https://compdemocracy.org/case-studies/2018-scoop-hivemind-taxes",
    "scoop-hivemind.ubi": "https://compdemocracy.org/case-studies/2017-scoop-hivemind-ubi",
    "ssis.land-bank-farmland": "https://compdemocracy.org/case-studies/2021-san-juan-island",
    "vtaiwan.uberx": "https://compdemocracy.org/case-studies/2015-vtaiwan-uberx",
}
ATTRIBUTION = ("Data was gathered using the Polis software (compdemocracy.org/polis) and is sub-licensed under "
               "CC BY 4.0 with Attribution to The Computational Democracy Project.")


def case_url(name):
    for k, v in OPENDATA_CASE.items():
        if name == k or name.startswith(k + "."):
            return v
    return ""


def iso_ts14(s):
    return f"{s[0:4]}-{s[4:6]}-{s[6:8]}T{s[8:10]}:{s[10:12]}:{s[12:14]}Z"


NONPUBLIC_ONLY = set()


def discovery():
    found = {}

    def add(rid, route, detail):
        found.setdefault(rid, {}).setdefault(route, []).append(detail)

    for line in open(os.path.join(L, "wayback-pol.is-report-cdx-20261119.txt"), encoding="utf-8"):
        p = line.split()
        if len(p) >= 2:
            for rid in RID.findall(p[0]):
                add(rid, "wayback_report", p[1])
    for line in open(os.path.join(L, "wayback-pol.is-domain-rid-20261119.txt"), encoding="utf-8"):
        for rid in RID.findall(line):
            add(rid, "wayback_domain", line.strip())
    for h in csv.DictReader(open(os.path.join(L, "github-code-search-pol.is-report-20261119.hits.tsv"), encoding="utf-8"), delimiter="\t"):
        if h.get("public", "1") == "1":
            add(h["report_id"], "github", h["repo"] + " " + h["path"])
        else:  # 公開でない repo。経路には数えず、ほかに経路が無いときだけ「手元のメモ」にする
            NONPUBLIC_ONLY.add(h["report_id"])
    for f in sorted(glob.glob(os.path.join(L, "commoncrawl-pol.is-report-20261119", "*.txt"))):
        crawl = os.path.basename(f)[:-4]
        for line in open(f, encoding="utf-8"):
            try:
                j = json.loads(line)
            except ValueError:
                continue
            for rid in RID.findall(j.get("url", "")):
                add(rid, "commoncrawl", f"{crawl}@{j.get('timestamp', '')}")
    return found


def sha(p):
    if not os.path.exists(p):
        return ""
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    found = discovery()
    extra = {l.strip() for l in open(os.path.join(L, "polis-report-ids-extra-20261119.txt")) if l.strip()}
    rep = {r["report_id"]: r for r in csv.DictReader(open(os.path.join(BASE, "clean", "reports.csv"), encoding="utf-8"))}
    cat = list(csv.DictReader(open(os.path.join(BASE, "catalog.csv"), encoding="utf-8")))
    od_convs = {r["conversation"]: r["report_id"] for r in cat if r["source"] == "openData"}
    rows = []
    for c in cat:
        rid, src = c["report_id"], c["source"]
        d = os.path.join(ROOT, "raw", "pol.is" if src == "pol.is" else "compdemocracy-openData", rid)
        summ = {}
        if os.path.exists(os.path.join(d, "summary.csv")):
            for row in csv.reader(open(os.path.join(d, "summary.csv"), encoding="utf-8", errors="replace")):
                if len(row) >= 2:
                    summ[row[0]] = row[1]
        fr = found.get(rid, {})
        routes = sorted(fr)
        if src == "pol.is" and not routes and (rid in extra or rid in NONPUBLIC_ONLY):
            routes = ["manual_note"]
        if src == "openData":
            routes = ["opendata"]
        r = rep.get(rid, {})
        conv = c.get("conversation", "")
        pvname = "participant-votes.csv" if src == "pol.is" else "participants-votes.csv"
        if src == "openData":
            lic, lic_basis = "CC-BY-4.0", "compdemocracy/openData README, section 'Licensing'"
            attribution = ATTRIBUTION + " " + (case_url(rid) or "https://github.com/compdemocracy/openData")
        elif conv in od_convs:
            lic = "CC-BY-4.0 (same conversation as openData/" + od_convs[conv] + ")"
            lic_basis = "the same conversation is distributed in compdemocracy/openData under CC BY 4.0; this export is a different snapshot"
            attribution = ATTRIBUTION + " " + (case_url(od_convs[conv]) or "https://github.com/compdemocracy/openData")
        else:
            lic, lic_basis = "not-stated", ("no license statement found for pol.is report exports; pol.is Terms of Use "
                                            "(polis repo client-admin/src/content/tos.md, 2022-03-07) sec. 5-7: posters retain "
                                            "copyright and license their content to The Computational Democracy Project and to "
                                            "other users of the Service")
            attribution = ""
        mt = os.path.getmtime(os.path.join(d, "summary.csv")) if os.path.exists(os.path.join(d, "summary.csv")) else None
        rows.append(dict(
            report_id=rid, source=src, conversation=conv,
            kept=r.get("kept", ""), duplicate_of=r.get("duplicate_of", ""),
            topic=summ.get("topic", c.get("topic", "")),
            conversation_url=summ.get("url", ""),
            report_url=f"https://pol.is/report/{rid}" if src == "pol.is" else "",
            export_url=(f"https://pol.is/api/v3/reportExport/{rid}/" if src == "pol.is"
                        else f"https://github.com/compdemocracy/openData/tree/master/{rid}"),
            discovered_via=";".join(routes),
            wayback_first=min((iso_ts14(t) for t in fr.get("wayback_report", []) if len(t) >= 14), default=""),
            commoncrawl_first=min(fr.get("commoncrawl", []), key=lambda s: s.split("@")[-1], default=""),
            github_where=" | ".join(sorted(set(fr.get("github", []))))[:500],
            fetched_at=(datetime.fromtimestamp(mt, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if mt else ""),
            fetch_method=("curl, default UA, 1.5 s interval (scripts/fetch_pol_is_reports.sh)" if src == "pol.is"
                          else "git clone --depth 1 of github.com/compdemocracy/openData on 2026-11-19 (commit not recorded)"),
            polis_groups=summ.get("groups", ""), voters=summ.get("voters", ""), comments=summ.get("comments", ""),
            license=lic, license_basis=lic_basis, attribution=attribution,
            openData_case_study=case_url(rid) if src == "openData" else "",
            sha256_summary=sha(os.path.join(d, "summary.csv")),
            sha256_comments=sha(os.path.join(d, "comments.csv")),
            sha256_votes=sha(os.path.join(d, "votes.csv")),
            sha256_participant_votes=sha(os.path.join(d, pvname)),
        ))
        x = snapshot.load(d) if src == "pol.is" and rows[-1]["sha256_participant_votes"] else None
        fp = snapshot.fingerprints(x) if x else {}
        for k in snapshot.FP_COLS:
            rows[-1][k] = fp.get(k, "")
    # 取れなかった書き出し（catalog に無い 3 件）
    errs = os.path.join(ROOT, "raw", "fetch-errors.log")
    with open(os.path.join(BASE, "sources.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"rows {len(rows)}; fetch-errors.log {'present' if os.path.exists(errs) else 'absent'}")
    import collections
    print(collections.Counter(r["discovered_via"] for r in rows).most_common())
    print(collections.Counter(r["license"].split(" ")[0] for r in rows))
    print(collections.Counter((r["license"].split(" ")[0], r["kept"]) for r in rows))


if __name__ == "__main__":
    main()
