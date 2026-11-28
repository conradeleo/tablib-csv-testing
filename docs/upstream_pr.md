# Upstream PR draft

Status: prepared locally; not submitted. The target baseline for this proposal is Tablib `b6a75dc`. Recheck overlap and run the tests against the actual target branch immediately before submission.

## Suggested title

Add CSV import regression tests for headerless data and empty rows

## PR body

CSV imports can silently lose records even when the import succeeds. These tests assert the exact headers and rows for headerless input, skipped preamble records, rows containing only empty fields, and short rows immediately after a skipped preamble.

For example, importing `1,Ann\n2,Bob\n` with `headers=False` must preserve both records, and `a,b\n,\n1,2\n` must preserve the empty-field record. The tests also distinguish that record from a truly blank line.

The change adds deterministic tests only. It uses the existing pytest dependency and does not change CSV import behavior. The proposed cases exercise baseline behavior and do not assert how rows wider than the header should be handled.

### Validation

Validated on Windows / Python 3.11.3 at baseline commit `b6a75dcbe01cc42b3fd45ae5005901e2639fa7a7`:

- Proposed file: **6 passed**.
- Unmodified upstream suite: **188 passed, 1 skipped** (plus 4 passing subtests).
- In separate detached worktrees, the proposed file detects each of four seeded faults: M1 drops the first headerless record (4 failures); M2 ignores skip_lines without headers (1 failure); M5 drops all-empty records (1 failure); M8 misses padding after skip (1 failure). These are controlled faults, not claims of existing upstream defects.

Reproduction from this course repository, using the interpreter with test dependencies:

```console
python scripts/validate_proposal.py --tablib work/tablib --output-dir results/proposal_local
```

The runner adds the selected checkout to PYTHONPATH, validates the baseline, and keeps each fault in a temporary worktree. [Machine-readable results and per-case logs](../results/proposal_20261127/results.json) are included. The [apply-ready patch](../upstream/csv-import-regressions.patch) has been checked against the fixed baseline. Validation against the branch current at submission time remains a submission step.

## Proposed test file

Prepared file: [`upstream/tests/test_csv_import_regressions.py`](../upstream/tests/test_csv_import_regressions.py). Target repository path: `tests/test_csv_import_regressions.py`. This focused file is preferable to copying the entire course test matrix, which includes characterization tests, behavior probing and xfails unrelated to this proposal.

```python
import pytest

import tablib


@pytest.mark.parametrize(
    "text, expected",
    [
        ("1,Ann\n", [("1", "Ann")]),
        ("1,Ann\n2,Bob\n", [("1", "Ann"), ("2", "Bob")]),
        ("id,name\n1,Ann\n", [("id", "name"), ("1", "Ann")]),
    ],
)
def test_csv_without_headers_keeps_first_record(text, expected):
    data = tablib.import_set(text, format="csv", headers=False)
    assert data.headers is None
    assert list(data) == expected


def test_csv_skip_records_without_headers():
    data = tablib.import_set(
        "title\n\n1,Ann\n2,Bob\n",
        format="csv", headers=False, skip_lines=2,
    )
    assert data.headers is None
    assert list(data) == [("1", "Ann"), ("2", "Bob")]


def test_csv_keeps_empty_fields_but_drops_blank_records():
    data = tablib.import_set("a,b\n\n,\n1,2\n\n", format="csv")
    assert data.headers == ["a", "b"]
    assert list(data) == [("", ""), ("1", "2")]


def test_csv_pads_short_record_after_skipped_preamble():
    data = tablib.import_set(
        "junk\na,b,c\n1\n", format="csv", skip_lines=1,
    )
    assert data.headers == ["a", "b", "c"]
    assert list(data) == [("1", "", "")]
```

## Maintainer review notes

The project identifiers C02/C03/C21, C06, C10/C11 and C08 map to the four test functions above. These identifiers and the mutant files are useful supporting evidence for the course project but do not need to be added to Tablib.

Keep the blank-header regression identified in the historical PR #647 review separate from this proposal. That finding depends on a specific PR implementation and has its own suggested fix. The generic CSV tests above should remain easy to review without the after-change toolchain.

Before opening the PR, verify the current contribution instructions and test style, check whether equivalent tests have since been added, apply the test file to a clean target branch, and run the target project's required checks. These preparation steps do not imply that an upstream PR has already been opened.
