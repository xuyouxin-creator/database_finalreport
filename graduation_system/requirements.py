
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from db import connect


BG = "#F4F6F9"
FG = "#243447"
FONT = ("Noto Sans CJK TC", 11)


# =========================================
# 畢業學分門檻欄位
# =========================================

CREDIT_FIELDS = [
    ("total_credits", "畢業總學分"),
    ("common_required", "共同必修"),
    ("general_education", "通識課程"),
    ("professional_required", "專業必修"),
    ("professional_elective", "專業選修"),
    ("external_required", "外系必修"),
    ("external_elective", "外系選修"),
    ("external_credit_limit", "外系學分認列上限")
]


# =========================================
# 共用：驗證學分
# =========================================

def validate_credits(value, allow_empty=False):

    value = value.strip()

    if not value and allow_empty:
        return None

    try:
        credits = int(value)

    except ValueError:
        raise ValueError("學分必須為整數。")

    if credits < 0:
        raise ValueError("學分不得小於零。")

    return credits


# =========================================
# 第一個分頁：畢業學分門檻
# =========================================

class CreditRequirementsPage:

    def __init__(self, parent, student_id):

        self.parent = parent
        self.student_id = student_id
        self.variables = {}

        tk.Label(
            parent,
            text="請依學校及科系的畢業規定設定學分門檻。",
            font=FONT,
            bg=BG,
            fg="#64748B"
        ).pack(anchor="w", padx=20, pady=15)

        form = tk.Frame(parent, bg=BG)
        form.pack(fill="x", padx=20)

        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        # 建立學分輸入欄位
        for index, (key, label) in enumerate(CREDIT_FIELDS):

            row = index // 2
            col = (index % 2) * 2

            var = tk.StringVar()

            self.variables[key] = var

            tk.Label(
                form,
                text=label,
                font=FONT,
                bg=BG,
                fg=FG
            ).grid(
                row=row,
                column=col,
                sticky="w",
                padx=10,
                pady=18
            )

            ttk.Entry(
                form,
                textvariable=var,
                width=15,
                font=FONT
            ).grid(
                row=row,
                column=col + 1,
                sticky="ew",
                padx=10,
                pady=18
            )

        tk.Label(
            parent,
            text=(
                "留空：尚未設定門檻。\n"
                "輸入0：該項目不要求最低學分。\n"
                "外系學分認列上限留空：尚未設定上限；"
                "輸入0：不認列外系學分。"
            ),
            font=FONT,
            bg=BG,
            fg="#64748B",
            justify="left",
            wraplength=700
        ).pack(anchor="w", padx=30, pady=15)

        buttons = tk.Frame(parent, bg=BG)
        buttons.pack(pady=20)

        ttk.Button(
            buttons,
            text="儲存門檻設定",
            command=self.save
        ).pack(side="left", padx=10)

        ttk.Button(
            buttons,
            text="重新整理",
            command=self.load
        ).pack(side="left", padx=10)

        self.load()


    # 讀取畢業門檻
    def load(self):

        try:

            with connect() as conn:
                with conn.cursor() as cur:

                    cur.execute("""
                        SELECT *
                        FROM graduation_requirements
                        WHERE student_id = %s
                    """, (self.student_id,))

                    result = cur.fetchone()

            for key, label in CREDIT_FIELDS:

                value = result[key] if result else None

                self.variables[key].set(
                    "" if value is None else str(value)
                )

        except Exception as e:

            messagebox.showerror(
                "讀取失敗",
                str(e)
            )


    # 儲存畢業門檻
    def save(self):

        try:

            data = {}

            for key, label in CREDIT_FIELDS:

                try:

                    data[key] = validate_credits(
                        self.variables[key].get(),
                        allow_empty=True
                    )

                except ValueError as e:

                    raise ValueError(f"{label}：{e}")

            # 畢業總學分必須大於零
            if data["total_credits"] is not None:

                if data["total_credits"] == 0:

                    raise ValueError(
                        "畢業總學分必須大於零。"
                    )

            with connect() as conn:
                with conn.cursor() as cur:

                    cur.execute("""
                        INSERT INTO graduation_requirements (
                            student_id,
                            total_credits,
                            common_required,
                            general_education,
                            professional_required,
                            professional_elective,
                            external_required,
                            external_elective,
                            external_credit_limit
                        )
                        VALUES (
                            %s, %s, %s,
                            %s, %s, %s,
                            %s, %s, %s
                        )
                        ON CONFLICT (student_id)
                        DO UPDATE SET
                            total_credits =
                                EXCLUDED.total_credits,
                            common_required =
                                EXCLUDED.common_required,
                            general_education =
                                EXCLUDED.general_education,
                            professional_required =
                                EXCLUDED.professional_required,
                            professional_elective =
                                EXCLUDED.professional_elective,
                            external_required =
                                EXCLUDED.external_required,
                            external_elective =
                                EXCLUDED.external_elective,
                            external_credit_limit =
                                EXCLUDED.external_credit_limit
                    """, (self.student_id,) + tuple(
                        data[key]
                        for key, label in CREDIT_FIELDS
                    ))

            messagebox.showinfo(
                "成功",
                "畢業學分門檻已儲存。"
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


# =========================================
# 第二個分頁：通識領域設定
# =========================================

class GeneralEducationPage:

    def __init__(self, parent, student_id):

        self.parent = parent
        self.student_id = student_id
        self.selected_id = None

        self.area_name = tk.StringVar()
        self.required_credits = tk.StringVar()

        tk.Label(
            parent,
            text="依照學校規定，自行新增通識領域及最低學分。",
            font=FONT,
            bg=BG,
            fg="#64748B"
        ).pack(anchor="w", padx=20, pady=15)

        # 輸入區域
        form = tk.Frame(parent, bg=BG)
        form.pack(fill="x", padx=20, pady=5)

        tk.Label(
            form,
            text="領域名稱",
            font=FONT,
            bg=BG
        ).grid(row=0, column=0, padx=10, pady=10)

        ttk.Entry(
            form,
            textvariable=self.area_name,
            width=25
        ).grid(row=0, column=1, padx=10)

        tk.Label(
            form,
            text="最低學分",
            font=FONT,
            bg=BG
        ).grid(row=0, column=2, padx=10)

        ttk.Entry(
            form,
            textvariable=self.required_credits,
            width=10
        ).grid(row=0, column=3, padx=10)

        # 操作按鈕
        buttons = tk.Frame(parent, bg=BG)
        buttons.pack(pady=10)

        for text, command in [
            ("新增領域", self.add),
            ("修改領域", self.update),
            ("刪除領域", self.delete),
            ("清除欄位", self.clear)
        ]:

            ttk.Button(
                buttons,
                text=text,
                command=command
            ).pack(side="left", padx=5)

        # 通識領域清單
        table_frame = tk.Frame(parent, bg=BG)

        table_frame.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=10
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=("name", "credits"),
            show="headings",
            selectmode="browse"
        )

        self.tree.heading("name", text="通識領域")
        self.tree.heading("credits", text="最低學分")

        self.tree.column(
            "name", width=350, anchor="center"
        )

        self.tree.column(
            "credits", width=150, anchor="center"
        )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview
        )

        self.tree.configure(
            yscrollcommand=scrollbar.set
        )

        scrollbar.pack(side="right", fill="y")

        self.tree.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.tree.bind(
            "<<TreeviewSelect>>",
            self.select
        )

        self.summary = tk.Label(
            parent,
            text="",
            font=FONT,
            bg=BG,
            fg=FG
        )

        self.summary.pack(anchor="w", padx=20, pady=10)

        self.load()


    # 讀取通識領域
    def load(self):

        try:

            with connect() as conn:
                with conn.cursor() as cur:

                    cur.execute("""
                        SELECT area_id,
                               area_name,
                               required_credits
                        FROM general_education_areas
                        WHERE student_id = %s
                        ORDER BY area_id
                    """, (self.student_id,))

                    rows = cur.fetchall()

            for item in self.tree.get_children():
                self.tree.delete(item)

            total = 0

            for row in rows:

                self.tree.insert(
                    "",
                    "end",
                    iid=str(row["area_id"]),
                    values=(
                        row["area_name"],
                        row["required_credits"]
                    )
                )

                total += row["required_credits"]

            self.summary.config(
                text=(
                    f"共 {len(rows)} 個通識領域，"
                    f"各領域最低學分合計：{total} 學分"
                )
            )

            self.clear()

        except Exception as e:

            messagebox.showerror(
                "讀取失敗",
                str(e)
            )


    # 選擇清單中的領域
    def select(self, event=None):

        selected = self.tree.selection()

        if not selected:
            return

        self.selected_id = int(selected[0])

        values = self.tree.item(
            selected[0], "values"
        )

        self.area_name.set(values[0])
        self.required_credits.set(values[1])


    # 清除輸入欄位
    def clear(self):

        self.selected_id = None

        self.area_name.set("")
        self.required_credits.set("")

        selected = self.tree.selection()

        if selected:
            self.tree.selection_remove(*selected)


    # 驗證輸入資料
    def get_data(self):

        name = self.area_name.get().strip()

        if not name:
            raise ValueError("請輸入通識領域名稱。")

        if len(name) > 50:
            raise ValueError("領域名稱不得超過50字。")

        credits = validate_credits(
            self.required_credits.get()
        )

        return name, credits


    # 新增通識領域
    def add(self):

        try:

            name, credits = self.get_data()

            with connect() as conn:
                with conn.cursor() as cur:

                    cur.execute("""
                        INSERT INTO general_education_areas (
                            student_id,
                            area_name,
                            required_credits
                        )
                        VALUES (%s, %s, %s)
                    """, (
                        self.student_id,
                        name,
                        credits
                    ))

            self.load()

        except ValueError as e:

            messagebox.showwarning(
                "輸入錯誤", str(e)
            )

        except Exception as e:

            messagebox.showerror(
                "新增失敗",
                f"請確認領域名稱是否重複。\n{e}"
            )


    # 修改通識領域
    def update(self):

        if self.selected_id is None:

            messagebox.showwarning(
                "提醒",
                "請先選擇要修改的領域。"
            )

            return

        try:

            name, credits = self.get_data()

            with connect() as conn:
                with conn.cursor() as cur:

                    cur.execute("""
                        UPDATE general_education_areas
                        SET area_name = %s,
                            required_credits = %s
                        WHERE area_id = %s
                          AND student_id = %s
                    """, (
                        name,
                        credits,
                        self.selected_id,
                        self.student_id
                    ))

            self.load()

        except ValueError as e:

            messagebox.showwarning(
                "輸入錯誤", str(e)
            )

        except Exception as e:

            messagebox.showerror(
                "修改失敗", str(e)
            )


    # 刪除通識領域
    def delete(self):

        if self.selected_id is None:

            messagebox.showwarning(
                "提醒",
                "請先選擇要刪除的領域。"
            )

            return

        if not messagebox.askyesno(
            "確認刪除",
            "確定要刪除此通識領域嗎？"
        ):
            return

        try:

            with connect() as conn:
                with conn.cursor() as cur:

                    # 確認是否已有課程使用此領域
                    cur.execute("""
                        SELECT COUNT(*) AS count
                        FROM course_records
                        WHERE area_id = %s
                          AND student_id = %s
                    """, (
                        self.selected_id,
                        self.student_id
                    ))

                    result = cur.fetchone()

                    if result["count"] > 0:

                        messagebox.showwarning(
                            "無法刪除",
                            "已有課程使用此領域，"
                            "請先修改相關課程的通識領域。"
                        )

                        return

                    cur.execute("""
                        DELETE FROM general_education_areas
                        WHERE area_id = %s
                          AND student_id = %s
                    """, (
                        self.selected_id,
                        self.student_id
                    ))

            self.load()

        except Exception as e:

            messagebox.showerror(
                "刪除失敗", str(e)
            )


