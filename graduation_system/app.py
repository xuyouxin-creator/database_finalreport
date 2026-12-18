
import tkinter as tk
from tkinter import ttk, messagebox
import importlib
from db import connect


# =========================================
# 系統主程式
# =========================================

class GraduationApp:

    def __init__(self, root):
        self.root = root
        self.root.title("大學生畢業學分審核與修課規劃系統")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 650)
        self.root.configure(bg="#F4F6F9")

        # 目前選擇的學生
        self.student_id = None
        self.student_name = None

        # 目前選擇的功能
        self.current_page = None

        # 系統功能名稱及對應的 Python 模組
        self.pages = {
            "畢業進度總覽": "dashboard",
            "學生基本資料": "student",
            "課程與抵免管理": "courses",
            "畢業門檻設定": "requirements",
            "歷年修課紀錄": "history",
            "未來修課規劃": "planning",
            "完整畢業審核": "audit"
        }

        # 儲存左側功能按鈕
        self.nav_buttons = {}

        # 設定介面風格
        self.setup_style()

        # 啟動時先選擇學生
        self.show_student_selector()


    # =====================================
    # 設定介面風格
    # =====================================

    def setup_style(self):

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "TButton",
            font=("Noto Sans CJK TC", 11),
            padding=8
        )

        style.configure(
            "TLabel",
            font=("Noto Sans CJK TC", 11),
            background="#F4F6F9"
        )

        style.configure(
            "Treeview",
            font=("Noto Sans CJK TC", 10),
            rowheight=32
        )

        style.configure(
            "Treeview.Heading",
            font=("Noto Sans CJK TC", 11, "bold")
        )


    # =====================================
    # 清除目前主視窗內容
    # =====================================

    def clear_window(self):

        for widget in self.root.winfo_children():
            widget.destroy()


    # =====================================
    # 學生檔案選擇介面
    # =====================================

    def show_student_selector(self):

        self.clear_window()

        self.student_id = None
        self.student_name = None
        self.current_page = None

        container = tk.Frame(
            self.root,
            bg="#F4F6F9"
        )
        container.pack(
            fill="both",
            expand=True,
            padx=100,
            pady=70
        )

        tk.Label(
            container,
            text="畢業學分審核與修課規劃系統",
            font=("Noto Sans CJK TC", 24, "bold"),
            bg="#F4F6F9",
            fg="#243447"
        ).pack(pady=(0, 10))

        tk.Label(
            container,
            text="請選擇學生檔案，或建立新的學生檔案",
            font=("Noto Sans CJK TC", 12),
            bg="#F4F6F9",
            fg="#64748B"
        ).pack(pady=(0, 30))

        # 建立學生清單
        self.student_tree = ttk.Treeview(
            container,
            columns=("name", "school", "department"),
            show="headings",
            selectmode="browse",
            height=10
        )

        self.student_tree.heading("name", text="學生姓名")
        self.student_tree.heading("school", text="學校")
        self.student_tree.heading("department", text="科系")

        self.student_tree.column(
            "name", width=150, anchor="center"
        )

        self.student_tree.column(
            "school", width=250, anchor="center"
        )

        self.student_tree.column(
            "department", width=250, anchor="center"
        )

        self.student_tree.pack(fill="both", expand=True)

        # 雙擊學生檔案即可進入系統
        self.student_tree.bind(
            "<Double-1>",
            lambda event: self.open_student()
        )

        # 下方操作按鈕
        button_frame = tk.Frame(
            container,
            bg="#F4F6F9"
        )
        button_frame.pack(pady=25)

        ttk.Button(
            button_frame,
            text="進入系統",
            command=self.open_student
        ).pack(side="left", padx=8)

        ttk.Button(
            button_frame,
            text="新增學生",
            command=self.create_student
        ).pack(side="left", padx=8)

        ttk.Button(
            button_frame,
            text="重新整理",
            command=self.load_students
        ).pack(side="left", padx=8)

        ttk.Button(
            button_frame,
            text="離開系統",
            command=self.root.destroy
        ).pack(side="left", padx=8)

        # 讀取資料庫中的學生資料
        self.load_students()


    # =====================================
    # 讀取學生清單
    # =====================================

    def load_students(self):

        # 清除原本的學生清單
        for item in self.student_tree.get_children():
            self.student_tree.delete(item)

        try:

            with connect() as conn:
                with conn.cursor() as cur:

                    cur.execute("""
                        SELECT student_id,
                               student_name,
                               school,
                               department
                        FROM students
                        ORDER BY student_id
                    """)

                    students = cur.fetchall()

            # 將學生資料加入清單
            for student in students:

                self.student_tree.insert(
                    "",
                    "end",
                    iid=str(student["student_id"]),
                    values=(
                        student["student_name"],
                        student["school"],
                        student["department"]
                    )
                )

        except Exception as e:

            messagebox.showerror(
                "資料庫錯誤",
                f"無法讀取學生資料：\n{e}"
            )


    # =====================================
    # 選擇學生並進入系統
    # =====================================

    def open_student(self):

        selected = self.student_tree.selection()

        if not selected:

            messagebox.showwarning(
                "提醒",
                "請先選擇學生檔案。"
            )

            return

        # 取得選擇的學生編號及姓名
        self.student_id = int(selected[0])

        values = self.student_tree.item(
            selected[0],
            "values"
        )

        self.student_name = values[0]

        # 建立系統主介面
        self.show_main_window()


    # =====================================
    # 新增學生檔案
    # =====================================

    def create_student(self):

        try:

            module = importlib.import_module("student")

            # 呼叫 student.py 的新增學生視窗
            module.create_student_dialog(
                self.root,
                self.load_students
            )

        except ModuleNotFoundError as e:

            if e.name == "student":

                messagebox.showinfo(
                    "系統提示",
                    "學生資料管理功能尚在開發中。"
                )

            else:

                messagebox.showerror(
                    "載入錯誤",
                    str(e)
                )

        except Exception as e:

            messagebox.showerror(
                "系統錯誤",
                str(e)
            )


    # =====================================
    # 建立系統主介面
    # =====================================

    def show_main_window(self):

        self.clear_window()

        self.nav_buttons = {}

        # 左側功能選單
        self.sidebar = tk.Frame(
            self.root,
            bg="#243447",
            width=230
        )

        self.sidebar.pack(
            side="left",
            fill="y"
        )

        self.sidebar.pack_propagate(False)

        # 右側主要區域
        self.main_area = tk.Frame(
            self.root,
            bg="#F4F6F9"
        )

        self.main_area.pack(
            side="right",
            fill="both",
            expand=True
        )

        # 左側系統名稱
        tk.Label(
            self.sidebar,
            text="畢業學分審核\n與修課規劃系統",
            font=("Noto Sans CJK TC", 16, "bold"),
            bg="#243447",
            fg="white",
            justify="center"
        ).pack(pady=30)

        # 顯示目前學生
        self.student_label = tk.Label(
            self.sidebar,
            text=f"目前學生：{self.student_name}",
            font=("Noto Sans CJK TC", 11),
            bg="#243447",
            fg="#CBD5E1"
        )

        self.student_label.pack(pady=(0, 20))

        # 建立七個功能按鈕
        for page_name in self.pages:

            button = tk.Button(
                self.sidebar,
                text=page_name,
                font=("Noto Sans CJK TC", 12),
                bg="#243447",
                fg="white",
                activebackground="#496783",
                activeforeground="white",
                relief="flat",
                bd=0,
                anchor="w",
                padx=20,
                pady=13,
                cursor="hand2",
                command=lambda name=page_name:
                    self.switch_page(name)
            )

            button.pack(fill="x", padx=10, pady=2)

            self.nav_buttons[page_name] = button

        # 左側底部操作按鈕
        bottom_frame = tk.Frame(
            self.sidebar,
            bg="#243447"
        )

        bottom_frame.pack(
            side="bottom",
            fill="x",
            pady=20
        )

        tk.Button(
            bottom_frame,
            text="切換學生",
            font=("Noto Sans CJK TC", 11),
            bg="#3C5066",
            fg="white",
            relief="flat",
            pady=10,
            command=self.show_student_selector
        ).pack(fill="x", padx=15, pady=5)

        tk.Button(
            bottom_frame,
            text="離開系統",
            font=("Noto Sans CJK TC", 11),
            bg="#3C5066",
            fg="white",
            relief="flat",
            pady=10,
            command=self.root.destroy
        ).pack(fill="x", padx=15, pady=5)

        # 右側上方標題區域
        header = tk.Frame(
            self.main_area,
            bg="white",
            height=70
        )

        header.pack(fill="x")
        header.pack_propagate(False)

        self.page_title = tk.Label(
            header,
            text="",
            font=("Noto Sans CJK TC", 20, "bold"),
            bg="white",
            fg="#243447"
        )

        self.page_title.pack(
            side="left",
            padx=25,
            pady=15
        )

        # 右側功能內容區域
        self.content = tk.Frame(
            self.main_area,
            bg="#F4F6F9"
        )

        self.content.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=20
        )

        # 預設顯示畢業進度總覽
        self.switch_page("畢業進度總覽")


    # =====================================
    # 切換功能介面
    # =====================================

    def switch_page(self, page_name):

        self.current_page = page_name

        # 清除右側原本的功能內容
        for widget in self.content.winfo_children():
            widget.destroy()

        # 更新右側標題
        self.page_title.config(text=page_name)

        # 更新左側按鈕顏色
        for name, button in self.nav_buttons.items():

            if name == page_name:
                button.config(bg="#496783")
            else:
                button.config(bg="#243447")

        # 取得對應的 Python 模組名稱
        module_name = self.pages[page_name]

        try:

            # 動態載入功能模組
            module = importlib.import_module(module_name)

            # 呼叫各功能模組的 show_page 函式
            module.show_page(
                self.content,
                self.student_id
            )

        except ModuleNotFoundError as e:

            if e.name == module_name:

                tk.Label(
                    self.content,
                    text=f"{page_name}\n\n功能開發中",
                    font=("Noto Sans CJK TC", 18),
                    bg="#F4F6F9",
                    fg="#64748B"
                ).pack(expand=True)

            else:

                messagebox.showerror(
                    "模組載入錯誤",
                    str(e)
                )

        except Exception as e:

            messagebox.showerror(
                "功能載入錯誤",
                f"{page_name}載入失敗：\n{e}"
            )


# =========================================
# 啟動系統
# =========================================

if __name__ == "__main__":

    root = tk.Tk()

    app = GraduationApp(root)

    root.mainloop()
