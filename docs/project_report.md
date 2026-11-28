# Tablib CSV 測試專案完整介紹與實驗報告

本專案研究一個容易被忽略的問題：CSV 檔案成功載入、程式沒有拋出例外，而且測試覆蓋率達到 100%，是否代表資料一定正確？答案是否定的。本專案以 Python 開源套件 Tablib 為對象，補上會檢查「欄名與每筆資料是否正確」的測試，並刻意植入錯誤，量測新測試能否發現既有測試漏掉的問題。

對第一次接觸本專案的人，可以先掌握三件事：這是一個**測試貢獻專案**；主要成果是**更有辨識能力的測試與可追溯的實驗證據**；本次維護另修正了實驗工具本身可能誤判成功的問題。手工植入的錯誤用於實驗，並不是宣稱 Tablib 基準版本本來就含有那些錯誤。

## 1. CSV、Tablib 與本專案的關係

CSV 是用文字表示表格的格式。下面的文字包含兩個欄名與兩筆資料：

```csv
id,name
1,Ann
2,Bob
```

Tablib 將它讀成 `Dataset`。`headers` 表示欄名，逐列讀取 Dataset 則會得到資料。CSV 的數字文字通常仍是字串，因此本專案的預期值是 `"1"`，不是整數 `1`。

```python
import tablib

data = tablib.import_set("id,name\n1,Ann\n2,Bob\n", format="csv")
assert data.headers == ["id", "name"]
assert list(data) == [("1", "Ann"), ("2", "Bob")]
```

實務上的 CSV 可能沒有欄名、前面附有報表說明、含空白行、某列少一個欄位，或在引號內包含逗號與換行。本專案聚焦 Tablib 如何處理這些情況。受測程式是 Tablib 的 `CSVFormat.import_set`、`export_set` 與 `export_stream_set`；自動猜測格式的 `detect()`、其他檔案格式及一般效能評測不在主要範圍內。

實驗基準固定為 Tablib commit `b6a75dc`。固定 commit 的用途是讓兩組測試面對同一份程式，避免上游更新造成比較基準改變。與 PR #647 有關的觀察來自專案保存的特定版本實驗，不能當作該 PR 目前的合併狀態。

## 2. 要解決的問題

分支覆蓋率衡量某個判斷的不同分支是否被執行過；它不會判斷測試是否檢查了正確的結果。例如，沒有欄名的檔案使用 `headers=False` 時，第一列應該是資料：

```text
輸入：1,Ann\n2,Bob\n
參數：headers=False
正確：[("1", "Ann"), ("2", "Bob")]
錯誤：[("2", "Bob")]
```

錯誤結果仍是一張合法表格，程式可能不會拋出任何例外。如果測試只檢查能否載入，或把已經錯誤的資料匯出後再讀回，比較仍可能成功。這種資料悄悄遺失的情況，是本專案優先處理的風險。

本專案以三個問題組織工作：

1. 哪些 CSV 使用情境缺少明確的結果檢查？
2. 加入測試後，能否抓到原本會漏掉的錯誤？
3. 如何確認「測試通過」確實代表測試有執行，且結果完整可信？

## 3. 測試如何設計

測試先依風險劃分輸入，再選代表案例。高風險組合包括 `headers`、`skip_lines` 與資料列長度；邊界包括空檔案、只有欄名、只有一筆資料、略過全部紀錄，以及略過說明列後第一筆資料不完整。

「Oracle」是判斷答案是否正確的依據。本專案使用四種互補的方法：

| 方法 | 例子 | 可以發現 | 限制 |
|---|---|---|---|
| O1 手寫預期結果 | 明列欄名與所有資料列 | 漏列、錯位、錯誤補值 | 人可能誤讀規格 |
| O2 匯出再匯入 | 比較轉換前後的表格 | 匯出漏欄名、漏末列、轉換不對稱 | 第一次匯入已經錯誤時，可能看不出來 |
| O3 參考實作 | `csv.reader` 加上明確的處理規則 | Tablib 表格處理與規則不一致 | 與 Tablib 共用 Python CSV parser，不能視為完全獨立的 parser |
| O4 輸入轉換關係 | 加上三筆前置說明，再略過三筆 | `skip_lines` 與欄名切換的錯位 | 兩次執行若有相同錯誤，關係仍可能成立 |

