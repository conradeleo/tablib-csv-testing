# CSV 匯入不可倒帶的文字串流

[專題 Issue #4](https://github.com/conradeleo/tablib-csv-testing/issues/4) 追蹤 [Tablib PR #639](https://github.com/jazzband/tablib/pull/639) 的 delimiter 自動偵測。該 PR 先讀取 2048 個字元供 `csv.Sniffer` 判斷，再嘗試 `seek(0)`。若串流只能向前讀，已取樣的內容便無法交給 `csv.reader`。即使可以倒帶，`seek(0)` 也會納入呼叫端已跳過的內容。

[`tests/test_csv_streams.py`](../tests/test_csv_streams.py) 透過公開的 `tablib.import_set(stream, format="csv")` 比對預期欄名、資料列及完整輸入的 `csv.reader` 結果。

| 案例 | 原始 PR head 的結果 |
|---|---|
| 沒有 `seek()` 的短串流 | 靜默回傳空 Dataset |
| `seek()` 拋出 `io.UnsupportedOperation` | 匯入中止 |
| 2048 字元取樣落在跨列的引號欄位內 | 遺失前綴，拋出 `InvalidDimensions` |
| 可倒帶串流從非零位置開始 | 已跳過的列被當成欄名 |

本專題的[建議修正](../experiments/pr639_nonseekable/suggested_fix.patch) 會還原取樣前的游標。無法還原時，將樣本與剩餘內容串接，再以 `StringIO(newline='')` 交給 CSV reader，因此能保留取樣邊界和原始換行。這個 fallback 會將剩餘輸入讀進記憶體。

## 重現

從專題根目錄執行，使用 Python 3.13。`prepare` 會在 `work/ac/` 建立兩個 Tablib checkout，分別固定在基準 commit 與 PR #639 的完整原始 head。

```bash
./after_change/setup_tools.sh
py="$PWD/work/venv-tools/bin/python"
label=pr639-repro
base=b6a75dcbe01cc42b3fd45ae5005901e2639fa7a7
head=44d05ebf8add6cc781bd2ce1adeff0c04d937f38
base_dir="$PWD/work/ac/$label/base"
head_dir="$PWD/work/ac/$label/head"

"$py" after_change/ac.py prepare --label "$label" --base "$base" --head "$head"
focused() {
  PYTHONPATH="$1/src" "$py" -m pytest -q --tb=short tests/test_csv_streams.py
}
focused "$base_dir"  # 4 passed
original_status=0
focused "$head_dir" || original_status=$?  # 4 failed
test "$original_status" -eq 1

"$py" after_change/ac.py evidence --label "$label"
"$py" after_change/ac.py verify --label "$label"
git -C "$head_dir" apply "$PWD/experiments/pr639_nonseekable/suggested_fix.patch"
git -C "$head_dir" -c user.name=after-change -c user.email=ac@localhost \
  commit -qam "Preserve CSV input when sniffing a text stream"
focused "$head_dir"  # 4 passed
(cd "$head_dir" && PYTHONPATH=src "$py" -m pytest -q -o addopts= \
  tests/test_tablib.py -k 'csv or tsv')

cp results/after_change/pr639-streams/fixes.json "results/after_change/$label/"
"$py" after_change/ac.py check --label "$label"
"$py" after_change/ac.py e2e --label "$label" --mode minimal
"$py" after_change/ac.py report --label "$label" --strict
```

在 Linux／Python 3.13.18 上，四個案例在基準版均通過，在原始 head 均失敗，套用修正後均通過。修正後 CSV／TSV 測試為 25 passed，另有 3 個 subtests 通過。完整 Tablib suite 為 191 passed、1 skipped，另有 7 個 subtests 通過。專題 suite 為 158 passed、13 skipped、1 xfailed。最小 E2E 為 28 pass、0 fail、12 preexisting、1 not_run（csv-spectrum 語料缺陷）。詳見 [after-change 報告](../results/after_change/pr639-streams/report.md)及[原始 head 的證據](../results/after_change/pr639-streams/evidence.md)。
