畢業學分系統 V3
六個主要介面；移除獨立未來修課規劃及學期修課上限管理。
課程與抵免管理仍可新增預計修習課程，完整畢業審核仍提供實際與預估結果。
修改 app.py、student.py、dashboard.py；移除 planning.py。其餘 Python 與建表 SQL 沿用 V2。
保留 semesters.credit_limit 欄位以相容既有資料庫，但不再使用。
既有 graduation_db 不需重建；全新資料庫才執行建表.sql。
Windows：若使用 D:\graduation 的環境，將本資料夾放入該目錄後，PowerShell 執行：
cd D:\graduation\graduation_system_v3
..\.venv\Scripts\python.exe app.py
先確認 PostgreSQL 已啟動。Ubuntu：啟用原本 .venv，進入本資料夾，執行 python app.py。
測試：Python 3.10 語法檢查、模組依賴及畢業學期推算檢查；實際 GUI 與 PostgreSQL 操作仍需驗證。
