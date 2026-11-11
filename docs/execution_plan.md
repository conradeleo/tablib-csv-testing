# 執行計畫（Week 9 – 16）

依 `3_proposal.pdf` 展開，並對齊課程評分標準。今天是 Week 10（2026‑11‑11）；Week 9 的基準量測已完成並記錄在 `results/`。

## 1. 三個階段與負責人

依提案「依組員名單順序輪流當負責人」：

| 階段 | 週次 | 負責人（lead） | 交付物 |
|---|---|---|---|
| P1 測試設計與資料 | W9–W10 | 陳宥翔 | 規格與既有測試盤點、測試矩陣、預期結果、Test Strategy 初稿 |
| P2 測試實作與重構 | W11–W12 | 陳宥丞 | 參數化重構、新增迴歸與邊界/組合案例、Hypothesis、本機與 CI 紀錄 |
| P3 成效驗證與交付 | W13–W16 | 陳重光 | 補測前後比較、upstream PR、期末報告、Demo |

Lead 負責拆 Issue、主持週會、寫該週進度報告；**每位組員每週都要有自己的 commit 與至少一次 PR review**（評分看「所有成員」的一致 commit 紀錄）。

## 2. 每週工作

| 週 | 工作 | 產出（可驗證） | 主責 / 協作 |
|---|---|---|---|
| **W9** ✅ | proposal、分工、以 `b6a75dc` 跑 tox/pytest 基準 | `results/baseline_20261111.txt`（188 passed；CSV coverage 100 %） | 全組 |
| **W10** | 盤點 19 個既有 CSV 測試、建立 EP/BVA/風險表、寫 C01–C25 預期值、建立 M1–M8 | `docs/test_strategy.md`、`tests/test_csv_matrix.py`、`mutants/`、`results/mutation_*.md`（3/8 → 7/8） | 宥翔 lead；宥丞審預期值；重光建 CI |
| **W11** | 重構 upstream 5 個重複的 round‑trip 測試為 parametrize（比資料不比字串）；開 upstream issue 詢問 BOM（Q1） | upstream fork 上的重構 branch；重構前後 mutation 結果不得退步 | 宥丞 lead |
| **W12** | 補組合案例（headers × skip × ragged pairwise 已在 W10 草稿，W12 補齊審查意見）；Hypothesis 測試；AI 實驗產生候選測試 | `tests/test_csv_properties.py`、`docs/ai_experiment.md` | 宥丞 lead；重光做 AI 實驗 |
| **W13** | 補測前後比較：手寫 mutants + mutmut 自動 mutants；分類存活者 | `results/mutation_*.md`、存活 mutant 分析表 | 重光 lead |
| **W14** | 重做 upstream 重疊檢查 → 送 upstream PR（見 §5）；回應 review | upstream PR 連結 | 重光 lead；全組回應 review |
| **W15** | 依 upstream review 修改；在乾淨環境從 `setup.sh` 重跑全部；整理報告；Demo 彩排 | `results/final_*`、報告初稿、投影片 | 全組 |
| **W16** | 繳交期末報告與 repo 連結；課堂 Demo | 報告 PDF、Demo | 全組 |

## 3. Demo 腳本（W16，約 5 分鐘）

1. 跑 `run_baseline.sh`：coverage 100 %。
2. `git apply mutants/M1_noheader_drops_first_row.patch`，跑原測試 → 全綠；跑我們的測試 → C02 等紅燈，錯誤訊息直接顯示少了 `('1', 'Ann')`。
3. 跑 `run_mutants.sh`：3/8 → 7/8，解釋 M3 為何 equivalent。
4. 展示 upstream PR 與 review 對話。

## 4. GitHub 專案管理流程（評分 18 %）

**Issues**
- 每週開始時由 lead 依本表建立 Issue，標籤：`phase:P1/P2/P3`、`type:test` / `type:docs` / `type:bug` / `type:infra`，並指派到人。
- 植入錯誤沒被抓到、或發現 tablib 疑似 bug，一律開 `type:bug` Issue 記錄重現步驟。
- 使用 GitHub Projects 看板（Todo / In progress / Review / Done）。

**Branch 與 PR**
- `main` 受保護：不直接 push；每個 Issue 一個 branch，命名 `fp/<issue號>-<簡述>`。
- PR 描述需包含 `Closes #<issue>`、執行指令與結果（貼 `results/` 片段）。
- 至少 1 位**非作者**組員 approve 才能 merge；審查者需檢查預期值是否來自規格而非照抄輸出（R9）。
- CI（`.github/workflows/final_project.yml`）必須綠燈。

**Commit**
- 格式：`fp: <動詞> <內容>`，例如 `fp: add C08 ragged-after-skip case`。
- 小而頻繁；每人每週至少 2 個有實質內容的 commit。

## 5. Upstream 貢獻計畫

| 項目 | 內容 |
|---|---|
| 目標 | 1 個小而聚焦的 PR，較容易被接受（加分項：accepted PR to major OSS） |
| 內容 | 將 `test_csv_matrix.py` 移植進 `tests/test_tablib.py`：C01–C25 的 O1/O2、MR1、MR2；**不含** Hypothesis、characterization（#647 相關）、BOM |
| 拆分 | 若維護者偏好小 PR：PR‑A 新增 `headers=False` / `skip_lines` 組合測試；PR‑B 重構 5 個重複測試 |
| 送出前檢查 | `tox -e py311,py313,lint` 全綠；rebase 到最新 `master`；重做 `findings.md` 重疊檢查；PR 描述附上「原測試殺 3/8 → 7/8」的數據 |
| 若未被接受 | 報告中記錄 review 意見與修改歷程；PR 本身仍是可驗證的貢獻證據 |

## 6. AI‑Assisted 主題（選用，W12–W13）

課程建議 Cat 1 可「用 LLM 產生單元測試並分析品質」。我們的植入錯誤剛好提供客觀評分基準：

1. 只給 LLM `_csv.py` 原始碼與 tablib 文件，要求產生 CSV 匯入匯出測試（記錄 prompt 與模型版本）。
2. 量測：對原程式是否全綠（斷言錯誤率）、殺死幾個 M1–M8、有多少案例是在「照抄目前輸出」。
3. 與我們手寫測試比較，寫入 `docs/ai_experiment.md`。所有 AI 使用另記錄於 `AI_USAGE_LOG.md`（比照 hw1）。

## 7. 每週進度報告

每週在 `progress/weekNN.md` 依 `progress/TEMPLATE.md` 填寫，連結當週 Issues、PR、CI run 與 `results/` 檔案。

## 8. 專案風險

| 風險 | 對策 |
|---|---|
| upstream 回應慢，W16 前 PR 未合併 | W14 第一天就送；評分仍可展示 PR 與 review 過程 |
| upstream 行為在期間改變（#647、#725 合併） | 基準固定 `b6a75dc`；W14 再對最新 `master` 重跑並記錄差異 |
| 組員 commit 不平均 | 每週進度報告列出每人 commit/PR/review 數，lead 週會時調整 |
| 我們的 oracle 寫錯 | 雙 oracle、交叉審查、對未修改程式必須全綠 |
