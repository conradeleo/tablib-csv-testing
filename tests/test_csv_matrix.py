"""Tablib CSV import/export test matrix (Group 3, Software Testing 2026).

Every case is checked by up to four oracles (see docs/oracles.md):

  O1  spec oracle         - hand-written expected headers/rows
  O2  round-trip oracle   - import -> export -> import gives the same table
  O3  differential oracle - an independent reference parser built on stdlib csv
  O4  metamorphic oracle  - relations between two runs (skip_lines, headers=)

This module depends only on tablib + pytest, so it can be copied into
tablib's own tests/ directory for the upstream PR.
"""

import csv
import io

import pytest

import tablib
from tablib.exceptions import InvalidDimensions


# --------------------------------------------------------------------------
# Test matrix. Case IDs map to docs/test_strategy.md (EP / BVA tables).
# expected_headers=None means "file has no header row".
# --------------------------------------------------------------------------
CASES = [
    # id, csv_text, import kwargs, expected_headers, expected_rows
    ("C01-header-basic",
     "id,name\n1,Ann\n2,Bob\n", {},
     ["id", "name"], [("1", "Ann"), ("2", "Bob")]),
    ("C02-no-header",
     "1,Ann\n2,Bob\n", {"headers": False},
     None, [("1", "Ann"), ("2", "Bob")]),
    ("C03-no-header-single-row",
     "1,Ann\n", {"headers": False},
     None, [("1", "Ann")]),
    ("C04-header-only",
     "id,name\n", {},
     ["id", "name"], []),
    ("C05-skip-1-with-header",
     "# exported 2026-11-11\nid,name\n1,Ann\n", {"skip_lines": 1},
     ["id", "name"], [("1", "Ann")]),
    ("C06-skip-2-no-header",
     "title\n\n1,Ann\n2,Bob\n", {"skip_lines": 2, "headers": False},
     None, [("1", "Ann"), ("2", "Bob")]),
    ("C07-ragged-short-row-padded",
     "a,b,c\n1,2\n3,4,5\n", {},
     ["a", "b", "c"], [("1", "2", ""), ("3", "4", "5")]),
    ("C08-ragged-first-row-after-skip",
     "junk\na,b,c\n1\n", {"skip_lines": 1},
     ["a", "b", "c"], [("1", "", "")]),
    ("C09-ragged-no-header",
     "1,2,3\n4\n", {"headers": False},
     None, [("1", "2", "3"), ("4", "", "")]),
    ("C10-blank-lines-dropped",
     "a,b\n\n1,2\n\n\n3,4\n", {},
     ["a", "b"], [("1", "2"), ("3", "4")]),
    ("C11-row-of-empty-fields-kept",
     "a,b\n,\n1,2\n", {},
     ["a", "b"], [("", ""), ("1", "2")]),
    ("C12-quoted-comma",
     'a,b\n"x, y",2\n', {},
     ["a", "b"], [("x, y", "2")]),
    ("C13-quoted-newline",
     'a,b\n"line1\nline2",2\n', {},
     ["a", "b"], [("line1\nline2", "2")]),
    ("C14-escaped-quote",
     'a,b\n"say ""hi""",2\n', {},
     ["a", "b"], [('say "hi"', "2")]),
    ("C15-semicolon-delimiter",
     "a;b\n1,5;2\n", {"delimiter": ";"},
     ["a", "b"], [("1,5", "2")]),
    ("C16-tab-delimiter",
     "a\tb\n1\t2\n", {"delimiter": "\t"},
     ["a", "b"], [("1", "2")]),
    ("C17-crlf-line-endings",
     "a,b\r\n1,2\r\n", {},
     ["a", "b"], [("1", "2")]),
    ("C18-spaces-preserved",
     "a,b\n 1 , 2 \n", {},
     ["a", "b"], [(" 1 ", " 2 ")]),
    ("C19-unicode",
     "名稱,城市\n陳宥翔,新竹\n", {},
     ["名稱", "城市"], [("陳宥翔", "新竹")]),
    ("C20-single-column-empty-value",
     'only\n""\nx\n', {},
     ["only"], [("",), ("x",)]),
    ("C21-no-header-first-row-looks-like-header",
     "id,name\n1,Ann\n", {"headers": False},
     None, [("id", "name"), ("1", "Ann")]),
    ("C22-skip-equals-line-count",
     "a,b\n1,2\n", {"skip_lines": 2},
     None, []),
    ("C23-skip-beyond-line-count",
     "a,b\n1,2\n", {"skip_lines": 5},
     None, []),
    ("C24-empty-input",
     "", {},
     None, []),
    ("C25-single-cell-header-only",
     "x\n", {},
     ["x"], []),
    # Added by the after-change review of PR #647 (CMP-3, COR-1): a blank
    # line in the header position means "no headers", with or without data.
    ("C30-blank-header-line-only",
     "\n", {},
     None, []),
    ("C31-blank-header-line-after-skip",
     "junk\n\n", {"skip_lines": 1},
     None, []),
    ("C32-blank-header-line-with-data",
     "\na,b\n1,2\n", {},
     None, [("a", "b"), ("1", "2")]),
]

