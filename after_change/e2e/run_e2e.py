"""E2E checks for one tablib build (stage 3 of the after-change flow).

Run by ac.py inside a per-worktree sandbox, with PYTHONPATH pointing at the
tablib worktree under test. It never decides pass/fail/preexisting itself:
it only reports, per check, whether *this* build produced the expected
table. ac.py runs it on base and head and classifies.

Suites
  spectrum   csv-spectrum: 12 RFC-4180 edge-case files with expected JSON
  pollock    Pollock (VLDB 2023): real-world pollutions with clean versions
  downstream django-import-export, a real application that loads CSV
             through tablib into a database and exports it again

Output: JSON {"tablib": <path>, "checks": [{"id", "suite", "ok", "detail"}]}
ok is True / False, or None when the check could not run here (not_run).
"""

import argparse
import csv
import io
import json
import re
import sys
import traceback
from pathlib import Path

import tablib


def _short(exc):
    return f"{type(exc).__name__}: {exc}"[:300]


# ------------------------------------------------------------- spectrum
def suite_spectrum(root, skip=None):
    checks, skip = [], skip or {}
    for csv_path in sorted((root / "csvs").glob("*.csv")):
        name = csv_path.stem
        expected = json.loads((root / "json" / f"{name}.json").read_text("utf-8"))
        cid = f"spectrum/{name}"
        if name in skip:
            checks.append({"id": cid, "suite": "spectrum", "ok": None, "detail": skip[name]})
            continue
        if isinstance(expected, dict):
            expected = [expected]
        try:
            text = csv_path.read_bytes().decode("utf-8")
            ds = tablib.import_set(text, format="csv")
            got = [dict(zip(ds.headers, row)) for row in ds]
            ok = got == expected
            detail = "" if ok else f"expected {expected[:2]} got {got[:2]}"
        except Exception as exc:  # noqa: BLE001 - any crash is a result
            ok, detail = False, _short(exc)
        checks.append({"id": cid, "suite": "spectrum", "ok": ok, "detail": detail})
    return checks


# -------------------------------------------------------------- pollock
def _pollock_names(root, corpora, mode):
    cfg = corpora["pollock"]
    if mode == "minimal":
        return cfg["minimal"]
    rx = re.compile(cfg["full_regex"])
    names = [p.stem for p in (root / "polluted_files" / "csv").glob("*.csv")]
    return sorted(set(cfg["minimal"]) | {n for n in names if rx.match(n)})


def _cell_agreement(exp, got):
    total = max(sum(len(r) for r in exp), sum(len(r) for r in got), 1)
    same = sum(1 for er, gr in zip(exp, got) for e, g in zip(er, gr) if e == g)
    return same / total


def suite_pollock(root, corpora, mode):
    checks = []
    base = root / "polluted_files"
    for name in _pollock_names(root, corpora, mode):
        cid = f"pollock/{name}"
        try:
            params = json.loads((base / "parameters" / f"{name}.csv_parameters.json").read_text())
            raw = (base / "csv" / f"{name}.csv").read_bytes()
            try:
                text = raw.decode(params.get("encoding") or "utf-8")
            except (UnicodeDecodeError, LookupError):
                text = raw.decode("utf-8", errors="replace")
            clean = list(csv.reader(io.StringIO((base / "clean" / f"{name}.csv").read_text("utf-8"), newline="")))
            has_header = params.get("header_lines", 0) > 0
            exp_headers = clean[0] if has_header and clean else None
            exp_rows = clean[1:] if has_header else clean

            # Pollock leaves dialect fields empty for files with no payload.
            kwargs = {"delimiter": params["delimiter"] or ",", "quotechar": params["quotechar"] or '"'}
            esc = params.get("escapechar")
            if esc and esc != params["quotechar"]:
                kwargs.update(escapechar=esc, doublequote=False)
            ds = tablib.import_set(
                text, format="csv", headers=has_header,
                skip_lines=params.get("preamble_lines", 0), **kwargs,
            )
            got_rows = [list(r) for r in ds]
            ok = ds.headers == exp_headers and got_rows == exp_rows
            agree = _cell_agreement(([exp_headers] if exp_headers else []) + exp_rows,
                                    ([list(ds.headers)] if ds.headers else []) + got_rows)
            detail = f"cell agreement {agree:.1%}; rows {len(got_rows)}/{len(exp_rows)}; width {ds.width}"
        except Exception as exc:  # noqa: BLE001
            ok, detail = False, _short(exc)
        checks.append({"id": cid, "suite": "pollock", "ok": ok, "detail": detail})
    return checks


