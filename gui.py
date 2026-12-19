from datetime import datetime, timedelta
import tkinter as tk
from tkinter import ttk, messagebox
import backend as db

BG_MAIN, BG_PANEL, BG_BTN = "#f5f7fb", "#ffffff", "#edf2f7"
#(bg: background) màu nền chính, màu các bảng phụ, màu nút bấm thường
BORDER, FG_TEXT, FG_MUTED = "#dce3ec", "#1f2937", "#6b7280"
#(fg: màu chữ) màu viền, màu chữ chính,màu chữ phụ
ACCENT, SUCCESS, DANGER_BG, DANGER_FG = "#2563eb", "#16a34a", "#fee2e2", "#dc2626"
#màu nhấn,màu thành công,nền cảnh báo, chữ cảnh báo

class ScheduleApp(tk.Tk):
    # Khởi tạo cửa sổ nền trắng và dựng giao diện
    def __init__(self):
        super().__init__()
        self.title("Quản Lý Deadline Học Tập")
        self.geometry("980x560")
        self.minsize(820, 460)
        self.configure(bg=BG_MAIN)
        self.hide_done_var = tk.BooleanVar(value=False)
        self._build_ui()
        self.refresh_all()

    # Tạo nút bấm thống nhất phong cách nền trắng
    def _btn(self, parent, text, cmd, bg=BG_BTN, fg=FG_TEXT, bold=False):
        return tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg, relief="flat", cursor="hand2",
                         font=("Segoe UI", 9, "bold" if bold else "normal"), padx=11, pady=5, activebackground=BORDER)

    # Dựng thanh công cụ, bảng deadline và thanh thao tác dưới
    def _build_ui(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Light.Treeview", background=BG_PANEL, foreground=FG_TEXT, fieldbackground=BG_PANEL, bordercolor=BORDER, rowheight=32, font=("Segoe UI", 9))
        style.configure("Light.Treeview.Heading", background="#f1f5f9", foreground=FG_TEXT, bordercolor=BORDER, font=("Segoe UI", 9, "bold"), padding=(6, 6))
        style.map("Light.Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", "#1e3a8a")])

        top = tk.Frame(self, bg=BG_PANEL, padx=12, pady=10, highlightbackground=BORDER, highlightthickness=1)
        top.pack(fill="x", padx=12, pady=(12, 8))
        self._btn(top, "+ Tạo Deadline", lambda: self.open_task_form(), ACCENT, "white", True).pack(side="left", padx=(0, 14))
        tk.Label(top, text="Lọc môn:", bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 9)).pack(side="left")
        self.filter_var = tk.StringVar(value="Tất cả")
        self.filter_cb = ttk.Combobox(top, textvariable=self.filter_var, state="readonly", width=18)
        self.filter_cb.pack(side="left", padx=(6, 12))
        self.filter_cb.bind("<<ComboboxSelected>>", lambda _: self.refresh_all())
        tk.Checkbutton(top, text="Ẩn bài đã xong", variable=self.hide_done_var, command=self.refresh_all,
                      bg=BG_PANEL, fg=FG_TEXT, activebackground=BG_PANEL, selectcolor=BG_PANEL).pack(side="left")
        self.alert_lbl = tk.Label(top, text="", bg=BG_PANEL, font=("Segoe UI", 9, "bold"), padx=10, pady=4)
        self.alert_lbl.pack(side="right")

        card = tk.Frame(self, bg=BG_PANEL, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="both", expand=True, padx=12, pady=4)
        self.tree = ttk.Treeview(card, columns=("subject", "title", "deadline", "progress", "urgency", "note"), show="headings", style="Light.Treeview")
        for col, text, w in [("subject", "Môn học", 150), ("title", "Công việc / Deadline", 260), ("deadline", "Hạn chót", 135), ("progress", "Tiến độ", 75), ("urgency", "Mức độ", 150), ("note", "Thời gian còn lại", 180)]:
            self.tree.heading(col, text=text)
            self.tree.column(col, width=w, anchor="w")
        for tag, bg, fg in [("urgent", "#fef2f2", "#b91c1c"), ("warn", "#fffbeb", "#b45309"), ("done", "#f0fdf4", "#15803d"), ("normal", BG_PANEL, FG_TEXT)]:
            self.tree.tag_configure(tag, background=bg, foreground=fg)
        sb = ttk.Scrollbar(card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda _: self.edit_selected_task())
        self.tree.bind("<Delete>", lambda _: self.delete_task())

        bot = tk.Frame(self, bg=BG_MAIN, padx=12, pady=10)
        bot.pack(fill="x")
        self._btn(bot, "Sửa deadline chọn", self.edit_selected_task, BG_PANEL).pack(side="left", padx=(0, 8))
        self._btn(bot, "✓ Đánh dấu xong (100%)", self.mark_done, SUCCESS, "white", True).pack(side="left")
        self._btn(bot, "Xóa deadline", self.delete_task, DANGER_BG, DANGER_FG, True).pack(side="right")

    # Cập nhật bộ lọc, bảng deadline và cảnh báo
    def refresh_all(self):
        subjects = db.get_subject_list()
        self.filter_cb["values"] = ["Tất cả"] + subjects
        if self.filter_var.get() not in ["Tất cả"] + subjects:
            self.filter_var.set("Tất cả")
        tasks = db.get_tasks(self.filter_var.get())
        self.tree.delete(*self.tree.get_children())
        urgent = 0
        for t in tasks:
            urg, note, tag = db.evaluate_task(t["deadline"], t["progress"])
            if tag == "urgent":
                urgent += 1
            if not (self.hide_done_var.get() and t["progress"] >= 100):
                self.tree.insert("", "end", iid=str(t["id"]), tags=(tag,), values=(t["category"], t["title"], t["deadline"].replace("T", " "), f"{t['progress']}%", urg, note))
        self.alert_lbl.config(text=f"⚠ {urgent} deadline cần chú ý" if urgent else "✓ Tiến độ ổn định",
                              bg=DANGER_BG if urgent else "#dcfce7", fg=DANGER_FG if urgent else "#15803d")

    # Mở form thêm mới hoặc sửa trực tiếp deadline (cho phép gõ môn mới hoặc xóa môn)
    def open_task_form(self, task=None):
        win = tk.Toplevel(self)
        win.title("Sửa Deadline" if task else "Tạo Deadline Mới")
        win.geometry("390x335")
        win.configure(bg=BG_PANEL)
        win.grab_set()
        now = datetime.now()

        tk.Label(win, text="Tên công việc:", bg=BG_PANEL, fg=FG_TEXT).pack(anchor="w", padx=16, pady=(10, 2))
        title_e = tk.Entry(win, bg=BG_MAIN, fg=FG_TEXT, relief="flat", highlightbackground=BORDER, highlightthickness=1)
        title_e.insert(0, task["title"] if task else "")
        title_e.pack(fill="x", padx=16, ipady=4)

        tk.Label(win, text="Môn học (chọn hoặc gõ tên môn mới):", bg=BG_PANEL, fg=FG_TEXT).pack(anchor="w", padx=16, pady=(8, 2))
        sub_row = tk.Frame(win, bg=BG_PANEL)
        sub_row.pack(fill="x", padx=16)
        subjects = db.get_subject_list()
        sub_cb = ttk.Combobox(sub_row, values=subjects)
        sub_cb.set(task["category"] if task else (subjects[0] if subjects else ""))
        sub_cb.pack(side="left", fill="x", expand=True)

        def remove_sub():
            name = sub_cb.get().strip()
            if name and messagebox.askyesno("Xóa môn", f"Xóa môn '{name}' khỏi danh sách gợi ý?", parent=win):
                db.delete_subject(name)
                sub_cb["values"] = db.get_subject_list()
                sub_cb.set("")
                self.refresh_all()

        tk.Button(sub_row, text="Xóa môn", bg=DANGER_BG, fg=DANGER_FG, relief="flat", cursor="hand2", padx=8, pady=2, command=remove_sub).pack(side="left", padx=(6, 0))

        tk.Label(win, text="Ngày nộp (YYYY-MM-DD):", bg=BG_PANEL, fg=FG_TEXT).pack(anchor="w", padx=16, pady=(8, 2))
        date_e = tk.Entry(win, bg=BG_MAIN, fg=FG_TEXT, relief="flat", highlightbackground=BORDER, highlightthickness=1)
        date_e.insert(0, task["deadline"][:10] if task else now.strftime("%Y-%m-%d"))
        date_e.pack(fill="x", padx=16, ipady=4)

        qf = tk.Frame(win, bg=BG_PANEL)
        qf.pack(fill="x", padx=16, pady=(4, 0))
        for lbl, off in [("Hôm nay", 0), ("Ngày mai", 1), ("+3 ngày", 3)]:
            dv = (now + timedelta(days=off)).strftime("%Y-%m-%d")
            tk.Button(qf, text=lbl, bg=BG_BTN, fg=FG_TEXT, relief="flat", cursor="hand2", padx=7, pady=2,
                      command=lambda v=dv: (date_e.delete(0, "end"), date_e.insert(0, v))).pack(side="left", padx=(0, 6))

        rg = tk.Frame(win, bg=BG_PANEL)
        rg.pack(fill="x", padx=16, pady=(8, 2))
        tk.Label(rg, text="Giờ (HH:MM):", bg=BG_PANEL, fg=FG_TEXT).pack(side="left")
        time_e = tk.Entry(rg, bg=BG_MAIN, fg=FG_TEXT, width=8, relief="flat", highlightbackground=BORDER, highlightthickness=1)
        time_e.insert(0, task["deadline"][11:16] if task and len(task["deadline"]) >= 16 else "23:59")
        time_e.pack(side="left", padx=(6, 14), ipady=3)
        tk.Label(rg, text="Tiến độ (%):", bg=BG_PANEL, fg=FG_TEXT).pack(side="left")
        prog_e = tk.Entry(rg, bg=BG_MAIN, fg=FG_TEXT, width=6, relief="flat", highlightbackground=BORDER, highlightthickness=1)
        prog_e.insert(0, str(task["progress"]) if task else "0")
        prog_e.pack(side="left", padx=6, ipady=3)

        def save():
            title, sub = title_e.get().strip(), sub_cb.get().strip()
            if not title or not sub:
                return messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập đầy đủ tên công việc và môn học.", parent=win)
            try:
                datetime.strptime(f"{date_e.get().strip()}T{time_e.get().strip()}", "%Y-%m-%dT%H:%M")
                prog = max(0, min(100, int(prog_e.get().strip())))
            except ValueError:
                return messagebox.showwarning("Sai định dạng", "Kiểm tra lại ngày YYYY-MM-DD, giờ HH:MM và % tiến độ.", parent=win)
            db.save_task(title, sub, f"{date_e.get().strip()}T{time_e.get().strip()}", prog, task["id"] if task else None)
            win.destroy()
            self.refresh_all()

        self._btn(win, "Lưu", save, ACCENT, "white", True).pack(side="right", padx=16, pady=12)

    # Mở form sửa cho dòng deadline đang chọn
    def edit_selected_task(self):
        if sel := self.tree.selection():
            if task := db.get_task_by_id(int(sel[0])):
                self.open_task_form(task)

    # Đánh dấu nhanh dòng đang chọn hoàn thành 100%
    def mark_done(self):
        if sel := self.tree.selection():
            db.mark_task_done(int(sel[0]))
            self.refresh_all()

    # Xóa dòng deadline đang chọn
    def delete_task(self):
        if sel := self.tree.selection():
            db.delete_task_by_id(int(sel[0]))
            self.refresh_all()


if __name__ == "__main__":
    db.init_db()
    ScheduleApp().mainloop()