IDS = [c[0] for c in CASES]


def _rejects_wider_rows():
    try:
        tablib.import_set("a\n1,2\n", format="csv")
    except InvalidDimensions:
        return True
    return False


# Rows wider than the header: master raises InvalidDimensions; PR #647 pads
# everything to the widest row. Both are specified below and the suite picks
# the behaviour the tablib under test implements, so it stays valid on both.
WIDER_ROWS_PADDED = not _rejects_wider_rows()
requires_widest_row = pytest.mark.skipif(
    not WIDER_ROWS_PADDED, reason="tablib rejects rows wider than the header (pre-#647)")
requires_wider_rejected = pytest.mark.skipif(
    WIDER_ROWS_PADDED, reason="tablib pads rows wider than the header (#647)")

WIDEST_CASES = [
    # From the after-change review of PR #647 (CMP-1, CMP-2).
    ("C26-row-wider-than-header",
     "a,b\n1,2,3\n", {},
     ["a", "b", ""], [("1", "2", "3")]),
    ("C27-no-header-first-row-shorter",
     "1\n2,3\n", {"headers": False},
     None, [("1", ""), ("2", "3")]),
    ("C28-skip-then-wider-row",
     "x,x,x,x,x\na,b\n1,2,3\n4\n", {"skip_lines": 1},
     ["a", "b", ""], [("1", "2", "3"), ("4", "", "")]),
    ("C29-skip-no-header-wider-later",
     "j,j,j,j\n\n1\n2,3\n", {"skip_lines": 2, "headers": False},
     None, [("1", ""), ("2", "3")]),
]
WIDEST_IDS = [c[0] for c in WIDEST_CASES]


def _import(text, **kwargs):
    return tablib.import_set(text, format="csv", **kwargs)


def _table(dset):
    return (dset.headers, [tuple(r) for r in dset])


# ---------------------------------------------------------------- O1 spec
@pytest.mark.parametrize("text,kwargs,exp_headers,exp_rows",
                         [c[1:] for c in CASES], ids=IDS)
def test_o1_import_matches_spec(text, kwargs, exp_headers, exp_rows):
    dset = _import(text, **kwargs)
    assert dset.headers == exp_headers
    assert [tuple(r) for r in dset] == exp_rows


@requires_widest_row
@pytest.mark.parametrize("text,kwargs,exp_headers,exp_rows",
                         [c[1:] for c in WIDEST_CASES], ids=WIDEST_IDS)
def test_o1_widest_row_matches_spec(text, kwargs, exp_headers, exp_rows):
    test_o1_import_matches_spec(text, kwargs, exp_headers, exp_rows)