四種方法不代表每個案例都執行相同數量的測試。一般案例由 O1–O3 檢查；O4 只套用符合關係前提的案例。案例數、pytest 收集出的測試數與 Hypothesis 生成的例子數，是三種不同數字。

Hypothesis 另外生成字串表格，檢查匯出與匯入是否保留欄名與資料。設定 `max_examples=300`，並將分隔符從四種選項中取樣，表示最多 300 組「表格與分隔符」案例；不是每種分隔符各跑 300 張表格。

完整等價類、邊界值與風險對照見 [測試策略](test_strategy.md)，oracle 的定義見 [Oracles](oracles.md)。

## 4. 如何證明測試有用

Mutation testing 的做法是暫時修改受測程式，植入一個已知錯誤，再執行測試。如果測試因此失敗，就稱這個 mutant 被 killed；如果仍通過，稱為 survived。此處的「殺死」指測試發現差異，不是修好了程式。

本專案的八個手工 mutant 各對應具體風險：

| Mutant | 刻意改壞的行為 | 對應測試重點 |
|---|---|---|
| M1 | 無欄名時丟掉第一筆資料 | `headers=False` 的資料完整性 |
| M2 | 無欄名時忽略 `skip_lines` | 說明列不應變成資料 |
| M3 | 改寫補齊條件，但不改變可觀察行為 | 等價性分析 |
| M4 | 短列補 `None`，不是空字串 | 每格內容與型態 |
| M5 | 丟掉所有欄位為空的資料列 | 空白行與空值資料列的區別 |
| M6 | 匯出時漏掉欄名 | 匯出後表格完整性 |
| M7 | 匯出時漏掉最後一筆 | 邊界資料列完整性 |
| M8 | 略過說明列後不再正確補齊短列 | `skip_lines` 與 ragged rows 的組合 |

M3 是 equivalent mutant：程式文字不同，但在這個固定基準的控制流程下結果相同。`i < skip_lines` 的紀錄已經被略過；`i == skip_lines` 時若為欄名就不進入補齊，若為第一筆無欄名資料則表寬仍為零。兩個補齊條件的差別不會改變輸出。它應保留為等價性證據，並從有效 mutation score 的分母排除。

有效 mutation score 定義為：

```text
被測試發現的非等價 mutants 數 / 可有效執行的非等價 mutants 數
```

測試程式啟動失敗、patch 套用失敗、沒有收集到測試或逾時，都不代表測試發現了程式錯誤，必須獨立分類，不能計入 killed。

## 5. 實驗結果與證據

### 5.1 原始提交所保存的歷史結果

以下數字來自專案既有紀錄，環境標記為 Linux、Python 3.13.18、Tablib `b6a75dc`。

| 指標 | 上游原測試 | 加入本專題測試 |
|---|---:|---:|
| CSV 分支覆蓋率 | 100% | 歷史摘要記為 100% |
| 八個手工 mutants 被發現 | 3/8 | 7/8 |
| 排除 M3 後的有效比例 | 3/7，42.9% | 7/7，100% |

歷史基準紀錄另記錄 upstream 全套為 188 passed、1 skipped，CSV 子集為 19 passed；早期新增測試為 136 passed。這些是各次保存時點的結果，不應拿來當作目前測試檔的固定數量。來源：[基準輸出](../results/baseline_20261111.txt)、[mutation 表格](../results/mutation_20261121.md)。

新增抓到的 M1、M2、M5、M8，分別對應無欄名、跳過紀錄、空值列與短列補齊的風險。結論應限定為「這組手工設計的七個非等價錯誤」，不能推論成所有 CSV 錯誤都能被發現。

### 5.2 本次修正後的重跑結果

本次於 2026-11-27 使用 Windows、Python 3.11.3 重跑。固定基準完整 SHA 為 `b6a75dcbe01cc42b3fd45ae5005901e2639fa7a7`，依賴版本見 [鎖版紀錄](../requirements-validation-py311.txt)。

