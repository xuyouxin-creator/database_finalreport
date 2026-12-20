import tkinter as tk
from tkinter import ttk, messagebox
from audit import calculate_audit, load_audit_data, is_actual
from common import get_graduation_semester, semester_name

BG = '#F4F6F9'
FG = '#243447'
MUTED = '#64748B'
BLUE = '#496783'
LIGHT = '#A4BCCF'
GREEN = '#238636'
WARN = '#B45309'
FONT = ('Noto Sans CJK TC', 11)


def semester_projection(student_id, data):
    records, requirements, areas, non_credit, course_map, student = data
    term = (student['current_year'], student['current_semester'])
    # 保留所有正式認列紀錄，只加入目前學期的未完成課程。
    selected = [r for r in records if is_actual(r) or
                (r['academic_year'], r['semester']) == term]
    return calculate_audit(student_id, projected=True,
                           data=(selected, requirements, areas, non_credit, course_map, student))


def fraction(value, required):
    if required is None:
        return 0
    return min(1, max(0, value / required)) if required else 1


class DashboardPage:
    def __init__(self, parent, student_id):
        self.student_id = student_id
        container = tk.Frame(parent, bg=BG)
        container.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(container, bg=BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient='vertical', command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        self.canvas.pack(side='left', fill='both', expand=True)
        self.content = tk.Frame(self.canvas, bg=BG)
        self.window_id = self.canvas.create_window((0, 0), window=self.content, anchor='nw')
        self.content.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>', lambda e: self.canvas.itemconfigure(self.window_id, width=e.width))
        self.load()

    def label(self, parent, text, color=FG, size=11, bold=False, **kwargs):
        return tk.Label(parent, text=text, fg=color, bg=parent.cget('bg'),
                        font=('Noto Sans CJK TC', size, 'bold' if bold else 'normal'), **kwargs)

    def panel(self, title):
        self.label(self.content, title, size=15, bold=True).pack(anchor='w', padx=10, pady=(15, 6))
        panel = tk.Frame(self.content, bg='white', highlightbackground='#E2E8F0', highlightthickness=1)
        panel.pack(fill='x', padx=10, pady=(0, 5))
        return panel

    def bar(self, parent, actual, required, projected=None):
        bar = tk.Canvas(parent, height=12, bg='#E2E8F0', highlightthickness=0)
        bar.pack(fill='x', padx=15, pady=(3, 8))
        def draw(event):
            bar.delete('all')
            a = fraction(actual, required) * event.width
            p = fraction(projected, required) * event.width if projected is not None else a
            bar.create_rectangle(0, 0, a, event.height, fill=BLUE, width=0)
            if p > a:
                bar.create_rectangle(a, 0, p, event.height, fill=LIGHT, width=0)
        bar.bind('<Configure>', draw)

    def cards(self, parent, entries, equation=False):
        row = tk.Frame(parent, bg=parent.cget('bg'))
        row.pack(fill='x', padx=10, pady=8)
        for i, (title, value, color) in enumerate(entries):
            col = i * 2 if equation else i
            row.columnconfigure(col, weight=1, uniform='cards')
            card = tk.Frame(row, bg='white', highlightbackground='#E2E8F0', highlightthickness=1)
            card.grid(row=0, column=col, sticky='nsew', padx=4)
            self.label(card, title, MUTED).pack(pady=(8, 2))
            self.label(card, str(value), color, 24, True).pack(pady=(0, 8))
            if equation and i < 2:
                self.label(row, '+' if i == 0 else '=', size=18).grid(row=0, column=col+1)

    def load(self):
        try:
            data = load_audit_data(self.student_id)
            student = data[-1]
            actual = calculate_audit(self.student_id, data=data)
            projected = semester_projection(self.student_id, data)
            current = semester_name(student['current_year'], student['current_semester'])
            graduation = semester_name(*get_graduation_semester(student))
            for widget in self.content.winfo_children():
                widget.destroy()
            header = tk.Frame(self.content, bg=BG)
            header.pack(fill='x', padx=10, pady=(10, 4))
            self.label(header, f"{student['student_name']} 的畢業進度", size=20, bold=True).pack(side='left')
            ttk.Button(header, text='重新整理', command=self.load).pack(side='right')
            self.label(self.content, f"{student['school']}｜{student['department']}｜{student['student_type']}", MUTED).pack(anchor='w', padx=10)
            self.label(self.content, f"目前 {current}・大{student['current_grade']}｜預計 {graduation} 畢業｜課程年度 {student['curriculum_year']}", MUTED).pack(anchor='w', padx=10, pady=4)
            total = actual['total_result']
            required = total['required']
            earned = actual['total']
            panel = self.panel('整體學分完成進度')
            self.cards(panel, [('已取得學分', earned, GREEN), ('畢業要求', required if required is not None else '未設定', FG), ('尚缺學分', total['remaining'] if required is not None else '—', WARN)])
            percent = '尚未設定' if required is None else f'{fraction(earned, required)*100:.1f}%'
            self.label(panel, percent, BLUE, 16, True).pack(anchor='w', padx=15)
            self.bar(panel, earned, required)
            self.label(panel, actual['overall_status'], GREEN if actual['overall_status'].startswith('已達成') else WARN).pack(anchor='w', padx=15, pady=(0, 8))

            panel = self.panel('各類別學分完成情況')
            for category, result in actual['category_results'].items():
                req, got, missing = result['required'], result['earned'], result['remaining']
                row = tk.Frame(panel, bg='white')
                row.pack(fill='x', padx=15, pady=(5, 0))
                self.label(row, category, bold=True).pack(side='left')
                detail = f'{got} / {req} 學分｜' + ('已達成' if missing == 0 else f'缺 {missing} 學分') if req is not None else f'已認列 {got} 學分｜未設定門檻'
                self.label(row, detail, MUTED if req is None else GREEN if missing == 0 else WARN).pack(side='right')
                self.bar(panel, got, req)

            panel = self.panel(f'目前學期修課預估｜{current}')
            predicted = projected['total']
            self.cards(panel, [('目前取得', earned, BLUE), (f'{current} 預估新增', predicted-earned, BLUE), ('預估累計學分', predicted, GREEN)], equation=True)
            self.bar(panel, earned, required, predicted)
            legend = tk.Frame(panel, bg='white')
            legend.pack(fill='x', padx=15)
            for text, color in [('目前取得', BLUE), ('本學期預估新增', LIGHT)]:
                tk.Frame(legend, bg=color, width=12, height=12).pack(side='left', padx=(0, 4))
                self.label(legend, text, MUTED, 10).pack(side='left', padx=(0, 12))
            missing = projected['total_result']['remaining']
            detail = '畢業總學分尚未設定' if missing is None else '預估總學分達標' if missing == 0 else f'預估仍缺 {missing} 學分'
            self.label(panel, detail, GREEN if missing == 0 else WARN, 13, True).pack(anchor='e', padx=15, pady=5)
            if required is not None:
                self.label(panel, f'預估學分完成率：{fraction(predicted, required)*100:.1f}%（{predicted} / {required}）', MUTED).pack(anchor='w', padx=15)
            self.label(panel, '假設本學期修課中及預計修習課程皆通過；依審核規則認列。', MUTED, 10, wraplength=550, justify='left').pack(anchor='w', padx=15, pady=(4, 10))

            panel = self.panel('非學分畢業門檻')
            count = actual['non_credit_total']
            self.label(panel, f"已完成 {actual['non_credit_completed']} / {count} 項" if count else '尚未設定非學分門檻', bold=True).pack(anchor='w', padx=15, pady=8)
            for item in actual['non_credit']:
                row = tk.Frame(panel, bg='white')
                row.pack(fill='x', padx=15, pady=4)
                self.label(row, item['requirement_name'], wraplength=400, justify='left').pack(side='left')
                done = item['is_completed']
                self.label(row, '已完成' if done else '未完成', GREEN if done else WARN).pack(side='right')

            panel = self.panel('待完成事項')
            tasks = []
            if required is None:
                tasks.append('設定畢業總學分門檻。')
            elif missing:
                tasks.append(f'本學期順利完成後，總學分預估仍缺 {missing} 學分。')
            for name, result in projected['category_results'].items():
                if result['required'] is None and name not in ('外系必修', '外系選修'):
                    tasks.append(f'設定{name}學分門檻。')
                elif result['remaining']:
                    tasks.append(f'本學期結束後，{name}預估仍缺 {result["remaining"]} 學分。')
            for result in projected['area_results']:
                if result['remaining']:
                    tasks.append(f'通識領域「{result["area_name"]}」預估仍缺 {result["remaining"]} 學分。')
            for item in actual['non_credit']:
                if not item['is_completed']:
                    tasks.append(f'完成非學分門檻：{item["requirement_name"]}。')
            for text in tasks or ['依目前設定，本學期預估無其他未達標項目。']:
                self.label(panel, '• '+text, WARN if tasks else GREEN, wraplength=550, justify='left').pack(anchor='w', padx=15, pady=4)
            self.label(self.content, '總學分達標不代表所有畢業門檻皆已完成；完整未來學期預估及認列明細請至完整畢業審核。', MUTED, 10, wraplength=550, justify='left').pack(anchor='w', padx=10, pady=(10, 20))
        except Exception as e:
            messagebox.showerror('讀取失敗', str(e))


def show_page(parent, student_id):
    DashboardPage(parent, student_id)
