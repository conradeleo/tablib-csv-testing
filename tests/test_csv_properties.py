"""Property-based round-trip tests (Hypothesis) - kept in the course repo only.

Hypothesis generates random tables (any text, embedded delimiters, quotes,
newlines, empty strings, unicode) and checks oracle O2: a Dataset written to
CSV and read back is the same Dataset. Failing examples are shrunk to a
minimal table and should be promoted into CASES in test_csv_matrix.py.

Upstream tablib does not depend on Hypothesis, so this file is not part of
the upstream PR.
"""

import pytest

hypothesis = pytest.importorskip("hypothesis")
from hypothesis import given, settings, strategies as st  # noqa: E402

import tablib  # noqa: E402

# Text CSV can represent: no NUL, no lone surrogates.
cell = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\x00"),
    max_size=8,
)


@st.composite
def tables(draw):
    width = draw(st.integers(min_value=1, max_value=5))
    row = st.lists(cell, min_size=width, max_size=width).map(tuple)
    headers = draw(st.one_of(st.none(), st.lists(cell, min_size=width, max_size=width)))
    rows = draw(st.lists(row, max_size=6))
    return headers, rows


@settings(max_examples=300, deadline=None)
@given(tables(), st.sampled_from([",", ";", "\t", "|"]))
def test_roundtrip_any_table(table, delimiter):
    headers, rows = table
    ds = tablib.Dataset(*rows, headers=headers)
    text = ds.export("csv", delimiter=delimiter)
    back = tablib.import_set(text, format="csv", headers=headers is not None,
                             delimiter=delimiter)
    assert back.headers == headers
    assert [tuple(r) for r in back] == rows
