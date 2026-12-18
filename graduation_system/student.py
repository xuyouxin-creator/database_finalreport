
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from db import connect


BG = "#F4F6F9"
FG = "#243447"
FONT = ("Noto Sans CJK TC", 11)


# =========================================
# 學生資料欄位設定
# =========================================

FIELDS = [
    ("student_name", "學生姓名"),
    ("student_number", "學號（選填）"),
    ("school", "學校名稱"),
    ("department", "科系名稱"),
    ("curriculum_year", "適用課程年度（民國）"),
    ("student_type", "學生身分"),
    ("current_year", "目前學年度（民國）"),
    ("current_semester", "目前學期"),
    ("current_grade", "目前年級"),
    ("study_duration", "標準修業年限"),
    ("graduation_year", "預計畢業學年度"),
    ("graduation_semester", "預計畢業學期")
]


# =========================================
# 取得目前學年度及學期
# =========================================

def get_current_semester():

    today = date.today()

    year = today.year - 1911

    if today.month >= 8:
        return year, 1

    if today.month == 1:
        return year - 1, 1

    return year - 1, 2


# =========================================
# 自動推算預計畢業學期
# =========================================

def calculate_graduation(year, grade, duration):

    graduation_year = year + duration - grade

    return graduation_year, 2


# =========================================
# 查詢學生資料
# =========================================

