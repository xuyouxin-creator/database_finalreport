
import tkinter as tk
from tkinter import ttk, messagebox

from db import connect
from courses import (
    get_records,
    get_semester_id,
    semester_name,
    record_dialog
)

from audit import calculate_audit


BG = "#F4F6F9"
FG = "#243447"
FONT = ("Noto Sans CJK TC", 11)

DEFAULT_CREDIT_LIMIT = 25


# =========================================
# 取得學生資料
# =========================================

def get_student(student_id):

    with connect() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT *
                FROM students
                WHERE student_id = %s
            """, (student_id,))

            student = cur.fetchone()

    if student is None:
        raise ValueError("找不到學生資料。")

    return student


# =========================================
# 取得預計畢業學期
# =========================================

def get_graduation_semester(student):

    year = student["graduation_year"]
    semester = student["graduation_semester"]

    if year is None or semester is None:

        year = (
            student["current_year"]
            + student["study_duration"]
            - student["current_grade"]
        )

        semester = 2

    return year, semester


# =========================================
# 產生未來學期
# =========================================

def generate_semesters(student, include_summer=False):

    start = (
        student["current_year"],
        student["current_semester"]
    )

    end = get_graduation_semester(student)

    if end < start:
        raise ValueError(
            "預計畢業學期早於目前學期，"
            "請先修改學生基本資料。"
        )

    semesters = []

    for year in range(start[0], end[0] + 1):

        terms = [1, 2, 3] if include_summer else [1, 2]

        for semester in terms:

            current = (year, semester)

            if start <= current <= end:

                semesters.append(current)

    return semesters


# =========================================
# 未來修課規劃主介面
# =========================================

class PlanningPage:

    def __init__(self, parent, student_id):

        self.parent = parent
        self.student_id = student_id

        self.student = get_student(student_id)

        self.semester_map = {}

        self.semester_var = tk.StringVar()
        self.limit_var = tk.StringVar()

        self.include_summer = tk.BooleanVar(
            value=False
        )

        tk.Label(
            parent,
            text="安排未來修課學期及預計修習課程。",
            font=FONT,
            bg=BG,
            fg="#64748B"
        ).pack(anchor="w", pady=(0, 10))

        # =================================
        # 學期選擇區域
        # =================================

        controls = tk.Frame(parent, bg=BG)
        controls.pack(fill="x", pady=10)

        tk.Label(
            controls,
            text="規劃學期",
            font=FONT,
            bg=BG
        ).grid(row=0, column=0, padx=5, pady=5)

        self.semester_combo = ttk.Combobox(
            controls,
            textvariable=self.semester_var,
            state="readonly",
            width=15
        )

        self.semester_combo.grid(
            row=0, column=1, padx=5
        )

        self.semester_combo.bind(
            "<<ComboboxSelected>>",
            lambda event: self.load()
        )

        ttk.Checkbutton(
            controls,
            text="顯示暑修學期",
            variable=self.include_summer,
            command=self.load_semesters
        ).grid(row=0, column=2, padx=10)

        tk.Label(
            controls,
            text="學期學分上限",
            font=FONT,
            bg=BG
        ).grid(row=1, column=0, padx=5, pady=10)

        ttk.Entry(
            controls,
            textvariable=self.limit_var,
            width=15
        ).grid(row=1, column=1, padx=5)

        ttk.Button(
            controls,
            text="儲存上限",
            command=self.save_limit
        ).grid(row=1, column=2, padx=5)

        # =================================
        # 學期學分統計
        # =================================

        summary = tk.Frame(parent, bg=BG)
        summary.pack(fill="x", pady=10)

        self.current_label = self.create_card(
            summary, "目前修課學分"
        )

        self.planned_label = self.create_card(
            summary, "預計修習學分"
        )

        self.remaining_label = self.create_card(
            summary, "剩餘可安排學分"
        )

        self.warning = tk.Label(
            parent,
            text="",
            font=FONT,
            bg=BG,
            fg="#B91C1C"
        )

        self.warning.pack(anchor="w", pady=5)

        # =================================
        # 操作按鈕
        # =================================

        buttons = tk.Frame(parent, bg=BG)
        buttons.pack(fill="x", pady=5)

        for text, command in [
            ("新增規劃課程", self.add),
            ("修改課程紀錄", self.edit),
            ("刪除規劃課程", self.delete),
            ("重新整理", self.load)
        ]:

            ttk.Button(
                buttons,
                text=text,
                command=command
            ).pack(side="left", padx=5)

        # =================================
        # 課程表格
        # =================================

        table = tk.Frame(parent, bg=BG)
        table.pack(fill="both", expand=True, pady=10)

        columns = [
            ("status", "修課狀態", 100),
            ("name", "課程名稱", 200),
            ("category", "認列類別", 120),
            ("credits", "修課學分", 90),
            ("recognized", "認列學分", 90),
            ("notes", "備註", 150)
        ]

        self.tree = ttk.Treeview(
            table,
            columns=[c[0] for c in columns],
            show="headings",
            selectmode="browse"
        )

        for key, label, width in columns:

            self.tree.heading(key, text=label)

            self.tree.column(
                key,
                width=width,
                anchor="center",
                stretch=False
            )

        vertical = ttk.Scrollbar(
            table,
            orient="vertical",
            command=self.tree.yview
        )

        horizontal = ttk.Scrollbar(
            table,
            orient="horizontal",
            command=self.tree.xview
        )

        self.tree.configure(
            yscrollcommand=vertical.set,
            xscrollcommand=horizontal.set
        )

        vertical.pack(side="right", fill="y")
        horizontal.pack(side="bottom", fill="x")

        self.tree.pack(fill="both", expand=True)

        self.tree.tag_configure(
            "planned",
            foreground="#496783"
        )

        self.tree.tag_configure(
            "current",
            foreground="#B45309"
        )

        self.tree.tag_configure(
            "passed",
            foreground="#238636"
        )

        self.tree.tag_configure(
            "failed",
            foreground="#B91C1C"
        )

        self.tree.bind(
            "<Double-1>",
            lambda event: self.edit()
        )

        # =================================
        # 整體畢業學分預估
        # =================================

        self.projection_label = tk.Label(
            parent,
            text="",
            font=FONT,
            bg=BG,
            fg=FG,
            justify="left"
        )

        self.projection_label.pack(
            anchor="w", pady=10
        )

        self.load_semesters()


    # =====================================
    # 建立統計卡片
    # =====================================

    def create_card(self, parent, title):

        card = tk.Frame(
            parent,
            bg="white",
            highlightbackground="#E2E8F0",
            highlightthickness=1
        )

        card.pack(
            side="left",
            fill="both",
            expand=True,
            padx=5
        )

        tk.Label(
            card,
            text=title,
            font=FONT,
            bg="white",
            fg="#64748B"
        ).pack(pady=(10, 5))

        value = tk.Label(
            card,
            text="0",
            font=("Noto Sans CJK TC", 24, "bold"),
            bg="white",
            fg=FG
        )

        value.pack(pady=(0, 10))

        return value


    # =====================================
    # 載入可規劃的學期
    # =====================================

    def load_semesters(self):

        try:

            self.student = get_student(
                self.student_id
            )

            semesters = generate_semesters(
                self.student,
                self.include_summer.get()
            )

            # 保留已經存在的規劃學期
            # 避免修改畢業時間後看不到舊規劃
            records = get_records(self.student_id)

            existing = {
                (r["academic_year"], r["semester"])
                for r in records
                if r["status"] == "預計修習"
            }

            semesters = sorted(
                set(semesters) | existing
            )

            self.semester_map = {
                semester_name(year, semester):
                (year, semester)
                for year, semester in semesters
            }

            options = list(self.semester_map)

            self.semester_combo.config(
                values=options
            )

            if self.semester_var.get() not in options:

                self.semester_var.set(
                    options[0] if options else ""
                )

            self.load()

        except Exception as e:

            messagebox.showerror(
                "讀取失敗", str(e)
            )


    # =====================================
    # 讀取學期學分上限
    # =====================================

    def get_limit(self, year, semester):

        with connect() as conn:
            with conn.cursor() as cur:

                cur.execute("""
                    SELECT credit_limit
                    FROM semesters
                    WHERE student_id = %s
                      AND academic_year = %s
                      AND semester = %s
                """, (
                    self.student_id,
                    year,
                    semester
                ))

                result = cur.fetchone()

        if result and result["credit_limit"] is not None:

            return result["credit_limit"]

        return DEFAULT_CREDIT_LIMIT


    # =====================================
    # 儲存學期學分上限
    # =====================================

    def save_limit(self):

        try:

            limit = int(self.limit_var.get())

            if limit < 0:
                raise ValueError(
                    "學分上限不得小於零。"
                )

            selected = self.semester_map.get(
                self.semester_var.get()
            )

            if selected is None:
                raise ValueError("請選擇學期。")

            year, semester = selected

            with connect() as conn:
                with conn.cursor() as cur:

                    semester_id = get_semester_id(
                        cur,
                        self.student_id,
                        year,
                        semester
                    )

                    cur.execute("""
                        UPDATE semesters
                        SET credit_limit = %s
                        WHERE semester_id = %s
                          AND student_id = %s
                    """, (
                        limit,
                        semester_id,
                        self.student_id
                    ))

            self.load()

            messagebox.showinfo(
                "成功",
                "學期學分上限已更新。"
            )

        except ValueError as e:

            messagebox.showwarning(
                "輸入錯誤", str(e)
            )

        except Exception as e:

            messagebox.showerror(
                "儲存失敗", str(e)
            )


    # =====================================
    # 載入選定學期的課程
    # =====================================

    def load(self):

        try:

            selected = self.semester_map.get(
                self.semester_var.get()
            )

            if selected is None:
                return

            year, semester = selected

            limit = self.get_limit(year, semester)

            self.limit_var.set(str(limit))

            records = get_records(self.student_id)

            self.records = [
                r for r in records
                if (
                    r["academic_year"] == year
                    and r["semester"] == semester
                    and r["method"] == "一般修課"
                )
            ]

            for item in self.tree.get_children():
                self.tree.delete(item)

            current_credits = 0
            planned_credits = 0
            completed_credits = 0

            for r in self.records:

                status = r["status"]

                if status == "預計修習":

                    planned_credits += r["credits"]
                    tag = "planned"

                elif status == "修課中":

                    current_credits += r["credits"]
                    tag = "current"

                elif status == "已通過":

                    completed_credits += r["credits"]
                    tag = "passed"

                else:

                    if status == "未通過":
                        completed_credits += r["credits"]

                    tag = "failed"

                recognized = r["recognized_credits"]

                self.tree.insert(
                    "",
                    "end",
                    iid=str(r["record_id"]),
                    values=(
                        status,
                        r["course_name"],
                        r["recognized_category"]
                        or r["category"],
                        r["credits"],
                        (
                            r["credits"]
                            if recognized is None
                            else recognized
                        ),
                        r["notes"] or ""
                    ),
                    tags=(tag,)
                )

            total = (
                current_credits
                + planned_credits
                + completed_credits
            )

            remaining = max(limit - total, 0)

            self.current_label.config(
                text=str(current_credits)
            )

            self.planned_label.config(
                text=str(planned_credits)
            )

            self.remaining_label.config(
                text=str(remaining)
            )

            if total > limit:

                self.warning.config(
                    text=(
                        f"此學期安排 {total} 學分，"
                        f"超過上限 {total - limit} 學分。"
                    )
                )

            else:

                self.warning.config(
                    text=f"本學期共安排 {total} / {limit} 學分",
                    fg=FG
                )

            if total > limit:

                self.warning.config(
                    fg="#B91C1C"
                )

            # 使用統一的畢業學分計算邏輯
            actual = calculate_audit(
                self.student_id,
                projected=False
            )

            projected = calculate_audit(
                self.student_id,
                projected=True
            )

            self.projection_label.config(
                text=(
                    f'目前正式認列：{actual["total"]} 學分\n'
                    f'完成目前及未來規劃後：'
                    f'{projected["total"]} 學分'
                )
            )

        except Exception as e:

            messagebox.showerror(
                "讀取失敗", str(e)
            )


    # =====================================
    # 新增規劃課程
    # =====================================

    def add(self):

        selected = self.semester_map.get(
            self.semester_var.get()
        )

        if selected is None:
            return

        year, semester = selected

        record_dialog(
            self.parent,
            self.student_id,
            self.load_semesters,
            default_year=year,
            default_semester=semester,
            default_status="預計修習"
        )


    # =====================================
    # 取得選取的課程紀錄
    # =====================================

    def get_selected(self):

        selected = self.tree.selection()

        if not selected:

            messagebox.showwarning(
                "提醒",
                "請先選擇課程。"
            )

            return None

        record_id = int(selected[0])

        return next(
            (
                r for r in self.records
                if r["record_id"] == record_id
            ),
            None
        )


    # =====================================
    # 修改規劃或修課狀態
    # =====================================

    def edit(self):

        record = self.get_selected()

        if record is None:
            return

        record_dialog(
            self.parent,
            self.student_id,
            self.load_semesters,
            record_id=record["record_id"]
        )


    # =====================================
    # 刪除尚未修習的規劃
    # =====================================

    def delete(self):

        record = self.get_selected()

        if record is None:
            return

        if record["status"] != "預計修習":

            messagebox.showwarning(
                "無法刪除",
                "本頁只能刪除預計修習的課程。\n"
                "其他紀錄請至課程與抵免管理修改。"
            )

            return

        if not messagebox.askyesno(
            "確認刪除",
            "確定刪除此筆修課規劃嗎？"
        ):
            return

        try:

            with connect() as conn:
                with conn.cursor() as cur:

                    cur.execute("""
                        DELETE FROM course_records
                        WHERE record_id = %s
                          AND student_id = %s
                          AND status = '預計修習'
                    """, (
                        record["record_id"],
                        self.student_id
                    ))

            self.load_semesters()

        except Exception as e:

            messagebox.showerror(
                "刪除失敗", str(e)
            )


# =========================================
# 提供 app.py 呼叫的介面入口
# =========================================

def show_page(parent, student_id):

    PlanningPage(parent, student_id)
