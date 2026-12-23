# Smaller observations

[日本語](MISC_ja.md)

Things we noticed while counting that are interesting but not central to the [README](README.md). All numbers are from the votes as fetched on 2026-11-19.

## The same person voting on the same statement more than once

1.1% of (person, statement) pairs have more than one row in `votes` (87,287 of 8,238,241 pairs; `analyses/basic-stats/results/summary.md`).

- Polis records every vote it receives without checking for duplicates. In the Polis source code ([compdemocracy/polis](https://github.com/compdemocracy/polis)), the `votes` table has no uniqueness constraint ("not enforcing uniqueness, save complete history"), and the older participation client lets a vote button be pressed again before the first vote is saved. Polis does not show a statement again once a person has voted on it (a pass counts as a vote), and a screen for changing votes existed only briefly in 2017.
- In 94.8% of these pairs the first and last votes are the same, and 92.3% repeat within a minute of the first vote. Most are probably double clicks or resends rather than changes of mind (an inference; we did not trace each case).
- In 4,538 pairs, 0.06% of all pairs, the first and last votes differ. Pairs that changed in between but ended on the same vote as the first are not counted here.
- When counting, use the last vote per (voter, statement). Polis's matrix export (`participant-votes.csv`) reads the rows without ordering them by time, so its cell is not always the last vote.

## Two approved statements whose texts are left out

`statements.csv` gives the text of every statement the organizers approved, except these two. Their rows, moderation status (`moderated` = 1) and votes are kept, so all counts are unchanged; only `body` in `statements.csv` and `body_sha1` in `clean/comments.csv` are empty.

| Statement | What it was | Why it is left out |
|---|---|---|
| `polis:9mx2hch8xd:78` | a participant's email address and nothing else | personal contact information, no opinion |
| `polis:5twd2jsnfk:424` | a Zoom meeting URL with its password, posted by the organizer during the conversation | access information for a meeting, no opinion |

Both are still visible in the original public reports.
