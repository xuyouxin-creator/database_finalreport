import getpass
import psycopg
from psycopg.rows import dict_row

# 資料庫連接設定
DB_HOST = "localhost"
DB_PORT = 5432
DB_NAME = "graduation_db"
DB_USER = "app_user"

# 暫存本次執行的資料庫密碼
_password = None


# 建立資料庫連接
def connect():
    global _password

    # 第一次連接時才要求輸入密碼
    if _password is None:
        _password = getpass.getpass("請輸入資料庫密碼：")

    try:
        conn = psycopg.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=_password,
            row_factory=dict_row
        )

        return conn

    except psycopg.Error:
        # 連接失敗時清除暫存密碼
        _password = None
        raise


# 測試資料庫連接
def test_connection():
    try:
        with connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT current_database(), current_user"
                )

                result = cur.fetchone()

                print("資料庫連接成功！")
                print("資料庫：", result["current_database"])
                print("使用者：", result["current_user"])

        return True

    except psycopg.Error as e:
        print("資料庫連接失敗：", e)
        return False


# 直接執行 db.py 時才進行連接測試
if __name__ == "__main__":
    test_connection()
