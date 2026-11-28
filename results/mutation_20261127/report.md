# Seeded mutation experiment

- UTC: 2026-11-27T11:45:13.354490+00:00
- Baseline SHA: `b6a75dcbe01cc42b3fd45ae5005901e2639fa7a7`
- Python: `3.11.3 (tags/v3.11.3:f3909b8, Apr  4 2023, 23:49:59) [MSC v.1934 64 bit (AMD64)]`
- Platform: Windows-10-10.0.26200-SP0
- Experiment status: **pass**

Each mutant is applied to a new detached worktree. Infrastructure failures are not kills.

| mutant | upstream CSV | our tests | upstream + ours | equivalent |
|---|---|---|---|---|
| M1_noheader_drops_first_row | survived | killed | killed | False |
| M2_skip_lines_ignored_without_headers | survived | killed | killed | False |
| M3_pad_from_skip_lines_EQUIVALENT | survived | survived | survived | True |
| M4_pad_with_none | killed | killed | killed | False |
| M5_drop_all_empty_field_rows | survived | killed | killed | False |
| M6_export_drops_header | killed | killed | killed | False |
| M7_export_drops_last_row | killed | killed | killed | False |
| M8_no_padding_after_skip | survived | killed | killed | False |

Adjusted score (non-equivalent): upstream **3/7 (42.9%)**, upstream + ours **7/7 (100.0%)**.

M3 is excluded only when its patch SHA-256 matches the reviewed equivalent patch. See docs/findings.md F4 for the equivalence argument; this does not generalize to arbitrary mutations.

Raw logs and JUnit files are in baseline/ and the per-mutant directories. results.json records commands, patch/test hashes, package versions and individual outcomes.
