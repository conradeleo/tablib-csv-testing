# Evidence — `m1`

base `master` @ `b6a75dc` → head `mutants/M1_noheader_drops_first_row.patch` @ `1fda009`  
Linux-6.18.44-fc-v553-x86_64-with-glibc2.39, Python 3.13.18

Changed files: src/tablib/formats/_csv.py  
Changed functions: CSVFormat.import_set

## Checks (base vs head)

| kind | pass | fail | preexisting | not_run |
|---|---|---|---|---|
| build | 1 | 0 | 0 | 0 |
| upstream | 188 | 0 | 0 | 1 |
| ours | 126 | 27 | 0 | 13 |

| check | base | head | status | note |
|---|---|---|---|---|
| `ours::test_csv_matrix::test_o1_import_matches_spec[C02-no-header]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o1_import_matches_spec[C03-no-header-single-row]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o1_import_matches_spec[C06-skip-2-no-header]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o1_import_matches_spec[C09-ragged-no-header]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o1_import_matches_spec[C21-no-header-first-row-looks-like-header]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C02-no-header]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C06-skip-2-no-header]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C09-ragged-no-header]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C21-no-header-first-row-looks-like-header]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C32-blank-header-line-with-data]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C02-no-header]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C03-no-header-single-row]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C06-skip-2-no-header]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C09-ragged-no-header]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C21-no-header-first-row-looks-like-header]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C01-header-basic]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C07-ragged-short-row-padded]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C10-blank-lines-dropped]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C11-row-of-empty-fields-kept]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C12-quoted-comma]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C13-quoted-newline]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C14-escaped-quote]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C17-crlf-line-endings]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C18-spaces-preserved]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C19-unicode]` | True | False | **fail** |  |
| `ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C20-single-column-empty-value]` | True | False | **fail** |  |
| `ours::test_csv_properties::test_roundtrip_any_table` | True | False | **fail** |  |

## Mutation (mutmut, `_csv.py`, upstream CSV tests + ours)

- base: killed 47/57, survived 10
- head: killed 46/56, survived 10 (deselected already-failing: tests/fp/test_csv_matrix.py::test_o1_import_matches_spec[C02-no-header], tests/fp/test_csv_matrix.py::test_o1_import_matches_spec[C03-no-header-single-row], tests/fp/test_csv_matrix.py::test_o1_import_matches_spec[C06-skip-2-no-header], tests/fp/test_csv_matrix.py::test_o1_import_matches_spec[C09-ragged-no-header], tests/fp/test_csv_matrix.py::test_o1_import_matches_spec[C21-no-header-first-row-looks-like-header], tests/fp/test_csv_matrix.py::test_o2_export_then_reimport_is_stable[C02-no-header], tests/fp/test_csv_matrix.py::test_o2_export_then_reimport_is_stable[C06-skip-2-no-header], tests/fp/test_csv_matrix.py::test_o2_export_then_reimport_is_stable[C09-ragged-no-header], tests/fp/test_csv_matrix.py::test_o2_export_then_reimport_is_stable[C21-no-header-first-row-looks-like-header], tests/fp/test_csv_matrix.py::test_o2_export_then_reimport_is_stable[C32-blank-header-line-with-data], tests/fp/test_csv_matrix.py::test_o3_agrees_with_reference_parser[C02-no-header], tests/fp/test_csv_matrix.py::test_o3_agrees_with_reference_parser[C03-no-header-single-row], tests/fp/test_csv_matrix.py::test_o3_agrees_with_reference_parser[C06-skip-2-no-header], tests/fp/test_csv_matrix.py::test_o3_agrees_with_reference_parser[C09-ragged-no-header], tests/fp/test_csv_matrix.py::test_o3_agrees_with_reference_parser[C21-no-header-first-row-looks-like-header], tests/fp/test_csv_matrix.py::test_o4_headers_false_keeps_header_as_first_row[C01-header-basic], tests/fp/test_csv_matrix.py::test_o4_headers_false_keeps_header_as_first_row[C07-ragged-short-row-padded], tests/fp/test_csv_matrix.py::test_o4_headers_false_keeps_header_as_first_row[C10-blank-lines-dropped], tests/fp/test_csv_matrix.py::test_o4_headers_false_keeps_header_as_first_row[C11-row-of-empty-fields-kept], tests/fp/test_csv_matrix.py::test_o4_headers_false_keeps_header_as_first_row[C12-quoted-comma], tests/fp/test_csv_matrix.py::test_o4_headers_false_keeps_header_as_first_row[C13-quoted-newline], tests/fp/test_csv_matrix.py::test_o4_headers_false_keeps_header_as_first_row[C14-escaped-quote], tests/fp/test_csv_matrix.py::test_o4_headers_false_keeps_header_as_first_row[C17-crlf-line-endings], tests/fp/test_csv_matrix.py::test_o4_headers_false_keeps_header_as_first_row[C18-spaces-preserved], tests/fp/test_csv_matrix.py::test_o4_headers_false_keeps_header_as_first_row[C19-unicode], tests/fp/test_csv_matrix.py::test_o4_headers_false_keeps_header_as_first_row[C20-single-column-empty-value], tests/fp/test_csv_properties.py::test_roundtrip_any_table)

## Diff coverage (diff-cover, head)

- 100% of changed src lines covered; uncovered: {}

## Machine findings (27)

- **M-COR-1** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o1_import_matches_spec[C02-no-header]
- **M-COR-2** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o1_import_matches_spec[C03-no-header-single-row]
- **M-COR-3** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o1_import_matches_spec[C06-skip-2-no-header]
- **M-COR-4** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o1_import_matches_spec[C09-ragged-no-header]
- **M-COR-5** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o1_import_matches_spec[C21-no-header-first-row-looks-like-header]
- **M-COR-6** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C02-no-header]
- **M-COR-7** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C06-skip-2-no-header]
- **M-COR-8** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C09-ragged-no-header]
- **M-COR-9** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C21-no-header-first-row-looks-like-header]
- **M-COR-10** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o2_export_then_reimport_is_stable[C32-blank-header-line-with-data]
- **M-COR-11** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C02-no-header]
- **M-COR-12** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C03-no-header-single-row]
- **M-COR-13** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C06-skip-2-no-header]
- **M-COR-14** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C09-ragged-no-header]
- **M-COR-15** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o3_agrees_with_reference_parser[C21-no-header-first-row-looks-like-header]
- **M-COR-16** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C01-header-basic]
- **M-COR-17** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C07-ragged-short-row-padded]
- **M-COR-18** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C10-blank-lines-dropped]
- **M-COR-19** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C11-row-of-empty-fields-kept]
- **M-COR-20** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C12-quoted-comma]
- **M-COR-21** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C13-quoted-newline]
- **M-COR-22** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C14-escaped-quote]
- **M-COR-23** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C17-crlf-line-endings]
- **M-COR-24** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C18-spaces-preserved]
- **M-COR-25** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C19-unicode]
- **M-COR-26** [correctness/high] check regressed on head: ours::test_csv_matrix::test_o4_headers_false_keeps_header_as_first_row[C20-single-column-empty-value]
- **M-COR-27** [correctness/high] check regressed on head: ours::test_csv_properties::test_roundtrip_any_table
