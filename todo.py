import tkinter as tk
from tkinter import messagebox
import json
import os

DATA_FILE = "todos.json"

COLUMNS = ["未着手", "進行中", "完了"]
COL_COLORS = {
    "未着手": "#e3f2fd",
    "進行中": "#fff8e1",
    "完了":   "#e8f5e9",
}
COL_HEADER_COLORS = {
    "未着手": "#1e88e5",
    "進行中": "#f9a825",
    "完了":   "#43a047",
}


def load_todos():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_todos(todos):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(todos, f, ensure_ascii=False, indent=2)


class CardWidget(tk.Frame):
    def __init__(self, parent, todo, app, col_width, **kwargs):
        super().__init__(parent, bg="white", relief="raised", bd=1, **kwargs)
        self.todo = todo
        self.app = app
        self.col_width = col_width
        self._build()

    def _build(self):
        for w in self.winfo_children():
            w.destroy()

        text_label = tk.Label(self, text=self.todo["text"], bg="white",
                              font=("Arial", 11), wraplength=max(self.col_width - 32, 80),
                              justify="left", anchor="w")
        text_label.pack(fill="x", padx=8, pady=(8, 4))

        btn_frame = tk.Frame(self, bg="white")
        btn_frame.pack(fill="x", padx=6, pady=(0, 6))

        col_idx = COLUMNS.index(self.todo["status"])

        if col_idx > 0:
            tk.Button(btn_frame, text="◀", font=("Arial", 9), relief="flat",
                      bg="#e0e0e0", activebackground="#bdbdbd", cursor="hand2",
                      command=lambda: self.app.move_card(self.todo, -1)
                      ).pack(side="left", padx=2)

        if col_idx < len(COLUMNS) - 1:
            next_col = COLUMNS[col_idx + 1]
            tk.Button(btn_frame, text="▶", font=("Arial", 9), relief="flat",
                      bg=COL_HEADER_COLORS[next_col], fg="white",
                      activebackground="#555", cursor="hand2",
                      command=lambda: self.app.move_card(self.todo, +1)
                      ).pack(side="left", padx=2)

        tk.Button(btn_frame, text="✕", font=("Arial", 9), relief="flat",
                  bg="#ffcdd2", activebackground="#ef9a9a", cursor="hand2",
                  command=lambda: self.app.delete_card(self.todo)
                  ).pack(side="right", padx=2)


