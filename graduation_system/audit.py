
import tkinter as tk
from tkinter import ttk, messagebox

from db import connect
from courses import get_records, CATEGORIES


BG = "#F4F6F9"
FG = "#243447"
FONT = ("Noto Sans CJK TC", 11)


# =========================================
# 畢業門檻欄位對照
# =========================================

CATEGORY_FIELDS = {
    "共同必修": "common_required",
    "通識課程": "general_education",
    "專業必修": "professional_required",
    "專業選修": "professional_elective",
    "外系必修": "external_required",
    "外系選修": "external_elective"
}


# =========================================
# 讀取畢業門檻
# =========================================

def get_requirements(student_id):

    with connect() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT *
                FROM graduation_requirements
                WHERE student_id = %s
            """, (student_id,))

            result = cur.fetchone()

    return result or {}


# =========================================
# 讀取通識領域
# =========================================

def get_areas(student_id):

    with connect() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT *
                FROM general_education_areas
                WHERE student_id = %s
                ORDER BY area_id
            """, (student_id,))

            return cur.fetchall()


# =========================================
# 讀取非學分門檻
# =========================================

def get_non_credit_requirements(student_id):

    with connect() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT *
                FROM non_credit_requirements
                WHERE student_id = %s
                ORDER BY requirement_id
            """, (student_id,))

            return cur.fetchall()


# =========================================
# 取得所有課程的等效關聯
# =========================================

def get_course_map(student_id):

    with connect() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT course_id,
                       equivalent_course_id,
                       repeatable
                FROM courses
                WHERE student_id = %s
            """, (student_id,))

            rows = cur.fetchall()

    return {
        r["course_id"]: r
        for r in rows
    }


# =========================================
# 找出等效課程群組的根節點
# =========================================

def get_equivalent_root(course_id, course_map):

    visited = set()
    current = course_id

    while current in course_map:

        if current in visited:

            raise ValueError(
                "發現等效課程循環關聯，"
                "請先修正課程設定。"
            )

        visited.add(current)

        equivalent_id = course_map[current][
            "equivalent_course_id"
        ]

        if equivalent_id is None:
            return current

        if equivalent_id not in course_map:

            raise ValueError(
                "等效課程關聯不存在或不屬於目前學生。"
            )

        current = equivalent_id

    return current


# =========================================
# 判斷是否已正式取得學分
# =========================================

def is_actual(record):

    return (
        (
            record["method"] == "一般修課"
            and record["status"] == "已通過"
        )
        or
        (
            record["method"] == "學分抵免"
            and record["status"] == "已核准"
        )
    )


# =========================================
# 判斷是否可以納入預估學分
# =========================================

def is_projected(record):

    return (
        is_actual(record)
        or
        (
            record["method"] == "一般修課"
            and record["status"] in [
                "修課中",
                "預計修習"
            ]
        )
    )


# =========================================
# 取得認列學分
# =========================================

def get_credit_value(record):

    if record["recognized_credits"] is not None:

        return record["recognized_credits"]

    return record["credits"]


# =========================================
# 取得學分認列順序
# =========================================

def record_priority(record):

    # 實際取得學分優先於預估學分
    actual_priority = (
        0 if is_actual(record) else 1
    )

    # 已核准抵免使用認列學期排序
    if (
        record["method"] == "學分抵免"
        and record["recognition_year"] is not None
    ):

        year = record["recognition_year"]
        semester = record["recognition_semester"]

    else:

        year = record["academic_year"]
        semester = record["semester"]

    return (
        actual_priority,
        year,
        semester,
        record["record_id"]
    )


# =========================================
# 共用：計算門檻完成狀態
# =========================================

def check_requirement(required, earned):

    if required is None:

        return {
            "required": None,
            "earned": earned,
            "remaining": None,
            "status": "尚未設定"
        }

    remaining = max(required - earned, 0)

    return {
        "required": required,
        "earned": earned,
        "remaining": remaining,
        "status": (
            "已達成"
            if remaining == 0
            else "未達成"
        )
    }


# =========================================
# 核心：完整畢業學分計算
# =========================================