# =========================================
# 第三個分頁：非學分畢業門檻
# =========================================

class NonCreditRequirementsPage:

    def __init__(self, parent, student_id):

        self.parent = parent
        self.student_id = student_id
        self.selected_id = None

        self.name = tk.StringVar()
        self.completed = tk.BooleanVar(value=False)
        self.completion_date = tk.StringVar()
        self.notes = tk.StringVar()

        tk.Label(
            parent,
            text="管理英文能力、專業證照、程式能力等非學分門檻。",
            font=FONT,
            bg=BG,
            fg="#64748B"
        ).pack(anchor="w", padx=20, pady=15)

        form = tk.Frame(parent, bg=BG)
        form.pack(fill="x", padx=20)

        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        tk.Label(
            form,
            text="門檻名稱",
            font=FONT,
            bg=BG
        ).grid(
            row=0, column=0, padx=10, pady=10
        )

        ttk.Entry(
            form,
            textvariable=self.name,
            width=25
        ).grid(
            row=0, column=1,
            sticky="ew", padx=10
        )

        ttk.Checkbutton(
            form,
            text="已完成",
            variable=self.completed,
            command=self.toggle_completed
        ).grid(
            row=0, column=2,
            columnspan=2, padx=10
        )

        tk.Label(
            form,
            text="完成日期",
            font=FONT,
            bg=BG
        ).grid(
            row=1, column=0, padx=10, pady=10
        )

        self.date_entry = ttk.Entry(
            form,
            textvariable=self.completion_date,
            width=20,
            state="disabled"
        )

        self.date_entry.grid(
            row=1, column=1,
            sticky="ew", padx=10
        )

        tk.Label(
            form,
            text="YYYY-MM-DD",
            font=FONT,
            bg=BG,
            fg="#64748B"
        ).grid(
            row=1, column=2,
            columnspan=2
        )

        tk.Label(
            form,
            text="備註",
            font=FONT,
            bg=BG
        ).grid(
            row=2, column=0, padx=10, pady=10
        )

        ttk.Entry(
            form,
            textvariable=self.notes
        ).grid(
            row=2, column=1,
            columnspan=3,
            sticky="ew", padx=10
        )

        # 操作按鈕
        buttons = tk.Frame(parent, bg=BG)
        buttons.pack(pady=10)

        for text, command in [
            ("新增門檻", self.add),
            ("修改門檻", self.update),
            ("刪除門檻", self.delete),
            ("清除欄位", self.clear)
        ]:

            ttk.Button(
                buttons,
                text=text,
                command=command
            ).pack(side="left", padx=5)

        # 門檻清單
        table_frame = tk.Frame(parent, bg=BG)

        table_frame.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=10
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=(
                "name",
                "status",
                "date",
                "notes"
            ),
            show="headings",
            selectmode="browse"
        )

        columns = [
            ("name", "門檻名稱", 200),
            ("status", "完成狀態", 100),
            ("date", "完成日期", 120),
            ("notes", "備註", 200)
        ]

        for key, label, width in columns:

            self.tree.heading(key, text=label)

            self.tree.column(
                key,
                width=width,
                anchor="center"
            )

        self.tree.tag_configure(
            "completed",
            foreground="#238636"
        )

        self.tree.tag_configure(
            "pending",
            foreground="#B45309"
        )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview
        )

        self.tree.configure(
            yscrollcommand=scrollbar.set
        )

        scrollbar.pack(side="right", fill="y")

        self.tree.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.tree.bind(
            "<<TreeviewSelect>>",
            self.select
        )

        self.summary = tk.Label(
            parent,
            text="",
            font=FONT,
            bg=BG,
            fg=FG
        )

        self.summary.pack(anchor="w", padx=20, pady=10)

        self.load()


    # 控制完成日期欄位
    def toggle_completed(self):

        if self.completed.get():

            self.date_entry.config(state="normal")

            if not self.completion_date.get():

                self.completion_date.set(
                    date.today().isoformat()
                )

        else:

            self.completion_date.set("")
            self.date_entry.config(state="disabled")


    # 讀取非學分門檻
    def load(self):

        try:

            with connect() as conn:
                with conn.cursor() as cur:

                    cur.execute("""
                        SELECT *
                        FROM non_credit_requirements
                        WHERE student_id = %s
                        ORDER BY requirement_id
                    """, (self.student_id,))

                    rows = cur.fetchall()

            for item in self.tree.get_children():
                self.tree.delete(item)

            completed_count = 0

            for row in rows:

                completed = row["is_completed"]

                if completed:
                    completed_count += 1

                self.tree.insert(
                    "",
                    "end",
                    iid=str(row["requirement_id"]),
                    values=(
                        row["requirement_name"],
                        "已完成" if completed else "未完成",
                        row["completion_date"] or "",
                        row["notes"] or ""
                    ),
                    tags=(
                        "completed" if completed else "pending",
                    )
                )

            self.summary.config(
                text=(
                    f"已完成：{completed_count} / {len(rows)} 項"
                    f"　尚未完成：{len(rows) - completed_count} 項"
                )
            )

            self.clear()

        except Exception as e:

            messagebox.showerror(
                "讀取失敗", str(e)
            )


    # 選擇非學分門檻
    def select(self, event=None):

        selected = self.tree.selection()

        if not selected:
            return

        self.selected_id = int(selected[0])

        values = self.tree.item(
            selected[0], "values"
        )

        self.name.set(values[0])

        self.completed.set(
            values[1] == "已完成"
        )

        self.completion_date.set(values[2])
        self.notes.set(values[3])

        if self.completed.get():
            self.date_entry.config(state="normal")
        else:
            self.date_entry.config(state="disabled")


    # 清除輸入欄位
    def clear(self):

        self.selected_id = None

        self.name.set("")
        self.completed.set(False)
        self.completion_date.set("")
        self.notes.set("")

        self.toggle_completed()

        selected = self.tree.selection()

        if selected:
            self.tree.selection_remove(*selected)


    # 驗證輸入資料
    def get_data(self):

        name = self.name.get().strip()

        if not name:
            raise ValueError("請輸入門檻名稱。")

        if len(name) > 100:
            raise ValueError("門檻名稱不得超過100字。")

        completed = self.completed.get()
        completion_date = None

        if completed:

            value = self.completion_date.get().strip()

            if value:

                try:

                    completion_date = date.fromisoformat(
                        value
                    )

                except ValueError:

                    raise ValueError(
                        "日期格式必須為 YYYY-MM-DD。"
                    )

                if completion_date > date.today():

                    raise ValueError(
                        "完成日期不得晚於今天。"
                    )

        notes = self.notes.get().strip() or None

        return (
            name,
            completed,
            completion_date,
            notes
        )


    # 新增非學分門檻
    def add(self):

        try:

            data = self.get_data()

            with connect() as conn:
                with conn.cursor() as cur:

                    cur.execute("""
                        INSERT INTO non_credit_requirements (
                            student_id,
                            requirement_name,
                            is_completed,
                            completion_date,
                            notes
                        )
                        VALUES (%s, %s, %s, %s, %s)
                    """, (self.student_id,) + data)

            self.load()

        except ValueError as e:

            messagebox.showwarning(
                "輸入錯誤", str(e)
            )

        except Exception as e:

            messagebox.showerror(
                "新增失敗",
                f"請確認門檻名稱是否重複。\n{e}"
            )


    # 修改非學分門檻
    def update(self):

        if self.selected_id is None:

            messagebox.showwarning(
                "提醒",
                "請先選擇要修改的門檻。"
            )

            return

        try:

            data = self.get_data()

            with connect() as conn:
                with conn.cursor() as cur:

                    cur.execute("""
                        UPDATE non_credit_requirements
                        SET requirement_name = %s,
                            is_completed = %s,
                            completion_date = %s,
                            notes = %s
                        WHERE requirement_id = %s
                          AND student_id = %s
                    """, data + (
                        self.selected_id,
                        self.student_id
                    ))

            self.load()

        except ValueError as e:

            messagebox.showwarning(
                "輸入錯誤", str(e)
            )

        except Exception as e:

            messagebox.showerror(
                "修改失敗", str(e)
            )


    # 刪除非學分門檻
    def delete(self):

        if self.selected_id is None:

            messagebox.showwarning(
                "提醒",
                "請先選擇要刪除的門檻。"
            )

            return

        if not messagebox.askyesno(
            "確認刪除",
            "確定要刪除此非學分門檻嗎？"
        ):
            return

        try:

            with connect() as conn:
                with conn.cursor() as cur:

                    cur.execute("""
                        DELETE FROM non_credit_requirements
                        WHERE requirement_id = %s
                          AND student_id = %s
                    """, (
                        self.selected_id,
                        self.student_id
                    ))

            self.load()

        except Exception as e:

            messagebox.showerror(
                "刪除失敗", str(e)
            )


# =========================================
# 畢業門檻設定主介面
# =========================================

def show_page(parent, student_id):

    style = ttk.Style()

    style.configure(
        "TNotebook.Tab",
        font=FONT,
        padding=(20, 10)
    )

    notebook = ttk.Notebook(parent)

    notebook.pack(
        fill="both",
        expand=True
    )

    # 建立三個分頁
    credit_page = tk.Frame(notebook, bg=BG)

    general_page = tk.Frame(notebook, bg=BG)

    non_credit_page = tk.Frame(notebook, bg=BG)

    notebook.add(
        credit_page,
        text="畢業學分門檻"
    )

    notebook.add(
        general_page,
        text="通識領域設定"
    )

    notebook.add(
        non_credit_page,
        text="非學分畢業門檻"
    )

    # 載入各分頁功能
    CreditRequirementsPage(
        credit_page,
        student_id
    )

    GeneralEducationPage(
        general_page,
        student_id
    )

    NonCreditRequirementsPage(
        non_credit_page,
        student_id
    )