class KanbanApp:
    def __init__(self, root):
        self.root = root
        self.root.title("カンバン ToDoアプリ")
        self.root.geometry("760x580")
        self.root.configure(bg="#eceff1")
        self.root.resizable(True, True)
        self.root.minsize(480, 400)

        self.todos = self._migrate(load_todos())
        self.col_frames = {}
        self.count_labels = {}
        self.col_canvases = {}

        self._build_ui()
        self._refresh()

    def _migrate(self, todos):
        migrated = []
        for t in todos:
            if "status" not in t:
                t["status"] = "完了" if t.get("done") else "未着手"
                t.pop("done", None)
            migrated.append(t)
        return migrated

    def _draw_kanban_icon(self, parent):
        """ヘッダ用カンバンアイコンをCanvasで描画"""
        c = tk.Canvas(parent, width=56, height=36,
                      bg="#37474f", highlightthickness=0)
        c.pack(side="left", padx=(14, 6), pady=6)

        col_w = 16
        col_colors_icon = ["#1e88e5", "#f9a825", "#43a047"]
        for i, color in enumerate(col_colors_icon):
            x0 = i * (col_w + 4) + 2
            x1 = x0 + col_w
            # 列背景
            c.create_rectangle(x0, 2, x1, 34, fill=color, outline="")
            # カード（白い小矩形）
            for j in range(2):
                cy0 = 5 + j * 14
                cy1 = cy0 + 10
                c.create_rectangle(x0 + 2, cy0, x1 - 2, cy1,
                                   fill="white", outline="")

    def _build_ui(self):
        # ── ヘッダー ──────────────────────────────
        top = tk.Frame(self.root, bg="#37474f", height=52)
        top.pack(fill="x")
        top.pack_propagate(False)

        self._draw_kanban_icon(top)

        tk.Label(top, text="カンバンボード", font=("Arial", 15, "bold"),
                 bg="#37474f", fg="white").pack(side="left", pady=10)

        # ── 入力エリア ────────────────────────────
        input_frame = tk.Frame(self.root, bg="#eceff1")
        input_frame.pack(fill="x", padx=16, pady=10)

        self.entry = tk.Entry(input_frame, font=("Arial", 12), relief="flat",
                              bd=0, highlightthickness=1,
                              highlightbackground="#ccc",
                              highlightcolor="#1e88e5")
        self.entry.pack(side="left", fill="x", expand=True, ipady=7, ipadx=8)
        self.entry.bind("<Return>", lambda e: self._add_todo())

        tk.Button(input_frame, text="＋ 追加", font=("Arial", 11, "bold"),
                  bg="#1e88e5", fg="white", relief="flat", cursor="hand2",
                  activebackground="#1565c0", command=self._add_todo,
                  padx=12, pady=6).pack(side="left", padx=(8, 0))

        # ── ボード（grid で均等幅） ────────────────
        self.board = tk.Frame(self.root, bg="#eceff1")
        self.board.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        for i, col in enumerate(COLUMNS):
            self.board.columnconfigure(i, weight=1, uniform="col")
        self.board.rowconfigure(0, weight=1)

        for i, col in enumerate(COLUMNS):
            col_outer = tk.Frame(self.board, bg=COL_COLORS[col])
            col_outer.grid(row=0, column=i, sticky="nsew",
                           padx=(0 if i == 0 else 6, 0))
            col_outer.rowconfigure(1, weight=1)
            col_outer.columnconfigure(0, weight=1)

            # 列ヘッダー
            header = tk.Frame(col_outer, bg=COL_HEADER_COLORS[col], height=36)
            header.grid(row=0, column=0, columnspan=2, sticky="ew")
            header.pack_propagate(False)

            tk.Label(header, text=col, font=("Arial", 12, "bold"),
                     bg=COL_HEADER_COLORS[col], fg="white"
                     ).pack(side="left", padx=12, pady=6)
            cnt_lbl = tk.Label(header, text="0", font=("Arial", 10),
                               bg=COL_HEADER_COLORS[col], fg="white")
            cnt_lbl.pack(side="right", padx=12)
            self.count_labels[col] = cnt_lbl

            # スクロール可能なカードエリア
            canvas = tk.Canvas(col_outer, bg=COL_COLORS[col],
                               highlightthickness=0)
            scrollbar = tk.Scrollbar(col_outer, orient="vertical",
                                     command=canvas.yview)
            canvas.configure(yscrollcommand=scrollbar.set)

            scrollbar.grid(row=1, column=1, sticky="ns")
            canvas.grid(row=1, column=0, sticky="nsew")

            inner = tk.Frame(canvas, bg=COL_COLORS[col])
            win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

            def _on_canvas_resize(event, c=canvas, wid=win_id):
                c.itemconfig(wid, width=event.width)

            def _on_inner_resize(event, c=canvas):
                c.configure(scrollregion=c.bbox("all"))

            canvas.bind("<Configure>", _on_canvas_resize)
            inner.bind("<Configure>", _on_inner_resize)

            # マウスホイールスクロール
            def _on_mousewheel(event, c=canvas):
                c.yview_scroll(int(-1 * (event.delta / 120)), "units")
            canvas.bind("<MouseWheel>", _on_mousewheel)

            self.col_frames[col] = inner
            self.col_canvases[col] = canvas

        # ── ステータスバー ────────────────────────
        self.status_var = tk.StringVar()
        tk.Label(self.root, textvariable=self.status_var, font=("Arial", 9),
                 bg="#b0bec5", fg="#37474f", anchor="w"
                 ).pack(fill="x", side="bottom")

    def _get_col_width(self, col):
        canvas = self.col_canvases.get(col)
        if canvas:
            w = canvas.winfo_width()
            return w if w > 1 else 200
        return 200

    def _refresh(self):
        for col, frame in self.col_frames.items():
            for w in frame.winfo_children():
                w.destroy()

        counts = {col: 0 for col in COLUMNS}
        for todo in self.todos:
            col = todo["status"]
            counts[col] += 1
            col_width = self._get_col_width(col)
            card = CardWidget(self.col_frames[col], todo, self, col_width)
            card.pack(fill="x", padx=6, pady=4)

        for col, lbl in self.count_labels.items():
            lbl.config(text=str(counts[col]))

        total = len(self.todos)
        self.status_var.set(
            f"  合計: {total}  "
            f"未着手: {counts['未着手']}  "
            f"進行中: {counts['進行中']}  "
            f"完了: {counts['完了']}")

    def _add_todo(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.todos.append({"text": text, "status": "未着手"})
        save_todos(self.todos)
        self.entry.delete(0, tk.END)
        self._refresh()

    def move_card(self, todo, direction):
        idx = COLUMNS.index(todo["status"])
        new_idx = idx + direction
        if 0 <= new_idx < len(COLUMNS):
            todo["status"] = COLUMNS[new_idx]
            save_todos(self.todos)
            self._refresh()

    def delete_card(self, todo):
        if messagebox.askyesno("削除確認", f'「{todo["text"]}」を削除しますか？'):
            self.todos.remove(todo)
            save_todos(self.todos)
            self._refresh()


if __name__ == "__main__":
    root = tk.Tk()
    app = KanbanApp(root)
    root.mainloop()
