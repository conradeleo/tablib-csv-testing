# After-change report — `rerun-pr647-raw-20261127`

- base: `b6a75dcbe01cc42b3fd45ae5005901e2639fa7a7` @ `b6a75dcbe0`
- head: `83da0b5362ec66e4fa3217efc13f02325157e3c3` @ `83da0b5362`
- changed: src/tablib/formats/_csv.py, tests/test_tablib.py

## 1 · Review

Evidence: [`evidence.md`](evidence.md). Findings after the verifier and repro run:

| id | from | category | sev | status | claim |
|---|---|---|---|---|---|
| M-COR-1 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o1_import_matches_spec[C32-blank-header-line-with-data] |
| M-COR-2 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C32-blank-header-line-with-data] |
| M-COR-3 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C32-blank-header-line-with-data] |
| M-COR-4 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C32-blank-header-line-with-data] |

Surviving (confirmed): **4** — fixed 0, deferred 0, open 4

## 2 · Fix

- build + tests once on head `83da0b5362`: **fail** (failed: test_csv_matrix::test_o1_import_matches_spec[C32-blank-header-line-with-data], test_csv_matrix::test_o2_export_then_reimport_is_stable[C32-blank-header-line-with-data], test_csv_matrix::test_o3_agrees_with_reference_parser[C32-blank-header-line-with-data], test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C32-blank-header-line-with-data])

## 3 · E2E (real-world files + real application)

### `e2e` — minimal on Windows-10-10.0.26200-SP0, Python 3.11.3

| suite | pass | fail | preexisting | not_run |
|---|---|---|---|---|
| downstream | 5 | 0 | 0 | 0 |
| pollock | 13 | 0 | 11 | 0 |
| spectrum | 11 | 0 | 0 | 1 |

| check | status | note | base | head |
|---|---|---|---|---|
| `downstream/D3-import-trailing-comma-row` | **pass** | fixed by change | InvalidDimensions:  |  |
| `pollock/file_escape_char_0x5C` | **preexisting** |  | cell agreement 99.9%; rows 83/83; width 9 | cell agreement 99.9%; rows 83/83; width 9 |
| `pollock/file_field_delimiter_0x2C_0x20` | **preexisting** |  | TypeError: "delimiter" must be a 1-character string | TypeError: "delimiter" must be a 1-character string |
| `pollock/file_header_multirow_2` | **preexisting** |  | cell agreement 13.5%; rows 84/83; width 9 | cell agreement 13.5%; rows 84/83; width 9 |
| `pollock/file_multitable_same` | **preexisting** |  | cell agreement 50.3%; rows 166/83; width 9 | cell agreement 50.3%; rows 166/83; width 9 |
| `pollock/file_quotation_char_0x27` | **preexisting** |  | InvalidDimensions:  | cell agreement 66.0%; rows 83/83; width 12 |
| `pollock/row_extra_quote1_col3` | **preexisting** |  | cell agreement 99.3%; rows 83/83; width 9 | cell agreement 99.3%; rows 83/83; width 9 |
| `pollock/row_field_delimiter_5_0x20` | **preexisting** |  | cell agreement 98.9%; rows 83/83; width 9 | cell agreement 98.9%; rows 83/83; width 9 |
| `pollock/row_less_sep_row0_col1` | **preexisting** |  | InvalidDimensions:  | cell agreement 98.8%; rows 83/83; width 9 |
| `pollock/row_more_sep_row0_col1` | **preexisting** |  | cell agreement 89.0%; rows 83/83; width 10 | cell agreement 89.0%; rows 83/83; width 10 |
| `pollock/row_more_sep_row5_col1` | **preexisting** |  | InvalidDimensions:  | cell agreement 89.0%; rows 83/83; width 10 |
| `pollock/row_more_sep_row5_col8` | **preexisting** |  | InvalidDimensions:  | cell agreement 90.0%; rows 83/83; width 10 |
| `spectrum/location_coordinates` | **not_run** |  | corpus defect: expected JSON is a single object and its phone number (1234567890) differs  | corpus defect: expected JSON is a single object and its phone number (1234567890) differs  |

## Verdict

**BLOCKED** — blocking items: 5