def get_student(student_id):

    with connect() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT *
                FROM students
                WHERE student_id = %s
            """, (student_id,))

            return cur.fetchone()


# =========================================
# 建立學生資料表單
# =========================================

class StudentForm:

    def __init__(self, parent, student=None):

        self.parent = parent
        self.student = student
        self.variables = {}

        current_year, current_semester = get_current_semester()

        # 新增學生時的預設資料
        defaults = {
            "student_name": "",
            "student_number": "",
            "school": "",
            "department": "",
            "curriculum_year": current_year,
            "student_type": "一般生",
            "current_year": current_year,
            "current_semester": current_semester,
            "current_grade": 1,
            "study_duration": 4,
            "graduation_year": "",
            "graduation_semester": ""
        }

        # 修改學生時讀取原本資料
        if student:
            defaults.update(student)

        # 判斷是否使用自動畢業學期
        self.auto_graduation = tk.BooleanVar(
            value=(
                not student
                or student["graduation_year"] is None
            )
        )

        self.frame = tk.Frame(parent, bg=BG)

        self.frame.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=10
        )

        self.frame.columnconfigure(1, weight=1)
        self.frame.columnconfigure(3, weight=1)

        # 建立所有欄位
        for index, (key, label) in enumerate(FIELDS):

            row = index // 2
            col = (index % 2) * 2

            value = defaults.get(key)

            var = tk.StringVar(
                value="" if value is None else str(value)
            )

            self.variables[key] = var

            tk.Label(
                self.frame,
                text=label,
                font=FONT,
                bg=BG,
                fg=FG
            ).grid(
                row=row,
                column=col,
                sticky="w",
                padx=10,
                pady=12
            )

            # 學生身分下拉選單
            if key == "student_type":

                widget = ttk.Combobox(
                    self.frame,
                    textvariable=var,
                    values=["一般生", "轉學生", "其他"],
                    state="readonly",
                    width=20
                )

            # 學期下拉選單
            elif key in (
                "current_semester",
                "graduation_semester"
            ):

                widget = ttk.Combobox(
                    self.frame,
                    textvariable=var,
                    values=["1", "2"],
                    state="readonly",
                    width=20
                )

            else:

                widget = ttk.Entry(
                    self.frame,
                    textvariable=var,
                    width=22,
                    font=FONT
                )

            widget.grid(
                row=row,
                column=col + 1,
                sticky="ew",
                padx=10,
                pady=12
            )

            # 保存畢業學期欄位
            if key == "graduation_year":
                self.graduation_year_entry = widget

            elif key == "graduation_semester":
                self.graduation_semester_entry = widget

        # 自動推算選項
        ttk.Checkbutton(
            self.frame,
            text="依目前年級及修業年限自動推算畢業學期",
            variable=self.auto_graduation,
            command=self.update_graduation
        ).grid(
            row=6,
            column=0,
            columnspan=4,
            sticky="w",
            padx=10,
            pady=15
        )

        # 自動更新預計畢業學期
        for key in [
            "current_year",
            "current_grade",
            "study_duration"
        ]:

            self.variables[key].trace_add(
                "write",
                self.update_graduation
            )

        self.update_graduation()


    # =====================================
    # 更新預計畢業學期
    # =====================================

    def update_graduation(self, *args):

        if self.auto_graduation.get():

            try:

                year = int(
                    self.variables["current_year"].get()
                )

                grade = int(
                    self.variables["current_grade"].get()
                )

                duration = int(
                    self.variables["study_duration"].get()
                )

                graduation_year, semester = (
                    calculate_graduation(
                        year, grade, duration
                    )
                )

                self.variables["graduation_year"].set(
                    graduation_year
                )

                self.variables["graduation_semester"].set(
                    semester
                )

            except ValueError:

                self.variables["graduation_year"].set("")
                self.variables["graduation_semester"].set("")

            self.graduation_year_entry.config(
                state="readonly"
            )

            self.graduation_semester_entry.config(
                state="disabled"
            )

        else:

            self.graduation_year_entry.config(
                state="normal"
            )

            self.graduation_semester_entry.config(
                state="readonly"
            )


    # =====================================
    # 驗證及取得表單資料
    # =====================================

    def get_data(self):

        data = {
            key: var.get().strip()
            for key, var in self.variables.items()
        }

        # 必填文字欄位
        for key, label in [
            ("student_name", "學生姓名"),
            ("school", "學校名稱"),
            ("department", "科系名稱")
        ]:

            if not data[key]:
                raise ValueError(f"請輸入{label}。")

        # 限制文字長度
        limits = {
            "student_name": 50,
            "student_number": 30,
            "school": 100,
            "department": 100
        }

        for key, limit in limits.items():

            if len(data[key]) > limit:
                raise ValueError(
                    f"{dict(FIELDS)[key]}不得超過{limit}字。"
                )

        # 數字欄位驗證
        for key in [
            "curriculum_year",
            "current_year",
            "current_semester",
            "current_grade",
            "study_duration",
            "graduation_year",
            "graduation_semester"
        ]:

            try:
                data[key] = int(data[key])

            except ValueError:
                raise ValueError(
                    f"{dict(FIELDS)[key]}必須為整數。"
                )

            if data[key] <= 0:
                raise ValueError(
                    f"{dict(FIELDS)[key]}必須大於零。"
                )

        if data["student_type"] not in [
            "一般生", "轉學生", "其他"
        ]:
            raise ValueError("請選擇學生身分。")

        if data["current_semester"] not in [1, 2]:
            raise ValueError("目前學期必須為1或2。")

        if data["graduation_semester"] not in [1, 2]:
            raise ValueError("畢業學期必須為1或2。")

        current = (
            data["current_year"],
            data["current_semester"]
        )

        graduation = (
            data["graduation_year"],
            data["graduation_semester"]
        )

        if graduation < current:
            raise ValueError(
                "預計畢業學期不得早於目前學期，"
                "延畢學生請取消自動推算並手動設定。"
            )

        # 選填欄位
        if not data["student_number"]:
            data["student_number"] = None

        # 自動推算時不儲存固定畢業學期
        if self.auto_graduation.get():

            data["graduation_year"] = None
            data["graduation_semester"] = None

        return data


# =========================================
# 新增學生視窗
# =========================================

def create_student_dialog(parent, on_success):

    dialog = tk.Toplevel(parent)

    dialog.title("新增學生檔案")
    dialog.geometry("900x540")
    dialog.minsize(850, 500)
    dialog.configure(bg=BG)
    dialog.transient(parent)
    dialog.grab_set()

    tk.Label(
        dialog,
        text="建立新的學生檔案",
        font=("Noto Sans CJK TC", 18, "bold"),
        bg=BG,
        fg=FG
    ).pack(pady=15)

    form = StudentForm(dialog)

    def save():

        try:

            data = form.get_data()

            with connect() as conn:
                with conn.cursor() as cur:

                    cur.execute("""
                        INSERT INTO students (
                            student_name,
                            student_number,
                            school,
                            department,
                            curriculum_year,
                            student_type,
                            current_year,
                            current_semester,
                            current_grade,
                            study_duration,
                            graduation_year,
                            graduation_semester
                        )
                        VALUES (
                            %s, %s, %s, %s,
                            %s, %s, %s, %s,
                            %s, %s, %s, %s
                        )
                    """, tuple(
                        data[key] for key, label in FIELDS
                    ))

            messagebox.showinfo(
                "成功",
                "學生檔案建立成功。",
                parent=dialog
            )

            dialog.destroy()
            on_success()

        except ValueError as e:

            messagebox.showwarning(
                "輸入錯誤",
                str(e),
                parent=dialog
            )

        except Exception as e:

            messagebox.showerror(
                "資料庫錯誤",
                str(e),
                parent=dialog
            )

    buttons = tk.Frame(dialog, bg=BG)
    buttons.pack(pady=15)

    ttk.Button(
        buttons,
        text="建立學生檔案",
        command=save
    ).pack(side="left", padx=10)

    ttk.Button(
        buttons,
        text="取消",
        command=dialog.destroy
    ).pack(side="left", padx=10)


# =========================================
# 學生基本資料主介面
# =========================================

def show_page(parent, student_id):

    try:

        student = get_student(student_id)

        if not student:
            raise ValueError("找不到學生資料。")

    except Exception as e:

        messagebox.showerror(
            "讀取失敗",
            str(e)
        )

        return

    tk.Label(
        parent,
        text="管理學生基本資料與預計畢業學期",
        font=FONT,
        bg=BG,
        fg="#64748B"
    ).pack(anchor="w", pady=(0, 15))

    form = StudentForm(parent, student)

    # 儲存修改
    def save():

        try:

            data = form.get_data()

            with connect() as conn:
                with conn.cursor() as cur:

                    cur.execute("""
                        UPDATE students
                        SET student_name = %s,
                            student_number = %s,
                            school = %s,
                            department = %s,
                            curriculum_year = %s,
                            student_type = %s,
                            current_year = %s,
                            current_semester = %s,
                            current_grade = %s,
                            study_duration = %s,
                            graduation_year = %s,
                            graduation_semester = %s
                        WHERE student_id = %s
                    """, tuple(
                        data[key] for key, label in FIELDS
                    ) + (student_id,))

                    if cur.rowcount != 1:
                        raise ValueError("找不到學生資料。")

            messagebox.showinfo(
                "成功",
                "學生基本資料已更新。"
            )

        except ValueError as e:

            messagebox.showwarning(
                "輸入錯誤",
                str(e)
            )

        except Exception as e:

            messagebox.showerror(
                "儲存失敗",
                str(e)
            )

    # 重新讀取資料
    def reload():

        for widget in parent.winfo_children():
            widget.destroy()

        show_page(parent, student_id)

    buttons = tk.Frame(parent, bg=BG)
    buttons.pack(pady=20)

    ttk.Button(
        buttons,
        text="儲存修改",
        command=save
    ).pack(side="left", padx=10)

    ttk.Button(
        buttons,
        text="重新整理",
        command=reload
    ).pack(side="left", padx=10)
