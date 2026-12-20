# How empty are the vote matrices?

[日本語](README_ja.md)

For each of the 300 conversations, we counted the share of empty cells in the participant × statement matrix.

- Rows: participants with at least one vote. Columns: statements with at least one vote, leaving out statements the organizers rejected. When a person voted on the same statement more than once, only the last vote counts.
- Rejected statements are left out because they stop being shown to participants, so their empty cells do not mean that people chose not to answer. Votes cast before a rejection make such a statement an almost empty column that inflates the share (29,214, or 38%, of the statements with votes were rejected ones).
- Unmoderated statements stay in. In conversations with strict moderation they may not have been shown, but the setting of each conversation is unknown. Values with approved statements only are also given.
- A pass counts as an answer (values counting passes as missing are also given).
- 3 conversations whose votes are all on rejected statements have no matrix left and are not counted.

## Results

Quartiles of the per-conversation share empty. "All cells" sums the cells of all conversations.

| Conversations | Count | Min | Q1 | Median | Q3 | Max | All cells | Median, passes as missing | Median, rejected statements kept | Median, approved only |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All | 297 | 0.0% | 31.7% | 51.2% | 70.2% | 99.6% | 96.1% | 61.8% | 58.3% | 43.3% |
| 100+ participants | 168 | 15.4% | 51.4% | 66.7% | 82.9% | 99.6% | 96.2% | 72.6% | 72.3% | 58.5% |
| 1,000+ participants | 30 | 62.5% | 81.8% | 90.7% | 95.6% | 99.6% | 96.8% | 92.3% | 94.5% | 83.0% |

For the 30 conversations with 1,000+ participants (columns as above, statements not rejected):

- median number of statements per conversation: 540.5
- mean votes per person (filled cells ÷ participants), median over conversations: 49.5
- median votes per person (the median person), median over conversations: 30

Per-conversation values are in `results/missingness.csv` (`missing` is the column summarized above; `missing_incl_rejected` and `missing_approved` use other column sets; `participants` is the number of participants before columns are filtered and is used to group conversations by size).

## Running

```sh
python3 analyses/missingness/missingness.py   # from the repository root; about a minute
```

## Updates

### 2026-12-20: rejected statements left out

The earlier version used every statement with votes as a column (median 58.3%, 94.5% for 1,000+ participants). Cells of rejected statements are empty as a matter of course, so this made Polis matrices look emptier than they are.
