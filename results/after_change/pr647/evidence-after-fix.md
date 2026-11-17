# Evidence — `pr647`

base `master` @ `b6a75dc` → head `pull/647/merge` @ `0a61b79` (after fix commits)  
Linux-6.18.44-fc-v553-x86_64-with-glibc2.39, Python 3.13.18

Changed files: src/tablib/formats/_csv.py, tests/test_tablib.py  
Changed functions: CSVFormat.import_set

## Checks (base vs head)

| kind | pass | fail | preexisting | not_run |
|---|---|---|---|---|
| build | 1 | 0 | 0 | 0 |
| upstream | 190 | 0 | 0 | 1 |
| ours | 164 | 0 | 0 | 2 |

| check | base | head | status | note |
|---|---|---|---|---|
| `upstream::tests.test_tablib.CSVTests::test_csv_import_set_ragged_wider_no_headers` | None | True | **pass** | new check |
| `upstream::tests.test_tablib.CSVTests::test_csv_import_set_ragged_wider_than_header` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o1_widest_row_matches_spec[C26-row-wider-than-header]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o1_widest_row_matches_spec[C27-no-header-first-row-shorter]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o1_widest_row_matches_spec[C28-skip-then-wider-row]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o1_widest_row_matches_spec[C29-skip-no-header-wider-later]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o2_widest_row_roundtrip[C26-row-wider-than-header]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o2_widest_row_roundtrip[C27-no-header-first-row-shorter]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o2_widest_row_roundtrip[C28-skip-then-wider-row]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o2_widest_row_roundtrip[C29-skip-no-header-wider-later]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o3_widest_row_agrees_with_reference[C26-row-wider-than-header]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o3_widest_row_agrees_with_reference[C27-no-header-first-row-shorter]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o3_widest_row_agrees_with_reference[C28-skip-then-wider-row]` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_o3_widest_row_agrees_with_reference[C29-skip-no-header-wider-later]` | None | True | **pass** | new check |

## Mutation (mutmut, `_csv.py`, upstream CSV tests + ours)

- base: killed 47/57, survived 10
- head: killed 58/67, survived 9 (2 documented equivalent)

## Diff coverage (diff-cover, head)

- 100% of changed src lines covered; uncovered: {}

## Machine findings (0)

- none
