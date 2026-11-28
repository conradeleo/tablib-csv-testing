# After-change flow：Review → Fix → E2E

> 2026-11-27：新增必要證據檢查、verified-meta.json 與來源指紋。strict 模式僅 READY 可 exit 0；缺少必要資料為 INCOMPLETE。最新實跑與命令見 [本次改動](../README_CHANGES.md)。下方 2026-11-17 實驗為歷史紀錄。

每當 tablib 的 CSV 程式碼有變更（upstream PR、我們自己的修改、或是 master 往前走），用同一套流程判斷「這個變更能不能進」。設計來自課堂投影片 *Review, fix, then test the final code*，並依本專題的情況具體化。

```
            ┌──────────── 1 · REVIEW（全部唯讀）───────────┐
 prepare →  │ evidence（確定性）→ 3 reviewers 平行 → verifier → verify（執行 repro）│
            └───────────────────────────────────────────────┘
                                    │ 只有 confirmed 的 finding 往下
                                    ▼
                  2 · FIX（唯一 editor）→ check（build + test 一次）
                                    │
                                    ▼
                  3 · E2E（最終程式碼；真實檔案 + 真實應用；base vs head）
                                    │
                                    ▼
                               report.md → READY / BLOCKED / INCOMPLETE
```

| 檔案 | 用途 |
|---|---|
| `after_change/ac.py` | 編排器：`prepare / evidence / verify / check / e2e / report / all` |
| `after_change/e2e/run_e2e.py`、`corpora.json` | E2E 檢查與固定版本的語料 |
| `after_change/findings.schema.json` | reviewer finding 與 verifier verdict 的格式 |
| `after_change/equivalent_mutants.json` | 已審查、確認為 equivalent 的 mutant |
| `.claude/agents/fp-*.md` | 3 個 reviewer、verifier、fixer 的 subagent 定義 |
| `.claude/skills/after-change/SKILL.md` | 在 Claude Code 中以 `/after-change <ref>` 執行整個流程 |
| `.github/workflows/after-change.yml` | CI：evidence、選用的 LLM review、E2E 矩陣、報告 |

## 四種狀態

每個檢查都在 **base 與 head 各跑一次**，再分類：

| 狀態 | 條件 | 意義 |
|---|---|---|
| `pass` | head 通過 | 若 base 失敗，另標 *fixed by change* |
| `fail` | head 失敗、base 通過（或是新檢查） | 這個變更造成的回歸 → 擋下 |
| `preexisting` | head、base 都失敗 | 既有問題，不是這次造成，不擋 |
| `not_run` | 無法在此執行 | 工具不支援此平台（mutmut 在 Windows）、語料抓不到、語料本身有錯 |

`preexisting` 是這個流程最重要的設計：沒有它，任何 E2E 語料上的既有缺陷（例如 Pollock 的多列標題）都會讓每個變更都失敗，大家很快就會忽略紅燈。

## Stage 1 · Review

**Evidence（確定性、無 LLM）**：`ac.py evidence`

| 證據 | 工具 | 給哪位 reviewer |
|---|---|---|
| upstream 全部測試 + 我們的測試，base vs head 逐一比對 | pytest + JUnit XML | correctness |
| `_csv.py` 的 mutation，只回報「變更函式中、base 沒有的」存活 mutant | mutmut 3.8.1 | completeness |
| 變更行的 branch coverage | diff-cover 11 + pytest-cov | completeness |
| 變更檔案「新增」的 lint 問題 | ruff 0.17 | refactor |

這些證據會自動變成 *machine findings*，所以**沒有 API key 的 CI 也能跑完整流程**（只是少了 LLM reviewer）。

**3 reviewers + verifier（Claude Code subagents）**

| Agent | 工具 | 問的問題 |
|---|---|---|
| `fp-correctness-reviewer` | Read, Grep, Glob | 哪個具體 CSV 輸入會讓 head 產生錯的表？ |
| `fp-completeness-reviewer` | Read, Grep, Glob | 變更引入的哪個行為沒有被任何測試釘住？ |
| `fp-refactor-reviewer` | Read, Grep, Glob | 死碼、重複、不必要的複雜度、記憶體/API 副作用 |
| `fp-verifier` | Read, Grep, Glob | 逐一嘗試**推翻** finding：追蹤程式、是否為預期行為、是否重複、repro 是否錯誤 |

- Reviewer 透過 frontmatter 的 `tools:` 限制為唯讀，**永遠不會修改它們評斷的程式碼**。
- 每個 finding 必須附可執行的 `repro`。`ac.py verify` 在 base 與 head 的 sandbox 中實際執行：
  - correctness：repro 在正確程式上 exit 0 → head 失敗才算 `confirmed`；base 也失敗則為 `preexisting`
  - completeness：repro 本身就是要補的測試 → 在 head 通過才算 `confirmed`
  - 無 repro 的 refactor 建議 → `advisory`（不阻擋）
- 所以 LLM 只負責「提出假設」，**判決由執行結果決定**。

## Stage 2 · Fix

