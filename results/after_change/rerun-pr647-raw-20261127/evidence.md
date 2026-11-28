# Evidence — `rerun-pr647-raw-20261127`

base `b6a75dcbe01cc42b3fd45ae5005901e2639fa7a7` @ `b6a75dc` → head `83da0b5362ec66e4fa3217efc13f02325157e3c3` @ `83da0b5`  
Windows-10-10.0.26200-SP0, Python 3.11.3

Changed files: src/tablib/formats/_csv.py, tests/test_tablib.py  
Changed functions: CSVFormat.import_set

## Checks (base vs head)

| kind | pass | fail | preexisting | not_run |
|---|---|---|---|---|
| build | 1 | 0 | 0 | 0 |
| upstream | 190 | 0 | 0 | 1 |
| ours | 161 | 4 | 0 | 3 |

| check | base | head | status | note |
|---|---|---|---|---|
| `upstream::tests.test_tablib.CSVTests::test_csv_import_set_ragged_wider_no_headers` | None | True | **pass** | new check |
| `upstream::tests.test_tablib.CSVTests::test_csv_import_set_ragged_wider_than_header` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o1_import_matches_spec[C32-blank-header-line-with-data]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o1_widest_row_matches_spec[C26-row-wider-than-header]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o1_widest_row_matches_spec[C27-no-header-first-row-shorter]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o1_widest_row_matches_spec[C28-skip-then-wider-row]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o1_widest_row_matches_spec[C29-skip-no-header-wider-later]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C32-blank-header-line-with-data]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o2_widest_row_roundtrip[C26-row-wider-than-header]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o2_widest_row_roundtrip[C27-no-header-first-row-shorter]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o2_widest_row_roundtrip[C28-skip-then-wider-row]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o2_widest_row_roundtrip[C29-skip-no-header-wider-later]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C32-blank-header-line-with-data]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o3_widest_row_agrees_with_reference[C26-row-wider-than-header]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o3_widest_row_agrees_with_reference[C27-no-header-first-row-shorter]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o3_widest_row_agrees_with_reference[C28-skip-then-wider-row]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o3_widest_row_agrees_with_reference[C29-skip-no-header-wider-later]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C32-blank-header-line-with-data]` | True | False | **fail** |  |

## Mutation (mutmut, `_csv.py`, upstream CSV tests + ours)

- base: not_run (mutmut needs POSIX fork)
- head: not_run (mutmut needs POSIX fork)

## Diff coverage (diff-cover, head)

- 100% of changed src lines covered; uncovered: {}

## Machine findings (4)

- **M-COR-1** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o1_import_matches_spec[C32-blank-header-line-with-data]
- **M-COR-2** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C32-blank-header-line-with-data]
- **M-COR-3** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C32-blank-header-line-with-data]
- **M-COR-4** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C32-blank-header-line-with-data]
