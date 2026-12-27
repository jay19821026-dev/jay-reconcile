# Jay Reconcile｜門市結算逐筆對帳

製作人 **Jay**。提供 Windows 單一 EXE，可免費試跑，無需安裝 Python。

## Windows 使用方式

從本儲存庫 Releases 下載 `Jay-Reconcile-Standalone.zip`，完整解壓縮後雙擊 `JayReconcile.exe`。程式會開啟本機操作頁面；使用期間請保留啟動視窗。

選擇門市 `store.csv` 與結算 `settlement.csv` → 開始對帳 → 搜尋交易或異常狀態 → 下載差異 CSV。搜尋僅篩選畫面，下載仍包含全部差異。資料只在本機處理。

## 資料格式與規則

兩份 CSV 均使用 UTF-8，可含 BOM，欄位如下：

```text
business_date,store_id,terminal_id,order_id,transaction_id,type,original_order_id,amount,payment_method,currency
```

`type` 為 SALE 或 REFUND；銷售金額正數、退款負數。以營業日、門市、機台、幣別及 transaction_id 組合逐筆核對。

可辨識漏列／多列、重複鍵、金額錯置、原訂單不符、跨日待確認、支付方式不符及缺少識別碼。任何差異或待確認均判為不通過，不以筆數或淨額相等代替逐筆確認。

## 說明與驗證

### 行號與結果解讀

- CSV 行號為紀錄結束的實體行號；欄位含換行時，不一定是起始行。
- 營業日、門市、機台、幣別等必要鍵缺漏或格式無效會停止處理。transaction_id 缺漏是例外：不自動配對，銷售列 MISSING_TRANSACTION_ID、退款列 UNVERIFIED_ORIGINAL_ORDER；退款缺 original_order_id 亦列待人工確認。
- 已配對紀錄 side=both：line 為門市行號、other_line 為結算行號；單邊漏列／多列只有該端行號。
- 差異數代表異常項目數，同一交易可能有多項，並非不重複交易數。
- 摘要金額以字串保留精度；多幣別淨額未分組，不可當作單一財務總額。任一差異或待確認即 passed=false。
- UI 搜尋只篩選畫面，下載一律包含全部差異。

- [解題邏輯](SOLUTION.md)
- [Code review](CODE_REVIEW.md)
- [EXE 驗收紀錄](EXE驗收.md)
- [EXE 操作說明](EXE說明.md)

已於 Windows 11 x64 執行六種情境與 Chromium 上傳、對帳、搜尋、CSV 下載測試；尚未於其他 Windows 版本驗證。EXE 未數位簽章。

## 原始碼執行

純 Python 標準庫版本，命令列與本機 UI 皆可使用。

Windows：先解壓縮全部檔案，再雙擊 `start.cmd`。使用期間請保留啟動視窗；關閉視窗即停止服務。不要只雙擊 ui/index.html，也不要直接在壓縮檔內啟動。

命令列：`python reconcile.py --store store.csv --settlement settlement.csv --out-csv diff_report.csv --out-json summary.json`

UI：`python app.py`，再開啟 `http://127.0.0.1:8765`。CSV 送至本機 Python 程式處理，不送外部服務。關閉終端機即可停止服務。

搜尋只篩選畫面；下載報告包含全部差異。差異筆數表示異常項目數，同一交易可能有多項異常。

核心測試：`python test_suite.py`（標準庫）。瀏覽器驗收：`python test_browser.py`（僅開發測試需 Playwright 與 Chromium，日常使用不需要）。

對帳鍵為 `(business_date, store_id, terminal_id, currency, transaction_id)`。任何差異都會使結果不通過。