| 項目 | 本次結果 | 原始證據 |
|---|---|---|
| 上游全部測試 | 188 passed、1 skipped，另 4 subtests passed | [log](../results/validation_20261127/upstream.log) |
| 上游 CSV 子集與覆蓋率 | 19 passed，CSV 分支覆蓋率 100% | [log](../results/validation_20261127/csv_coverage.log) |
| 本專題 CSV 測試 | 154 passed、13 skipped、1 xfailed | [log](../results/validation_20261127/project.log) |
| 工具自身回歸測試 | 39 passed | [最終 log](../results/tooling_final_20261127.log) |
| 手工 mutation | 原測試 3/7 → 原測試＋本專題 7/7 | [摘要及逐項證據](../results/mutation_20261127/report.md) |
| 精簡 upstream 提案 | baseline 6 passed，且 M1/M2/M5/M8 均 killed | [結果](../results/proposal_20261127/results.json) |
| PR #647 指定原始快照 | 4 個本專題測試失敗，BLOCKED | [原始快照報告](../results/after_change/rerun-pr647-raw-20261127/report.md) |
| 同快照加既有修補 patch | 本專題 165 passed、1 skipped、2 xfailed，READY | [修補後報告](../results/after_change/rerun-pr647-fixed-20261127/report.md) |

這次 mutation 實驗沒有 invalid、error 或 timeout。八個 mutants 逐項結果與歷史紀錄一致，M3 依已審查 patch hash 確認等價，從分母排除。這是使用修正後工具重新取得的證據。

baseline 的 13 skips 為只適用 widest-row 行為的測試；1 xfail 為 skip_lines 的既有文件語意問題。修補後的 2 xfails 包含該問題與 COR-2。跳過與預期失敗不算 passed；本次沒有新增 skip 或 xfail 來掩蓋實驗失敗。

兩個 PR 快照的 minimal E2E 均為 **29 pass、0 fail、11 preexisting、1 not_run**。最後一項是明確排除的既有語料缺陷。原始快照的空白標題問題由單元測試擋下，說明 E2E 沒有新增失敗仍不足以取代單元測試。修補後 READY 代表本次機械檢查通過，不代表 COR-2 已解決或上游已接受修補。

實跑另發現語料 filtered fetch 缺少 promisor remote 設定，以及 Windows autocrlf 會更改 CSV 引號內的換行。這兩項已修正並加入離線 Git 整合測試。首次下載不完整的報告保存在各 label 的 attempts 子目錄，未當成成功；根目錄保存修正後的最終結果。

本次執行的是 Windows/Python 3.11 與 minimal E2E。未重跑 mutmut（Windows 不支援 fork）、Linux/macOS 或 Python 3.13 的 CI，這些既有數字仍屬歷史結果。新機械驗證沒有重新執行歷史 LLM reviewers。更完整的變更與可複製命令見 [本次改動 README](../README_CHANGES.md)。

## 6. 專案如何運作

```text
固定 Tablib 版本
    ├─ 原有測試與 CSV coverage → 基準結果
    ├─ 本專題案例與 Hypothesis → 檢查欄名及資料
    └─ 逐一套用 M1–M8
          ├─ 原測試
          └─ 原測試＋本專題測試 → mutation 對照、log、JUnit

針對一個變更
    prepare → evidence → verify → check → E2E → report
```

一般測試回答「資料正不正確」；mutation 實驗回答「測試能不能抓到刻意植入的錯誤」。After-change 流程則比較 base 與 head，收集測試、review 與實際應用的證據，再判定變更是否符合放行條件。

E2E 包含 csv-spectrum 的 CSV 邊界語料、Pollock 的污染資料，以及 django-import-export 將 CSV 載入資料庫再匯出的流程。這些證據補足小型單元測試，但不能保證所有真實 CSV 都受支援。

| 路徑 | 新接手的人應該看什麼 |
|---|---|
| `tests/test_csv_matrix.py` | 案例輸入、預期欄名、預期資料與四種 oracle |
| `tests/test_csv_properties.py` | Hypothesis 生成範圍與 round-trip 性質 |
| `mutants/` | 八個故意改壞程式的 patch |
| `scripts/` | 建立環境、基準測試與 mutation 實驗入口 |
| `after_change/ac.py` | 證據收集、檢查與放行邏輯 |
| `after_change/e2e/` | 固定語料版本與下游應用檢查 |
| `tests_tooling/` | 實驗工具自身的回歸測試 |
| `results/` | 歷史與本次實驗證據 |

## 7. 本次為什麼要修工具

審查發現，舊流程存在三種假成功的可能：pytest 沒有啟動成功且沒有 JUnit 檔時，`check` 仍可能回報 pass；必要 review 或 E2E 結果缺少時，總報告仍可能顯示 READY；`--strict` 遇到 INCOMPLETE 也會正常結束。Mutation runner 另把所有非零結束碼都當作 killed，無法區分斷言失敗與測試環境出錯。

