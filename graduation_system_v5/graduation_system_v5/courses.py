import tkinter as tk
from tkinter import ttk, messagebox
from db import connect
BG = "#F4F6F9"
FG = "#243447"
FONT = ("Noto Sans CJK TC", 11)
from common import CATEGORIES, NORMAL_STATUS, TRANSFER_STATUS, semester_name, validate_integer
from course_data import get_semester_id, get_records, get_record, save_course
# 修課與抵免紀錄編輯視窗
def record_dialog(
    parent,
    student_id,
    on_success,
    record_id=None,
    default_year=None,
    default_semester=None,
    default_status=None
):
    record = (get_record(student_id, record_id) if record_id is not None else None)
    if record_id is not None and record is None:
        messagebox.showwarning("提醒", "找不到修課紀錄。")
        return
    data = record or {}
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT current_year, current_semester
                FROM students
                WHERE student_id = %s
            """, (student_id,))
            student = cur.fetchone()
            cur.execute("""
                SELECT area_id, area_name
                FROM general_education_areas
                WHERE student_id = %s
                ORDER BY area_id
            """, (student_id,))
            areas = cur.fetchall()
    dialog = tk.Toplevel(parent)
    dialog.title("修改修課紀錄" if record else "新增修課紀錄")
    dialog.geometry("900x650")
    dialog.minsize(780, 650)
    dialog.configure(bg=BG)
    dialog.transient(parent)
    dialog.grab_set()
    # 建立表單變數
    variables = {
        "course": tk.StringVar(),
        "year": tk.StringVar(
            value=data.get(
                "academic_year",
                default_year or student["current_year"]
            )
        ),
        "semester": tk.StringVar(
            value=data.get(
                "semester",
                default_semester or student["current_semester"]
            )
        ),
        "method": tk.StringVar(
            value=data.get("method", "一般修課")
        ),
        "status": tk.StringVar(
            value=data.get(
                "status",
                default_status or ("預計修習" if (default_year or student["current_year"], default_semester or student["current_semester"]) > (student["current_year"], student["current_semester"]) else "修課中")
            )
        ),
        "recognized_category": tk.StringVar(
            value=data.get("recognized_category") or ""
        ),
        "recognized_credits": tk.StringVar(
            value=(
                ""
                if data.get("recognized_credits") is None
                else str(data["recognized_credits"])
            )
        ),
        "recognition_year": tk.StringVar(
            value=data.get("recognition_year") or ""
        ),
        "recognition_semester": tk.StringVar(
            value=data.get("recognition_semester") or ""
        ),
        "area": tk.StringVar(),
        "original_school": tk.StringVar(
            value=data.get("original_school") or ""
        ),
        "original_department": tk.StringVar(
            value=data.get("original_department") or ""
        ),
        "notes": tk.StringVar(
            value=data.get("notes") or ""
        )
    }
    course_map = {}
    area_map = {"": None}
    for area in areas:
        area_map[area["area_name"]] = area["area_id"]
        if area["area_id"] == data.get("area_id"):
            variables["area"].set(area["area_name"])
    form = tk.Frame(dialog, bg=BG)
    form.pack(fill="both", expand=True, padx=20, pady=15)
    form.columnconfigure(1, weight=1)
    form.columnconfigure(3, weight=1)
    widgets = {}
    # 共用表單欄位建立函式
    def add_field(key, label, row, col, options=None, span=1):
        tk.Label(form, text=label, font=FONT, bg=BG, fg=FG).grid(row=row, column=col, sticky="w", padx=8, pady=4)
        if options is None:
            widget = ttk.Entry(form, textvariable=variables[key], width=18)
        else:
            widget = ttk.Combobox(form, textvariable=variables[key], values=options, state="readonly", width=18)
        widget.grid(row=row, column=col + 1, columnspan=span, sticky="ew", padx=8, pady=4)
        widgets[key] = widget
    NEW = "＋ 建立新課程"
    variables.update({key: tk.StringVar() for key in ("code", "name", "credits", "category", "equivalent")})
    repeatable = tk.BooleanVar()
    equivalent_map = {"無": None}
    add_field("course", "選擇課程", 0, 0, [])
    add_field("code", "課程代碼（選填）", 1, 0)
    add_field("name", "課程名稱", 1, 2)
    add_field("credits", "原始學分", 2, 0)
    add_field("category", "原始類別", 2, 2, CATEGORIES)
    add_field("equivalent", "等效課程", 3, 0, [])
    ttk.Checkbutton(form, text="允許重複取得學分", variable=repeatable).grid(row=3,column=2,columnspan=2)
    add_field("year", "原始修課年度", 4, 0)
    add_field("semester", "原始修課學期", 4, 2, ["1", "2", "3"])
    add_field("method", "修課方式", 5, 0, ["一般修課", "學分抵免"])
    add_field("status", "修課狀態", 5, 2, NORMAL_STATUS)
    add_field("recognized_category", "認列類別", 6, 0, CATEGORIES)
    add_field("recognized_credits", "認列學分", 6, 2)
    add_field("recognition_year", "抵免認列年度", 7, 0)
    add_field("recognition_semester", "抵免認列學期", 7, 2, ["1", "2", "3"])
    add_field("area", "通識領域", 8, 0, list(area_map))
    add_field("original_school", "原始修課學校", 9, 0)
    add_field("original_department", "原始修課科系", 9, 2)
    add_field("notes", "備註", 10, 0, span=3)
    # 更新欄位啟用狀態
    def update_fields(event=None):
        transfer = (variables["method"].get() == "學分抵免")
        statuses = (TRANSFER_STATUS if transfer else NORMAL_STATUS)
        widgets["status"].config(values=statuses)
        if variables["status"].get() not in statuses:
            variables["status"].set(statuses[0])
        approved = (transfer and variables["status"].get() == "已核准")
        widgets["recognition_year"].config(state="normal" if approved else "disabled")
        widgets["recognition_semester"].config(state="readonly" if approved else "disabled")
        if not approved:
            variables["recognition_year"].set("")
            variables["recognition_semester"].set("")
        for key in ["original_school", "original_department"]:
            widgets[key].config(state="normal" if transfer else "disabled")
            if not transfer:
                variables[key].set("")
        # 尚未核准的抵免不設定正式認列資料
        can_recognize = not transfer or approved
        widgets["recognized_category"].config(state=("readonly" if can_recognize else "disabled"))
        widgets["recognized_credits"].config(state=("normal" if can_recognize else "disabled"))
        if not can_recognize:
            variables["recognized_category"].set("")
            variables["recognized_credits"].set("")
        else:
            if not variables["recognized_category"].get():
                variables["recognized_category"].set(variables["category"].get())
            if not variables["recognized_credits"].get():
                variables["recognized_credits"].set(variables["credits"].get())
        general = (can_recognize and variables["recognized_category"].get() == "通識課程")
        widgets["area"].config(state="readonly" if general else "disabled")
        if not general:
            variables["area"].set("")
    def select_course(event=None, reset=True):
        course = course_map.get(variables["course"].get()) or {}
        for key, field, default in [("code","course_code",""),("name","course_name",""),("credits","credits",3),("category","category","專業必修")]:
            variables[key].set(course.get(field) if course.get(field) is not None else default)
        repeatable.set(course.get("repeatable", False))
        equivalent_map.clear()
        equivalent_map["無"] = None
        equivalent_map.update({label:c["course_id"] for label,c in course_map.items() if c["course_id"] != course.get("course_id")})
        widgets["equivalent"].config(values=list(equivalent_map))
        variables["equivalent"].set(next((k for k,v in equivalent_map.items() if v == course.get("equivalent_course_id")), "無"))
        if reset:
            variables["recognized_category"].set(variables["category"].get())
            variables["recognized_credits"].set(variables["credits"].get())
            variables["area"].set("")
        update_fields()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM courses WHERE student_id = %s ORDER BY course_name, course_id", (student_id,))
            for course in cur.fetchall():
                course_map[f'{course["course_id"]}｜{course["course_name"]}'] = course
    widgets["course"].config(values=[NEW, *course_map])
    variables["course"].set(next((k for k,v in course_map.items() if v["course_id"] == data.get("course_id")), NEW))
    widgets["course"].bind("<<ComboboxSelected>>", select_course)
    for key in ["method", "status", "recognized_category"]:
        widgets[key].bind("<<ComboboxSelected>>", update_fields)
    select_course(reset=not bool(record))
    def sync_original(key, target):
        if variables["course"].get() == NEW:
            variables[target].set(variables[key].get())
            update_fields()
    widgets["category"].bind("<<ComboboxSelected>>", lambda e: sync_original("category", "recognized_category"))
    widgets["credits"].bind("<FocusOut>", lambda e: sync_original("credits", "recognized_credits"))
    tk.Label(
        form,
        text=(
            "學期代碼：1＝第一學期，2＝第二學期，3＝暑修。\n"
            "重修時請選擇原有課程，再新增一筆修課紀錄。\n"
            "通識課程須先於畢業門檻設定建立通識領域。"
        ),
        font=FONT,
        bg=BG,
        fg="#64748B",
        justify="left"
    ).grid(
        row=11, column=0,
        columnspan=4, sticky="w",
        padx=8, pady=10
    )
    # 儲存修課紀錄
    def save():
        try:
            course = course_map.get(variables["course"].get())
            course_id = course["course_id"] if course else None
            name = variables["name"].get().strip()
            code = variables["code"].get().strip() or None
            credit = validate_integer(variables["credits"].get(), "原始學分")
            category = variables["category"].get()
            equivalent_id = equivalent_map[variables["equivalent"].get()]
            if not name or len(name)>100 or (code and len(code)>30):
                raise ValueError("請輸入有效課程名稱（100字內）及代碼（30字內）。")
            if repeatable.get() and equivalent_id is not None:
                raise ValueError("可重複取得學分的課程不可設定等效課程。")
            changed = not course or (code,name,credit,category,repeatable.get(),equivalent_id) != tuple(course[k] for k in ("course_code","course_name","credits","category","repeatable","equivalent_course_id"))
            if course and changed and not messagebox.askyesno("確認修改", "課程基本資料會影響所有相關紀錄；其他紀錄的認列學分及類別維持原值。確定修改？", parent=dialog):
                return
            year = validate_integer(variables["year"].get(), "原始修課年度", 1)
            semester = int(variables["semester"].get())
            method = variables["method"].get()
            status = variables["status"].get()
            recognized_category = None
            recognized_credits = None
            area_id = None
            recognition_year = None
            recognition_semester = None
            # 一般修課或已核准抵免
            if (method == "一般修課" or status == "已核准"):
                recognized_category = variables["recognized_category"].get()
                if recognized_category not in CATEGORIES:
                    raise ValueError("請選擇認列類別。")
                recognized_credits = validate_integer(variables["recognized_credits"].get(), "認列學分")
                if recognized_category == "通識課程":
                    area_id = area_map.get(variables["area"].get())
                    if area_id is None:
                        raise ValueError("請選擇通識領域。")
            # 已核准抵免必須有認列學期
            if (method == "學分抵免" and status == "已核准"):
                recognition_year = validate_integer(variables["recognition_year"].get(), "抵免認列年度", 1)
                if variables["recognition_semester"].get() not in ["1", "2", "3"]:
                    raise ValueError("請選擇抵免認列學期。")
                recognition_semester = int(variables["recognition_semester"].get())
                if (recognition_year, recognition_semester) < (year, semester):
                    raise ValueError("抵免認列學期不得早於原始修課學期。")
            original_school = (variables["original_school"].get().strip() or None)
            original_department = (variables["original_department"].get().strip() or None)
            for value in [original_school, original_department]:
                if value and len(value) > 100:
                    raise ValueError("原始學校及科系不得超過100字。")
            notes = (variables["notes"].get().strip() or None)
            with connect() as conn:
                with conn.cursor() as cur:
                    if changed:
                        course_id = save_course(cur, student_id, course_id, code, name, credit, category, repeatable.get(), equivalent_id)
                    # 取得原始修課學期
                    semester_id = get_semester_id(cur, student_id, year, semester)
                    recognition_id = None
                    if recognition_year is not None:
                        recognition_id = get_semester_id(cur, student_id, recognition_year, recognition_semester)
                    # 避免同一課程在同一學期
                    # 被重複建立相同修課方式的紀錄
                    cur.execute("""
                        SELECT record_id
                        FROM course_records
                        WHERE student_id = %s
                          AND course_id = %s
                          AND semester_id = %s
                          AND method = %s
                          AND record_id IS DISTINCT FROM %s
                    """, (
                        student_id,
                        course_id,
                        semester_id,
                        method,
                        record_id
                    ))
                    if cur.fetchone():
                        raise ValueError("此課程在該學期已有相同修課方式的紀錄，" "請修改原有紀錄。")
                    values = (
                        course_id,
                        semester_id,
                        recognition_id,
                        method,
                        status,
                        recognized_category,
                        recognized_credits,
                        area_id,
                        original_school,
                        original_department,
                        notes
                    )
                    if record_id is None:
                        cur.execute("""
                            INSERT INTO course_records (
                                student_id,
                                course_id,
                                semester_id,
                                recognition_semester_id,
                                method,
                                status,
                                recognized_category,
                                recognized_credits,
                                area_id,
                                original_school,
                                original_department,
                                notes
                            )
                            VALUES (
                                %s, %s, %s, %s,
                                %s, %s, %s, %s,
                                %s, %s, %s, %s
                            )
                        """, (student_id,) + values)
                    else:
                        cur.execute("""
                            UPDATE course_records
                            SET course_id = %s,
                                semester_id = %s,
                                recognition_semester_id = %s,
                                method = %s,
                                status = %s,
                                recognized_category = %s,
                                recognized_credits = %s,
                                area_id = %s,
                                original_school = %s,
                                original_department = %s,
                                notes = %s
                            WHERE record_id = %s
                              AND student_id = %s
                        """, values + (
                            record_id, student_id
                        ))
                        if cur.rowcount != 1:
                            raise ValueError("找不到修課紀錄。")
            dialog.destroy()
            on_success()
        except ValueError as e:
            messagebox.showwarning("輸入錯誤", str(e), parent=dialog)
        except Exception as e:
            messagebox.showerror("儲存失敗", str(e), parent=dialog)
    buttons = tk.Frame(dialog, bg=BG)
    buttons.pack(pady=15)
    ttk.Button(buttons, text="儲存修課紀錄", command=save).pack(side="left", padx=10)
    ttk.Button(buttons, text="取消", command=dialog.destroy).pack(side="left", padx=10)
# 課程與抵免管理主介面
class CoursesPage:
    def __init__(self, parent, student_id):
        self.parent = parent
        self.student_id = student_id
        self.keyword = tk.StringVar()
        self.semester_filter = tk.StringVar(value="全部學期")
        self.category = tk.StringVar(value="全部")
        self.method = tk.StringVar(value="全部")
        self.status = tk.StringVar(value="全部")
        # 搜尋及篩選區域
        filters = tk.Frame(parent, bg=BG)
        filters.pack(fill="x", pady=10)
        tk.Label(filters, text="搜尋課程", bg=BG, font=FONT).grid(row=0, column=0, padx=5, pady=5)
        search_entry = ttk.Entry(filters, textvariable=self.keyword, width=25)
        search_entry.grid(row=0, column=1, padx=5)
        search_entry.bind("<Return>", lambda event: self.load())
        ttk.Button(filters, text="搜尋", command=self.load).grid(row=0, column=2, padx=5)
        ttk.Button(filters, text="清除篩選", command=self.reset).grid(row=0, column=3, padx=5)
        filter_options = [
            (
                self.category,
                ["全部"] + CATEGORIES
            ),
            (
                self.method,
                ["全部", "一般修課", "學分抵免"]
            ),
            (
                self.status,
                ["全部"] + NORMAL_STATUS + TRANSFER_STATUS
            )
        ]
        for col, (var, options) in enumerate(filter_options):
            combo = ttk.Combobox(filters, textvariable=var, values=options, state="readonly", width=16)
            combo.grid(row=1, column=col, padx=5, pady=10)
            combo.bind("<<ComboboxSelected>>", lambda event: self.load())
        tk.Label(filters, text="學期", bg=BG, font=FONT).grid(row=2, column=0, padx=5)
        self.semester_combo = ttk.Combobox(filters, textvariable=self.semester_filter, state="readonly", width=16)
        self.semester_combo.grid(row=2, column=1, padx=5, sticky="w")
        self.semester_combo.bind("<<ComboboxSelected>>", lambda event: self.load())
        # 操作按鈕
        buttons = tk.Frame(parent, bg=BG)
        buttons.pack(fill="x", pady=5)
        for text, command in [
            ("新增修課紀錄", self.add),
            ("修改", self.edit),
            ("刪除紀錄", self.delete),
            ("重新整理", self.load)
        ]:
            ttk.Button(buttons, text=text, command=command).pack(side="left", padx=4)
        summary = tk.Frame(parent, bg=BG)
        summary.pack(fill="x", pady=8)
        self.attempted_label = self.create_card(summary, "累計修習學分", FG)
        self.earned_label = self.create_card(summary, "取得學分（未去重）", "#238636")
        self.count_label = self.create_card(summary, "課程紀錄數", "#496783")
        tree_buttons = tk.Frame(parent, bg=BG)
        tree_buttons.pack(fill="x", pady=5)
        ttk.Button(tree_buttons, text="全部展開", command=self.expand_all).pack(side="left", padx=5)
        ttk.Button(tree_buttons, text="全部收合", command=self.collapse_all).pack(side="left", padx=5)
        # 課程清單
        table = tk.Frame(parent, bg=BG)
        table.pack(fill="both", expand=True, pady=10)
        columns = [
            ("status", "狀態", 90),
            ("name", "課程名稱", 170),
            ("credits", "原始學分", 80),
            ("category", "原始類別", 100),
            ("earned", "取得學分", 80),
            ("method", "修課方式", 100),
            ("recognized", "認列類別", 100),
            ("recognized_credits", "認列學分", 80),
            ("recognition_semester", "抵免認列學期", 110),
            ("area", "通識領域", 100)
        ]
        self.tree = ttk.Treeview(table, columns=[c[0] for c in columns], show="tree headings", selectmode="browse")
        self.tree.heading("#0", text="原始學期")
        self.tree.column("#0", width=140, minwidth=100, stretch=False)
        self.tree.tag_configure("semester", background="#E2E8F0", foreground=FG, font=("Noto Sans CJK TC", 11, "bold"))
        for key, label, width in columns:
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, minwidth=70, anchor="center", stretch=False)
        vertical = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        horizontal = ttk.Scrollbar(table, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        vertical.pack(side="right", fill="y")
        horizontal.pack(side="bottom", fill="x")
        self.tree.pack(fill="both", expand=True)
        self.tree.tag_configure(
            "passed", foreground="#238636"
        )
        self.tree.tag_configure(
            "failed", foreground="#B91C1C"
        )
        self.tree.tag_configure(
            "pending", foreground="#B45309"
        )
        self.tree.bind("<Double-1>", self.on_double_click)
        self.summary = tk.Label(parent, text="", bg=BG, font=FONT)
        self.summary.pack(anchor="w", pady=5)
        tk.Label(parent, text="統計依目前篩選；修習學分不含退選及預計修習，取得學分未去重及扣除外系上限。", bg=BG, fg="#64748B", font=FONT, wraplength=850, justify="left").pack(anchor="w")
        self.load()
    # 讀取及篩選課程
    def load(self):
        try:
            records = get_records(self.student_id)
            semesters = sorted({(r["academic_year"], r["semester"]) for r in records}, reverse=True)
            options = ["全部學期"] + [semester_name(*key) for key in semesters]
            self.semester_combo.config(values=options)
            if self.semester_filter.get() not in options:
                self.semester_filter.set("全部學期")
            groups = {}
            for item in self.tree.get_children():
                self.tree.delete(item)
            count = 0
            keyword = self.keyword.get().strip().lower()
            for r in records:
                searchable = (r["course_name"] + " " + (r["course_code"] or "")).lower()
                if keyword not in searchable:
                    continue
                if (self.category.get() != "全部" and self.category.get() not in (r["category"], r["recognized_category"])):
                    continue
                if (self.method.get() != "全部" and r["method"] != self.method.get()):
                    continue
                if (self.status.get() != "全部" and r["status"] != self.status.get()):
                    continue
                key = (r["academic_year"], r["semester"])
                if self.semester_filter.get() not in ("全部學期", semester_name(*key)):
                    continue
                groups.setdefault(key, []).append(r)
            for key in sorted(groups, reverse=True):
                rows = groups[key]
                group_id = f"semester_{key[0]}_{key[1]}"
                self.tree.insert("", "end", iid=group_id, text=semester_name(*key),
                    values=("", f"共 {len(rows)} 筆紀錄", sum(self.attempted_credits(r) for r in rows), "", sum(self.earned_credits(r) for r in rows)), tags=("semester",), open=True)
                for r in rows:
                    self.insert_record(group_id, r)
                    count += 1
            visible = [r for rows in groups.values() for r in rows]
            self.attempted_label.config(text=str(sum(self.attempted_credits(r) for r in visible)))
            self.earned_label.config(text=str(sum(self.earned_credits(r) for r in visible)))
            self.count_label.config(text=str(count))
            self.summary.config(text=f"顯示 {count} 筆修課紀錄")
        except Exception as e:
            messagebox.showerror("讀取失敗", str(e))
    def insert_record(self, group_id, r):
        status = r["status"]
        if status in ["已通過", "已核准"]:
            tag = "passed"
        elif status in ["未通過", "未核准", "退選"]:
            tag = "failed"
        else:
            tag = "pending"
        recognition = ""
        if r["recognition_year"] is not None:
            recognition = semester_name(r["recognition_year"], r["recognition_semester"])
        self.tree.insert(
            group_id,
            "end",
            iid=str(r["record_id"]),
            values=(
                status,
                r["course_name"],
                r["credits"],
                r["category"],
                self.earned_credits(r),
                r["method"],
                r["recognized_category"] or "",
                (
                    ""
                    if r["recognized_credits"] is None
                    else r["recognized_credits"]
                ),
                recognition,
                r["area_name"] or ""
            ),
            tags=(tag,)
        )
    # 建立統計卡片
    def create_card(self, parent, title, color):
        card = tk.Frame(
            parent,
            bg="white",
            highlightbackground="#E2E8F0",
            highlightthickness=1
        )
        card.pack(side="left", fill="both", expand=True, padx=5)
        tk.Label(
            card,
            text=title,
            font=FONT,
            bg="white",
            fg="#64748B"
        ).pack(pady=(12, 5))
        value = tk.Label(card, text="0", font=("Noto Sans CJK TC", 24, "bold"), bg="white", fg=color)
        value.pack(pady=(0, 12))
        return value
    # 計算單筆紀錄取得學分
    def earned_credits(self, record):
        if record["status"] in ["已通過", "已核准"]:
            if record["recognized_credits"] is not None:
                return record["recognized_credits"]
            return record["credits"]
        return 0
    # 計算單筆紀錄修習學分
    def attempted_credits(self, record):
        # 退選及尚未修習不列入修習學分
        if record["status"] in ["退選", "預計修習"]:
            return 0
        return record["credits"]
    # 全部展開
    def expand_all(self):
        for item in self.tree.get_children():
            self.tree.item(item, open=True)
    # 全部收合
    def collapse_all(self):
        for item in self.tree.get_children():
            self.tree.item(item, open=False)
    def on_double_click(self, event):
        item = self.tree.identify_row(event.y)
        if item.isdigit():
            self.tree.selection_set(item)
            self.edit()
    # 清除搜尋條件
    def reset(self):
        self.semester_filter.set("全部學期")
        self.keyword.set("")
        self.category.set("全部")
        self.method.set("全部")
        self.status.set("全部")
        self.load()
    # 取得目前選擇的紀錄
    def selected_record(self):
        selected = self.tree.selection()
        if not selected or not selected[0].isdigit():
            messagebox.showwarning("提醒", "請先選擇一筆修課紀錄。")
            return None
        return int(selected[0])
    # 新增修課紀錄
    def add(self):
        term = self.semester_filter.get()
        if term != "全部學期":
            year, semester = term.split("-", 1)
            year, semester = int(year), 3 if semester == "暑修" else int(semester)
            record_dialog(self.parent, self.student_id, self.load, default_year=year, default_semester=semester)
        else:
            record_dialog(self.parent, self.student_id, self.load)
    # 修改修課紀錄
    def edit(self):
        record_id = self.selected_record()
        if record_id is None:
            return
        record_dialog(self.parent, self.student_id, self.load, record_id=record_id)
    # 刪除修課紀錄
    def delete(self):
        record_id = self.selected_record()
        if record_id is None:
            return
        if not messagebox.askyesno("確認刪除", "確定刪除此筆修課紀錄嗎？\n" "其他學期的同課程紀錄不會受到影響。"):
            return
        try:
            with connect() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        DELETE FROM course_records
                        WHERE record_id = %s
                          AND student_id = %s
                    """, (
                        record_id,
                        self.student_id
                    ))
            self.load()
        except Exception as e:
            messagebox.showerror("刪除失敗", str(e))
# 提供 app.py 呼叫的介面入口
def show_page(parent, student_id):
    CoursesPage(parent, student_id)
