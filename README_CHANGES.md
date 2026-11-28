# 本次改動與驗證結果

更新日期：2026-11-27（Asia/Taipei）。本次依據原始 ZIP 修正驗證工具的假成功判定與 mutation 實驗的錯誤分類，實際重跑後保存新證據，並準備 upstream 測試提案與 Demo。原始歷史結果完整保留。

新接手專案請先閱讀 [整體專案報告](docs/project_report.md)；本文件著重本次修改、驗證方式與交付內容。

## 修正內容

### 驗證流程必須有完成證據

`after_change/ac.py` 不再以「失敗清單是空的」推論成功。每個 pytest 程序都檢查結束碼、有效 JUnit、實際執行數與 collection/setup/teardown errors。啟動失敗、沒有報告、零測試、全部跳過或結束碼與 XML 不一致，均不能算通過。

READY 必須同時具備有效 evidence、verification、最終 build/test check，以及 spectrum、pollock、downstream 三個必要 E2E suites。明確的空 findings 清單可以有效，但缺少檔案不可以。只有既有的 `spectrum/location_coordinates` 語料缺陷可依指定 ID 與理由列為允許的 `not_run`。

`report --strict` 與 `all --strict` 對 BLOCKED、INCOMPLETE 都回傳 exit 1；READY 才回傳 0。`check` 本身仍是產生證據的步驟，完整 CI 放行判定由 strict report 負責。

新增 `verified-meta.json` 綁定 evidence 與 verification 的 SHA-256。check/E2E 使用 Git tree 與測試內容指紋比對，避免混用版本；Python 測試內容的 LF/CRLF 差異會正規化，讓跨平台 checkout 可比較。每次重跑清除舊階段輸出；重新 prepare 相同 label 會將舊結果移到 `_archive/`。

### Mutation runner 區分測試失敗與工具失敗

`scripts/run_mutants.py` 為跨平台主入口；原 `run_mutants.sh` 保留為相容入口。baseline 與每個 mutant 都建立新的 detached worktree，結束時只清理該次工作目錄，不修改使用者原 checkout。

先確認未修改 baseline 的兩組測試通過，才進行植入。每個 patch 先做 `git apply --check`；套用失敗為 invalid。僅 pytest exit 1 且 JUnit 有測試 failure、沒有 error 時才算 killed。啟動/收集錯誤、缺少/損壞報告與逾時分別記錄，不計入偵測成功。

每個 mutant 都保留 stdout、stderr、JUnit、patch log、命令與內容 hashes。M3 必須符合已審查 patch hash 才排除為 equivalent。實驗出現 error、invalid、timeout 或非預期存活時會非零結束，且不輸出有效 aggregate score。既有結果目錄拒絕覆蓋。

### 實跑發現並修正的語料取得問題

Git init 後執行 filtered fetch，必須配置 promisor remote，checkout 才能取得延遲下載的 blobs。另將語料 checkout 的 `core.autocrlf=false`、`core.eol=lf` 固定，並保留語料 `.gitattributes` 指定的 CRLF fixtures，避免 Windows 全域設定改變 CSV 引號內換行。新增離線 Git 整合測試驗證這些行為。

第一次下載不完整時的 E2E/report 保存在各新 label 的 `attempts/corpus-download-failure/`，最終結果在 label 根目錄。該次不完整輸出沒有被算成成功。

### CI 與可重現入口

兩個 workflow 加入工具回歸測試；失敗也上傳結果。After-change report job 額外要求 review 與整個 E2E job 成功，避免部分矩陣失敗卻放行。新增 `run_validation.py` 保存基準、coverage、本專題、upstream 提案與工具測試結果；`validate_proposal.py` 單獨驗證精簡提案能抓到 M1/M2/M5/M8。

## 本次實測結果

環境：Windows、Python 3.11.3。基準完整 SHA：`b6a75dcbe01cc42b3fd45ae5005901e2639fa7a7`。依賴版本見 [Python 3.11 實驗鎖版](requirements-validation-py311.txt)。

