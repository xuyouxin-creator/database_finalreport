
import tkinter as tk
from tkinter import ttk, messagebox

from courses import (
    get_records,
    semester_name,
    NORMAL_STATUS,
    TRANSFER_STATUS
)


BG = "#F4F6F9"
FG = "#243447"
FONT = ("Noto Sans CJK TC", 11)


# =========================================
# 歷年修課紀錄主介面
# =========================================

class HistoryPage:

    def __init__(self, parent, student_id):

        self.parent = parent
        self.student_id = student_id

        self.semester_filter = tk.StringVar(
            value="全部學期"
        )

        self.status_filter = tk.StringVar(
            value="全部狀態"
        )

        # 儲存讀取的修課紀錄
        self.records = []

        tk.Label(
            parent,
            text="依學期查看歷年修課及學分抵免紀錄。",
            font=FONT,
            bg=BG,
            fg="#64748B"
        ).pack(anchor="w", pady=(0, 15))

        # =================================
        # 篩選區域
        # =================================

        filters = tk.Frame(parent, bg=BG)
        filters.pack(fill="x", pady=5)

        tk.Label(
            filters,
            text="學期",
            bg=BG,
            font=FONT
        ).pack(side="left", padx=5)

        self.semester_combo = ttk.Combobox(
            filters,
            textvariable=self.semester_filter,
            state="readonly",
            width=15
        )

        self.semester_combo.pack(
            side="left", padx=5
        )

        self.semester_combo.bind(
            "<<ComboboxSelected>>",
            lambda event: self.display()
        )

        tk.Label(
            filters,
            text="修課狀態",
            bg=BG,
            font=FONT
        ).pack(side="left", padx=5)

        status_combo = ttk.Combobox(
            filters,
            textvariable=self.status_filter,
            values=(
                ["全部狀態"]
                + NORMAL_STATUS
                + TRANSFER_STATUS
            ),
            state="readonly",
            width=15
        )

        status_combo.pack(
            side="left", padx=5
        )

        status_combo.bind(
            "<<ComboboxSelected>>",
            lambda event: self.display()
        )

        ttk.Button(
            filters,
            text="重新整理",
            command=self.load
        ).pack(side="right", padx=5)

        # =================================
        # 統計資訊
        # =================================

        summary = tk.Frame(parent, bg=BG)
        summary.pack(fill="x", pady=15)

        self.attempted_label = self.create_card(
            summary,
            "累計修習學分",
            "#243447"
        )

        self.earned_label = self.create_card(
            summary,
            "取得學分（未去重）",
            "#238636"
        )

        self.count_label = self.create_card(
            summary,
            "修課紀錄數",
            "#496783"
        )

        # =================================
        # 展開及收合按鈕
        # =================================

        buttons = tk.Frame(parent, bg=BG)
        buttons.pack(fill="x", pady=5)

        ttk.Button(
            buttons,
            text="全部展開",
            command=self.expand_all
        ).pack(side="left", padx=5)

        ttk.Button(
            buttons,
            text="全部收合",
            command=self.collapse_all
        ).pack(side="left", padx=5)

        # =================================
        # 歷年修課紀錄表格
        # =================================

        table = tk.Frame(parent, bg=BG)
        table.pack(fill="both", expand=True, pady=10)

        self.tree = ttk.Treeview(
            table,
            columns=(
                "status",
                "name",
                "category",
                "credits",
                "earned",
                "method"
            ),
            show="tree headings"
        )

        # 第一欄用來顯示學期及展開按鈕
        self.tree.heading("#0", text="學期")

        self.tree.column(
            "#0",
            width=140,
            minwidth=100,
            stretch=False
        )

        columns = [
            ("status", "狀態", 85),
            ("name", "課程名稱", 180),
            ("category", "課程類別", 100),
            ("credits", "原始學分", 80),
            ("earned", "取得學分", 80),
            ("method", "修課方式", 100)
        ]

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

        # 設定各種狀態顏色
        self.tree.tag_configure(
            "semester",
            background="#E2E8F0",
            foreground=FG,
            font=("Noto Sans CJK TC", 11, "bold")
        )

        self.tree.tag_configure(
            "passed",
            foreground="#238636"
        )

        self.tree.tag_configure(
            "failed",
            foreground="#B91C1C"
        )

        self.tree.tag_configure(
            "pending",
            foreground="#B45309"
        )

        # 雙擊紀錄可以查看詳細資料
        self.tree.bind(
            "<Double-1>",
            self.show_detail
        )

        tk.Label(
            parent,
            text=(
                "本頁保留歷次修課紀錄，取得學分尚未扣除"
                "重修、等效課程及外系認列上限。\n"
                "正式畢業認列學分請查看「完整畢業審核」。"
            ),
            font=FONT,
            bg=BG,
            fg="#64748B",
            justify="left",
            wraplength=850
        ).pack(anchor="w", pady=5)

        self.load()


    # =====================================
    # 建立統計卡片
    # =====================================

    def create_card(self, parent, title, color):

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
        ).pack(pady=(12, 5))

        value = tk.Label(
            card,
            text="0",
            font=("Noto Sans CJK TC", 24, "bold"),
            bg="white",
            fg=color
        )

        value.pack(pady=(0, 12))

        return value


    # =====================================
    # 讀取歷年修課紀錄
    # =====================================

    def load(self):

        try:

            records = get_records(self.student_id)

            # 歷年修課紀錄不包含尚未修習的規劃
            self.records = [
                r for r in records
                if r["status"] != "預計修習"
            ]

            semesters = sorted(
                {
                    (
                        r["academic_year"],
                        r["semester"]
                    )
                    for r in self.records
                },
                reverse=True
            )

            options = ["全部學期"] + [
                semester_name(year, semester)
                for year, semester in semesters
            ]

            self.semester_combo.config(
                values=options
            )

            if self.semester_filter.get() not in options:

                self.semester_filter.set("全部學期")

            self.display()

        except Exception as e:

            messagebox.showerror(
                "讀取失敗", str(e)
            )


    # =====================================
    # 計算單筆紀錄取得學分
    # =====================================

    def earned_credits(self, record):

        if record["status"] in [
            "已通過", "已核准"
        ]:

            if record["recognized_credits"] is not None:

                return record["recognized_credits"]

            return record["credits"]

        return 0


    # =====================================
    # 計算單筆紀錄修習學分
    # =====================================

    def attempted_credits(self, record):

        # 退選及尚未修習不列入修習學分
        if record["status"] in [
            "退選", "預計修習"
        ]:
            return 0

        return record["credits"]


    # =====================================
    # 依照篩選條件顯示修課紀錄
    # =====================================

    def display(self):

        for item in self.tree.get_children():
            self.tree.delete(item)

        groups = {}

        attempted_total = 0
        earned_total = 0
        record_count = 0

        for record in self.records:

            year = record["academic_year"]
            semester = record["semester"]

            name = semester_name(year, semester)

            # 學期篩選
            if (
                self.semester_filter.get() != "全部學期"
                and name != self.semester_filter.get()
            ):
                continue

            # 狀態篩選
            if (
                self.status_filter.get() != "全部狀態"
                and record["status"] != self.status_filter.get()
            ):
                continue

            key = (year, semester)

            if key not in groups:
                groups[key] = []

            groups[key].append(record)

            attempted_total += self.attempted_credits(
                record
            )

            earned_total += self.earned_credits(
                record
            )

            record_count += 1

        # =================================
        # 依學期建立可展開的群組
        # =================================

        for key in sorted(groups, reverse=True):

            year, semester = key
            records = groups[key]

            attempted = sum(
                self.attempted_credits(r)
                for r in records
            )

            earned = sum(
                self.earned_credits(r)
                for r in records
            )

            group_id = f"semester_{year}_{semester}"

            # 建立學期父節點
            self.tree.insert(
                "",
                "end",
                iid=group_id,
                text=semester_name(year, semester),
                values=(
                    "",
                    f"共 {len(records)} 筆紀錄",
                    "",
                    attempted,
                    earned,
                    ""
                ),
                tags=("semester",),
                open=True
            )

            # 建立該學期的課程子節點
            for record in records:

                status = record["status"]

                if status in ["已通過", "已核准"]:
                    tag = "passed"

                elif status in [
                    "未通過", "未核准", "退選"
                ]:
                    tag = "failed"

                else:
                    tag = "pending"

                self.tree.insert(
                    group_id,
                    "end",
                    iid=f'record_{record["record_id"]}',
                    text="",
                    values=(
                        status,
                        record["course_name"],
                        (
                            record["recognized_category"]
                            or record["category"]
                        ),
                        record["credits"],
                        self.earned_credits(record),
                        record["method"]
                    ),
                    tags=(tag,)
                )

        # 更新統計資訊
        self.attempted_label.config(
            text=str(attempted_total)
        )

        self.earned_label.config(
            text=str(earned_total)
        )

        self.count_label.config(
            text=str(record_count)
        )


    # =====================================
    # 全部展開
    # =====================================

    def expand_all(self):

        for item in self.tree.get_children():

            self.tree.item(
                item,
                open=True
            )


    # =====================================
    # 全部收合
    # =====================================

    def collapse_all(self):

        for item in self.tree.get_children():

            self.tree.item(
                item,
                open=False
            )


    # =====================================
    # 查看單筆修課詳細資料
    # =====================================

    def show_detail(self, event):

        item = self.tree.identify_row(event.y)

        if not item.startswith("record_"):
            return

        record_id = int(
            item.replace("record_", "")
        )

        record = next(
            (
                r for r in self.records
                if r["record_id"] == record_id
            ),
            None
        )

        if record is None:
            return

        recognition = "無"

        if record["recognition_year"] is not None:

            recognition = semester_name(
                record["recognition_year"],
                record["recognition_semester"]
            )

        detail = (
            f'課程名稱：{record["course_name"]}\n'
            f'課程代碼：{record["course_code"] or "無"}\n'
            f'原始修課學期：'
            f'{semester_name(record["academic_year"], record["semester"])}\n'
            f'修課方式：{record["method"]}\n'
            f'修課狀態：{record["status"]}\n'
            f'原始課程類別：{record["category"]}\n'
            f'原始學分：{record["credits"]}\n'
            f'認列類別：{record["recognized_category"] or "未認列"}\n'
            f'取得學分：{self.earned_credits(record)}\n'
            f'抵免認列學期：{recognition}\n'
            f'通識領域：{record["area_name"] or "無"}\n'
            f'原始學校：{record["original_school"] or "無"}\n'
            f'原始科系：{record["original_department"] or "無"}\n'
            f'備註：{record["notes"] or "無"}'
        )

        messagebox.showinfo(
            "修課詳細資料",
            detail
        )


# =========================================
# 提供 app.py 呼叫的介面入口
# =========================================

def show_page(parent, student_id):

    HistoryPage(parent, student_id)
