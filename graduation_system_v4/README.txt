畢業學分系統 V4
五個主要介面；歷年修課紀錄整合至課程與抵免管理。
依原始修課學期分組、搜尋、展開及收合；保留原有 CRUD 與篩選。
統計依目前篩選，取得學分未去重；預計修習及退選不計入修習學分。
資料庫結構不變，既有 graduation_db 不需重建或重新執行建表.sql。
Ubuntu：cd ~/graduation_system_v4；source ~/graduation_system_v3/.venv/bin/activate；python app.py（各自執行）。
Windows：沿用既有 Python 虛擬環境，進入 V4 資料夾執行 app.py。
本包僅含程式、SQL 與說明，不含舊版報告及虛擬環境。