| 驗證 | 結果 | 證據 |
|---|---|---|
| 上游全部測試 | 188 passed、1 skipped，另 4 subtests passed | [log](results/validation_20261127/upstream.log) |
| 上游 CSV 子集 | 19 passed，CSV 分支覆蓋率 100% | [coverage log](results/validation_20261127/csv_coverage.log) |
| 本專題 CSV 測試 | 154 passed、13 skipped、1 xfailed | [log](results/validation_20261127/project.log) |
| 工具回歸測試 | 39 passed | [最終 log](results/tooling_final_20261127.log) |
| 手工 mutation | 原測試 3/7；加入本專題後 7/7，排除等價 M3 | [摘要](results/mutation_20261127/report.md) |
| 精簡 upstream 提案 | baseline 6 passed；M1/M2/M5/M8 均被偵測 | [逐項結果](results/proposal_20261127/results.json) |
| PR #647 原始指定快照 | 4 個本專題測試失敗，最終 BLOCKED | [報告](results/after_change/rerun-pr647-raw-20261127/report.md) |
| 同快照加既有 suggested fix | 165 passed、1 skipped、2 xfailed；最終 READY | [報告](results/after_change/rerun-pr647-fixed-20261127/report.md) |

兩個 PR 快照的 minimal E2E 最終均為 29 pass、0 fail、11 preexisting、1 明確排除的 not_run。原始快照仍由單元測試擋下，說明 E2E 全部沒有新增失敗也不能取代資料斷言。修補後 READY 只代表本次機械檢查通過；COR-2 重複空欄名造成字典遺失資料的已知設計問題仍由 strict xfail 記錄，未宣稱已修復。

baseline 的 13 skips 對應只適用 widest-row 行為的 12 個案例與一個補欄名測試；1 xfail 是既有 `skip_lines` 文件語意問題。修補後 1 skip 是舊版拒絕寬列的 characterization；2 xfails 是 COR-2 與 skip_lines 問題。此次未新增隱藏失敗的 skip/xfail。

本次沒有執行 Windows 不支援的 mutmut，也沒有重跑 Linux/macOS 或 Python 3.13 CI。原始自動 mutation 與其他平台的數字僅保留作歷史紀錄。39 個工具測試包含新增語料測試；較早的 validation 內 tooling log 記錄的是當時的 37 個測試。

## Windows 重現步驟

以下從專案根目錄執行，首次建立環境使用。所有實驗輸出請使用新的目錄名稱。

```powershell
git clone https://github.com/jazzband/tablib work/tablib
git -C work/tablib checkout b6a75dcbe01cc42b3fd45ae5005901e2639fa7a7
python -m venv work/venv-validation
work/venv-validation/Scripts/python.exe -m pip install -r requirements-validation-py311.txt
# 下游應用依賴會帶入發行版 Tablib；受測程式由各 runner 的 PYTHONPATH 指定。
work/venv-validation/Scripts/python.exe -m pip uninstall -y tablib
work/venv-validation/Scripts/python.exe scripts/run_validation.py --tablib work/tablib --output-dir results/validation_local
work/venv-validation/Scripts/python.exe scripts/run_mutants.py --tablib work/tablib --output-dir results/mutation_local
work/venv-validation/Scripts/python.exe scripts/validate_proposal.py --tablib work/tablib --output-dir results/proposal_local
```

Linux/macOS 可使用既有 setup.sh 與 Shell 入口；跨平台 Python runner 的參數相同。這份鎖版記錄是本次 Windows/Python 3.11 環境，其他 Python 版本應另驗證依賴相容性。

重跑歷史 PR 快照時，使用完整 SHA，勿以移動中的 PR ref 取代：

```powershell
work/venv-validation/Scripts/python.exe after_change/ac.py all --label local-pr647-raw --base b6a75dcbe01cc42b3fd45ae5005901e2639fa7a7 --head 83da0b5362ec66e4fa3217efc13f02325157e3c3 --strict
# 上一個命令預期 exit 1 / BLOCKED。以下加入保存的修補 patch：
work/venv-validation/Scripts/python.exe after_change/ac.py all --label local-pr647-fixed --base b6a75dcbe01cc42b3fd45ae5005901e2639fa7a7 --head 83da0b5362ec66e4fa3217efc13f02325157e3c3 --head-patch results/after_change/pr647/suggested_fix.patch --strict
```

## PR 與 Demo 交付

- [英文 PR 草稿](docs/upstream_pr.md)：只提出 6 個既有行為測試。
- [可套用的 upstream patch](upstream/csv-import-regressions.patch) 與 [測試檔](upstream/tests/test_csv_import_regressions.py)。
- [約 7 分鐘 Demo 操作稿](docs/demo.md)，可使用已保存的 log 現場解說。
- [整體專案報告](docs/project_report.md) 與 HTML 閱讀版，從 CSV/Tablib 基礎到實驗方法與限制。

上述 PR 為本地草稿，尚未發送至 GitHub。測試提案已對固定 baseline 驗證；送出前仍須在當時的目標 branch 檢查重複案例與貢獻規範。本次沒有變更第 3、4 項審查建議的規格自動切換與 preexisting 分類語意，已列在整體報告的後續工作。
