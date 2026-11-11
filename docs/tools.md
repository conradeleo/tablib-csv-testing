# Tools

| 工具 | 用途 | 為何選它 | 何時用 |
|---|---|---|---|
| **tox** | 以 upstream 設定在多個 Python 版本跑測試 | upstream 的 `tox.ini` 就是官方跑法（`py311`–`py315`），用同一套才能保證 PR 在對方 CI 會過 | W9 基準、W15 重跑 |
| **pytest** | 測試執行器；`@pytest.mark.parametrize` 實作測試矩陣 | upstream 已用 pytest；parametrize 讓一個案例一列資料，報告中每個案例有獨立 id（C01…） | 全程 |
| **pytest-cov**（branch） | 量測 `_csv.py` 的 branch coverage | 用來**證明覆蓋率不足以代表測試品質**：基準就已 100 %，卻抓不到 5/8 植入錯誤 | W9、W13 |
| **Seeded faults**（`mutants/*.patch` + `run_mutants.sh`） | 提案中的「實驗分支刻意引入錯誤」 | 每個 patch 對應一個風險（R1–R6），可讀、可重現、可在 Demo 中逐一展示；比全自動 mutation 更能對應到我們要說的故事 | W10 建立、W13 比較 |
| **mutmut**（選用） | 自動產生大量 mutant，補人為盲點 | 手寫 mutant 只會測到我們想得到的錯誤；自動 mutant 可發現沒想到的漏洞。存活者人工分類為「需補測」或「equivalent」 | W13 若時間允許 |
| **Hypothesis** | Property‑based testing：隨機產生表格檢查 round‑trip | 引號、換行、分隔符、空字串、Unicode 的組合太多，手寫無法窮舉；失敗時會自動縮小成最小反例，再收進固定案例 | W12 |
| **GitHub Actions** | 本 repo 的 CI：每次 push/PR 跑 baseline、我們的測試、mutation 比較，上傳 `results/` | 評分要求「CI integration」與可重現性；也作為每週進度報告的客觀紀錄 | W10 起 |
| **GitHub Issues / PR / Projects** | 任務規劃、bug 追蹤、code review | 評分 18 % 直接看 GitHub 活動 | 全程 |
| **pre-commit / ruff** | upstream 的 lint 規則 | 送 upstream PR 前必須通過 `tox -e lint` | W14 |
| **LLM 助手**（選用，AI 主題） | 產生候選單元測試，再用我們的 mutants 評估品質 | 課程建議的 Cat 1 AI 主題；用客觀指標（殺死幾個 mutant、是否有錯誤斷言）而非主觀評價 | W12–13 |

## 依賴放在哪裡

- `final_project/requirements.txt`：pytest、pytest-cov、hypothesis（只在本 repo 使用）。
- 送 upstream 的測試（`test_csv_matrix.py` 移植版）**只依賴 tablib + pytest**，不新增任何依賴，降低維護者審查負擔。Hypothesis 測試不送 upstream。

## 為何不用其他工具

| 工具 | 不用的理由 |
|---|---|
| unittest 風格改寫 | upstream 雖然用 `unittest.TestCase` 類別，但以 pytest 執行；新測試用 pytest 函式 + parametrize 更精簡，且與現有測試共存無衝突 |
| Fuzzer（atheris 等） | 目標是語意正確性而非崩潰；Hypothesis 的 property‑based 方式直接檢查語意，更適合 |
| pandas 作為 oracle | 見 `oracles.md`：預設行為差異太多，誤報高 |
