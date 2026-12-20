"""基本の数のうち、分布を見たいものをヒストグラムにする。LLM は使わない。matplotlib が要る（basic_stats.py は標準の Python だけ）。

使い方（repo の根で）: python3 analyses/basic-stats/histograms.py
読むもの: clean/reports.csv、clean/comments.csv、votes/<会話の番号>.csv.gz
書くもの: analyses/basic-stats/results/ に、図ごとに日本語版（.png）と英語版（_en.png）
  hist_statements_per_conversation  会話ごとの、却下されていない意見の数（300 会話。10 ずつ、右端は 300 以上）
  hist_votes_per_participant        参加者ごとの票の数（全会話の参加者を足す。1 ずつ、右端は 101 以上）
  hist_statements_per_later_author  後から意見を投稿した人が投稿した意見の数（却下された意見も含む。1 ずつ、右端は 21 以上）
  histograms.md                     図の数と、後から意見を投稿した人の数え方

数え方：
- 会話ごとの意見の数からは、却下された意見（moderated = -1）を外す。却下された意見は参加者に表示されなくなるので（欠損率と同じ。2026-12-20）。
- 参加者ごとの票は、basic_stats.py と同じく全部の票（却下される前に入った票も含む）。却下された意見への票を外しても、
  中央値は 23 のまま、7 票未満は 29.7% → 29.2%。
- 票は人 × 意見のマスで数える（同じ意見への投票し直しは 1）。
- 「後から意見を投稿した人」：主催者でも、種（会話の開始＝主催者以外の最初の票より前に置かれた意見）の投稿者でもない投稿者。
  投稿したことを数えるので、却下された意見も数える。参加者（分母）は 1 票以上入れた人。
"""
import collections
import csv
import gzip
import io
import os
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

csv.field_size_limit(10**9)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
OUT = os.path.join(HERE, "results")

