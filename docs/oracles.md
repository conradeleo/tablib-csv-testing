# Test Oracles

Oracle 決定「這個輸出到底對不對」。我們用課堂上的框架描述每個 oracle：**它看到什麼（sees）**、**它的權威來自哪裡（authority）**。原則是：每個案例至少由兩個權威來源不同的 oracle 檢查，避免單一 oracle 本身寫錯時測試仍然綠燈（風險 R9）。

## 總覽

| ID | 名稱 | 類型 | sees | authority | 能抓到的典型錯誤 |
|---|---|---|---|---|---|
| **O1** | Spec oracle | Deterministic code | 第一次匯入後的 `headers` 與每一列 | 規格，寫成手寫預期值 | 漏列、欄名錯、補齊錯（M1, M2, M4, M5, M8） |
| **O2** | Round‑trip oracle | Property / invariant | 第一次匯入的結果 vs 匯出後再匯入的結果 | 不變量：`import(export(x)) == x` | 匯出遺失欄名或列、引號處理不對稱（M6, M7） |
| **O3** | Differential oracle | Reference implementation | 第一次匯入的結果 vs 參考解析器 | 獨立實作：stdlib `csv.reader` + 文件化規則 | 與規格偏離的任何解析差異 |
| **O4** | Metamorphic oracle | Relation between runs | 兩次不同輸入/參數的匯入結果 | 輸入變換與輸出變換之間的關係 | `skip_lines` / `headers` 組合錯位（M1, M2） |
| O5 | Exception oracle | Deterministic code | 是否拋出指定例外 | 目前行為（characterization） | 列過長時的處理改變 |

## O1 — Spec oracle（主要 oracle）

```python
("C02-no-header", "1,Ann\n2,Bob\n", {"headers": False},
 None, [("1", "Ann"), ("2", "Bob")])
```

- **為何需要**：提案中最在意的錯誤（無欄名時漏掉第一筆）只有「明確寫出應該有幾列、每列是什麼」才抓得到。Upstream 現有測試大多比的是「匯出字串 == 再匯出字串」，若匯入少了一列，兩次匯出會一起少，比對仍然相等。
- **權威**：tablib 文件與既有測試所表達的行為。預期值由負責人依規格先寫、另一位組員審查。
- **限制**：預期值是人寫的，可能寫錯 → 由 O3 交叉驗證。

## O2 — Round‑trip oracle

`first = import(text)`；`second = import(first.export())`；斷言 `second == first`（比較欄名與資料，**不比字串**）。

- **為何比資料不比字串**：CSV 文字有許多等價寫法（引號可有可無、`\n` vs `\r\n`），字串比對會因無害差異而失敗，也可能因錯誤剛好對稱而通過。
- **正規化**：CSV 沒有型別，`None` 會變 `''`、`1.5` 會變 `'1.5'`。O2 只套用在「第一次匯入的結果」上（已經全是字串），因此不需要另外正規化。Hypothesis 測試同樣只產生字串。
- **限制**：若匯入與匯出犯同一個對稱錯誤，O2 看不到 → 由 O1 補。

## O3 — Differential oracle

`reference_import()` 用 Python 標準函式庫 `csv.reader` 加上文件化的四條規則（略過 `skip_lines` 筆紀錄 → 取欄名 → 丟空紀錄 → 短列補 `''`）重新實作一次匯入。

- **為何需要**：它是 O1 預期值的「第二意見」。若 O1 與 O3 不一致，代表要嘛規格理解錯、要嘛預期值手誤，兩種都需要在審查時處理。
- **權威**：CSV 文字切分交給 stdlib（被大量使用、行為穩定），tablib 自己的語意則來自文件。
- **限制**：它和受測程式共用 `csv.reader`，所以抓不到 stdlib 本身的問題——這不在本專題範圍。
- **考慮過但沒採用**：`pandas.read_csv`。它預設會做型別推斷、`NaN` 轉換、`skip_blank_lines` 等，需要大量參數才能和 tablib 對齊，差異多半是設計選擇而非錯誤，誤報太多。

## O4 — Metamorphic relations

| 關係 | 輸入變換 | 預期輸出關係 | 鎖定的風險 |
|---|---|---|---|
| MR1 prefix–skip | 在檔首加 n 行雜訊，並設 `skip_lines=n` | 結果與原檔、`skip_lines=0` 相同 | R2 |
| MR2 headers 切換 | 同一檔案 `headers=True` vs `False` | `False` 的第 0 列 = `True` 的欄名；列數多 1 | R1 |
| MR3 換行符 | LF / CRLF / CR | 結果相同 | R7 |

- **為何需要**：MR 不需要知道「正確答案」，只需要知道兩次執行的關係，因此可以套用在**所有**既有案例上，以很少的程式碼放大測試範圍（25 個案例 × 3 種 n）。

## O5 — Exception / characterization

`"a,b\n1,2,3"` 目前拋出 `InvalidDimensions`。這只記錄**目前行為**（標記 `@pytest.mark.characterization`），不送 upstream，因為 open PR #647 正打算改成以最寬列為準。

## 刻意不用的 oracle 類型

| 類型 | 為何不用 |
|---|---|
| Snapshot / golden file（錄下目前輸出當答案） | 權威是「錄下來的那一次輸出」，若錄的當下就有錯會被永久鎖住；upstream 已有 `test_csv_export` 這類字串比對。我們只在 O1 中用「手寫」的預期值。 |
| LLM‑as‑judge | CSV 解析有唯一、可機械判定的正確答案，用確定性程式比對更便宜、可重現，不需要由另一個模型打分。LLM 只用在「產生候選測試」的 AI 實驗中（見 `execution_plan.md` §6），其品質仍由本文件的 oracle 與植入錯誤來評估。 |

## Oracle 的有效性如何驗證

Oracle 自己也可能太弱。我們用**植入錯誤（seeded faults / mutation analysis）**衡量：每個 mutant 若沒有任何 oracle 失敗，就代表 oracle 有盲點。目前結果：原測試 3/8，加上 O1–O4 後 7/8；剩下的 M3 是 equivalent mutant（理由見 `findings.md`）。
