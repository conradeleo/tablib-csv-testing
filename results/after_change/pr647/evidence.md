# Evidence — `pr647`

base `master` @ `b6a75dc` → head `pull/647/merge` @ `83da0b5`  
Linux-6.18.44-fc-v553-x86_64-with-glibc2.39, Python 3.13.18

Changed files: src/tablib/formats/_csv.py, tests/test_tablib.py  
Changed functions: CSVFormat.import_set

## Checks (base vs head)

| kind | pass | fail | preexisting | not_run |
|---|---|---|---|---|
| build | 1 | 0 | 0 | 0 |
| upstream | 190 | 0 | 0 | 1 |
| ours | 135 | 1 | 0 | 0 |

| check | base | head | status | note |
|---|---|---|---|---|
| `upstream::tests.test_tablib.CSVTests::test_csv_import_set_ragged_wider_no_headers` | None | True | **pass** | new check |
| `upstream::tests.test_tablib.CSVTests::test_csv_import_set_ragged_wider_than_header` | None | True | **pass** | new check |
| `ours::test_csv_matrix::test_longer_row_than_header_is_rejected_today` | True | False | **fail** |  |

## Mutation (mutmut, `_csv.py`, upstream CSV tests + ours)

- base: killed 47/57, survived 10
- head: killed 65/74, survived 9 (deselected already-failing: tests/fp/test_csv_matrix.py::test_longer_row_than_header_is_rejected_today)

## Diff coverage (diff-cover, head)

- 100% of changed src lines covered; uncovered: {}

## Machine findings (3)

- **M-COR-1** [correctness/high] check regressed on head: ours::test_csv_matrix::test_longer_row_than_header_is_rejected_today
- **M-CMP-2** [completeness/medium] surviving mutant in changed function CSVFormat.import_set
- **M-CMP-3** [completeness/medium] surviving mutant in changed function CSVFormat.import_set