def calculate_audit(student_id, projected=False):

    records = get_records(student_id)

    requirements = get_requirements(student_id)

    areas = get_areas(student_id)

    non_credit = get_non_credit_requirements(
        student_id
    )

    course_map = get_course_map(student_id)

    # 取得學生的預計畢業學期
    with connect() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT current_year,
                       current_grade,
                       study_duration,
                       graduation_year,
                       graduation_semester
                FROM students
                WHERE student_id = %s
            """, (student_id,))

            student = cur.fetchone()

    if student is None:
        raise ValueError("找不到學生資料。")

    graduation_year = student["graduation_year"]
    graduation_semester = student["graduation_semester"]

    if graduation_year is None or graduation_semester is None:

        graduation_year = (
            student["current_year"]
            + student["study_duration"]
            - student["current_grade"]
        )

        graduation_semester = 2

    graduation = (
        graduation_year,
        graduation_semester
    )

    # =====================================
    # 篩選符合認列資格的修課紀錄
    # =====================================

    candidates = []

    for record in records:

        if projected:

            if not is_projected(record):
                continue

            # 尚未完成的課程必須在預計畢業前
            if not is_actual(record):

                term = (
                    record["academic_year"],
                    record["semester"]
                )

                if term > graduation:
                    continue

        else:

            if not is_actual(record):
                continue

        candidates.append(record)

    candidates.sort(key=record_priority)

    # =====================================
    # 初始化統計變數
    # =====================================

    category_credits = {
        category: 0
        for category in CATEGORIES
    }

    area_credits = {
        area["area_id"]: 0
        for area in areas
    }

    counted_groups = set()

    accepted_records = []
    duplicate_records = []

    external_used = 0
    external_excluded = 0

    external_limit = requirements.get(
        "external_credit_limit"
    )

    # =====================================
    # 逐筆進行學分認列
    # =====================================

    for record in candidates:

        course_id = record["course_id"]

        category = (
            record["recognized_category"]
            or record["category"]
        )

        credits = get_credit_value(record)

        if category not in category_credits:

            raise ValueError(
                f'課程「{record["course_name"]}」'
                "的認列類別不正確。"
            )

        # ---------------------------------
        # 重修及等效課程去重
        # ---------------------------------

        if record["repeatable"]:

            group = (
                "record",
                record["record_id"]
            )

        else:

            root = get_equivalent_root(
                course_id,
                course_map
            )

            group = ("course", root)

        if group in counted_groups:

            duplicate_records.append(record)
            continue

        counted_groups.add(group)

        # ---------------------------------
        # 外系學分認列上限
        # ---------------------------------

        # 以原始課程類別判斷是否屬於外系
        # 即使認列為專業選修，仍受外系上限限制

        is_external = record["category"] in [
            "外系必修",
            "外系選修"
        ]

        recognized = credits

        if is_external:

            if external_limit is not None:

                remaining = max(
                    external_limit - external_used,
                    0
                )

                recognized = min(
                    credits,
                    remaining
                )

                external_excluded += (
                    credits - recognized
                )

            external_used += recognized

        # ---------------------------------
        # 認列至指定畢業類別
        # ---------------------------------

        category_credits[category] += recognized

        # ---------------------------------
        # 通識領域學分
        # ---------------------------------

        if category == "通識課程":

            area_id = record["area_id"]

            if area_id in area_credits:

                area_credits[area_id] += recognized

        accepted_records.append({
            "record_id": record["record_id"],
            "course_name": record["course_name"],
            "category": category,
            "original_credits": credits,
            "accepted_credits": recognized,
            "status": record["status"]
        })

    # =====================================
    # 計算總學分
    # =====================================

    total = sum(category_credits.values())

    total_result = check_requirement(
        requirements.get("total_credits"),
        total
    )

    # =====================================
    # 計算各類別學分門檻
    # =====================================

    category_results = {}

    for category, field in CATEGORY_FIELDS.items():

        required = requirements.get(field)

        category_results[category] = check_requirement(
            required,
            category_credits[category]
        )

    # =====================================
    # 計算通識領域門檻
    # =====================================

    area_results = []

    for area in areas:

        result = check_requirement(
            area["required_credits"],
            area_credits[area["area_id"]]
        )

        result["area_id"] = area["area_id"]
        result["area_name"] = area["area_name"]

        area_results.append(result)

    # =====================================
    # 非學分門檻
    # =====================================

    completed_count = sum(
        1 for r in non_credit
        if r["is_completed"]
    )

    non_credit_passed = all(
        r["is_completed"]
        for r in non_credit
    )

    # =====================================
    # 判斷整體畢業審核結果
    # =====================================

    required_checks = [
        total_result,
        *category_results.values(),
        *area_results
    ]

    # 外系必修及外系選修為選填門檻
    # 未設定時不阻擋整體審核
    required_checks = [
        total_result,
        category_results["共同必修"],
        category_results["通識課程"],
        category_results["專業必修"],
        category_results["專業選修"],
        *area_results
    ] + [
        category_results[c]
        for c in ["外系必修", "外系選修"]
        if category_results[c]["required"] is not None
    ]

    has_unset = any(
        r["required"] is None
        for r in required_checks
    )

    has_failed = any(
        r["status"] == "未達成"
        for r in required_checks
    )

    if has_unset:

        overall_status = "畢業門檻尚未設定完整"

    elif has_failed or not non_credit_passed:

        overall_status = "尚未達成畢業門檻"

    else:

        overall_status = "已達成已設定的畢業門檻"

    # =====================================
    # 回傳所有審核結果
    # =====================================

    return {
        "total": total,
        "total_result": total_result,
        "category_credits": category_credits,
        "category_results": category_results,
        "area_results": area_results,
        "non_credit": non_credit,
        "non_credit_completed": completed_count,
        "non_credit_total": len(non_credit),
        "external_used": external_used,
        "external_limit": external_limit,
        "external_excluded": external_excluded,
        "accepted_records": accepted_records,
        "duplicate_records": duplicate_records,
        "overall_status": overall_status,
        "projected": projected
    }


# =========================================
# 完整畢業審核主介面
# =========================================

class AuditPage:

    def __init__(self, parent, student_id):

        self.parent = parent
        self.student_id = student_id

        self.mode = tk.StringVar(
            value="實際畢業審核"
        )

        # =================================
        # 審核模式
        # =================================

        controls = tk.Frame(parent, bg=BG)
        controls.pack(fill="x", pady=10)

        for text in [
            "實際畢業審核",
            "預估畢業審核"
        ]:

            ttk.Radiobutton(
                controls,
                text=text,
                value=text,
                variable=self.mode,
                command=self.load
            ).pack(side="left", padx=10)

        ttk.Button(
            controls,
            text="重新審核",
            command=self.load
        ).pack(side="right", padx=5)

        # =================================
        # 整體審核結果
        # =================================

        self.result_label = tk.Label(
            parent,
            text="",
            font=("Noto Sans CJK TC", 18, "bold"),
            bg=BG,
            fg=FG
        )

        self.result_label.pack(
            anchor="w", pady=10
        )

        self.total_label = tk.Label(
            parent,
            text="",
            font=FONT,
            bg=BG,
            fg=FG
        )

        self.total_label.pack(
            anchor="w", pady=5
        )

        self.progress = ttk.Progressbar(
            parent,
            mode="determinate",
            maximum=100
        )

        self.progress.pack(
            fill="x", pady=10
        )

        # =================================
        # 建立審核結果分頁
        # =================================

        notebook = ttk.Notebook(parent)

        notebook.pack(
            fill="both",
            expand=True,
            pady=10
        )

        credit_page = tk.Frame(notebook, bg=BG)
        area_page = tk.Frame(notebook, bg=BG)
        non_credit_page = tk.Frame(notebook, bg=BG)
        recognition_page = tk.Frame(notebook, bg=BG)

        notebook.add(
            credit_page,
            text="學分門檻"
        )

        notebook.add(
            area_page,
            text="通識領域"
        )

        notebook.add(
            non_credit_page,
            text="非學分門檻"
        )

        notebook.add(
            recognition_page,
            text="學分認列明細"
        )

        # 學分門檻及通識領域共用欄位
        credit_columns = [
            ("name", "審核項目", 180),
            ("required", "要求學分", 100),
            ("earned", "認列學分", 100),
            ("remaining", "尚缺學分", 100),
            ("status", "審核結果", 120)
        ]

        self.credit_tree = self.create_tree(
            credit_page,
            credit_columns
        )

        self.area_tree = self.create_tree(
            area_page,
            credit_columns
        )

        self.non_credit_tree = self.create_tree(
            non_credit_page,
            [
                ("name", "門檻名稱", 220),
                ("status", "完成狀態", 120),
                ("date", "完成日期", 120),
                ("notes", "備註", 200)
            ]
        )

        self.recognition_tree = self.create_tree(
            recognition_page,
            [
                ("name", "課程名稱", 180),
                ("category", "認列類別", 110),
                ("original", "認列前學分", 100),
                ("accepted", "實際採計", 100),
                ("status", "修課狀態", 100)
            ]
        )

        self.external_label = tk.Label(
            recognition_page,
            text="",
            font=FONT,
            bg=BG,
            fg=FG,
            justify="left"
        )

        self.external_label.pack(
            anchor="w", padx=10, pady=10
        )

        tk.Label(
            parent,
            text=(
                "本系統依使用者輸入的課程及畢業門檻進行審核，"
                "不代表學校正式畢業資格。\n"
                "預估審核假設畢業前規劃的課程皆順利通過，"
                "非學分門檻仍依目前完成狀態判定。"
            ),
            font=FONT,
            bg=BG,
            fg="#64748B",
            justify="left",
            wraplength=850
        ).pack(anchor="w", pady=10)

        self.load()


    # =====================================
    # 建立審核結果表格
    # =====================================

    def create_tree(self, parent, columns):

        frame = tk.Frame(parent, bg=BG)
        frame.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        tree = ttk.Treeview(
            frame,
            columns=[c[0] for c in columns],
            show="headings"
        )

        for key, label, width in columns:

            tree.heading(key, text=label)

            tree.column(
                key,
                width=width,
                anchor="center",
                stretch=False
            )

        vertical = ttk.Scrollbar(
            frame,
            orient="vertical",
            command=tree.yview
        )

        horizontal = ttk.Scrollbar(
            frame,
            orient="horizontal",
            command=tree.xview
        )

        tree.configure(
            yscrollcommand=vertical.set,
            xscrollcommand=horizontal.set
        )

        vertical.pack(side="right", fill="y")
        horizontal.pack(side="bottom", fill="x")

        tree.pack(fill="both", expand=True)

        tree.tag_configure(
            "passed",
            foreground="#238636"
        )

        tree.tag_configure(
            "failed",
            foreground="#B91C1C"
        )

        tree.tag_configure(
            "unset",
            foreground="#64748B"
        )

        return tree


    # =====================================
    # 清除表格資料
    # =====================================

    def clear_tree(self, tree):

        for item in tree.get_children():

            tree.delete(item)


    # =====================================
    # 新增一筆審核結果
    # =====================================

    def insert_result(
        self,
        tree,
        name,
        result,
        optional=False
    ):

        required = result["required"]
        remaining = result["remaining"]
        status = result["status"]

        if required is None:

            tag = "unset"

            if optional:
                status = "未設定選填門檻"

        elif status == "已達成":

            tag = "passed"

        else:

            tag = "failed"

        tree.insert(
            "",
            "end",
            values=(
                name,
                "—" if required is None else required,
                result["earned"],
                "—" if remaining is None else remaining,
                status
            ),
            tags=(tag,)
        )


    # =====================================
    # 執行審核並更新介面
    # =====================================

    def load(self):

        try:

            projected = (
                self.mode.get() == "預估畢業審核"
            )

            result = calculate_audit(
                self.student_id,
                projected=projected
            )

            # ---------------------------------
            # 更新整體結果
            # ---------------------------------

            overall = result["overall_status"]

            if overall.startswith("已達成"):

                color = "#238636"

            elif overall.startswith("尚未達成"):

                color = "#B91C1C"

            else:

                color = "#B45309"

            self.result_label.config(
                text=overall,
                fg=color
            )

            total = result["total_result"]
            required = total["required"]

            if required is None:

                self.total_label.config(
                    text=(
                        f'認列學分：{result["total"]}'
                        "　畢業總學分尚未設定"
                    )
                )

                self.progress["value"] = 0

            else:

                self.total_label.config(
                    text=(
                        f'認列學分：{result["total"]}'
                        f' / {required}'
                        f'　尚缺：{total["remaining"]} 學分'
                    )
                )

                percent = (
                    result["total"] / required * 100
                    if required > 0
                    else 100
                )

                self.progress["value"] = min(
                    percent, 100
                )

            # ---------------------------------
            # 清除舊資料
            # ---------------------------------

            for tree in [
                self.credit_tree,
                self.area_tree,
                self.non_credit_tree,
                self.recognition_tree
            ]:

                self.clear_tree(tree)

            # ---------------------------------
            # 畢業總學分及各類別門檻
            # ---------------------------------

            self.insert_result(
                self.credit_tree,
                "畢業總學分",
                total
            )

            for category, item in result[
                "category_results"
            ].items():

                self.insert_result(
                    self.credit_tree,
                    category,
                    item,
                    optional=category in [
                        "外系必修",
                        "外系選修"
                    ]
                )

            # ---------------------------------
            # 通識領域審核
            # ---------------------------------

            for area in result["area_results"]:

                self.insert_result(
                    self.area_tree,
                    area["area_name"],
                    area
                )

            if not result["area_results"]:

                self.area_tree.insert(
                    "",
                    "end",
                    values=(
                        "尚未設定通識領域",
                        "—", "—", "—", "—"
                    ),
                    tags=("unset",)
                )

            # ---------------------------------
            # 非學分門檻審核
            # ---------------------------------

            for item in result["non_credit"]:

                completed = item["is_completed"]

                self.non_credit_tree.insert(
                    "",
                    "end",
                    values=(
                        item["requirement_name"],
                        (
                            "已完成"
                            if completed
                            else "未完成"
                        ),
                        item["completion_date"] or "",
                        item["notes"] or ""
                    ),
                    tags=(
                        "passed"
                        if completed
                        else "failed",
                    )
                )

            if not result["non_credit"]:

                self.non_credit_tree.insert(
                    "",
                    "end",
                    values=(
                        "尚未設定非學分門檻",
                        "—", "", ""
                    ),
                    tags=("unset",)
                )

            # ---------------------------------
            # 學分認列明細
            # ---------------------------------

            for record in result["accepted_records"]:

                self.recognition_tree.insert(
                    "",
                    "end",
                    values=(
                        record["course_name"],
                        record["category"],
                        record["original_credits"],
                        record["accepted_credits"],
                        record["status"]
                    )
                )

            # 顯示未重複採計的課程
            for record in result["duplicate_records"]:

                self.recognition_tree.insert(
                    "",
                    "end",
                    values=(
                        record["course_name"],
                        (
                            record["recognized_category"]
                            or record["category"]
                        ),
                        get_credit_value(record),
                        0,
                        "重複課程"
                    ),
                    tags=("unset",)
                )

            limit = result["external_limit"]

            limit_text = (
                "未設定"
                if limit is None
                else str(limit)
            )

            self.external_label.config(
                text=(
                    f'外系學分已認列：'
                    f'{result["external_used"]} 學分\n'
                    f'外系學分認列上限：{limit_text}\n'
                    f'因重修或等效課程未重複採計：'
                    f'{len(result["duplicate_records"])} 筆'
                )
            )

        except Exception as e:

            messagebox.showerror(
                "審核失敗", str(e)
            )


# =========================================
# 提供 app.py 呼叫的介面入口
# =========================================

def show_page(parent, student_id):

    AuditPage(parent, student_id)
