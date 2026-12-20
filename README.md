# 300-polis-conversations: what 300 public Polis conversations tell us

[日本語](README_ja.md)

[Polis](https://pol.is) lets participants write short statements and vote agree, disagree or pass on other people's statements. From the vote matrix it finds opinion groups and surfaces statements that are agreed on across groups. It has been used around the world, starting with vTaiwan.

The best-known public Polis data are the 20 cases distributed by The Computational Democracy Project ([compdemocracy/openData](https://github.com/compdemocracy/openData)). Here, we searched the Internet Archive's Wayback Machine, Common Crawl and GitHub code search for URLs of public Polis reports, **collected the 300 conversations that could be fetched on 2026-11-19**, and counted across them.

| Conversations | Statements | Votes | Participants who voted (summed over conversations) | Years |
|---:|---:|---:|---:|---|
| 300 | 77,483 | 8,370,973 | 175,026 | 2014–2026 |

## Findings

### 1. A person answers about 20 statements; one in six writes one

- The median number of votes per person (per conversation) is 23, while the median number of statements that participants can be shown (those not rejected by the organizers) is 55, so most people answer only part of the statements.
- A median of 21% of participants leave with fewer than 7 votes (Polis places in groups the people who voted on at least 7 statements, or on all of them if there are fewer; when fewer than 15 people qualify, it adds the most active voters until there are 15). Pooling all participants, it is 29.7%, and 14.8% cast a single vote.
- A median of 17% of participants wrote a statement. Leaving out the organizer and anyone who placed statements before launch (the first vote by someone other than the organizer), it is 16%. Of these later authors, 72% wrote only one statement.

![Statements per conversation](analyses/basic-stats/results/hist_statements_per_conversation_en.png)
![Votes per participant](analyses/basic-stats/results/hist_votes_per_participant_en.png)
![Statements written per later author](analyses/basic-stats/results/hist_statements_per_later_author_en.png)

### 2. Six in ten votes are agree

Overall, 61.2% of votes are agree, 18.7% disagree and 20.1% pass. Per conversation, the medians are 55.9%, 23.2% and 18.7%.

### 3. Rejections are concentrated in a few large conversations; organizers' statements get more votes and more disagreement

- 38% of statements were rejected by the organizers in moderation. But the median per conversation is 7.7%, and 84 conversations rejected none. 55% of all rejected statements come from the 5 conversations with the most rejections.
- Statements the organizer placed before launch ("seeds") are 7% of all statements but a median of 24% per conversation.

| Author | Statements | Rejected | Votes per statement | Agree | Disagree | Pass |
|---|---:|---:|---:|---:|---:|---:|
| Organizer (seeded before launch) | 5,473 | 9.1% | 272 | 56.1% | 29.0% | 15.0% |
| Organizer (added after launch) | 3,717 | 7.1% | 273 | 56.8% | 19.0% | 24.2% |
| Participants | 68,293 | 42.0% | 84 | 63.3% | 15.9% | 20.8% |

Organizers' statements receive about three times as many votes as participants'. Seeded statements are disagreed with more (29% vs 16%) and passed less (15% vs 21%) than participants' statements.

### 4. Most Polis conversations have two groups, and votes arrive in the first few days

- Polis assigned 2 groups in 188 conversations, 3 in 77, 4 in 18 and 5 in 9. Polis tries 2 to 5 groups, but the 7 conversations with a single group are tiny (1–7 participants, or 1–9 statements voted on; one has 26 participants) and their votes apparently fall into one cluster. One conversation (17 participants, about 14 votes each) has no group at all: the computation Polis serves for it dates from when it had 3 statements and no one qualified, and was never updated. It is the only conversation where people who should be in groups have none, but group ids in an export are only as fresh as Polis's last computation. The largest group holds a median of 60% of the people placed in groups.
- Half of the votes arrive within 2.8 days of launch and 90% within 12 days (medians per conversation).

→ [analyses/basic-stats/](analyses/basic-stats/)

### 5. Vote matrices are mostly empty

For each conversation, we counted the share of empty cells in the participant × statement matrix (a pass counts as an answer; statements rejected by the organizers are left out, since they stop being shown to participants). 3 conversations whose votes are all on rejected statements have no matrix left, so 297 are counted.

| Conversations | Count | Median share empty | Q1–Q3 |
|---|---:|---:|---|
| All | 297 | 51.2% | 31.7%–70.2% |
| 100+ participants | 168 | 66.7% | 51.4%–82.9% |
| 1,000+ participants | 30 | 90.7% | 81.8%–95.6% |

- Larger conversations are emptier. Conversations with 1,000+ participants have a median of about 540 non-rejected statements. A person votes on about 50 of them on average (about 30 for the median person), so about 90% of the matrix is empty.
- The gaps are not random. They depend on which statements were shown to whom (Polis's routing), when a statement was posted, and where a person stopped voting. Analyses that use the matrix (grouping, vote prediction) need to account for this.

**A special case not included here: Yoronchizu (世論地図).** Mielka ran Yoronchizu, a Polis-style opinion map, for Japan's national elections in 2024–2026 (18 themes). It is not a public pol.is report, so it is not among the 300 conversations; its data are published separately in [mielka/yoronchizu-data](https://github.com/mielka/yoronchizu-data). There, the operators set 7–20 statements per theme and users cannot add statements, so the number of columns does not grow with participants, and in every year about 80% of participants answered every statement of their theme. Counted the same way, among conversations with 1,000+ participants the median share empty is 13.6% for Yoronchizu (17 themes) and 90.7% for the public Polis conversations here.

→ [analyses/missingness/](analyses/missingness/)

## Included: the data and the collector

Everything above can be re-checked from this repository alone. It contains the 300 conversations' votes (8.37 million), the groups Polis assigned, the texts of statements approved by the organizers, and a catalog of the conversations. It also contains scripts to re-fetch the data from pol.is and cut it back to 2026-11-19. You can ask your own questions of the same 300 conversations.

| | Count |
|---|---:|
| Conversations | 300 (pol.is 295, openData 5; the other 15 openData cases are the same conversations as pol.is exports) |
| Statements | 77,483 (29,725 approved by the organizers) |
| Votes | 8,370,973 |
| Participants who voted (summed over conversations) | 175,026 |
| Year started | 2014–2026 (mostly 2021–2025) |
| Participants per conversation | median 128, max 33,422; 30 conversations with 1,000+ |
| Language | mostly English; Japanese 43, Chinese 8 (the script used by most statements of each conversation) |

### Contents

| File | Contents |
|---|---|
| `sources.csv` | One row per export (329 rows): how it was found, URL and time fetched, conversation id and title, deduplication, license and its basis, sha256 of the original CSVs, hashes for checking whether a re-fetched export matches the 2026-11-19 snapshot (`snapshot_*`, `fp_*`). Columns are described in `sources.schema.json` |
| `votes/<conversation>.csv.gz` | Votes per conversation (one row per vote: time, statement id, voter id, vote). The fetched `votes.csv`, only gzipped; the sha256 of the decompressed file equals `sha256_votes` in `sources.csv` |
| `groups.csv` | The group Polis assigned to each participant (`conversation`, `report_id`, `participant`, `group_id`), as of 2026-11-19. Empty means Polis did not place the person in a group |
| `statements.csv` | One row per statement (77,483): statement id, moderation status, text (approved statements only; 2 are left out, see `MISC.md`) |
| `clean/reports.csv` | The 300 conversations after merging 326 exports by conversation id (when there are several exports of one conversation, the one with the most votes is kept) |
| `clean/comments.csv` | Per-statement flags: written by the organizer, seeded before launch, etc.; sha1 of the text (approved statements only) |
| `clean/clones.csv` | Pairs of conversations with different ids but overlapping statements (not removed) |
| `catalog.csv` | Size of every fetched export |
| `lists/` | Records of the search for report URLs: the report ids found (`polis-report-ids.txt`; `polis-report-ids-extra-20261119.txt`, from the collector's own notes; `polis.tw-report-ids.txt`, the polis.tw host), Wayback CDX results, the Common Crawl index, and hits in public GitHub repositories |
| `scripts/` | Scripts to re-fetch, verify and rebuild (below), and `materialize.py`, which rebuilds per-conversation folders in Polis's export layout from the public data |
| `MISC.md` | Smaller observations (e.g. repeated votes on the same statement) |
| `analyses/` | The scripts and results behind the findings above; they run from the public data alone ([analyses/README.md](analyses/README.md)) |

#### Ids

- Statement: `polis:<conversation>:<statement>` (e.g. `polis:7pypjyefxw:32`). The numbers are assigned by Polis, so they do not change on re-fetch.
- Conversation: `polis:<conversation>`. Export: the report id (starting with `r`) or the openData case name.
- Voter: a number within each conversation (`voter-id` in `votes`, `participant` in `groups.csv`). Nothing links the same person across conversations.

#### Loading the data

The four tables are also on Hugging Face as Parquet files, ready for `load_dataset`: [nishiohirokazu/300-polis-conversations](https://huggingface.co/datasets/nishiohirokazu/300-polis-conversations).

```python
import pandas as pd

st = pd.read_csv("statements.csv")                    # statement_id, conversation, report_id, comment_id, moderated, body
v = pd.read_csv("votes/7pypjyefxw.csv.gz")            # timestamp, datetime, comment-id, voter-id, vote, important
last = v.sort_values("timestamp", kind="stable").groupby(["voter-id", "comment-id"]).tail(1)  # last vote per pair
m = last.merge(st[st.conversation == "7pypjyefxw"], left_on="comment-id", right_on="comment_id")
```

## Re-fetching and checking (optional)

The votes are included, so you do not need to re-fetch. You can still re-fetch from pol.is, compare with the current state, or cut back to 2026-11-19.

```sh
# Fetch the 295 kept pol.is exports (one at a time, 1.5 s apart; about 1.4 GB)
awk -F, '$2=="pol.is" && $4=="1" {print $1}' clean/reports.csv > ids.txt
scripts/fetch_pol_is_reports.sh ids.txt raw/pol.is

# Cut back to 2026-11-19 and check against this repository
python3 scripts/snapshot.py check raw/pol.is
python3 scripts/snapshot.py cut raw/pol.is raw/pol.is-20261119
```

For each export, `snapshot.py check` reports one of:

- `same`: byte-identical to what we fetched
- `restored`: votes or statements were added later, and cutting at 2026-11-19 gives the same content
- `differs`: does not match even after cutting

openData cases are fixed releases, so the check is for pol.is exports. `differs` happens when:

- Polis recomputed the groups
- the organizer later changed moderation
- the report was removed

**All numbers in this repository are computed from the votes as of the fetch on 2026-11-19.**

## Notes for reading the data

- **Vote values**: agree = +1, disagree = −1, pass = 0. The 5 conversations from openData (whose `report_id` is a case name, not starting with `r`) have timestamps in milliseconds and no `important` column.
- **Re-votes**: when a person votes on the same statement more than once, `votes.csv` keeps every vote. Polis's matrix export (`participant-votes.csv`, not included here) reads the vote rows without ordering them by time, so for such a pair the cell shows whichever row the database returns last: in our exports it was not always the last vote (1,750 cells in 93 exports), and it changed between two fetches of the same conversation. Use the last vote in `votes` when counting.
- **Moderation**: `moderated` is 1 for approved, −1 for rejected, 0 for not yet moderated. In conversations with strict moderation, unmoderated statements were not shown to participants. Texts of rejected and unmoderated statements are not included, because they often contain abuse or personal information.
- **Bias**: the conversations were found from report URLs that appeared on the web. Conversations without a report, or whose URL was never shared, are missing. Wayback and Common Crawl favor English-language sites. We searched for pol.is URLs, so Polis on other hosts, such as Taiwan's polis.tw, was hardly searched (a Wayback search found 7 polis.tw reports, which offer no export). This is probably why only 8 conversations are in Chinese, although Polis is widely used in Taiwan.
- **Organizer statements**: in many conversations the organizer seeded statements before launch (`seed` in `clean/comments.csv`). We recommend reading them separately from participants' statements.

## License and rights

- **The 20 conversations in openData**: openData releases them under CC BY 4.0 ("Data was gathered using the Polis software (compdemocracy.org/polis) and is sub-licensed under CC BY 4.0 with Attribution to The Computational Democracy Project." plus each case's URL; the `attribution` column of `sources.csv`). 5 are included from openData's files. The other 15 are included as pol.is exports fetched on 2026-11-19, which can contain votes and statements added after the openData release.
- **The other 280 conversations**: pol.is exports carry no license statement. Under the pol.is terms of use, authors keep the copyright of what they post. For research use, with the source given, this repository includes the votes, the texts of statements approved by the organizers, and conversation titles. The texts of rejected and unmoderated statements were also public in the reports, but they are not included.
- **What we made** (catalog, scripts, computed results, this README): CC BY 4.0 (`LICENSE`).
- **If you want a statement or conversation removed**, contact nishio.hirokazu@gmail.com and we will remove the rows.

## Citation

Please cite this repository as follows (GitHub's "Cite this repository" also gives BibTeX and other formats from `CITATION.cff`).

> NISHIO Hirokazu. *300 Polis Conversations: what 300 public Polis conversations tell us* (v1.0.0, data snapshot 2026-11-19). Zenodo. https://doi.org/10.5281/zenodo.25445821

The DOI above is for v1.0.0. To refer to the latest version, use https://doi.org/10.5281/zenodo.25445518 .

When you use conversations from openData, also give openData's attribution (the `attribution` column of `sources.csv`).

## Rebuilding

This rebuilds the tables from the raw exports. Put pol.is exports in `<data dir>/raw/pol.is/<report id>/` and openData cases in `<data dir>/raw/compdemocracy-openData/<case>/`. Re-fetched exports may have changed since 2026-11-19, so cut them back with `snapshot.py cut` first. Run on the exports as of 2026-11-19, these scripts reproduce `catalog.csv`, `clean/` and `sources.csv` (in `clean/comments.csv`, `body_sha1` is then filled for every statement; this repository leaves it empty for statements that are not approved).

```sh
python3 scripts/summarize.py <data dir>        # catalog.csv
python3 scripts/build_clean.py <data dir>      # clean/
python3 scripts/provenance.py <data dir>       # sources.csv (with the hashes for checking re-fetches)
POLIS_ROOT=<data dir> python3 scripts/whereis.py --verify   # raw data matches the ledger
```

## Acknowledgments

We thank The Computational Democracy Project, which builds and runs Polis and distributes openData, and the organizers and participants who opened their conversations in public reports.
