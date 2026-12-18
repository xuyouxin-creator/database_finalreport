
import tkinter as tk
from tkinter import ttk, messagebox

from planning import (
    get_student,
    get_graduation_semester
)

from audit import calculate_audit


BG = "#F4F6F9"
FG = "#243447"
FONT = ("Noto Sans CJK TC", 11)


# =========================================
# 畢業進度總覽主介面
# =========================================

class DashboardPage:

    def __init__(self, parent, student_id):

        self.parent = parent
        self.student_id = student_id

        # =================================
        # 建立可垂直捲動的頁面
        # =================================

        container = tk.Frame(parent, bg=BG)

        container.pack(
            fill="both",
            expand=True
        )

        self.canvas = tk.Canvas(
            container,
            bg=BG,
            highlightthickness=0
        )

        scrollbar = ttk.Scrollbar(
            container,
            orient="vertical",
            command=self.canvas.yview
        )

        self.canvas.configure(
            yscrollcommand=scrollbar.set
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.content = tk.Frame(
            self.canvas,
            bg=BG
        )

        self.window_id = self.canvas.create_window(
            (0, 0),
            window=self.content,
            anchor="nw"
        )

        self.content.bind(
            "<Configure>",
            self.update_scroll
        )

        self.canvas.bind(
            "<Configure>",
            self.resize_content
        )

        self.load()


    # =====================================
    # 更新捲動範圍
    # =====================================

    def update_scroll(self, event=None):

        self.canvas.configure(
            scrollregion=self.canvas.bbox("all")
        )


    # =====================================
    # 自動調整內容寬度
    # =====================================

    def resize_content(self, event):

        self.canvas.itemconfigure(
            self.window_id,
            width=event.width
        )


    # =====================================
    # 建立區塊標題
    # =====================================

    def section_title(self, parent, text):

        tk.Label(
            parent,
            text=text,
            font=("Noto Sans CJK TC", 15, "bold"),
            bg=BG,
            fg=FG
        ).pack(
            anchor="w",
            pady=(20, 10)
        )


    # =====================================
    # 建立資訊卡片
    # =====================================

    def create_card(
        self,
        parent,
        title,
        value,
        color=FG,
        description=""
    ):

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
            padx=5,
            pady=5
        )

        tk.Label(
            card,
            text=title,
            font=FONT,
            bg="white",
            fg="#64748B"
        ).pack(pady=(15, 5))

        tk.Label(
            card,
            text=value,
            font=("Noto Sans CJK TC", 24, "bold"),
            bg="white",
            fg=color
        ).pack(pady=5)

        tk.Label(
            card,
            text=description,
            font=("Noto Sans CJK TC", 10),
            bg="white",
            fg="#64748B"
        ).pack(pady=(0, 15))

        return card


    # =====================================
    # 建立學分進度條
    # =====================================

    def create_progress_row(
        self,
        parent,
        name,
        result
    ):

        frame = tk.Frame(
            parent,
            bg="white"
        )

        frame.pack(
            fill="x",
            padx=20,
            pady=8
        )

        frame.columnconfigure(
            1, weight=1
        )

        required = result["required"]
        earned = result["earned"]

        tk.Label(
            frame,
            text=name,
            font=FONT,
            bg="white",
            fg=FG,
            width=12,
            anchor="w"
        ).grid(
            row=0,
            column=0,
            sticky="w",
            padx=(0, 10)
        )

        # 未設定門檻
        if required is None:

            tk.Label(
                frame,
                text="尚未設定門檻",
                font=FONT,
                bg="white",
                fg="#64748B"
            ).grid(
                row=0,
                column=1,
                sticky="w"
            )

            tk.Label(
                frame,
                text=f"{earned} 學分",
                font=FONT,
                bg="white",
                fg=FG
            ).grid(
                row=0,
                column=2,
                padx=10
            )

            return

        # 計算完成比例
        percent = (
            earned / required * 100
            if required > 0
            else 100
        )

        progress = ttk.Progressbar(
            frame,
            mode="determinate",
            maximum=100,
            value=min(percent, 100)
        )

        progress.grid(
            row=0,
            column=1,
            sticky="ew",
            padx=10
        )

        tk.Label(
            frame,
            text=f"{earned} / {required}",
            font=FONT,
            bg="white",
            fg=FG,
            width=10
        ).grid(
            row=0,
            column=2,
            padx=5
        )

        completed = earned >= required

        tk.Label(
            frame,
            text=(
                "已達成"
                if completed
                else f"尚缺 {required - earned}"
            ),
            font=FONT,
            bg="white",
            fg=(
                "#238636"
                if completed
                else "#B45309"
            ),
            width=10
        ).grid(
            row=0,
            column=3,
            padx=5
        )


    # =====================================
    # 重新讀取畢業進度
    # =====================================

    def load(self):

        try:

            student = get_student(
                self.student_id
            )

            actual = calculate_audit(
                self.student_id,
                projected=False
            )

            projected = calculate_audit(
                self.student_id,
                projected=True
            )

            graduation_year, graduation_semester = (
                get_graduation_semester(student)
            )

            # 清除原本的畫面
            for widget in self.content.winfo_children():

                widget.destroy()

            # =================================
            # 學生基本資訊
            # =================================

            header = tk.Frame(
                self.content,
                bg=BG
            )

            header.pack(
                fill="x",
                padx=10,
                pady=10
            )

            tk.Label(
                header,
                text=(
                    f'{student["student_name"]}'
                    " 的畢業進度"
                ),
                font=("Noto Sans CJK TC", 20, "bold"),
                bg=BG,
                fg=FG
            ).pack(
                side="left"
            )

            ttk.Button(
                header,
                text="重新整理",
                command=self.load
            ).pack(
                side="right"
            )

            tk.Label(
                self.content,
                text=(
                    f'{student["school"]}'
                    f'｜{student["department"]}'
                    f'｜{student["student_type"]}'
                ),
                font=FONT,
                bg=BG,
                fg="#64748B"
            ).pack(
                anchor="w",
                padx=10
            )

            # =================================
            # 目前及預計畢業學期
            # =================================

            semester_frame = tk.Frame(
                self.content,
                bg=BG
            )

            semester_frame.pack(
                fill="x",
                pady=10
            )

            self.create_card(
                semester_frame,
                "目前學期",
                (
                    f'{student["current_year"]}'
                    f'-{student["current_semester"]}'
                ),
                description=(
                    f'目前年級：大{student["current_grade"]}'
                )
            )

            self.create_card(
                semester_frame,
                "預計畢業學期",
                f"{graduation_year}-{graduation_semester}",
                description=(
                    f'適用課程年度：'
                    f'{student["curriculum_year"]}'
                )
            )

            # =================================
            # 畢業學分統計
            # =================================

            total = actual["total_result"]
            required = total["required"]
            remaining = total["remaining"]

            if required is None:

                percent = None

            elif required > 0:

                percent = (
                    actual["total"] / required * 100
                )

            else:

                percent = 100

            credit_frame = tk.Frame(
                self.content,
                bg=BG
            )

            credit_frame.pack(
                fill="x",
                pady=5
            )

            self.create_card(
                credit_frame,
                "已取得學分",
                str(actual["total"]),
                color="#238636",
                description="正式認列學分"
            )

            self.create_card(
                credit_frame,
                "畢業要求學分",
                (
                    "未設定"
                    if required is None
                    else str(required)
                ),
                description="依使用者設定"
            )

            self.create_card(
                credit_frame,
                "尚缺學分",
                (
                    "—"
                    if remaining is None
                    else str(remaining)
                ),
                color="#B45309",
                description="畢業總學分差額"
            )

            # =================================
            # 整體畢業進度
            # =================================

            progress_card = tk.Frame(
                self.content,
                bg="white",
                highlightbackground="#E2E8F0",
                highlightthickness=1
            )

            progress_card.pack(
                fill="x",
                padx=5,
                pady=10
            )

            tk.Label(
                progress_card,
                text="畢業總學分完成進度",
                font=FONT,
                bg="white",
                fg=FG
            ).pack(
                anchor="w",
                padx=20,
                pady=(15, 5)
            )

            tk.Label(
                progress_card,
                text=(
                    "尚未設定"
                    if percent is None
                    else f"{percent:.1f}%"
                ),
                font=("Noto Sans CJK TC", 26, "bold"),
                bg="white",
                fg="#496783"
            ).pack(
                anchor="w",
                padx=20
            )

            progress = ttk.Progressbar(
                progress_card,
                mode="determinate",
                maximum=100,
                value=(
                    0 if percent is None
                    else min(percent, 100)
                )
            )

            progress.pack(
                fill="x",
                padx=20,
                pady=15
            )

            tk.Label(
                progress_card,
                text=actual["overall_status"],
                font=FONT,
                bg="white",
                fg=(
                    "#238636"
                    if actual["overall_status"].startswith(
                        "已達成"
                    )
                    else "#B45309"
                )
            ).pack(
                anchor="w",
                padx=20,
                pady=(0, 15)
            )

            # =================================
            # 各類別學分進度
            # =================================

            self.section_title(
                self.content,
                "各類別學分進度"
            )

            category_card = tk.Frame(
                self.content,
                bg="white",
                highlightbackground="#E2E8F0",
                highlightthickness=1
            )

            category_card.pack(
                fill="x",
                padx=5,
                pady=5
            )

            for category, result in actual[
                "category_results"
            ].items():

                self.create_progress_row(
                    category_card,
                    category,
                    result
                )

            # =================================
            # 通識領域進度
            # =================================

            self.section_title(
                self.content,
                "通識領域完成進度"
            )

            area_card = tk.Frame(
                self.content,
                bg="white",
                highlightbackground="#E2E8F0",
                highlightthickness=1
            )

            area_card.pack(
                fill="x",
                padx=5,
                pady=5
            )

            if actual["area_results"]:

                for area in actual["area_results"]:

                    self.create_progress_row(
                        area_card,
                        area["area_name"],
                        area
                    )

            else:

                tk.Label(
                    area_card,
                    text="尚未設定通識領域。",
                    font=FONT,
                    bg="white",
                    fg="#64748B"
                ).pack(
                    anchor="w",
                    padx=20,
                    pady=15
                )

            # =================================
            # 非學分門檻
            # =================================

            self.section_title(
                self.content,
                "非學分畢業門檻"
            )

            non_credit_card = tk.Frame(
                self.content,
                bg="white",
                highlightbackground="#E2E8F0",
                highlightthickness=1
            )

            non_credit_card.pack(
                fill="x",
                padx=5,
                pady=5
            )

            completed = actual[
                "non_credit_completed"
            ]

            count = actual[
                "non_credit_total"
            ]

            tk.Label(
                non_credit_card,
                text=(
                    f"已完成 {completed} / {count} 項"
                    if count
                    else "尚未設定非學分門檻"
                ),
                font=("Noto Sans CJK TC", 13, "bold"),
                bg="white",
                fg=FG
            ).pack(
                anchor="w",
                padx=20,
                pady=15
            )

            for requirement in actual["non_credit"]:

                row = tk.Frame(
                    non_credit_card,
                    bg="white"
                )

                row.pack(
                    fill="x",
                    padx=20,
                    pady=5
                )

                tk.Label(
                    row,
                    text=requirement["requirement_name"],
                    font=FONT,
                    bg="white",
                    fg=FG
                ).pack(side="left")

                is_completed = requirement[
                    "is_completed"
                ]

                tk.Label(
                    row,
                    text=(
                        "已完成"
                        if is_completed
                        else "未完成"
                    ),
                    font=FONT,
                    bg="white",
                    fg=(
                        "#238636"
                        if is_completed
                        else "#B45309"
                    )
                ).pack(side="right")

            # =================================
            # 預估畢業學分
            # =================================

            self.section_title(
                self.content,
                "未來修課預估"
            )

            projected_frame = tk.Frame(
                self.content,
                bg=BG
            )

            projected_frame.pack(
                fill="x",
                pady=5
            )

            self.create_card(
                projected_frame,
                "目前正式認列",
                str(actual["total"]),
                description="已取得學分"
            )

            self.create_card(
                projected_frame,
                "預估新增認列",
                str(
                    projected["total"]
                    - actual["total"]
                ),
                color="#496783",
                description="修課中及預計修習"
            )

            self.create_card(
                projected_frame,
                "預估畢業學分",
                str(projected["total"]),
                color="#238636",
                description="假設規劃課程皆通過"
            )

            projected_remaining = projected[
                "total_result"
            ]["remaining"]

            if projected_remaining is None:

                text = "畢業總學分尚未設定。"

            elif projected_remaining == 0:

                text = (
                    "依目前修課規劃，"
                    "預估可達到畢業總學分要求。"
                )

            else:

                text = (
                    f"完成目前修課規劃後，"
                    f"預估仍缺 {projected_remaining} 學分。"
                )

            tk.Label(
                self.content,
                text=(
                    text + "\n"
                    + projected["overall_status"]
                ),
                font=FONT,
                bg=BG,
                fg=FG,
                justify="left"
            ).pack(
                anchor="w",
                padx=10,
                pady=10
            )

            # =================================
            # 使用說明
            # =================================

            tk.Label(
                self.content,
                text=(
                    "畢業總學分達標不代表所有畢業門檻皆已完成。\n"
                    "詳細結果請至完整畢業審核查看。"
                ),
                font=FONT,
                bg=BG,
                fg="#64748B",
                justify="left"
            ).pack(
                anchor="w",
                padx=10,
                pady=(10, 25)
            )

        except Exception as e:

            messagebox.showerror(
                "讀取失敗", str(e)
            )


# =========================================
# 提供 app.py 呼叫的介面入口
# =========================================

def show_page(parent, student_id):

    DashboardPage(parent, student_id)
