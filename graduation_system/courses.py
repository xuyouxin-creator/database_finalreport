
import tkinter as tk
from tkinter import ttk, messagebox
from db import connect


BG = "#F4F6F9"
FG = "#243447"
FONT = ("Noto Sans CJK TC", 11)

# 課程類別
CATEGORIES = [
    "共同必修",
    "通識課程",
    "專業必修",
    "專業選修",
    "外系必修",
    "外系選修"
]

# 一般修課狀態
NORMAL_STATUS = [
    "預計修習",
    "修課中",
    "已通過",
    "未通過",
    "退選"
]

# 學分抵免狀態
TRANSFER_STATUS = [
    "尚未申請",
    "審核中",
    "已核准",
    "未核准"
]


# =========================================
# 共用：取得學期名稱
# =========================================

def semester_name(year, semester):

    if semester == 3:
        return f"{year}-暑修"

    return f"{year}-{semester}"


# =========================================
# 共用：驗證整數
# =========================================

def validate_integer(value, name, minimum=0):

    try:
        number = int(value)

    except ValueError:
        raise ValueError(f"{name}必須為整數。")

    if number < minimum:
        raise ValueError(
            f"{name}不得小於{minimum}。"
        )

    return number


# =========================================
# 共用：取得或建立學期
# =========================================

def get_semester_id(cur, student_id, year, semester):

    cur.execute("""
        INSERT INTO semesters (
            student_id,
            academic_year,
            semester
        )
        VALUES (%s, %s, %s)
        ON CONFLICT (
            student_id,
            academic_year,
            semester
        )
        DO NOTHING
    """, (student_id, year, semester))

    cur.execute("""
        SELECT semester_id
        FROM semesters
        WHERE student_id = %s
          AND academic_year = %s
          AND semester = %s
    """, (student_id, year, semester))

    return cur.fetchone()["semester_id"]


# =========================================
# 共用：讀取課程及修課紀錄
# =========================================

