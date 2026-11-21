# Findings（持續更新）

## Baseline — 2026-11-11（Week 10）

環境：tablib `b6a75dc`，Python 3.13.18，Linux。原始輸出見 `results/baseline_20261111.txt`、`results/mutation_20261111.md`。

| 項目 | 結果 |
|---|---|
| upstream 全部測試 | 188 passed, 1 skipped |
| upstream CSV 測試 | 19 個，`_csv.py` branch coverage **100 %**（41 statements, 12 branches） |
| 植入錯誤（8 個）被原測試抓到 | **3 / 8** |
| 植入錯誤被原測試 + 我們的測試抓到 | **7 / 8**（M3 為 equivalent） |
| 我們的測試對未修改程式 | 136 passed（C01–C25 × O1–O3、O4 關係、Hypothesis 300 例） |

## F1 — 100 % branch coverage，但 `headers=False` 從未被斷言過

既有 19 個 CSV 測試沒有任何一個傳入 `headers=False`。由於 `if i == skip_lines and headers` 的 False 分支可以由「後續資料列」走到，覆蓋率工具認為分支已覆蓋，但「沒有欄名時第一列要成為資料」這個語意完全沒有被檢查。M1（無欄名時丟掉第一列）、M2（無欄名時忽略 `skip_lines`）都因此存活。

**意義**：這是本專題的核心論點與 Demo 素材——coverage 衡量「執行到」，mutation 衡量「檢查到」。

## F2 — 欄位全空的列與空行無法被區分的風險（M5）

`csv.reader` 對 `,` 回傳 `['', '']`、對空行回傳 `[]`。目前程式正確地只丟後者，但沒有測試鎖住這個區分；把條件改成 `any(row)` 的 M5 會靜默刪除「全部欄位為空」的資料列，原測試無法察覺。

## F3 — `skip_lines` 後第一筆資料列的補齊（M8）

既有 ragged 測試沒有搭配 `skip_lines`，既有 `skip_lines` 測試的資料列又剛好是滿的。兩者的交叉點（C08）原本無人看管。

## F4 — M3 是 equivalent mutant（無法也不需要殺死）

M3 把補齊條件 `i > 0` 改成 `i > skip_lines`。兩者只在 `0 < i ≤ skip_lines` 時不同：
- `i < skip_lines`：該列已被 `continue` 略過，不會走到補齊。
- `i == skip_lines`：若 `headers=True`，此列成為欄名，不走補齊；若 `headers=False`，此列是第一筆資料，此時 `dset.width == 0`，`len(row) < 0` 恆為假。

因此兩者對所有輸入行為相同。報告中會以此說明「mutation score 的分母應排除 equivalent mutant」。

## F5 — 待向維護者確認的行為（不寫成斷言）

| # | 觀察 | 目前行為 | 相關 upstream |
|---|---|---|---|
| Q1 | 以 `encoding='utf-8'` 讀入 Excel 產生的 CSV 時，UTF‑8 BOM 會留在第一個欄名 | `headers == ['﻿id', ...]`，之後 `dset['id']` 找不到欄 | #18（export 端 utf‑8‑sig，已關閉） |
| Q2 | `headers=False` 且第一列比後面短 | 拋 `InvalidDimensions`；但後面列較短時會補齊，兩者不對稱 | open PR #647 |
| Q3 | 資料列比欄名長 | 拋 `InvalidDimensions` | open PR #647 |
| Q4 | `skip_lines` 計算的是 CSV 紀錄而非實體行；跨行的引號欄位只算 1 筆，照文件數行數會把資料列當成欄名且無錯誤 | `skip_lines=2` → headers=`['1','Ann']`、rows=`[]` | docs/formats.rst 第 43 行寫 "lines"；本 repo Issue #3 |
處理方式：W12 前在 upstream 開 discussion/issue 詢問 Q1 是否屬預期行為；Q2/Q3 等 #647 結論，我們的 upstream PR 不碰。

## Upstream 重疊檢查（2026-11-11）

| upstream | 狀態 | 對本專題的影響 |
|---|---|---|
| #647 Normalize ragged CSV to the widest row | open PR | 不對「較長列」下斷言；C07–C09 只測較短列，兩種設計下皆成立 |
| #725 Add `na_filter` option to CSV/TSV import | open PR | 不測 `na_filter`；若合併，W14 需確認我們的空字串案例（C11、C20）仍成立 |
| #642 Type hints for `CSVFormat` | open PR | 只改型別註記，與測試無衝突 |
| #622 Sniffer 參數導致 detect 失敗 | open issue | `detect()` 不在範圍內 |
| #497 / #456 skip_lines、ragged 支援 | 已合併 | 當時加入的測試即為我們的基準案例來源 |

W14 送 PR 前必須重做此表。

## After-change review of upstream PR #647 — 2026-11-17

流程與完整報告見 [`after_change_flow.md`](after_change_flow.md)、[`../results/after_change/pr647/report.md`](../results/after_change/pr647/report.md)。

| # | 發現 | 狀態 |
|---|---|---|
| F6 (COR-1) | PR #647 讓「標題位置是空行」的檔案得到假標題 `['', '']`（master 為 `None`），`.dict` 因此遺失資料 | 已修正於 `suggested_fix.patch`；C30–C32 |
| F7 (COR-2) | 資料列比標題寬 ≥2 格時，補出的標題全為 `''`，`.dict` / JSON 匯出靜默丟欄 | deferred，strict xfail 釘住；待在 #647 提問 |
| F8 | csv-spectrum 的 `location_coordinates` 預期 JSON 與 CSV 內容不一致（語料本身的錯） | E2E 中標為 `not_run` 並記錄原因 |
| F9 | mutmut 的 57 個語法 mutant，upstream 測試已殺 47 個，存活的 10 個多為 equivalent 或屬範圍外的 `detect()`；但我們依風險手寫的 M1/M2/M5/M8 原測試全部漏掉 → 自動與手寫 mutation 互補 | 寫入報告 |
| F10 | Pollock 真實污染檔：tablib 在 master 上 24 個檔中有 11 個無法與 clean 版本完全一致（多列標題、多表、多字元分隔符…）；PR #647 把其中 4 個從例外變成部分正確載入 | `preexisting`，列為 tablib 已知限制 |

Q2、Q3 的狀態：若 #647 合併即解決；我們的測試已改為依 tablib 實際行為自動選擇規格（`requires_widest_row` / `requires_wider_rejected`），在兩種版本上都有效。

