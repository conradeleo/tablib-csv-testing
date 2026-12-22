# After-change report — `pr639-streams`

- base: `b6a75dcbe01cc42b3fd45ae5005901e2639fa7a7` @ `b6a75dcbe0`
- head: `44d05ebf8add6cc781bd2ce1adeff0c04d937f38` @ `44d05ebf8a`
- changed: AUTHORS, src/tablib/formats/_csv.py, tests/test_tablib.py

## 1 · Review

Evidence: [`evidence.md`](evidence.md). Findings after the verifier and repro run:

| id | from | category | sev | status | claim |
|---|---|---|---|---|---|
| M-COR-1 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_streams::test_csv_import_from_nonseekable_stream[no-seek-method] |
| M-COR-2 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_streams::test_csv_import_from_nonseekable_stream[seek-raises] |
| M-COR-3 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_streams::test_csv_import_preserves_text_past_sniffer_sample |
| M-COR-4 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_streams::test_csv_import_starts_at_current_position |
| M-CMP-5 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.import_set |
| M-CMP-6 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.import_set |
| M-CMP-7 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.import_set |
| M-CMP-8 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.import_set |
| M-CMP-9 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.import_set |
| M-CMP-10 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.import_set |
| M-CMP-11 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.import_set |
| M-CMP-12 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.detect |
| M-CMP-13 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.detect |
| M-CMP-14 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.detect |
| M-CMP-15 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.detect |
| M-CMP-16 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.detect |
| M-CMP-17 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.detect |
| M-CMP-18 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.detect |
| M-CMP-19 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.detect |
| M-CMP-20 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.detect |

Surviving (confirmed): **4** — fixed 4, deferred 0, open 0

## 2 · Fix

- build + tests once on head `e860e4f699`: **pass**
- **M-COR-1** (fixed): Restore the starting cursor or replay the complete input.
- **M-COR-2** (fixed): Restore the starting cursor or replay the complete input.
- **M-COR-3** (fixed): Restore the starting cursor or replay the complete input.
- **M-COR-4** (fixed): Restore the starting cursor or replay the complete input.

## 3 · E2E (real-world files + real application)

### `e2e` — minimal on Linux-6.8.0-79-generic-x86_64-with-glibc2.35, Python 3.13.18

| suite | pass | fail | preexisting | not_run |
|---|---|---|---|---|
| downstream | 4 | 0 | 1 | 0 |
| pollock | 13 | 0 | 11 | 0 |
| spectrum | 11 | 0 | 0 | 1 |

| check | status | note | base | head |
|---|---|---|---|---|
| `downstream/D3-import-trailing-comma-row` | **preexisting** |  | InvalidDimensions:  | InvalidDimensions:  |
| `pollock/file_escape_char_0x5C` | **preexisting** |  | cell agreement 99.9%; rows 83/83; width 9 | cell agreement 99.9%; rows 83/83; width 9 |
| `pollock/file_field_delimiter_0x2C_0x20` | **preexisting** |  | TypeError: "delimiter" must be a 1-character string | TypeError: "delimiter" must be a 1-character string |
| `pollock/file_header_multirow_2` | **preexisting** |  | cell agreement 13.5%; rows 84/83; width 9 | cell agreement 13.5%; rows 84/83; width 9 |
| `pollock/file_multitable_same` | **preexisting** |  | cell agreement 50.3%; rows 166/83; width 9 | cell agreement 50.3%; rows 166/83; width 9 |
| `pollock/file_quotation_char_0x27` | **preexisting** |  | InvalidDimensions:  | InvalidDimensions:  |
| `pollock/row_extra_quote1_col3` | **preexisting** |  | cell agreement 99.3%; rows 83/83; width 9 | cell agreement 99.3%; rows 83/83; width 9 |
| `pollock/row_field_delimiter_5_0x20` | **preexisting** |  | cell agreement 98.9%; rows 83/83; width 9 | cell agreement 98.9%; rows 83/83; width 9 |
| `pollock/row_less_sep_row0_col1` | **preexisting** |  | InvalidDimensions:  | InvalidDimensions:  |
| `pollock/row_more_sep_row0_col1` | **preexisting** |  | cell agreement 89.0%; rows 83/83; width 10 | cell agreement 89.0%; rows 83/83; width 10 |
| `pollock/row_more_sep_row5_col1` | **preexisting** |  | InvalidDimensions:  | InvalidDimensions:  |
| `pollock/row_more_sep_row5_col8` | **preexisting** |  | InvalidDimensions:  | InvalidDimensions:  |
| `spectrum/location_coordinates` | **not_run** |  | corpus defect: expected JSON is a single object and its phone number (1234567890) differs  | corpus defect: expected JSON is a single object and its phone number (1234567890) differs  |

## Verdict

**READY** — blocking items: 0
