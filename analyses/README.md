# Analyses

[日本語](README_ja.md)

The analyses behind the findings in the top-level [README](../README.md). Each runs from the public data in this repository alone (`votes/`, `groups.csv`, `clean/`) in about a minute. `histograms.py` needs matplotlib; the others use only the Python standard library. No LLM is used.

| Folder | Contents |
|---|---|
| `basic-stats/` | Skewed participation, what the votes are, moderation and organizers, Polis groups and timing |
| `missingness/` | How empty the vote matrices are |

All numbers come from the votes as fetched on 2026-11-19. The scripts write their result files (`results/*.md`) in Japanese; the tables are translated in each folder's README.
