# Test Strategy Document

> 本文件是期末報告必備的「Test Strategy Document」章節草稿，涵蓋**等價類劃分（EP）、邊界值分析（BVA）、風險評估、測試案例設計**四部分。案例編號 C01–C25 對應 `tests/test_csv_matrix.py` 的 pytest id。

## 1. 範圍

| 項目 | 在範圍內 | 不在範圍內 |
|---|---|---|
| 程式 | `tablib/formats/_csv.py`：`import_set`、`export_set`、`export_stream_set` | `detect()` 的 Sniffer 行為（已有 issue #622）、TSV 子類別、其他格式 |
| 參數 | `headers`、`skip_lines`、`delimiter`，以及 csv 模組本身的引號/換行規則 | `na_filter`（open PR #725 新增中）、編碼（tablib 接收的是 `str`） |
| 性質 | 欄名正確、資料不漏列、不錯位、匯出再讀回不變 | 效能、型別推斷（CSV 一律是字串） |

**規格來源（test basis）**為 tablib 文件中 `headers` / `skip_lines` 的說明、upstream 既有測試所表達的行為（例如 ragged 列補空字串）、Python `csv` 模組文件，以及 RFC 4180 的引號規則。規格未定的行為記錄在 `findings.md`。Issue #5 用 `characterization` 標記觀察到的結果，建議契約與後續決策見 [F11](findings.md#f11--csv-skip_lines-的負數與布林值issue-5)。

## 2. 等價類劃分（Equivalence Partitioning）

將輸入拆成互相獨立的維度，每個維度劃分等價類；V = valid，I = 目前會被拒絕的類別。

| 維度 | 等價類 | 代表案例 |
|---|---|---|
| D1 `headers` | V1a `True`（預設）｜V1b `False` | C01 / C02 |
| D2 `skip_lines` | V2a `0`｜V2b `1..n-1`（還有內容）｜V2c `≥ n`（全部略過）｜V2d 略過區含跨行引號欄位｜待定：負整數與 `bool` | C01 / C05, C06 / C22, C23 / Q4、Issue #5 |
| D3 列長度 vs 表寬 | V3a 相等｜V3b 較短（補 `''`）｜I3c 較長（`InvalidDimensions`） | C01 / C07, C09 / characterization |
| D4 空紀錄 | V4a 空行（整列丟棄）｜V4b 欄位全空的列 `,`（保留） | C10 / C11 |
| D5 欄位內容 | 一般文字｜含分隔符｜含換行｜含跳脫引號｜前後空白｜Unicode｜空字串 | C01 / C12 / C13 / C14 / C18 / C19 / C20 |
| D6 分隔符 | `,`｜`;`｜`\t` | C01 / C15 / C16 |
| D7 換行符 | LF｜CRLF｜CR | O4 line-ending 測試、C17 |
| D8 檔案大小 | 空｜只有欄名｜一列｜多列 | C24 / C04 / C03 / C01 |
| D9 語意陷阱 | 無欄名但第一列「看起來像」欄名 | C21 |

**為什麼 D4 要分兩類**：`import_set` 用 `elif row:` 丟掉空紀錄。`csv.reader` 對空行回傳 `[]`、對 `,` 回傳 `['', '']`。兩者在使用者眼中都是「空的」，但只有前者該被丟掉；M5 植入錯誤正是把後者也丟掉，原測試抓不到。

## 3. 邊界值分析（Boundary Value Analysis）

| 邊界 | 取值 | 案例 | 為什麼重要 |
|---|---|---|---|
| `skip_lines` 與 CSV 紀錄數 n | -3、-1、0、1、2、n、n+1、n+3、`False`、`True` | C01、C05、C06、C22、C23、Q4、Issue #5 | 臨界值可能讓欄名或第一筆資料錯位。引號內換行讓實體行數與紀錄數不同 |
| 列長度 vs 表寬 w | w‑2、w‑1、w、w+1 | C08、C07、C01、characterization | `len(row) < dset.width` 是補齊條件 |
| 表寬 | 1 欄、2 欄、3 欄 | C20/C25、C01、C07 | 單欄 + 空值時，csv 會寫出 `""`；寫錯成空行就會在讀回時被丟掉 |
| 資料列數 | 0、1、2+ | C04、C03、C01 | `headers=False` 時「第一列」同時是寬度來源與第一筆資料 |
| 補齊發生的位置 | 第一筆資料列（剛跳過 skip 區之後） | C08 | 原測試的 ragged 案例沒有搭配 `skip_lines`；M8 就躲在這裡 |
| 空白行數量 | 0、1、2 連續 | C10 | |

