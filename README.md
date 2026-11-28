# Final Project — 強化 Tablib 的 CSV 匯入與匯出測試

> 本 repo 由 `conradeleo/2026_test` 的 `final_project/` 資料夾拆出（2026-11-19），保留原 commit 歷史；包含原 PR #1 的 after-change 流程與簡報。

軟體測試期末專題｜**Category 1 — Open Source Testing Contribution**｜組別 3

| 組員 | 學號 |
|---|---|
| 陳宥翔 | 314551089 |
| 陳宥丞 | 315551160 |
| 陳重光 | 314552022 |

受測專案：[jazzband/tablib](https://github.com/jazzband/tablib)，基準 commit **`b6a75dc`**（`ci: require approval for Jazzband uploads (#718)`）
受測單元：`src/tablib/formats/_csv.py`（`CSVFormat.import_set` / `export_set` / `export_stream_set`）

## 一句話目標

CSV「讀得進來」不等於「讀對了」。我們用**有明確權威來源的 oracle** 檢查匯入後的欄名與資料，以及「匯出再讀回」是否不變，並用**刻意植入錯誤（seeded faults）**量化補測前後能抓到的錯誤數。

## 2026-11-27 更新

已修正驗證流程與 mutation runner 的假成功判定，並完成 Windows/Python 3.11 實跑。上游 188 passed、1 skipped；本專題 154 passed、13 skipped、1 xfailed；工具回歸測試 39 passed。排除等價 M3 後，手工 mutation 偵測率重現為 3/7 → 7/7。

- 第一次接觸：閱讀 [整體專案報告](docs/project_report.md) 或 [HTML 閱讀版](docs/project_report.html)。
- 本次修改與重現命令：[README_CHANGES](README_CHANGES.md)。
- 最新證據：[mutation](results/mutation_20261127/report.md)、[PR 原始快照](results/after_change/rerun-pr647-raw-20261127/report.md)、[修補後](results/after_change/rerun-pr647-fixed-20261127/report.md)。
- 交付準備：[upstream PR 草稿](docs/upstream_pr.md)、[Demo](docs/demo.md)。PR 尚未提交。

以下 Week 10 結果與原交付物清單保留作歷史脈絡，不代表本次測試數或新的 upstream 接受狀態。

## 歷史量測結果（Week 10，2026-11-11）

| 指標 | 補測前（upstream 原有 19 個 CSV 測試） | 補測後（+ 本專題測試） |
|---|---|---|
| `_csv.py` branch coverage | **100 %** | 100 % |
| 植入錯誤被抓到 | **3 / 8** | **7 / 8**（剩下 1 個是 equivalent mutant） |
| 測試數 | 19 | 19 + 136 |

> 重點：覆蓋率早已 100 %，但「`headers=False` 會吃掉第一筆資料」這種錯誤原本完全抓不到。覆蓋率只證明程式碼被執行過，不證明結果被檢查過——這就是本專題要補的洞。詳見 [`results/`](results/) 與 [`docs/findings.md`](docs/findings.md)。

## 文件導覽

| 文件 | 內容 | 對應評分項目 |
|---|---|---|
| [`docs/execution_plan.md`](docs/execution_plan.md) | 第 9–16 週執行計畫、分工、Issue/PR 流程、每週進度報告 | Project Execution & Collaboration 18 % |
| [`docs/test_strategy.md`](docs/test_strategy.md) | **Test Strategy Document**：等價類劃分、邊界值、風險評估、測試案例設計 | Report（Test Strategy 必備章節） |
| [`docs/oracles.md`](docs/oracles.md) | 四種 oracle（spec / round-trip / differential / metamorphic）與其權威來源 | Technical Depth 25 % |
| [`docs/tools.md`](docs/tools.md) | 工具選擇與用途：tox、pytest、pytest-cov、Hypothesis、seeded faults、mutmut、GitHub Actions | Technical Depth 25 % |
| [`docs/findings.md`](docs/findings.md) | 基準測試觀察、已發現的行為疑點、與 upstream 現有 PR 的關係 | Impact & Challenge 10 % |
| [`docs/after_change_flow.md`](docs/after_change_flow.md) | **After-change flow**：Review（3 reviewers + verifier）→ Fix（單一 editor）→ E2E（真實 CSV 語料 + 真實應用），四種狀態 pass/fail/preexisting/not_run | Technical Depth、Impact |
| [`progress/`](progress/) | 每週進度報告（Week 9–15） | Progress Report |
| [`slides/progress_20261117.md`](slides/progress_20261117.md)（[PDF](slides/progress_20261117.pdf)） | 進度簡報：所有檔案、已解決的問題、剩下給組員的工作 A–K | Demo、組內分工 |

## 目錄結構

```
tablib-csv-testing/
├── README.md
├── requirements.txt          # pytest, pytest-cov, hypothesis
├── docs/                     # 計畫與策略文件
├── tests/
│   ├── test_csv_matrix.py    # 32 個案例 × 4 種 oracle（可直接移植到 upstream）
│   ├── test_csv_properties.py# Hypothesis 隨機表格 round-trip（僅留在本 repo）
│   └── conftest.py
├── mutants/                  # M1–M8 植入錯誤 patch（實驗分支用）
├── after_change/             # Review → Fix → E2E 流程（ac.py、E2E 語料設定、finding schema）
├── scripts/
│   ├── setup.sh              # clone tablib@b6a75dc + venv
│   ├── run_baseline.sh       # upstream 全套測試 + CSV branch coverage
│   └── run_mutants.sh        # 每個 mutant：原測試 vs 原測試+我們的測試
├── results/                  # 每次執行的輸出（commit 進來當證據）
├── progress/                 # 週報
├── slides/                   # 進度簡報（Marp Markdown + PDF）
└── work/                     # (gitignored) tablib checkout 與 venv
```

## 如何重現

```bash
./scripts/setup.sh            # 下載 tablib 並固定在 b6a75dc
. work/venv/bin/activate
./scripts/run_baseline.sh     # → results/baseline_<date>.txt
python -m pytest tests        # 我們的測試（對未修改的 tablib 應全綠）
./scripts/run_mutants.sh      # → results/mutation_<date>.md
```

### 對任一變更執行 after-change flow

```bash
./after_change/setup_tools.sh && . work/venv-tools/bin/activate   # 工具環境（不含 tablib）
python after_change/ac.py all --label pr647 --head pull/647/merge  # machine-only：evidence→verify→check→E2E→report
# 含 LLM reviewers / verifier / fixer：在 Claude Code 中執行 /after-change pull/647/merge pr647
```

結果在 `results/after_change/<label>/report.md`。已執行：[PR #647](results/after_change/pr647/report.md)（READY，找到並修正 1 個 bug、1 個待維護者決定）、[植入錯誤 M1](results/after_change/m1/report.md)（BLOCKED）。

CI：`.github/workflows/tests.yml` 在每次 push / PR 時於 Python 3.11 與 3.13 上跑上述三個步驟，並把 `results/` 上傳成 artifact；`.github/workflows/after-change.yml` 執行 Review → E2E → Report（strict 模式在 BLOCKED 或 INCOMPLETE 時失敗）。

## 交付物對照（評分標準 Required Deliverables）

- [x] GitHub Repository：本 repo（程式、測試、文件、結果）
- [ ] Project Management Evidence：Issues / PR / 每位組員 commit（流程見 `docs/execution_plan.md` §4）
- [ ] Final Report（含 Test Strategy Document 章節，草稿源自 `docs/test_strategy.md`）
- [ ] Upstream PR 到 jazzband/tablib（Week 14）
- [ ] Demo（Week 16）