# ----------------------------------------------------------- downstream
DOWNSTREAM_CASES = [
    # id, csv text, expected (name, price) rows in the database
    ("D1-import-header-quoted-unicode",
     'id,name,price\n,"Pen, blue",12\n,筆記本,30\n', [("Pen, blue", "12"), ("筆記本", "30")]),
    ("D2-import-short-row", "id,name,price\n,Eraser\n", [("Eraser", "")]),
    ("D3-import-trailing-comma-row", "id,name,price\n,Ruler,5,\n", [("Ruler", "5")]),
    ("D4-import-crlf-blank-lines", "id,name,price\r\n\r\n,Tape,7\r\n\r\n", [("Tape", "7")]),
]


def suite_downstream():
    try:
        import django
        from django.conf import settings
    except ImportError as exc:
        return [{"id": "downstream/django-import-export", "suite": "downstream",
                 "ok": None, "detail": f"not installed: {exc}"}]
    if not settings.configured:
        settings.configure(
            INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth", "import_export"],
            DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
            USE_TZ=True,
        )
        django.setup()
    try:
        from django.db import connection, models
        from import_export import resources
    except ImportError as exc:
        return [{"id": "downstream/django-import-export", "suite": "downstream",
                 "ok": None, "detail": f"not installed: {exc}"}]

    class Item(models.Model):
        name = models.CharField(max_length=100)
        price = models.CharField(max_length=20, blank=True, default="")

        class Meta:
            app_label = "auth"  # reuse an installed app; table created below

    with connection.schema_editor() as editor:
        editor.create_model(Item)

    class ItemResource(resources.ModelResource):
        class Meta:
            model = Item
            fields = ("id", "name", "price")

    checks = []
    for cid, text, expected in DOWNSTREAM_CASES:
        Item.objects.all().delete()
        try:
            ds = tablib.Dataset().load(text, format="csv")
            result = ItemResource().import_data(ds, dry_run=False, raise_errors=True)
            got = list(Item.objects.order_by("id").values_list("name", "price"))
            ok = not result.has_errors() and got == expected
            detail = "" if ok else f"db={got}"
        except Exception as exc:  # noqa: BLE001
            ok, detail = False, _short(exc)
        checks.append({"id": f"downstream/{cid}", "suite": "downstream", "ok": ok, "detail": detail})

    # D5: export through the app, then read the CSV back with tablib.
    Item.objects.all().delete()
    Item.objects.create(name='Glue "super"', price="")
    Item.objects.create(name="多行\n名稱", price="9")
    try:
        exported = ItemResource().export().csv
        back = tablib.import_set(exported, format="csv")
        got = [(r[1], r[2]) for r in back]
        exp = list(Item.objects.order_by("id").values_list("name", "price"))
        ok = back.headers == ["id", "name", "price"] and got == exp
        detail = "" if ok else f"headers={back.headers} rows={got}"
    except Exception as exc:  # noqa: BLE001
        ok, detail = False, _short(exc)
    checks.append({"id": "downstream/D5-export-roundtrip", "suite": "downstream", "ok": ok, "detail": detail})
    return checks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpora-dir", required=True, type=Path)
    ap.add_argument("--corpora-json", required=True, type=Path)
    ap.add_argument("--mode", choices=["minimal", "full"], default="minimal")
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    corpora = json.loads(args.corpora_json.read_text())

    checks = []
    for name, fn in [
        ("spectrum", lambda: suite_spectrum(args.corpora_dir / "csv_spectrum", corpora["csv_spectrum"].get("skip"))),
        ("pollock", lambda: suite_pollock(args.corpora_dir / "pollock", corpora, args.mode)),
        ("downstream", suite_downstream),
    ]:
        try:
            checks += fn()
        except Exception:  # noqa: BLE001 - a broken suite is not_run, not a crash
            checks.append({"id": f"{name}/*", "suite": name, "ok": None,
                           "detail": traceback.format_exc(limit=2)[-300:]})
    args.out.write_text(json.dumps({"tablib": tablib.__file__, "checks": checks}, ensure_ascii=False, indent=1))
    print(f"{sum(c['ok'] is True for c in checks)}/{len(checks)} ok -> {args.out}")


if __name__ == "__main__":
    sys.exit(main())
