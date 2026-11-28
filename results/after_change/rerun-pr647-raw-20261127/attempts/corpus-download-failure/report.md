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
| csv_spectrum | 0 | 0 | 0 | 1 |
| downstream | 5 | 0 | 0 | 0 |
| pollock | 0 | 0 | 0 | 25 |

| check | status | note | base | head |
|---|---|---|---|---|
| `downstream/D3-import-trailing-comma-row` | **pass** | fixed by change | InvalidDimensions:  |  |
| `pollock/file_double_trailing_newline` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/file_escape_char_0x5C` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/file_field_delimiter_0x2C_0x20` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/file_field_delimiter_0x3B` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/file_field_delimiter_0x9` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/file_header_multirow_2` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/file_header_only` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/file_multitable_same` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/file_no_header` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/file_no_payload` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/file_no_trailing_newline` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/file_one_data_row` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/file_preamble` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/file_quotation_char_0x27` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/file_record_delimiter_0xA` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/file_record_delimiter_0xD` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/row_extra_quote1_col3` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/row_field_delimiter_5_0x20` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/row_less_sep_row0_col1` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/row_less_sep_row5_col8` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/row_more_sep_row0_col1` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/row_more_sep_row5_col1` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/row_more_sep_row5_col8` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `pollock/source` | **not_run** |  | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\User\\Documents\\Codex |
| `csv_spectrum/*` | **not_run** | corpus unreachable |  | $ git checkout -q d30e80f8b99d2eecb3778f1d7b9ed1cb425502ec -- .gitattributes
error: unable |
| `pollock/*` | **not_run** | corpus unreachable |  | f6fcf55f8743ee754edf)
error: unable to read sha1 file of polluted_files/parameters/row_mor |

## Verdict

**BLOCKED** — blocking items: 5

Missing or invalid evidence:
- e2e: required suites missing: spectrum
- e2e: required check unavailable: pollock/file_double_trailing_newline
- e2e: required check unavailable: pollock/file_escape_char_0x5C
- e2e: required check unavailable: pollock/file_field_delimiter_0x2C_0x20
- e2e: required check unavailable: pollock/file_field_delimiter_0x3B
- e2e: required check unavailable: pollock/file_field_delimiter_0x9
- e2e: required check unavailable: pollock/file_header_multirow_2
- e2e: required check unavailable: pollock/file_header_only
- e2e: required check unavailable: pollock/file_multitable_same
- e2e: required check unavailable: pollock/file_no_header
- e2e: required check unavailable: pollock/file_no_payload
- e2e: required check unavailable: pollock/file_no_trailing_newline
- e2e: required check unavailable: pollock/file_one_data_row
- e2e: required check unavailable: pollock/file_preamble
- e2e: required check unavailable: pollock/file_quotation_char_0x27
- e2e: required check unavailable: pollock/file_record_delimiter_0xA
- e2e: required check unavailable: pollock/file_record_delimiter_0xD
- e2e: required check unavailable: pollock/row_extra_quote1_col3
- e2e: required check unavailable: pollock/row_field_delimiter_5_0x20
- e2e: required check unavailable: pollock/row_less_sep_row0_col1
- e2e: required check unavailable: pollock/row_less_sep_row5_col8
- e2e: required check unavailable: pollock/row_more_sep_row0_col1
- e2e: required check unavailable: pollock/row_more_sep_row5_col1
- e2e: required check unavailable: pollock/row_more_sep_row5_col8
- e2e: required check unavailable: pollock/source
- e2e: required check unavailable: csv_spectrum/*
- e2e: required check unavailable: pollock/*
