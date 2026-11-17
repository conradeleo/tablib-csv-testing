# After-change report — `pr647`

- base: `master` @ `b6a75dcbe0`
- head: `pull/647/merge` @ `83da0b5362`
- changed: src/tablib/formats/_csv.py, tests/test_tablib.py

## 1 · Review

Evidence: [`evidence.md`](evidence.md). Findings after the verifier and repro run:

| id | from | category | sev | status | claim |
|---|---|---|---|---|---|
| M-COR-1 | machine | correctness | high | **confirmed** | check regressed on head: ours::test_csv_matrix::test_longer_row_than_header_is_rejected_today |
| M-CMP-2 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.import_set |
| M-CMP-3 | machine | completeness | medium | **advisory** | surviving mutant in changed function CSVFormat.import_set |
| COR-1 | correctness | correctness | medium | **confirmed** | For CSV input "\na,b\n1,2\n" (a blank line in the header position, headers=True), head creates the fake header ['', ''] where base gave headers=None; this chang — _Trace holds: blank header row -> header_row = [], width 2 from data, headers ['', ''] kept by the setter; base turns [] _ |
| COR-2 | correctness | correctness | medium | **confirmed** | For CSV input "H\nA,B,C\n" (a data row two or more cells wider than the header), head pads the headers to ['H', '', ''] with duplicate '' names, so dset.dict /  — _Trace holds: 'H\nA,B,C' -> headers ['H','',''], dict(zip()) loses B. Whether duplicate '' headers are a defect is a judg_ |
| COR-3 | correctness | correctness | low | **refuted** | Our characterization test test_longer_row_than_header_is_rejected_today expects InvalidDimensions for "a,b\n1,2,3\n", but head now returns headers ['a','b','']  — _Duplicate of CMP-1, which covers the same failing check with an executable repro plus the oracle and findings.md updates_ |
| CMP-1 | completeness | completeness | high | **confirmed** | The PR deliberately changes how a row longer than the header is handled (base raised InvalidDimensions, head pads it), so our characterization test test_longer_ — _Repro holds on head (width 3, headers ['a','b',''], O2 round-trip, headers=False shorter-first-row padded); raises Inval_ |
| CMP-2 | completeness | completeness | medium | **confirmed** | No test checks that rows skipped by skip_lines are left out of the new widest-row computation, or that wider-row normalization works together with skip_lines, w — _Both parts traced on head; skipped rows are excluded from the width. Real coverage gap in the skip x wider-row pairwise _ |
| CMP-3 | completeness | completeness | medium | **confirmed** | Mutant import_set__mutmut_27 (`max(..., default=0)` changed to `default=1`) survives. It is not equivalent: for input whose header row is blank and that has no  — _Mutant default=1 is not equivalent: blank header row with no data gives headers [''] / width 1 instead of None / 0. Repr_ |
| CMP-4 | completeness | completeness | medium | **refuted** | When the header row is blank but data rows follow (for example '\n1,2\n' with headers=True, or 'title\n\n1,Ann\n' with skip_lines=1), the PR silently changes ds — _Duplicate of COR-1 and its repro is wrong: it asserts head's ['', ''] output, i.e. pins the regression COR-1 shows, and _ |
| REF-1 | refactor | refactor | low | **advisory** | The padding loop has a guard it doesn't need and copies every short row. csv.reader already returns a new list for each row, and dset.append makes its own copy. — _Accurate: the guard only prevents a no-op and row + [...] allocates per short row; extend in place is safe. Low severity_ |
| REF-2 | refactor | refactor | low | **advisory** | The import changed from one streaming pass to two passes. Every parsed row is now held in an extra `data_rows` list before any of them goes into the Dataset. On — _Accurate: buffering is unavoidable, but the separate max() scan can be folded into the first loop. Minor._ |
| REF-3 | refactor | refactor | medium | **refuted** | Public behaviour changes and nothing documents it. A CSV whose data row is wider than the header used to raise tablib.InvalidDimensions from Dataset.append/_val — _Behaviour change is intended and stated in the PR (comment + new upstream tests). HISTORY.md stopped at 3.9.0 ('See GitH_ |

Surviving (confirmed): **6** — fixed 5, deferred 1, open 0

## 2 · Fix

- build + tests once on head `0a61b798fb`: **pass**
- **COR-1** (fixed): tablib (head): pad the header only when the header row is non-empty, so a blank header line keeps headers=None as on master. Regression case C32 added.
- **CMP-3** (fixed): tests: C30/C31 (blank header line with no data) kill mutant default=1.
- **CMP-1** (fixed): tests: characterization test now runs only where wider rows are rejected; C26/C27 specify the #647 behaviour; O3 reference_import uses the widest row and treats a blank header line as no headers.
- **M-COR-1** (fixed): same root cause as CMP-1: the test encoded pre-#647 behaviour.
- **CMP-2** (fixed): tests: C28/C29 cover skip_lines x wider rows, with and without headers.
- **REF-1** (fixed): tablib (head): pad in place with row.extend(); dropped the no-op length guard.
- **REF-2** (fixed): tablib (head): width computed in the reading loop; the separate max() pass is gone.
- **COR-2** (deferred): Design decision for the #647 maintainers (unique names for padded headers vs. documenting that .dict needs unique headers). Pinned by strict xfail test_padded_headers_keep_every_value_in_dict; to be raised as a review question on #647.
- mutation on head `_csv.py`: killed 65/74 before fix → 58/67 after (see `evidence-after-fix.md`)

## 3 · E2E (real-world files + real application)

### `e2e-Linux-full` — full on Linux-6.18.44-fc-v553-x86_64-with-glibc2.39, Python 3.13.18

| suite | pass | fail | preexisting | not_run |
|---|---|---|---|---|
| downstream | 5 | 0 | 0 | 0 |
| pollock | 17 | 0 | 54 | 0 |
| spectrum | 11 | 0 | 0 | 1 |

| check | status | note | base | head |
|---|---|---|---|---|
| `downstream/D3-import-trailing-comma-row` | **pass** | fixed by change | InvalidDimensions:  |  |
| `pollock/file_escape_char_0x00` | **preexisting** |  | InvalidDimensions:  | cell agreement 80.4%; rows 83/83; width 11 |
| `pollock/file_escape_char_0x5C` | **preexisting** |  | cell agreement 99.9%; rows 83/83; width 9 | cell agreement 99.9%; rows 83/83; width 9 |
| `pollock/file_field_delimiter_0x20` | **preexisting** |  | InvalidDimensions:  | cell agreement 47.6%; rows 83/83; width 14 |
| `pollock/file_field_delimiter_0x2C_0x20` | **preexisting** |  | TypeError: "delimiter" must be a 1-character string | TypeError: "delimiter" must be a 1-character string |
| `pollock/file_header_multirow_2` | **preexisting** |  | cell agreement 13.5%; rows 84/83; width 9 | cell agreement 13.5%; rows 84/83; width 9 |
| `pollock/file_header_multirow_3` | **preexisting** |  | cell agreement 12.1%; rows 85/83; width 9 | cell agreement 12.1%; rows 85/83; width 9 |
| `pollock/file_multitable_less` | **preexisting** |  | cell agreement 50.3%; rows 166/83; width 9 | cell agreement 50.3%; rows 166/83; width 9 |
| `pollock/file_multitable_more` | **preexisting** |  | InvalidDimensions:  | cell agreement 45.3%; rows 166/83; width 10 |
| `pollock/file_multitable_same` | **preexisting** |  | cell agreement 50.3%; rows 166/83; width 9 | cell agreement 50.3%; rows 166/83; width 9 |
| `pollock/file_quotation_char_0x27` | **preexisting** |  | InvalidDimensions:  | cell agreement 66.0%; rows 83/83; width 12 |
| `pollock/row_extra_quote1_col0` | **preexisting** |  | cell agreement 98.9%; rows 83/83; width 9 | cell agreement 98.9%; rows 83/83; width 9 |
| `pollock/row_extra_quote1_col3` | **preexisting** |  | cell agreement 99.3%; rows 83/83; width 9 | cell agreement 99.3%; rows 83/83; width 9 |
| `pollock/row_extra_quote1_col4` | **preexisting** |  | cell agreement 99.5%; rows 83/83; width 9 | cell agreement 99.5%; rows 83/83; width 9 |
| `pollock/row_extra_quote1_col8` | **preexisting** |  | InvalidDimensions:  | cell agreement 11.0%; rows 82/83; width 13 |
| `pollock/row_extra_quote20_col0` | **preexisting** |  | cell agreement 98.9%; rows 83/83; width 9 | cell agreement 98.9%; rows 83/83; width 9 |
| `pollock/row_extra_quote20_col4` | **preexisting** |  | cell agreement 99.7%; rows 83/83; width 9 | cell agreement 99.7%; rows 83/83; width 9 |
| `pollock/row_extra_quote20_col8` | **preexisting** |  | InvalidDimensions:  | cell agreement 24.7%; rows 82/83; width 13 |
| `pollock/row_extra_quote5_col0` | **preexisting** |  | cell agreement 98.9%; rows 83/83; width 9 | cell agreement 98.9%; rows 83/83; width 9 |
| `pollock/row_extra_quote5_col4` | **preexisting** |  | cell agreement 99.7%; rows 83/83; width 9 | cell agreement 99.7%; rows 83/83; width 9 |
| `pollock/row_extra_quote5_col8` | **preexisting** |  | InvalidDimensions:  | cell agreement 15.1%; rows 82/83; width 12 |
| `pollock/row_field_delimiter_0_0x20` | **preexisting** |  | InvalidDimensions:  | cell agreement 98.8%; rows 83/83; width 9 |
| `pollock/row_field_delimiter_20_0x20` | **preexisting** |  | cell agreement 98.9%; rows 83/83; width 9 | cell agreement 98.9%; rows 83/83; width 9 |
| `pollock/row_field_delimiter_5_0x20` | **preexisting** |  | cell agreement 98.9%; rows 83/83; width 9 | cell agreement 98.9%; rows 83/83; width 9 |
| `pollock/row_less_sep_row0_col1` | **preexisting** |  | InvalidDimensions:  | cell agreement 98.8%; rows 83/83; width 9 |
| `pollock/row_less_sep_row0_col4` | **preexisting** |  | InvalidDimensions:  | cell agreement 99.2%; rows 83/83; width 9 |
| `pollock/row_less_sep_row0_col8` | **preexisting** |  | InvalidDimensions:  | cell agreement 99.7%; rows 83/83; width 9 |
| `pollock/row_less_sep_row10_col1` | **preexisting** |  | cell agreement 98.9%; rows 83/83; width 9 | cell agreement 98.9%; rows 83/83; width 9 |
| `pollock/row_less_sep_row10_col4` | **preexisting** |  | cell agreement 99.3%; rows 83/83; width 9 | cell agreement 99.3%; rows 83/83; width 9 |
| `pollock/row_less_sep_row1_col1` | **preexisting** |  | cell agreement 98.9%; rows 83/83; width 9 | cell agreement 98.9%; rows 83/83; width 9 |
| `pollock/row_less_sep_row1_col4` | **preexisting** |  | cell agreement 99.3%; rows 83/83; width 9 | cell agreement 99.3%; rows 83/83; width 9 |
| `pollock/row_less_sep_row20_col1` | **preexisting** |  | cell agreement 98.9%; rows 83/83; width 9 | cell agreement 98.9%; rows 83/83; width 9 |
| `pollock/row_less_sep_row20_col4` | **preexisting** |  | cell agreement 99.3%; rows 83/83; width 9 | cell agreement 99.3%; rows 83/83; width 9 |
| `pollock/row_less_sep_row40_col1` | **preexisting** |  | cell agreement 98.9%; rows 83/83; width 9 | cell agreement 98.9%; rows 83/83; width 9 |
| `pollock/row_less_sep_row40_col4` | **preexisting** |  | cell agreement 99.3%; rows 83/83; width 9 | cell agreement 99.3%; rows 83/83; width 9 |
| `pollock/row_less_sep_row5_col1` | **preexisting** |  | cell agreement 98.9%; rows 83/83; width 9 | cell agreement 98.9%; rows 83/83; width 9 |
| `pollock/row_less_sep_row5_col4` | **preexisting** |  | cell agreement 99.3%; rows 83/83; width 9 | cell agreement 99.3%; rows 83/83; width 9 |
| `pollock/row_more_sep_row0_col1` | **preexisting** |  | cell agreement 89.0%; rows 83/83; width 10 | cell agreement 89.0%; rows 83/83; width 10 |
| `pollock/row_more_sep_row0_col4` | **preexisting** |  | cell agreement 89.4%; rows 83/83; width 10 | cell agreement 89.4%; rows 83/83; width 10 |
| `pollock/row_more_sep_row0_col8` | **preexisting** |  | cell agreement 89.9%; rows 83/83; width 10 | cell agreement 89.9%; rows 83/83; width 10 |
| `pollock/row_more_sep_row10_col1` | **preexisting** |  | InvalidDimensions:  | cell agreement 89.0%; rows 83/83; width 10 |
| `pollock/row_more_sep_row10_col4` | **preexisting** |  | InvalidDimensions:  | cell agreement 89.4%; rows 83/83; width 10 |
| `pollock/row_more_sep_row10_col8` | **preexisting** |  | InvalidDimensions:  | cell agreement 90.0%; rows 83/83; width 10 |
| `pollock/row_more_sep_row1_col1` | **preexisting** |  | InvalidDimensions:  | cell agreement 89.0%; rows 83/83; width 10 |
| `pollock/row_more_sep_row1_col4` | **preexisting** |  | InvalidDimensions:  | cell agreement 89.4%; rows 83/83; width 10 |
| `pollock/row_more_sep_row1_col8` | **preexisting** |  | InvalidDimensions:  | cell agreement 90.0%; rows 83/83; width 10 |
| `pollock/row_more_sep_row20_col1` | **preexisting** |  | InvalidDimensions:  | cell agreement 89.0%; rows 83/83; width 10 |
| `pollock/row_more_sep_row20_col4` | **preexisting** |  | InvalidDimensions:  | cell agreement 89.4%; rows 83/83; width 10 |
| `pollock/row_more_sep_row20_col8` | **preexisting** |  | InvalidDimensions:  | cell agreement 90.0%; rows 83/83; width 10 |
| `pollock/row_more_sep_row40_col1` | **preexisting** |  | InvalidDimensions:  | cell agreement 89.0%; rows 83/83; width 10 |
| `pollock/row_more_sep_row40_col4` | **preexisting** |  | InvalidDimensions:  | cell agreement 89.4%; rows 83/83; width 10 |
| `pollock/row_more_sep_row40_col8` | **preexisting** |  | InvalidDimensions:  | cell agreement 90.0%; rows 83/83; width 10 |
| `pollock/row_more_sep_row5_col1` | **preexisting** |  | InvalidDimensions:  | cell agreement 89.0%; rows 83/83; width 10 |
| `pollock/row_more_sep_row5_col4` | **preexisting** |  | InvalidDimensions:  | cell agreement 89.4%; rows 83/83; width 10 |
| `pollock/row_more_sep_row5_col8` | **preexisting** |  | InvalidDimensions:  | cell agreement 90.0%; rows 83/83; width 10 |
| `spectrum/location_coordinates` | **not_run** |  | corpus defect: expected JSON is a single object and its phone number (1234567890) differs  | corpus defect: expected JSON is a single object and its phone number (1234567890) differs  |

### `e2e` — minimal on Linux-6.18.44-fc-v553-x86_64-with-glibc2.39, Python 3.13.18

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

**READY** — blocking items: 0

Deferred to the change's owners (not blocking, must be answered):
- **COR-2**: For CSV input "H\nA,B,C\n" (a data row two or more cells wider than the header), head pads the headers to ['H', '', ''] with duplicate '' names, so dset.dict / JSON export drops column B: you get {'H': 'A', '': 'C'} instead of three values.
