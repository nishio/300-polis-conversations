# Basic numbers of the 300 conversations

[日本語](README_ja.md)

Skewed participation, what the votes are, moderation and organizers, and Polis groups and timing, counted from the votes and statements of the 300 conversations. No LLM is used.

Definitions:
- Vote: a row of `votes`. When a person voted on the same statement more than once, the cell (person × statement) counts only the last vote.
- Participant: a person with at least one vote (organizers included).
- Launch: the first vote by someone other than the organizer (`launch_utc` in `clean/reports.csv`). A seed is a statement placed before launch (`seed` in `clean/comments.csv`).
- Values are computed per conversation and summarized across conversations by median and quartiles (each conversation weighs the same). "Overall" sums all conversations.

## Results

### 1. Skewed participation

| | Median (Q1–Q3) |
|---|---|
| Participants (1+ votes) | 128 (37.8–350.8) |
| Statements | 62.5 (30–154.8) |
| Statements not rejected (can be shown to participants) | 55 (27.8–116) |
| Votes per person (cells) | 23.0 (13.0–35.0) |
| Share of participants with fewer than 7 votes | 21.0% (12.1%–33.8%) |
| Share of votes cast by the top 10% of voters | 20.0% (15.1%–28.1%) |
| Share of participants who wrote a statement | 17.3% (10.0%–30.0%) |

Summed over conversations there are 175,026 participants (a person in several conversations counts once per conversation). The top 10% by number of votes cast 45.9% of all cells. The median number of votes per person is 23.

### 2. What the votes are

| | Overall | Median per conversation (Q1–Q3) |
|---|---|---|
| Agree | 61.2% | 55.9% (50.9%–63.2%) |
| Disagree | 18.7% | 23.2% (16.5%–30.3%) |
| Pass | 20.1% | 18.7% (14.3%–24.1%) |
| (person, statement) pairs with 2+ votes | 1.1% | 0.2% (0.1%–0.6%) |
| Pairs whose first and last votes differ | 0.1% | 0.0% (0.0%–0.0%) |

87,287 pairs have 2+ votes; in 4,538 of them (0.06% of cells) the first and last votes differ. In 94.8% of the pairs with 2+ votes the first and last votes are the same, and 92.3% repeat within a minute of the first vote ([MISC.md](../../MISC.md)).

There are 8,238,241 cells (person × statement, last vote) and 8,370,973 rows in `votes`.

### 3. Moderation and organizers

| | Overall | Median per conversation (Q1–Q3) |
|---|---|---|
| Approved (`moderated` = 1) | 38.4% | 73.5% (40.4%–90.5%) |
| Rejected (−1) | 38.0% | 7.7% (0.0%–21.7%) |
| Not moderated (0) | 23.6% | 3.2% (0.0%–34.2%) |
| Seeds (placed by the organizer before launch) | 7.1% | 24.3% (7.7%–49.4%) |

84 conversations rejected nothing; 19 rejected half or more. The 5 conversations with the most rejected statements hold 55.0% of all rejected statements.

Statements by author (summed over conversations):

| Author | Statements | Rejected | Votes per statement | Agree | Disagree | Pass |
|---|---:|---:|---:|---:|---:|---:|
| Organizer (seeds) | 5,473 | 9.1% | 272.2 | 56.1% | 29.0% | 15.0% |
| Organizer (added after launch) | 3,717 | 7.1% | 273.0 | 56.8% | 19.0% | 24.2% |
| Participants | 68,293 | 42.0% | 84.0 | 63.3% | 15.9% | 20.8% |

### 4. Polis groups and timing

Number of groups Polis assigned (`groups.csv`, as of 2026-11-19):

| Groups | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|---:|
| Conversations | 1 | 7 | 188 | 77 | 18 | 9 |

| | Median (Q1–Q3) |
|---|---|
| Share of participants placed in a group | 82.0% (69.9%–90.9%) |
| Share of the largest group (among people in groups; conversations with 2+ groups) | 59.6% (50.0%–75.0%) |
| Days from launch until half of the votes | 2.8 (0.7–11.6) |
| Days from launch until 90% of the votes | 12.0 (3.4–37.2) |
| Days from launch until the last vote | 51.9 (14.0–375.8) |

Year of launch: 2014: 1, 2015: 2, 2016: 1, 2017: 13, 2018: 11, 2019: 10, 2020: 11, 2021: 38, 2022: 63, 2023: 54, 2024: 37, 2025: 46, 2026: 12, unknown: 1.

## Running

```sh
python3 analyses/basic-stats/basic_stats.py   # from the repository root; about a minute
python3 analyses/basic-stats/histograms.py    # histograms; needs matplotlib; about 30 seconds
```

## Histograms and later authors

`histograms.py` writes to `results/` (each figure in Japanese, `.png`, and English, `_en.png`):

- `hist_statements_per_conversation`: statements not rejected, per conversation (300 conversations)
- `hist_votes_per_participant`: votes per participant (all 175,026 participants pooled)
- `hist_statements_per_later_author`: statements written per later author (rejected ones included)
- `histograms.md`: the numbers in the figures and how later authors are defined

Statements rejected by the organizers are left out of the statement counts, since they stop being shown to participants (as in `missingness/`). The median is 55; in 2 conversations every statement was rejected. Votes per participant count all votes, as in the table above (leaving out votes on rejected statements keeps the median at 23 and moves "fewer than 7" from 29.7% to 29.2%).

A later author is someone who wrote a statement and is neither the organizer nor the author of a seed. The 17.3% in the table above includes organizers and seed authors; without them it is 16.0% per conversation (Q1–Q3 9.1%–28.3%), or 34,976 of 175,026 participants (20.0%) pooled. 71.6% of the 34,994 later authors wrote only one statement.

25,900 participants (14.8%) cast a single vote. They concentrate in large conversations (13,304, or 51.4%, are in the 4 conversations with the most of them). For 4,755 of them, that one vote is on a statement they wrote.

![Statements per conversation](results/hist_statements_per_conversation_en.png)
![Votes per participant](results/hist_votes_per_participant_en.png)
![Statements written per later author](results/hist_statements_per_later_author_en.png)