def get_records(student_id):

    with connect() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT
                    r.*,
                    c.course_code,
                    c.course_name,
                    c.credits,
                    c.category,
                    c.repeatable,
                    c.equivalent_course_id,
                    s.academic_year,
                    s.semester,
                    rs.academic_year AS recognition_year,
                    rs.semester AS recognition_semester,
                    a.area_name
                FROM course_records r

                JOIN courses c
                    ON r.course_id = c.course_id

                JOIN semesters s
                    ON r.semester_id = s.semester_id

                LEFT JOIN semesters rs
                    ON r.recognition_semester_id =
                       rs.semester_id

                LEFT JOIN general_education_areas a
                    ON r.area_id = a.area_id

                WHERE r.student_id = %s

                ORDER BY
                    s.academic_year DESC,
                    s.semester DESC,
                    r.record_id DESC
            """, (student_id,))

            return cur.fetchall()


# =========================================
# 共用：取得單筆修課紀錄
# =========================================

def get_record(student_id, record_id):

    for record in get_records(student_id):

        if record["record_id"] == record_id:
            return record

    return None


# =========================================
# 課程基本資料編輯視窗
# =========================================

def course_dialog(
    parent,
    student_id,
    on_success,
    course_id=None
):

    with connect() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT *
                FROM courses
                WHERE student_id = %s
                ORDER BY course_name, course_id
            """, (student_id,))

            courses = cur.fetchall()

    course = next(
        (
            c for c in courses
            if c["course_id"] == course_id
        ),
        None
    )

    if course_id is not None and course is None:
        messagebox.showwarning(
            "提醒", "找不到課程資料。"
        )
        return

    dialog = tk.Toplevel(parent)
    dialog.title(
        "修改課程資料" if course else "建立課程資料"
    )
    dialog.geometry("650x460")
    dialog.configure(bg=BG)
    dialog.transient(parent)
    dialog.grab_set()

    data = course or {}

    code = tk.StringVar(
        value=data.get("course_code") or ""
    )

    name = tk.StringVar(
        value=data.get("course_name", "")
    )

    credits = tk.StringVar(
        value=str(data.get("credits", 3))
    )

    category = tk.StringVar(
        value=data.get("category", "專業必修")
    )

    repeatable = tk.BooleanVar(
        value=data.get("repeatable", False)
    )

    equivalent = tk.StringVar(value="無")

    # 等效課程選單
    equivalent_map = {"無": None}

    for item in courses:

        if item["course_id"] == course_id:
            continue

        label = (
            f'{item["course_id"]}｜'
            f'{item["course_name"]}'
        )

        equivalent_map[label] = item["course_id"]

        if (
            item["course_id"]
            == data.get("equivalent_course_id")
        ):
            equivalent.set(label)

    form = tk.Frame(dialog, bg=BG)
    form.pack(fill="both", expand=True, padx=25, pady=20)
    form.columnconfigure(1, weight=1)

    fields = [
        ("課程代碼（選填）", code, None),
        ("課程名稱", name, None),
        ("原始學分", credits, None),
        ("原始課程類別", category, CATEGORIES),
        (
            "等效課程",
            equivalent,
            list(equivalent_map)
        )
    ]

    for row, (label, var, options) in enumerate(fields):

        tk.Label(
            form,
            text=label,
            font=FONT,
            bg=BG
        ).grid(
            row=row, column=0,
            sticky="w", padx=10, pady=10
        )

        if options is None:

            widget = ttk.Entry(
                form,
                textvariable=var
            )

        else:

            widget = ttk.Combobox(
                form,
                textvariable=var,
                values=options,
                state="readonly"
            )

        widget.grid(
            row=row, column=1,
            sticky="ew", padx=10, pady=10
        )

    ttk.Checkbutton(
        form,
        text="此課程允許重複取得學分",
        variable=repeatable
    ).grid(
        row=5, column=0,
        columnspan=2, sticky="w",
        padx=10, pady=10
    )

    tk.Label(
        form,
        text=(
            "一般重修不需勾選重複取得學分。\n"
            "等效課程用於名稱不同但不得重複認列的課程。"
        ),
        bg=BG,
        fg="#64748B",
        justify="left",
        font=FONT
    ).grid(
        row=6, column=0,
        columnspan=2, sticky="w", padx=10
    )

    def save():

        try:

            course_name = name.get().strip()
            course_code = code.get().strip() or None

            if not course_name:
                raise ValueError("請輸入課程名稱。")

            if len(course_name) > 100:
                raise ValueError("課程名稱不得超過100字。")

            if course_code and len(course_code) > 30:
                raise ValueError("課程代碼不得超過30字。")

            credit = validate_integer(
                credits.get(), "學分"
            )

            equivalent_id = equivalent_map[
                equivalent.get()
            ]

            if repeatable.get() and equivalent_id is not None:
                raise ValueError(
                    "可重複取得學分的課程不可設定等效課程。"
                )

            with connect() as conn:
                with conn.cursor() as cur:

                    # 檢查等效課程是否形成循環
                    if equivalent_id is not None:

                        visited = set()
                        current = equivalent_id

                        while current is not None:

                            if (
                                current == course_id
                                or current in visited
                            ):
                                raise ValueError(
                                    "等效課程不可形成循環關聯。"
                                )

                            visited.add(current)

                            cur.execute("""
                                SELECT equivalent_course_id,
                                       repeatable
                                FROM courses
                                WHERE course_id = %s
                                  AND student_id = %s
                            """, (current, student_id))

                            result = cur.fetchone()

                            if result is None:
                                raise ValueError(
                                    "找不到等效課程。"
                                )

                            if result["repeatable"]:
                                raise ValueError(
                                    "不可連結可重複取得學分的課程。"
                                )

                            current = result[
                                "equivalent_course_id"
                            ]

                    # 避免等效課程被改成可重複取得學分
                    if repeatable.get() and course_id:

                        cur.execute("""
                            SELECT 1
                            FROM courses
                            WHERE student_id = %s
                              AND equivalent_course_id = %s
                            LIMIT 1
                        """, (student_id, course_id))

                        if cur.fetchone():
                            raise ValueError(
                                "已有其他課程連結此等效課程。"
                            )

                    values = (
                        course_code,
                        course_name,
                        credit,
                        category.get(),
                        repeatable.get(),
                        equivalent_id
                    )

                    if course_id is None:

                        cur.execute("""
                            INSERT INTO courses (
                                student_id,
                                course_code,
                                course_name,
                                credits,
                                category,
                                repeatable,
                                equivalent_course_id
                            )
                            VALUES (
                                %s, %s, %s, %s,
                                %s, %s, %s
                            )
                            RETURNING course_id
                        """, (student_id,) + values)

                        saved_id = cur.fetchone()[
                            "course_id"
                        ]

                    else:

                        # 修改基本資料會影響同課程所有紀錄
                        if not messagebox.askyesno(
                            "確認修改",
                            "課程基本資料修改後，"
                            "所有相關修課紀錄都會受到影響。\n"
                            "既有認列學分與類別將維持原值。\n"
                            "確定修改嗎？",
                            parent=dialog
                        ):
                            return

                        cur.execute("""
                            UPDATE courses
                            SET course_code = %s,
                                course_name = %s,
                                credits = %s,
                                category = %s,
                                repeatable = %s,
                                equivalent_course_id = %s
                            WHERE course_id = %s
                              AND student_id = %s
                        """, values + (
                            course_id, student_id
                        ))

                        saved_id = course_id

            dialog.destroy()
            on_success(saved_id)

        except ValueError as e:

            messagebox.showwarning(
                "輸入錯誤", str(e), parent=dialog
            )

        except Exception as e:

            messagebox.showerror(
                "儲存失敗", str(e), parent=dialog
            )

    buttons = tk.Frame(dialog, bg=BG)
    buttons.pack(pady=15)

    ttk.Button(
        buttons,
        text="儲存課程",
        command=save
    ).pack(side="left", padx=10)

    ttk.Button(
        buttons,
        text="取消",
        command=dialog.destroy
    ).pack(side="left", padx=10)