本次修正的原則是讓「成功」需要正面證據：確認測試程序完成、產生有效報告、實際執行測試，且必要階段結果齊全。缺少證據要顯示未完成或工具錯誤；已知資料集缺陷則用明確的排除規則留下理由。Mutation 實驗在獨立 worktree 執行，保留各次輸出，並讓錯誤狀態影響程式結束碼。

工具回歸測試會針對「pytest 不存在」「沒有收集到測試」「報告遺失」「patch 無法套用」等情況驗證失敗路徑。它們驗證的是實驗工具，不能取代真正的 CSV 測試。詳細變更見 [本次改動 README](../README_CHANGES.md)。

## 8. PR #647 的案例與貢獻界線

原始專案對 PR #647 的特定快照做過比較。該變更嘗試將每列補到最寬列，卻讓開頭空白行的輸入產生虛構欄名。例如 `\na,b\n1,2\n` 在基準中應保留 `headers=None`；該快照卻產生空字串欄名。專案保存了修補 patch，並新增 C30–C32 檢查。

另一個案例是 `H\nA,B,C\n`：若補出的欄名都是空字串，轉成字典時重複 key 可能覆蓋資料。原始紀錄將它列為待維護者決定的設計問題，並以 strict xfail 保留。不能因整體測試通過，就宣稱這個資料遺失問題已解決。

本次準備的 upstream PR 聚焦 M1、M2、M5、M8 對應的既有語意測試，避免把課程工具、LLM review 流程或未定規格一起送入上游。PR 草稿見 [Upstream PR](upstream_pr.md)。專案內的 patch、草稿與實驗都不等同於上游已接受或合併的貢獻。

## 9. 新成員如何開始

先閱讀本報告第 1–4 節，再看 C02、C06、C08、C11 四個案例。接著用專案 README 的環境建立步驟安裝固定基準，先跑未修改版本的測試，再跑 mutation 實驗；不要直接在正在開發的 Tablib checkout 上手動覆蓋 mutant。

Windows PowerShell 可依序建立獨立環境（前提是已安裝 Git 與 Python；從本專案根目錄執行）：

```powershell
New-Item -ItemType Directory -Force work
git clone https://github.com/jazzband/tablib work/tablib
git -C work/tablib checkout b6a75dc
python -m venv work/venv
work/venv/Scripts/python.exe -m pip install -e work/tablib -r work/tablib/tests/requirements.txt -r requirements.txt
work/venv/Scripts/python.exe -m pytest -q tests
python scripts/run_mutants.py --tablib work/tablib --python work/venv/Scripts/python.exe --output-dir results/mutation_local
```

上述 clone 適用第一次建立環境；已存在的 checkout 不需重複 clone。每次實驗必須使用新的結果目錄，runner 會拒絕覆蓋既有目錄。若要對照本次結果，需再使用本次實驗所保存的依賴版本，而非假設未鎖版安裝得到完全相同的環境。

Linux/macOS 可先執行 `./scripts/setup.sh`，再使用：

```bash
work/venv/bin/python -m pytest -q tests
python3 scripts/run_mutants.py --tablib work/tablib --python work/venv/bin/python --output-dir results/mutation_local
```

工具本身的測試可從專案根目錄執行：

```console
python -m unittest discover -s tests_tooling -v
```

Windows 可使用 Python 版 mutation runner，無須依賴 Bash 啟動腳本；完整路徑與參數以 `python scripts/run_mutants.py --help` 為準。Linux/macOS 的既有 Shell 入口保留為相容入口。結果應檢查完整摘要與環境紀錄，不只看終端最後一行。

## 10. 限制與下一步

手工 mutants 是依風險設計的小樣本，可能偏向測試作者已知的問題。下一輪可由未參與寫測試的成員獨立設計 mutants，或補充自動 mutation 的人工分類，避免用同一份思路同時設計題目與答案。

目前較寬資料列的測試仍會依實際行為切換規格，存在退回舊行為也可能通過的盲點；後續應改由測試設定指定 baseline 或 widest-row 契約。E2E 的 `preexisting` 分類也仍需進一步區分結果改善或惡化，不能僅憑 base/head 都失敗就斷言沒有新影響。

本次工具回歸測試、手工 mutation 與固定 baseline 上的 upstream 測試提案驗證已完成。下一步是向上游提交範圍明確的測試 PR，並在提交當時的目標 branch 重跑必要檢查。Demo 操作稿見 [示範流程](demo.md)。