BAR = "#257de0"
INK = "#191919"
INK2 = "#666666"
GRID = "#e6e6e6"


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelcolor=INK)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def lin_hist(values, start, width, stop, title, xlabel, ylabel, over, path, marks=(), ticks=None, pct=False):
    """幅の揃った棒（start から width ずつ、stop の手前まで）と、stop 以上をまとめた右端の棒。
    棒の幅をそろえないと、右の広い範囲ほど数が積もって、ありもしない山ができる（2026-12-20、西尾）。
    右端の棒は広い範囲を足すので高くなるが、データを外すよりよい（西尾）。"""
    nb = (stop - start) // width
    counts = [0] * nb
    rest = 0
    for v in values:
        if v >= stop:
            rest += 1
        elif v >= start:
            counts[(v - start) // width] += 1
    lefts = [start + i * width for i in range(nb)] + [stop + width * 1.0]  # 右端の棒は少し離す
    counts = counts + [rest]
    fig, ax = plt.subplots(figsize=(9, 4.4), dpi=150)
    style(ax)
    ax.bar(lefts, counts, width=width * 0.85, align="edge", color=BAR)
    n = len(values)
    if pct:
        for x, y in zip(lefts, counts):
            if y / n >= 0.004:  # 小さい棒には付けない（文字が重なるので）
                ax.text(x + width * 0.425, y, f"{100 * y / n:.1f}%", ha="center", va="bottom", fontsize=7, color=INK2)
    top = max(counts)
    for v, label in marks:  # 棒は [x, x + width) なので、値 v の位置は v（width = 1 のときは棒の真ん中に寄せる）
        x = v + (0.425 if width == 1 else 0)
        ax.axvline(x, color=INK, linewidth=1, linestyle=(0, (3, 3)))
        ax.text(x + width * 0.3, top * 1.1, label, color=INK, fontsize=9, va="bottom")
    if not pct:  # 右端の棒の数と割合（割合を棒に付ける図では要らない）
        ax.text(0.99, 0.97, over.format(lo=stop, n=rest, p=100 * rest / n), transform=ax.transAxes, ha="right", va="top",
                fontsize=9, color=INK)
    ax.set_xlim(start - width * 0.2, lefts[-1] + width)
    ticks = list(ticks or [])
    ax.set_xticks([t + (0.425 if width == 1 else 0) for t in ticks] + [lefts[-1] + width * 0.425])
    ax.set_xticklabels([f"{t:,}" for t in ticks] + [f"{stop:,}+"])
    ax.set_ylim(0, top * 1.2)
    ax.set_title(title, color=INK, fontsize=11, loc="left")
    ax.set_xlabel(xlabel, color=INK, fontsize=9)
    ax.set_ylabel(ylabel, color=INK, fontsize=9)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


TEXT = {
    "ja": dict(
        stm_title="会話ごとの意見の数（{n} 会話、中央値 {med:g}）",
        stm_x="却下されていない意見の数（10 ずつ）", stm_y="会話の数", stm_over="{lo:,} 以上：{n:,} 会話（{p:.1f}%）",
        vote_title="参加者ごとの票の数（全会話の {n:,} 人、中央値 {med:g}、7 票未満 {lt7:.1f}%）",
        vote_x="1 人が票を入れた意見の数（1 ずつ。同じ意見への投票し直しは 1）", vote_y="参加者の数", vote_over="{lo:,} 以上：{n:,} 人（{p:.1f}%）",
        auth_title="後から意見を投稿した人が投稿した意見の数（{n:,} 人、中央値 {med:g}）",
        auth_x="1 人が投稿した意見の数（却下された意見も含む）", auth_y="人の数", auth_over="{lo:,} 以上：{n:,} 人（{p:.1f}%）",
        median="中央値 {med:g}", suffix=""),
    "en": dict(
        stm_title="Statements per conversation ({n} conversations, median {med:g})",
        stm_x="Statements not rejected by the organizers (bins of 10)", stm_y="Conversations", stm_over="{lo:,} or more: {n:,} conversations ({p:.1f}%)",
        vote_title="Votes per participant ({n:,} participants in all conversations, median {med:g}, under 7: {lt7:.1f}%)",
        vote_x="Statements a person voted on (bins of 1; a revote counts once)", vote_y="Participants", vote_over="{lo:,} or more: {n:,} people ({p:.1f}%)",
        auth_title="Statements written per later author ({n:,} people, median {med:g})",
        auth_x="Statements a person wrote (including rejected ones)", auth_y="People", auth_over="{lo:,} or more: {n:,} people ({p:.1f}%)",
        median="median {med:g}", suffix="_en"),
}


def jp_font():
    names = {f.name for f in matplotlib.font_manager.fontManager.ttflist}
    for fam in ("IPAGothic", "IPAPGothic", "Noto Sans CJK JP", "Hiragino Sans"):
        if fam in names:
            return fam
    return None


def main():
    os.makedirs(OUT, exist_ok=True)
    reps = [r for r in csv.DictReader(open(os.path.join(ROOT, "clean", "reports.csv"), encoding="utf-8")) if r["kept"] == "1"]
    stm = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(ROOT, "clean", "comments.csv"), encoding="utf-8")):
        stm[r["report_id"]].append(r)

    n_statements = []      # 会話ごとの、却下されていない意見の数
    votes_per_person = []  # 参加者ごとの票（全部の票。basic_stats.py と同じ）
    later_counts = []      # 後から意見を投稿した人ごとの意見の数
    one_vote = []          # (会話, 1 票だけの人の数)
    tot = collections.Counter()
    share_later, share_any = [], []
    for rep in reps:
        rid = rep["report_id"]
        st = stm[rid]
        rejected = {s["comment_id"] for s in st if s["moderated"] == "-1"}
        n_statements.append(len(st) - len(rejected))
        raw = gzip.open(os.path.join(ROOT, "votes", rep["conversation"] + ".csv.gz")).read().decode("utf-8", errors="replace")
        cells = {(v["voter-id"], v["comment-id"]) for v in csv.DictReader(io.StringIO(raw))}
        per_person = collections.Counter(p for p, _ in cells)
        votes_per_person += per_person.values()
        ones = {p for p, k in per_person.items() if k == 1}
        one_vote.append((rep["conversation"], len(ones)))
        own = {(s["author_id"], s["comment_id"]) for s in st}
        tot["one_vote_own"] += sum(1 for p, c in cells if p in ones and (p, c) in own)
        # 投稿者（分母の参加者は、どの意見にでも 1 票以上入れた人）
        voters = set(per_person)
        owner = rep["owner_author_id"]
        seed_authors = {s["author_id"] for s in st if s["seed"] == "1"}
        later = collections.Counter(s["author_id"] for s in st
                                    if s["seed"] != "1" and s["author_id"] != owner and s["author_id"] not in seed_authors)
        authors = {s["author_id"] for s in st}
        later_counts += later.values()
        n = len(voters)
        tot["participants"] += n
        tot["later_authors"] += len(later)
        tot["later_authors_voting"] += len(set(later) & voters)
        tot["any_authors_voting"] += len(authors & voters)
        tot["owner_or_seed_voting"] += len((seed_authors | {owner}) & authors & voters)
        tot["later_statements"] += sum(later.values())
        if n:
            share_later.append(len(set(later) & voters) / n)
            share_any.append(len(authors & voters) / n)

    med_s = statistics.median(n_statements)
    med_v = statistics.median(votes_per_person)
    lt7 = 100 * sum(1 for v in votes_per_person if v < 7) / len(votes_per_person)
    med_l = statistics.median(later_counts)
    fam = jp_font()
    for lang, t in TEXT.items():
        plt.rcParams["font.family"] = (fam if lang == "ja" and fam else "DejaVu Sans")
        name = lambda stem: os.path.join(OUT, stem + t["suffix"] + ".png")
        lin_hist(n_statements, 0, 10, 300, t["stm_title"].format(n=len(n_statements), med=med_s), t["stm_x"], t["stm_y"],
                 t["stm_over"], name("hist_statements_per_conversation"), marks=[(med_s, t["median"].format(med=med_s))],
                 ticks=list(range(0, 251, 50)))
        lin_hist(votes_per_person, 1, 1, 101, t["vote_title"].format(n=len(votes_per_person), med=med_v, lt7=lt7),
                 t["vote_x"], t["vote_y"], t["vote_over"], name("hist_votes_per_participant"),
                 marks=[(med_v, t["median"].format(med=med_v))], ticks=[1, 7, 10, 20, 30, 40, 50, 60, 70, 80, 90])
        lin_hist(later_counts, 1, 1, 21, t["auth_title"].format(n=len(later_counts), med=med_l), t["auth_x"], t["auth_y"],
                 t["auth_over"], name("hist_statements_per_later_author"), ticks=list(range(1, 21)), pct=True)

    q = lambda xs: statistics.quantiles(xs, n=4, method="inclusive")
    qs = q(n_statements)
    n_one = sum(k for _, k in one_vote)
    top4 = sum(sorted((k for _, k in one_vote), reverse=True)[:4])
    c = collections.Counter(later_counts)
    ql, qa = q(share_later), q(share_any)
    top = sorted(later_counts, reverse=True)
    top10 = sum(top[:round(len(top) * 0.1)]) / sum(top)
    P = lambda x: f"{100 * x:.1f}%"
    num = lambda x: f"{x:,.1f}".rstrip("0").rstrip(".")  # basic_stats.py と同じ丸め
    L = ["# ヒストグラムの数（2026-11-19 の時点の票）", "",
         "会話ごとの意見の数からは、却下された意見（moderated = -1）を外す（参加者に表示されなくなるので）。参加者ごとの票は全部の票（basic_stats.py と同じ）。図は日本語版（`.png`）と英語版（`_en.png`）。", "",
         "## 会話ごとの意見の数（`hist_statements_per_conversation`）", "",
         f"却下されていない意見の数：{len(n_statements)} 会話の中央値 {med_s:g}（Q1〜Q3 {num(qs[0])}〜{num(qs[2])}）。"
         f"意見が全部却下された会話が {sum(1 for x in n_statements if x == 0)}。", "",
         "## 参加者ごとの票の数（`hist_votes_per_participant`）", "",
         f"1 票以上入れた人は、全会話を足して {len(votes_per_person):,} 人（同じ人が複数の会話にいても別に数える）。"
         f"1 人が票を入れた意見の数の中央値 {med_v:g}、7 票未満 {lt7:.1f}%。", "",
         f"1 票だけの人は {n_one:,} 人（{P(n_one / len(votes_per_person))}）。1 票だけの人の多い上位 4 会話に {top4:,} 人（{P(top4 / n_one)}）。"
         f" {tot['one_vote_own']:,} 人は、その 1 票が自分の投稿した意見への票。", "",
         "## 後から意見を投稿した人（`hist_statements_per_later_author`）", "",
         "「後から意見を投稿した人」は、主催者でも、種（会話の開始＝主催者以外の最初の票より前に置かれた意見）の投稿者でもない投稿者。"
         "投稿したことを数えるので、却下された意見も数える。参加者は 1 票以上入れた人。全会話を足した値。", "",
         "| | 値 |", "|---|---|",
         f"| 参加者（1 票以上） | {tot['participants']:,} |",
         f"| 意見を 1 つ以上投稿した参加者（主催者・種の投稿者を含む） | {tot['any_authors_voting']:,}（{P(tot['any_authors_voting'] / tot['participants'])}） |",
         f"| 　うち主催者・種の投稿者 | {tot['owner_or_seed_voting']:,} |",
         f"| 後から意見を投稿した人（票を入れた人） | {tot['later_authors_voting']:,}（{P(tot['later_authors_voting'] / tot['participants'])}） |",
         f"| 後から意見を投稿した人（票の無い人も含む） | {tot['later_authors']:,} |",
         f"| その人たちが投稿した意見 | {tot['later_statements']:,} |", "",
         "会話ごとの割合（参加者のうち）の中央値（Q1〜Q3）：", "",
         f"- 意見を 1 つ以上投稿した人（主催者・種の投稿者を含む）：{P(qa[1])}（{P(qa[0])}〜{P(qa[2])}）",
         f"- 後から意見を投稿した人：{P(ql[1])}（{P(ql[0])}〜{P(ql[2])}）", "",
         "1 人が投稿した意見の数（後から意見を投稿した人）：", "",
         "| 意見の数 | " + " | ".join(str(k) for k in range(1, 10)) + " | 10〜19 | 20〜49 | 50 以上 |",
         "|---|" + "---:|" * 12,
         "| 人 | " + " | ".join(f"{c[k]:,}" for k in range(1, 10)) + f" | {sum(v for k, v in c.items() if 10 <= k < 20):,}"
         f" | {sum(v for k, v in c.items() if 20 <= k < 50):,} | {sum(v for k, v in c.items() if k >= 50):,} |", "",
         f"中央値 {med_l:g}、平均 {statistics.mean(later_counts):.2f}、最大 {max(later_counts)}。1 つだけ投稿した人は {P(c[1] / len(later_counts))}。"
         f" 投稿した意見の多い上位 10% の人が、この人たちの意見の {P(top10)} を投稿している。", ""]
    open(os.path.join(OUT, "histograms.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
