# Evidence — `pr639-streams`

base `b6a75dcbe01cc42b3fd45ae5005901e2639fa7a7` @ `b6a75dc` → head `44d05ebf8add6cc781bd2ce1adeff0c04d937f38` @ `44d05eb`  
Linux-6.8.0-79-generic-x86_64-with-glibc2.35, Python 3.13.18

Changed files: AUTHORS, src/tablib/formats/_csv.py, tests/test_tablib.py  
Changed functions: CSVFormat.detect, CSVFormat.import_set

## Checks (base vs head)

| kind | pass | fail | preexisting | not_run |
|---|---|---|---|---|
| build | 1 | 0 | 0 | 0 |
| upstream | 191 | 0 | 0 | 1 |
| ours | 154 | 4 | 0 | 14 |

| check | base | head | status | note |
|---|---|---|---|---|
| `upstream::tests.test_tablib.CSVTests::test_csv_detect_non_comma_delimiter` | None | True | **pass** | new check |
| `upstream::tests.test_tablib.CSVTests::test_csv_import_set_auto_detect_delimiter` | None | True | **pass** | new check |
| `upstream::tests.test_tablib.TSVTests::test_tsv_import_one_column_with_non_tab_punctuation` | None | True | **pass** | new check |
| `ours::test_csv_streams::test_csv_import_from_nonseekable_stream[no-seek-method]` | True | False | **fail** |  |
| `ours::test_csv_streams::test_csv_import_from_nonseekable_stream[seek-raises]` | True | False | **fail** |  |
| `ours::test_csv_streams::test_csv_import_preserves_text_past_sniffer_sample` | True | False | **fail** |  |
| `ours::test_csv_streams::test_csv_import_starts_at_current_position` | True | False | **fail** |  |

## Mutation (mutmut, `_csv.py`, upstream CSV tests + ours)

- base: killed 47/57, survived 10
- head: killed 71/92, survived 21 (deselected already-failing: tests/fp/test_csv_streams.py::test_csv_import_from_nonseekable_stream[no-seek-method], tests/fp/test_csv_streams.py::test_csv_import_from_nonseekable_stream[seek-raises], tests/fp/test_csv_streams.py::test_csv_import_preserves_text_past_sniffer_sample, tests/fp/test_csv_streams.py::test_csv_import_starts_at_current_position)

## Diff coverage (diff-cover, head)

- 100% of changed src lines covered; uncovered: {}

## Machine findings (20)

- **M-COR-1** [correctness/high] check regressed on head: ours::test_csv_streams::test_csv_import_from_nonseekable_stream[no-seek-method]
- **M-COR-2** [correctness/high] check regressed on head: ours::test_csv_streams::test_csv_import_from_nonseekable_stream[seek-raises]
- **M-COR-3** [correctness/high] check regressed on head: ours::test_csv_streams::test_csv_import_preserves_text_past_sniffer_sample
- **M-COR-4** [correctness/high] check regressed on head: ours::test_csv_streams::test_csv_import_starts_at_current_position
- **M-CMP-5** [completeness/medium] surviving mutant in changed function CSVFormat.import_set
- **M-CMP-6** [completeness/medium] surviving mutant in changed function CSVFormat.import_set
- **M-CMP-7** [completeness/medium] surviving mutant in changed function CSVFormat.import_set
- **M-CMP-8** [completeness/medium] surviving mutant in changed function CSVFormat.import_set
- **M-CMP-9** [completeness/medium] surviving mutant in changed function CSVFormat.import_set
- **M-CMP-10** [completeness/medium] surviving mutant in changed function CSVFormat.import_set
- **M-CMP-11** [completeness/medium] surviving mutant in changed function CSVFormat.import_set
- **M-CMP-12** [completeness/medium] surviving mutant in changed function CSVFormat.detect
- **M-CMP-13** [completeness/medium] surviving mutant in changed function CSVFormat.detect
- **M-CMP-14** [completeness/medium] surviving mutant in changed function CSVFormat.detect
- **M-CMP-15** [completeness/medium] surviving mutant in changed function CSVFormat.detect
- **M-CMP-16** [completeness/medium] surviving mutant in changed function CSVFormat.detect
- **M-CMP-17** [completeness/medium] surviving mutant in changed function CSVFormat.detect
- **M-CMP-18** [completeness/medium] surviving mutant in changed function CSVFormat.detect
- **M-CMP-19** [completeness/medium] surviving mutant in changed function CSVFormat.detect
- **M-CMP-20** [completeness/medium] surviving mutant in changed function CSVFormat.detect