# ---------------------------------------------------------- O2 round trip
@pytest.mark.parametrize("text,kwargs,exp_headers,exp_rows",
                         [c[1:] for c in CASES], ids=IDS)
def test_o2_export_then_reimport_is_stable(text, kwargs, exp_headers, exp_rows):
    first = _import(text, **kwargs)
    delimiter = kwargs.get("delimiter", ",")
    exported = first.export("csv", delimiter=delimiter)
    second = _import(exported, headers=exp_headers is not None,
                     delimiter=delimiter)
    assert _table(second) == _table(first)


@requires_widest_row
@pytest.mark.parametrize("text,kwargs,exp_headers,exp_rows",
                         [c[1:] for c in WIDEST_CASES], ids=WIDEST_IDS)
def test_o2_widest_row_roundtrip(text, kwargs, exp_headers, exp_rows):
    test_o2_export_then_reimport_is_stable(text, kwargs, exp_headers, exp_rows)


# -------------------------------------------------------- O3 differential
def reference_import(text, headers=True, skip_lines=0, delimiter=","):
    """Independent re-statement of the documented behaviour, on stdlib csv.

    Rules (from tablib docs + existing tests + PR #647): skip `skip_lines`
    CSV records, optionally take the next one as headers (a blank one means
    no headers), drop empty records, pad every row - and the header - with ''
    up to the widest row. On master the widest row is never wider than the
    header or first row (wider input raises), so one rule covers both.

    The reference slice models non-negative built-in integer counts only.
    """
    if type(skip_lines) is not int or skip_lines < 0:
        raise ValueError("reference_import requires a non-negative built-in integer count")
    records = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    records = records[skip_lines:]
    hdr = (records.pop(0) or None) if headers and records else None
    rows = [r for r in records if r]
    width = max([len(hdr or [])] + [len(r) for r in rows])
    rows = [tuple(r + [""] * (width - len(r))) for r in rows]
    if hdr:
        hdr = hdr + [""] * (width - len(hdr))
    return hdr, rows


@pytest.mark.parametrize("text,kwargs,exp_headers,exp_rows",
                         [c[1:] for c in CASES], ids=IDS)
def test_o3_agrees_with_reference_parser(text, kwargs, exp_headers, exp_rows):
    assert _table(_import(text, **kwargs)) == reference_import(text, **kwargs)


@requires_widest_row
@pytest.mark.parametrize("text,kwargs,exp_headers,exp_rows",
                         [c[1:] for c in WIDEST_CASES], ids=WIDEST_IDS)
def test_o3_widest_row_agrees_with_reference(text, kwargs, exp_headers, exp_rows):
    test_o3_agrees_with_reference_parser(text, kwargs, exp_headers, exp_rows)


# --------------------------------------------------------- O4 metamorphic
BODIES = [c for c in CASES if not c[2]]  # cases imported with default kwargs


@pytest.mark.parametrize("n", [0, 1, 3])
@pytest.mark.parametrize("text", [c[1] for c in BODIES],
                         ids=[c[0] for c in BODIES])
def test_o4_prefix_n_lines_and_skip_n_is_identity(text, n):
    prefix = "".join(f"comment {k}\n" for k in range(n))
    assert _table(_import(prefix + text, skip_lines=n)) == _table(_import(text))


@pytest.mark.parametrize("text", [c[1] for c in BODIES],
                         ids=[c[0] for c in BODIES])
def test_o4_headers_false_keeps_header_as_first_row(text):
    with_hdr = _import(text)
    without = _import(text, headers=False)
    assert without.headers is None
    rows = [tuple(r) for r in without]
    if with_hdr.headers is None:  # blank header line: nothing to move
        assert rows == [tuple(r) for r in with_hdr]
        return
    if not rows:
        return
    # Header row becomes data row 0 (padding may widen it); data follows.
    assert rows[0][:len(with_hdr.headers)] == tuple(with_hdr.headers)
    assert len(rows) == len(with_hdr) + 1
    assert rows[1:] == [tuple(row) for row in with_hdr]