- 只有一個 editor（`fp-fixer` 或主 session），避免多個 agent 同時改同一處。
- 規則：修 root cause、刪除修完後的死碼、每個 confirmed repro 都變成永久測試案例、最後 `ac.py check` **只跑一次**。
- 修改分兩處：tablib 程式碼 → head worktree（產生 `suggested_fix.patch` 可回饋給 upstream）；我們的測試 → `tests/`。
- 需要維護者決定的設計問題記為 `deferred`，用 `xfail(strict=True)` 釘住，在報告中列出但不阻擋。

## Stage 3 · E2E

在**修好後的最終程式碼**上執行，三類「真實」輸入：

| Suite | 來源 | Oracle |
|---|---|---|
| `spectrum` | [csv-spectrum](https://github.com/maxogden/csv-spectrum)（BSD-2，固定 commit `d30e80f`）：12 個 RFC 4180 邊界檔 | 附帶的預期 JSON |
| `pollock` | [Pollock](https://github.com/HPI-Information-Systems/Pollock)（MIT，VLDB 2023，固定 commit `bd2a646`）：從 24.5 萬個公開 CSV 歸納出的污染類型 | 附帶的 clean 版本 + 載入參數；同時記錄 cell agreement |
| `downstream` | [django-import-export](https://github.com/django-import-export/django-import-export) 4.4.5：真實應用經由 tablib 把 CSV 匯入資料庫再匯出 | 資料庫中的實際列 |

- `minimal`：目前平台、24 個 Pollock 檔。`full`：CI 加上 Windows 與 macOS runner，Pollock 擴充到 69 個檔。
- 每個 worktree 有自己的 sandbox（cwd、TMP、Hypothesis DB），且 tablib 只從該 worktree 匯入，因此多個 label 可同時測試。

## 實測結果（2026-11-17）

| 變更 | Review | Fix | E2E（minimal, Linux） | 判定 |
|---|---|---|---|---|
| **upstream PR #647**（以最寬列補齊 ragged CSV）| 10 個 LLM finding + 3 個 machine finding → verifier 推翻 3 個 → repro 確認 6 個 | 5 個修正、1 個 deferred；mutation 存活者只剩已文件化的 equivalent | 29 pass、0 fail、11 preexisting、1 not_run；django-import-export 的「尾逗號」案例由 fail 變 pass | **READY**（1 個問題待維護者回答） |
| **植入錯誤 M1**（`headers=False` 吃掉第一列）| 27 個回歸 confirmed（machine only） | check fail | `pollock/file_no_header` fail（83 → 82 列） | **BLOCKED** |

PR #647 中被找到並以 repro 確認的兩個實際缺陷：

1. **COR-1**：檔案第一行（標題位置）是空行時，PR 會產生假標題 `['', '']`（master 為 `None`），`.dict` 因此遺失資料。已修正（`suggested_fix.patch`）並加上 C30–C32。
2. **COR-2**：資料列比標題寬 2 格以上時，補出的標題全是 `''`，`.dict` / JSON 匯出會靜默丟掉欄位。這是設計選擇，列為 deferred，由 strict xfail 測試釘住。

被 verifier 推翻的例子也有價值：CMP-4 的 repro 斷言的正是 COR-1 指出的錯誤行為；如果沒有 verifier，fixer 會把 bug 寫成測試永久鎖住。

## 為什麼這樣設計

1. **LLM 提出、執行判決**：課堂投影片中的 oracle 分成確定性程式與 LLM-as-judge。CSV 有唯一正確答案，因此 reviewer 的意見必須轉成 repro 由程式判定。LLM 用在它擅長的地方，也就是想到人沒想到的輸入（空白標題行、兩格以上的寬列）。
2. **Reviewer 唯讀、只有一個 editor**：評斷者不修改被評斷的程式碼，避免「自己出題自己改」。也避免多個 agent 同時編輯造成衝突。
3. **E2E 最後跑、跑在最終程式碼上**：fix 可能引入新問題；在修正前跑 E2E 的結果沒有意義。
4. **base vs head 才能區分回歸與既有問題**：Pollock 上 tablib 本來就有 11 個檔載不對；若不比較 base，每個變更都會被這些既有問題擋下。
5. **mutmut 與手寫植入錯誤互補**：mutmut 的 57 個語法 mutant 中，upstream 測試本來就殺掉 47 個，剩下的多為 equivalent；但我們依風險手寫的 M1、M2、M5、M8 卻全部存活。自動 mutation 量測「語法敏感度」，手寫錯誤量測「領域風險」。
6. **corpus 固定 commit**：base 與 head 必須讀到位元組相同的輸入，報告才可重現。也因此發現 csv-spectrum 的 `.gitattributes`（`eol=crlf`）必須先 checkout，否則 `*_crlf.csv` 會變成 LF。另外它的 `location_coordinates` 預期值本身有誤，標為 `not_run` 並記錄原因。

## 限制

- Fix 階段在 CI 中不自動執行（CI 不該自行改碼）；需要本機的 Claude Code 或組員執行。
- LLM reviewer 在 CI 需要 `ANTHROPIC_API_KEY` 或 `CLAUDE_CODE_OAUTH_TOKEN` secret；沒有時只跑 machine findings。
- mutmut 需要 `fork()`，Windows 上為 `not_run`。
- 預設 E2E 只比對「完全相同」；Pollock 的部分正確以 cell agreement 記錄於細節中，不影響狀態。
