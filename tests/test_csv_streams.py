"""CSV import must preserve input from the stream's current position."""

import csv
import io

import pytest
import tablib


class NonSeekableTextStream:
    """Readable, iterable text stream without a seek method."""

    def __init__(self, text):
        self._stream = io.StringIO(text, newline="")

    def read(self, size=-1):
        return self._stream.read(size)

    def __iter__(self):
        return self

    def __next__(self):
        return next(self._stream)


class RejectingSeekTextStream(io.StringIO):
    def seek(self, offset, whence=io.SEEK_SET):
        raise io.UnsupportedOperation("stream is not seekable")


def assert_csv_import(stream, text, headers, rows):
    dataset = tablib.import_set(stream, format="csv")

    assert dataset.headers == headers
    assert list(dataset) == rows
    # Check the intact input separately from Tablib's stream handling.
    reference = csv.reader(io.StringIO(text, newline=""))
    assert [dataset.headers, *map(list, dataset)] == list(reference)


@pytest.mark.parametrize(
    "stream_type",
    [NonSeekableTextStream, RejectingSeekTextStream],
    ids=["no-seek-method", "seek-raises"],
)
def test_csv_import_from_nonseekable_stream(stream_type):
    text = "name,age\nAlice,30\nBob,25\n"
    assert_csv_import(
        stream_type(text), text, ["name", "age"], [("Alice", "30"), ("Bob", "25")]
    )


def test_csv_import_preserves_text_past_sniffer_sample():
    # The sample ends inside the first data record's quoted field.
    name = "x" * 2100 + "\r\ncontinued"
    text = f'name,age\r\n"{name}",30\r\nBob,25\r\n'
    assert_csv_import(
        NonSeekableTextStream(text), text, ["name", "age"], [(name, "30"), ("Bob", "25")]
    )


def test_csv_import_starts_at_current_position():
    prefix = "before,position\n"
    text = "name,age\nAlice,30\n"
    stream = io.StringIO(prefix + text, newline="")
    assert stream.readline() == prefix
    assert_csv_import(stream, text, ["name", "age"], [("Alice", "30")])