@pytest.mark.parametrize("eol", ["\n", "\r\n", "\r"], ids=["LF", "CRLF", "CR"])
def test_o4_line_ending_does_not_change_table(eol):
    text = eol.join(["a,b", "1,2", "3,4"]) + eol
    assert _table(_import(text)) == (["a", "b"], [("1", "2"), ("3", "4")])


# ---------------------------------------- behaviour that depends on #647
@pytest.mark.characterization
@requires_wider_rejected
def test_longer_row_than_header_is_rejected_before_647():
    with pytest.raises(InvalidDimensions):
        _import("a,b\n1,2,3\n")


@requires_widest_row
@pytest.mark.xfail(strict=True, reason="COR-2: padded headers are all '' so "
                   "Dataset.dict keeps only one of them; deferred to the #647 maintainers")
def test_padded_headers_keep_every_value_in_dict():
    row = _import("H\nA,B,C\n").dict[0]
    assert sorted(row.values()) == ["A", "B", "C"]


# ------------------------------------------ Q4 / Issue #5: skip_lines
MULTILINE_PREAMBLE = '"Report generated\nby system X",metadata\nid,name\n1,Ann\n'


@pytest.mark.characterization
@pytest.mark.parametrize(
    "skip_lines,headers,expected",
    [
        pytest.param(0, True, (["Report generated\nby system X", "metadata"],
                               [("id", "name"), ("1", "Ann")]), id="zero"),
        pytest.param(1, True, (["id", "name"], [("1", "Ann")]), id="one-record"),
        pytest.param(1, False, (None, [("id", "name"), ("1", "Ann")]), id="no-headers"),
        pytest.param(2, True, (["1", "Ann"], []), id="two-records"),
        pytest.param(3, True, (None, []), id="all-records"),
        pytest.param(4, True, (None, []), id="beyond-records"),
    ],
)
def test_skip_lines_counts_csv_records(skip_lines, headers, expected):
    # Three parsed records span four physical lines.
    assert reference_import(MULTILINE_PREAMBLE, headers=headers, skip_lines=skip_lines) == expected
    assert _table(_import(MULTILINE_PREAMBLE, headers=headers, skip_lines=skip_lines)) == expected


@pytest.mark.xfail(strict=True, reason="Q4: interpreting the docs' 'lines' as physical lines "
                   "selects the wrong header because import_set counts CSV records")
def test_skip_lines_with_physical_line_count():
    assert _table(_import(MULTILINE_PREAMBLE, skip_lines=2)) == (["id", "name"], [("1", "Ann")])


SKIP_LINES_SAMPLE = "a,b\n1,2\n"


@pytest.mark.characterization
@pytest.mark.parametrize("skip_lines", [-1, -3])
@pytest.mark.parametrize("headers", [True, False], ids=["headers", "no-headers"])
def test_negative_skip_lines_currently_keep_every_record_without_headers(skip_lines, headers):
    # Issue #5 documents the silent loss of the header role. A deliberate
    # upstream decision to reject or normalize negatives should revisit this test.
    expected = (None, [("a", "b"), ("1", "2")])
    assert reference_import(SKIP_LINES_SAMPLE, headers=False) == expected
    assert _table(_import(SKIP_LINES_SAMPLE, headers=headers, skip_lines=skip_lines)) == expected


@pytest.mark.characterization
@pytest.mark.parametrize("skip_lines,integer_count", [(False, 0), (True, 1)])
def test_boolean_skip_lines_currently_follow_integer_counts(skip_lines, integer_count):
    # The integer oracle captures today's bool-as-int behavior for Issue #5.
    expected = reference_import(SKIP_LINES_SAMPLE, skip_lines=integer_count)
    assert _table(_import(SKIP_LINES_SAMPLE, skip_lines=skip_lines)) == expected
