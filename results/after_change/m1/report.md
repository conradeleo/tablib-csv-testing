# After-change report — `m1`

- base: `master` @ `b6a75dcbe0`
- head: `mutants/M1_noheader_drops_first_row.patch` @ `1fda00902c`
- changed: src/tablib/formats/_csv.py

## 1 · Review

Evidence: [`evidence.md`](evidence.md). Findings after the verifier and repro run:

| id | from | category | sev | status | claim |
|---|---|---|---|---|---|
| M-COR-1 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o1_import_matches_spec[C02-no-header] |
| M-COR-2 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o1_import_matches_spec[C03-no-header-single-row] |
| M-COR-3 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o1_import_matches_spec[C06-skip-2-no-header] |
| M-COR-4 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o1_import_matches_spec[C09-ragged-no-header] |
| M-COR-5 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o1_import_matches_spec[C21-no-header-first-row-looks-like-header] |
| M-COR-6 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C02-no-header] |
| M-COR-7 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C06-skip-2-no-header] |
| M-COR-8 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C09-ragged-no-header] |
| M-COR-9 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C21-no-header-first-row-looks-like-header] |
| M-COR-10 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C32-blank-header-line-with-data] |
| M-COR-11 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C02-no-header] |
| M-COR-12 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C03-no-header-single-row] |
| M-COR-13 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C06-skip-2-no-header] |
| M-COR-14 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C09-ragged-no-header] |
| M-COR-15 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C21-no-header-first-row-looks-like-header] |
| M-COR-16 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C01-header-basic] |
| M-COR-17 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C07-ragged-short-row-padded] |
| M-COR-18 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C10-blank-lines-dropped] |
| M-COR-19 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C11-row-of-empty-fields-kept] |
| M-COR-20 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C12-quoted-comma] |
| M-COR-21 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C13-quoted-newline] |
| M-COR-22 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C14-escaped-quote] |
| M-COR-23 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C17-crlf-line-endings] |
| M-COR-24 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C18-spaces-preserved] |
| M-COR-25 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C19-unicode] |
| M-COR-26 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C20-single-column-empty-value] |
| M-COR-27 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_properties::test_roundtrip_any_table |

Surviving (confirmed): **27** — fixed 0, deferred 0, open 27

## 2 · Fix

- build + tests once on head `1fda00902c`: **fail** (failed: test_csv_matrix::test_o1_import_matches_spec[C02-no-header], test_csv_matrix::test_o1_import_matches_spec[C03-no-header-single-row], test_csv_matrix::test_o1_import_matches_spec[C06-skip-2-no-header], test_csv_matrix::test_o1_import_matches_spec[C09-ragged-no-header], test_csv_matrix::test_o1_import_matches_spec[C21-no-header-first-row-looks-like-header], test_csv_matrix::test_o2_export_then_reimport_is_stable[C02-no-header], test_csv_matrix::test_o2_export_then_reimport_is_stable[C06-skip-2-no-header], test_csv_matrix::test_o2_export_then_reimport_is_stable[C09-ragged-no-header], test_csv_matrix::test_o2_export_then_reimport_is_stable[C21-no-header-first-row-looks-like-header], test_csv_matrix::test_o2_export_then_reimport_is_stable[C32-blank-header-line-with-data], test_csv_matrix::test_o3_agrees_with_reference_parser[C02-no-header], test_csv_matrix::test_o3_agrees_with_reference_parser[C03-no-header-single-row], test_csv_matrix::test_o3_agrees_with_reference_parser[C06-skip-2-no-header], test_csv_matrix::test_o3_agrees_with_reference_parser[C09-ragged-no-header], test_csv_matrix::test_o3_agrees_with_reference_parser[C21-no-header-first-row-looks-like-header], test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C01-header-basic], test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C07-ragged-short-row-padded], test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C10-blank-lines-dropped], test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C11-row-of-empty-fields-kept], test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C12-quoted-comma], test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C13-quoted-newline], test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C14-escaped-quote], test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C17-crlf-line-endings], test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C18-spaces-preserved], test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C19-unicode], test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C20-single-column-empty-value], test_csv_properties::test_roundtrip_any_table)

## 3 · E2E (real-world files + real application)

### `e2e` — minimal on Linux-6.18.44-fc-v553-x86_64-with-glibc2.39, Python 3.13.18

| suite | pass | fail | preexisting | not_run |
|---|---|---|---|---|
| downstream | 4 | 0 | 1 | 0 |
| pollock | 12 | 1 | 11 | 0 |
| spectrum | 11 | 0 | 0 | 1 |

| check | status | note | base | head |
|---|---|---|---|---|
| `downstream/D3-import-trailing-comma-row` | **preexisting** |  | InvalidDimensions:  | InvalidDimensions:  |
| `pollock/file_escape_char_0x5C` | **preexisting** |  | cell agreement 99.9%; rows 83/83; width 9 | cell agreement 99.9%; rows 83/83; width 9 |
| `pollock/file_field_delimiter_0x2C_0x20` | **preexisting** |  | TypeError: "delimiter" must be a 1-character string | TypeError: "delimiter" must be a 1-character string |
| `pollock/file_header_multirow_2` | **preexisting** |  | cell agreement 13.5%; rows 84/83; width 9 | cell agreement 13.5%; rows 84/83; width 9 |
| `pollock/file_multitable_same` | **preexisting** |  | cell agreement 50.3%; rows 166/83; width 9 | cell agreement 50.3%; rows 166/83; width 9 |
| `pollock/file_no_header` | **fail** |  | cell agreement 100.0%; rows 83/83; width 9 | cell agreement 13.8%; rows 82/83; width 9 |
| `pollock/file_quotation_char_0x27` | **preexisting** |  | InvalidDimensions:  | InvalidDimensions:  |
| `pollock/row_extra_quote1_col3` | **preexisting** |  | cell agreement 99.3%; rows 83/83; width 9 | cell agreement 99.3%; rows 83/83; width 9 |
| `pollock/row_field_delimiter_5_0x20` | **preexisting** |  | cell agreement 98.9%; rows 83/83; width 9 | cell agreement 98.9%; rows 83/83; width 9 |
| `pollock/row_less_sep_row0_col1` | **preexisting** |  | InvalidDimensions:  | InvalidDimensions:  |
| `pollock/row_more_sep_row0_col1` | **preexisting** |  | cell agreement 89.0%; rows 83/83; width 10 | cell agreement 89.0%; rows 83/83; width 10 |
| `pollock/row_more_sep_row5_col1` | **preexisting** |  | InvalidDimensions:  | InvalidDimensions:  |
| `pollock/row_more_sep_row5_col8` | **preexisting** |  | InvalidDimensions:  | InvalidDimensions:  |
| `spectrum/location_coordinates` | **not_run** |  | corpus defect: expected JSON is a single object and its phone number (1234567890) differs  | corpus defect: expected JSON is a single object and its phone number (1234567890) differs  |

## Verdict

**BLOCKED** — blocking items: 29
