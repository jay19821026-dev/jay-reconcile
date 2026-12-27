# 單一 EXE 驗收

製作人 Jay｜2026-12-27

Code review：單檔資源從 PyInstaller 解壓縮位置載入；UI／CLI 共用核心；僅綁定 127.0.0.1，使用動態連接埠；關閉啟動視窗會停止服務。windowed EXE 沒有標準錯誤輸出，因此 HTTP handler 已停用預設終端機日誌，避免請求時崩潰。

實測：直接執行 outputs/JayReconcile.exe，測試子程序移除 PATH 中的 Python，移除 PYTHONHOME/PYTHONPATH；程式成功獨立啟動。EXE API 六種情境全部通過；Chromium 實際操作 EXE 服務，上傳、對帳、交易與狀態搜尋、無結果搜尋、完整 CSV 下載與行號驗證、相符結果及零差異下載均通過。品牌與製作人資訊已以瀏覽器斷言驗證。無 JavaScript 錯誤。

環境：Windows 11 x64。尚未在全新 VM 或其他 Windows 版本驗證；EXE 未數位簽章。