## 4. 風險評估

評分：可能性 L、影響 I 各 1–3，風險 = L × I。影響以「靜默資料錯誤」最高，因為使用者不會收到例外。

| # | 風險 | L | I | R | 對應措施 |
|---|---|---|---|---|---|
| R1 | `headers=False` 漏掉第一筆資料（靜默） | 2 | 3 | **6** | C02、C03、C21、O4 headers 關係、M1 |
| R2 | `skip_lines` 與 `headers` 組合錯位 | 2 | 3 | **6** | C05、C06、C08、O4 prefix 關係、M2、M8 |
| R3 | ragged 列補齊錯誤（補 `None`、少補、錯位） | 2 | 3 | **6** | C07–C09、M4、M8 |
| R4 | 欄位全空的列被當成空行丟掉 | 2 | 2 | 4 | C11、M5 |
| R5 | 引號內逗號/換行/引號造成欄位分裂 | 1 | 3 | 3 | C12–C14、Hypothesis |
| R6 | 匯出遺失欄名或最後一列 | 1 | 3 | 3 | O2 round‑trip、M6、M7（原測試已能抓到） |
| R7 | 換行符或分隔符造成解析差異 | 1 | 2 | 2 | C15–C17、O4 line‑ending |
| R8 | 我們的 PR 與 upstream 進行中的改動衝突（#647、#725） | 2 | 2 | 4 | 不對「較長列」行為下斷言；送 PR 前重新比對 |
| R9 | 我們自己的 oracle 寫錯（測試本身的 bug） | 2 | 2 | 4 | 每個案例至少兩個獨立 oracle；交叉審查；對未修改程式必須全綠 |

**資源配置原則**：R ≥ 6 的項目每一項至少有 2 個 EP 類別 + 1 個邊界案例 + 1 個植入錯誤去驗證測試確實抓得到。

## 5. 測試案例設計

### 5.1 組合策略
- **Each‑choice**：每個等價類至少出現在一個案例中（見 §2 代表案例欄）。
- **高風險維度做 pairwise**：D1 × D2 × D3（headers × skip_lines × 列長度）是 R1–R3 交會處，列出所有兩兩組合：

| | skip=0 | skip≥1 | 列較短 |
|---|---|---|---|
| headers=True | C01 | C05 | C07；skip≥1 且較短：C08 |
| headers=False | C02 | C06 | C09 |

- **其餘維度**（內容、分隔符、換行）與 headers=True、skip=0 搭配即可，額外由 Hypothesis 隨機組合。

### 5.2 案例格式
每個案例寫成一列資料：`(id, csv_text, kwargs, expected_headers, expected_rows)`。預期值在**寫程式之前**由負責人依規格手寫，交叉審查者只看規格與預期值、不看實際輸出，以避免「照抄目前輸出」。

### 5.3 每個案例跑哪些檢查
| 檢查 | 套用範圍 |
|---|---|
| O1 spec | 全部 C01–C25 |
| O2 round‑trip | 全部 C01–C25 |
| O3 differential | 全部 C01–C25 |
| O4 metamorphic | 使用預設參數的案例 × skip n ∈ {0,1,3}；headers 關係；三種換行 |
| Hypothesis round‑trip | 300 張隨機表格 × 4 種分隔符 |

### 5.4 重構既有測試（Week 11）
upstream `CSVTests` 中 `test_csv_import_set`、`_semicolons`、`_with_spaces`、`_semicolon_with_spaces`、`_with_newlines` 五個測試結構相同（建資料 → 匯出 → 匯入 → 比字串），差別只在資料與分隔符；將它們收斂成一個 `@pytest.mark.parametrize` 測試，並把比對對象從「CSV 字串」改成「欄名＋資料」，以免同一個錯誤同時影響匯出與比對而互相抵銷。

### 5.5 完成標準（Exit criteria）
1. 對未修改的 tablib 全部通過（Python 3.11–3.15，upstream CI 矩陣）。
2. 非 equivalent 的植入錯誤 100 % 被殺死；equivalent 者附理由。
3. R ≥ 6 的風險皆有對應案例與植入錯誤。
4. 規格未定的行為用明確的 characterization 或 xfail 記錄，並在 findings 說明觀察值及待確認的契約。