# =========================================
# 修課與抵免紀錄編輯視窗
# =========================================

def record_dialog(
    parent,
    student_id,
    on_success,
    record_id=None,
    default_year=None,
    default_semester=None,
    default_status=None
):

    record = (
        get_record(student_id, record_id)
        if record_id is not None
        else None
    )

    if record_id is not None and record is None:

        messagebox.showwarning(
            "提醒", "找不到修課紀錄。"
        )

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
    dialog.title(
        "修改修課紀錄" if record else "新增修課紀錄"
    )
    dialog.geometry("850x650")
    dialog.minsize(780, 600)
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
                default_status or "修課中"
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
    def add_field(
        key, label, row, col,
        options=None, span=1
    ):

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
            padx=8,
            pady=10
        )

        if options is None:

            widget = ttk.Entry(
                form,
                textvariable=variables[key],
                width=18
            )

        else:

            widget = ttk.Combobox(
                form,
                textvariable=variables[key],
                values=options,
                state="readonly",
                width=18
            )

        widget.grid(
            row=row,
            column=col + 1,
            columnspan=span,
            sticky="ew",
            padx=8,
            pady=10
        )

        widgets[key] = widget

    add_field("course", "選擇課程", 0, 0, [])

    original_info = tk.Label(
        form,
        text="尚未選擇課程",
        bg=BG,
        fg="#64748B",
        font=FONT
    )

    original_info.grid(
        row=1, column=0,
        columnspan=4, sticky="w", padx=8
    )

    add_field("year", "原始修課年度", 2, 0)

    add_field(
        "semester", "原始修課學期",
        2, 2, ["1", "2", "3"]
    )

    add_field(
        "method", "修課方式", 3, 0,
        ["一般修課", "學分抵免"]
    )

    add_field(
        "status", "修課狀態",
        3, 2, NORMAL_STATUS
    )

    add_field(
        "recognized_category", "認列類別",
        4, 0, CATEGORIES
    )

    add_field(
        "recognized_credits", "認列學分", 4, 2
    )

    add_field(
        "recognition_year", "抵免認列年度", 5, 0
    )

    add_field(
        "recognition_semester", "抵免認列學期",
        5, 2, ["1", "2", "3"]
    )

    add_field(
        "area", "通識領域",
        6, 0, list(area_map)
    )

    add_field(
        "original_school", "原始修課學校", 7, 0
    )

    add_field(
        "original_department", "原始修課科系", 7, 2
    )

    add_field(
        "notes", "備註", 8, 0, span=3
    )

    # =====================================
    # 更新欄位啟用狀態
    # =====================================

    def update_fields(event=None):

        transfer = (
            variables["method"].get() == "學分抵免"
        )

        statuses = (
            TRANSFER_STATUS
            if transfer
            else NORMAL_STATUS
        )

        widgets["status"].config(values=statuses)

        if variables["status"].get() not in statuses:
            variables["status"].set(statuses[0])

        approved = (
            transfer
            and variables["status"].get() == "已核准"
        )

        widgets["recognition_year"].config(
            state="normal" if approved else "disabled"
        )

        widgets["recognition_semester"].config(
            state="readonly" if approved else "disabled"
        )

        if not approved:
            variables["recognition_year"].set("")
            variables["recognition_semester"].set("")

        for key in [
            "original_school",
            "original_department"
        ]:

            widgets[key].config(
                state="normal" if transfer else "disabled"
            )

            if not transfer:
                variables[key].set("")

        # 尚未核准的抵免不設定正式認列資料
        can_recognize = not transfer or approved

        widgets["recognized_category"].config(
            state=(
                "readonly"
                if can_recognize
                else "disabled"
            )
        )

        widgets["recognized_credits"].config(
            state=(
                "normal"
                if can_recognize
                else "disabled"
            )
        )

        course = course_map.get(
            variables["course"].get()
        )

        if not can_recognize:

            variables["recognized_category"].set("")
            variables["recognized_credits"].set("")

        elif course:

            if not variables["recognized_category"].get():

                variables["recognized_category"].set(
                    course["category"]
                )

            if not variables["recognized_credits"].get():

                variables["recognized_credits"].set(
                    course["credits"]
                )

        general = (
            can_recognize
            and variables["recognized_category"].get()
            == "通識課程"
        )

        widgets["area"].config(
            state="readonly" if general else "disabled"
        )

        if not general:
            variables["area"].set("")


    # =====================================
    # 選擇課程
    # =====================================

    def select_course(event=None, reset=True):

        course = course_map.get(
            variables["course"].get()
        )

        if not course:
            return

        original_info.config(
            text=(
                f'原始類別：{course["category"]}'
                f'　原始學分：{course["credits"]}'
            )
        )

        if reset:

            variables["recognized_category"].set(
                course["category"]
            )

            variables["recognized_credits"].set(
                course["credits"]
            )

            variables["area"].set("")

        update_fields()


    # =====================================
    # 重新讀取課程清單
    # =====================================

    def load_courses(selected_id=None, reset=True):

        with connect() as conn:
            with conn.cursor() as cur:

                cur.execute("""
                    SELECT *
                    FROM courses
                    WHERE student_id = %s
                    ORDER BY course_name, course_id
                """, (student_id,))

                courses = cur.fetchall()

        course_map.clear()

        for course in courses:

            label = (
                f'{course["course_id"]}｜'
                f'{course["course_name"]}'
            )

            course_map[label] = course

            if course["course_id"] == selected_id:
                variables["course"].set(label)

        widgets["course"].config(
            values=list(course_map)
        )

        select_course(reset=reset)


    # 新增課程基本資料
    def create_course():

        def finished(saved_id):

            dialog.grab_set()
            load_courses(saved_id)

        course_dialog(
            dialog,
            student_id,
            finished
        )

        # 子視窗關閉後恢復原視窗操作
        children = [
            w for w in dialog.winfo_children()
            if isinstance(w, tk.Toplevel)
        ]

        if children:
            dialog.wait_window(children[-1])

        if dialog.winfo_exists():
            dialog.grab_set()

    ttk.Button(
        form,
        text="建立新課程",
        command=create_course
    ).grid(
        row=0, column=2,
        columnspan=2, padx=8
    )

    widgets["course"].bind(
        "<<ComboboxSelected>>",
        select_course
    )

    for key in [
        "method", "status", "recognized_category"
    ]:

        widgets[key].bind(
            "<<ComboboxSelected>>",
            update_fields
        )

    load_courses(
        data.get("course_id"),
        reset=not bool(record)
    )

    update_fields()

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
        row=9, column=0,
        columnspan=4, sticky="w",
        padx=8, pady=10
    )

    # =====================================
    # 儲存修課紀錄
    # =====================================

    def save():

        try:

            course = course_map.get(
                variables["course"].get()
            )

            if course is None:
                raise ValueError("請選擇課程。")

            year = validate_integer(
                variables["year"].get(),
                "原始修課年度", 1
            )

            semester = int(
                variables["semester"].get()
            )

            method = variables["method"].get()
            status = variables["status"].get()

            recognized_category = None
            recognized_credits = None
            area_id = None

            recognition_year = None
            recognition_semester = None

            # 一般修課或已核准抵免
            if (
                method == "一般修課"
                or status == "已核准"
            ):

                recognized_category = variables[
                    "recognized_category"
                ].get()

                if recognized_category not in CATEGORIES:
                    raise ValueError("請選擇認列類別。")

                recognized_credits = validate_integer(
                    variables["recognized_credits"].get(),
                    "認列學分"
                )

                if recognized_category == "通識課程":

                    area_id = area_map.get(
                        variables["area"].get()
                    )

                    if area_id is None:
                        raise ValueError(
                            "請選擇通識領域。"
                        )

            # 已核准抵免必須有認列學期
            if (
                method == "學分抵免"
                and status == "已核准"
            ):

                recognition_year = validate_integer(
                    variables["recognition_year"].get(),
                    "抵免認列年度", 1
                )

                if variables[
                    "recognition_semester"
                ].get() not in ["1", "2", "3"]:

                    raise ValueError(
                        "請選擇抵免認列學期。"
                    )

                recognition_semester = int(
                    variables["recognition_semester"].get()
                )

                if (
                    recognition_year,
                    recognition_semester
                ) < (year, semester):

                    raise ValueError(
                        "抵免認列學期不得早於原始修課學期。"
                    )

            original_school = (
                variables["original_school"].get().strip()
                or None
            )

            original_department = (
                variables["original_department"].get().strip()
                or None
            )

            for value in [
                original_school,
                original_department
            ]:

                if value and len(value) > 100:
                    raise ValueError(
                        "原始學校及科系不得超過100字。"
                    )

            notes = (
                variables["notes"].get().strip()
                or None
            )

            with connect() as conn:
                with conn.cursor() as cur:

                    # 取得原始修課學期
                    semester_id = get_semester_id(
                        cur,
                        student_id,
                        year,
                        semester
                    )

                    recognition_id = None

                    if recognition_year is not None:

                        recognition_id = get_semester_id(
                            cur,
                            student_id,
                            recognition_year,
                            recognition_semester
                        )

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
                        course["course_id"],
                        semester_id,
                        method,
                        record_id
                    ))

                    if cur.fetchone():
                        raise ValueError(
                            "此課程在該學期已有相同修課方式的紀錄，"
                            "請修改原有紀錄。"
                        )

                    values = (
                        course["course_id"],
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
                            raise ValueError(
                                "找不到修課紀錄。"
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
                "儲存失敗",
                str(e),
                parent=dialog
            )

    buttons = tk.Frame(dialog, bg=BG)
    buttons.pack(pady=15)

    ttk.Button(
        buttons,
        text="儲存修課紀錄",
        command=save
    ).pack(side="left", padx=10)

    ttk.Button(
        buttons,
        text="取消",
        command=dialog.destroy
    ).pack(side="left", padx=10)


# =========================================
# 課程與抵免管理主介面
# =========================================

class CoursesPage:

    def __init__(self, parent, student_id):

        self.parent = parent
        self.student_id = student_id

        self.keyword = tk.StringVar()
        self.category = tk.StringVar(value="全部")
        self.method = tk.StringVar(value="全部")
        self.status = tk.StringVar(value="全部")

        # 搜尋及篩選區域
        filters = tk.Frame(parent, bg=BG)
        filters.pack(fill="x", pady=10)

        tk.Label(
            filters, text="搜尋課程",
            bg=BG, font=FONT
        ).grid(row=0, column=0, padx=5, pady=5)

        search_entry = ttk.Entry(
            filters,
            textvariable=self.keyword,
            width=25
        )

        search_entry.grid(
            row=0, column=1, padx=5
        )

        search_entry.bind(
            "<Return>",
            lambda event: self.load()
        )

        ttk.Button(
            filters,
            text="搜尋",
            command=self.load
        ).grid(row=0, column=2, padx=5)

        ttk.Button(
            filters,
            text="清除篩選",
            command=self.reset
        ).grid(row=0, column=3, padx=5)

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

            combo = ttk.Combobox(
                filters,
                textvariable=var,
                values=options,
                state="readonly",
                width=16
            )

            combo.grid(
                row=1, column=col,
                padx=5, pady=10
            )

            combo.bind(
                "<<ComboboxSelected>>",
                lambda event: self.load()
            )

        # 操作按鈕
        buttons = tk.Frame(parent, bg=BG)
        buttons.pack(fill="x", pady=5)

        for text, command in [
            ("新增修課紀錄", self.add),
            ("修改修課紀錄", self.edit),
            ("修改課程資料", self.edit_course),
            ("刪除紀錄", self.delete),
            ("重新整理", self.load)
        ]:

            ttk.Button(
                buttons,
                text=text,
                command=command
            ).pack(side="left", padx=4)

        # 課程清單
        table = tk.Frame(parent, bg=BG)
        table.pack(fill="both", expand=True, pady=10)

        columns = [
            ("semester", "原始學期", 85),
            ("status", "狀態", 90),
            ("name", "課程名稱", 170),
            ("credits", "原始學分", 80),
            ("category", "原始類別", 100),
            ("method", "修課方式", 100),
            ("recognized", "認列類別", 100),
            ("recognized_credits", "認列學分", 80),
            ("recognition_semester", "抵免認列學期", 110),
            ("area", "通識領域", 100)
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
                minwidth=70,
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
            "passed", foreground="#238636"
        )

        self.tree.tag_configure(
            "failed", foreground="#B91C1C"
        )

        self.tree.tag_configure(
            "pending", foreground="#B45309"
        )

        self.tree.bind(
            "<Double-1>",
            lambda event: self.edit()
        )

        self.summary = tk.Label(
            parent, text="", bg=BG, font=FONT
        )

        self.summary.pack(anchor="w", pady=10)

        self.load()


    # 讀取及篩選課程
    def load(self):

        try:

            records = get_records(self.student_id)

            for item in self.tree.get_children():
                self.tree.delete(item)

            count = 0
            keyword = self.keyword.get().strip().lower()

            for r in records:

                searchable = (
                    r["course_name"] + " "
                    + (r["course_code"] or "")
                ).lower()

                if keyword not in searchable:
                    continue

                if (
                    self.category.get() != "全部"
                    and self.category.get() not in (
                        r["category"],
                        r["recognized_category"]
                    )
                ):
                    continue

                if (
                    self.method.get() != "全部"
                    and r["method"] != self.method.get()
                ):
                    continue

                if (
                    self.status.get() != "全部"
                    and r["status"] != self.status.get()
                ):
                    continue

                status = r["status"]

                if status in ["已通過", "已核准"]:
                    tag = "passed"

                elif status in [
                    "未通過", "未核准", "退選"
                ]:
                    tag = "failed"

                else:
                    tag = "pending"

                recognition = ""

                if r["recognition_year"] is not None:

                    recognition = semester_name(
                        r["recognition_year"],
                        r["recognition_semester"]
                    )

                self.tree.insert(
                    "",
                    "end",
                    iid=str(r["record_id"]),
                    values=(
                        semester_name(
                            r["academic_year"],
                            r["semester"]
                        ),
                        status,
                        r["course_name"],
                        r["credits"],
                        r["category"],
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

                count += 1

            self.summary.config(
                text=f"顯示 {count} 筆修課紀錄"
            )

        except Exception as e:

            messagebox.showerror(
                "讀取失敗", str(e)
            )


    # 清除搜尋條件
    def reset(self):

        self.keyword.set("")
        self.category.set("全部")
        self.method.set("全部")
        self.status.set("全部")

        self.load()


    # 取得目前選擇的紀錄
    def selected_record(self):

        selected = self.tree.selection()

        if not selected:

            messagebox.showwarning(
                "提醒",
                "請先選擇一筆修課紀錄。"
            )

            return None

        return int(selected[0])


    # 新增修課紀錄
    def add(self):

        record_dialog(
            self.parent,
            self.student_id,
            self.load
        )


    # 修改修課紀錄
    def edit(self):

        record_id = self.selected_record()

        if record_id is None:
            return

        record_dialog(
            self.parent,
            self.student_id,
            self.load,
            record_id=record_id
        )


    # 修改課程基本資料
    def edit_course(self):

        record_id = self.selected_record()

        if record_id is None:
            return

        record = get_record(
            self.student_id, record_id
        )

        if record is None:
            return

        course_dialog(
            self.parent,
            self.student_id,
            lambda saved_id: self.load(),
            course_id=record["course_id"]
        )


    # 刪除修課紀錄
    def delete(self):

        record_id = self.selected_record()

        if record_id is None:
            return

        if not messagebox.askyesno(
            "確認刪除",
            "確定刪除此筆修課紀錄嗎？\n"
            "其他學期的同課程紀錄不會受到影響。"
        ):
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

            messagebox.showerror(
                "刪除失敗", str(e)
            )


# =========================================
# 提供 app.py 呼叫的介面入口
# =========================================

def show_page(parent, student_id):

    CoursesPage(parent, student_id)
