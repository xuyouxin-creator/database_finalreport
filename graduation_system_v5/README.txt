畢業學分系統 V5
五個主要介面；歷年修課紀錄整合至課程與抵免管理。
依原始修課學期分組、搜尋、展開及收合；保留原有 CRUD 與篩選。
統計依目前篩選，取得學分未去重；預計修習及退選不計入修習學分。
資料庫結構不變，既有 graduation_db 不需重建或重新執行建表.sql。
Ubuntu：cd ~/graduation_system_v5；source ~/graduation_system_v3/.venv/bin/activate；python app.py（各自執行）。
Windows：沿用既有 Python 虛擬環境，進入 V5 資料夾執行 app.py。
本包僅含程式、SQL 與說明，不含舊版報告及虛擬環境。

V5：新增及修改使用同一表單；課程及紀錄同一交易儲存。外系完全不採計的正學分課程不占等效群組；部分採計仍占用。總覽保留摘要，詳細資訊見完整審核。
