"""
메인 GUI 윈도우: 파일 선택, 옵션 설정, 비교 실행
"""

import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, colorchooser

from core.docx_builder import build_comparison_document, CompareOptions


COLOR_PRESETS = {
    "파란색 (0000FF)": "0000FF",
    "빨간색 (FF0000)": "FF0000",
    "초록색 (008000)": "008000",
    "보라색 (800080)": "800080",
    "주황색 (FF6600)": "FF6600",
    "사용자 지정...": "custom",
}


class MainWindow:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("워드 문서 비교기")
        self.root.geometry("580x560")
        self.root.resizable(True, True)

        self.original_path = tk.StringVar()
        self.modified_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.status_var = tk.StringVar(value="원본과 수정본 파일을 선택한 후 비교를 실행하세요.")
        self.progress_var = tk.DoubleVar(value=0.0)

        self.deleted_mode_var = tk.StringVar(value="strike")  # "strike" or "hide"
        self.deleted_color_var = tk.StringVar(value="(없음)")
        self.deleted_color_hex = ""
        self.added_color_var = tk.StringVar(value="파란색 (0000FF)")
        self.added_color_hex = "0000FF"

        self._build_ui()

    def _build_ui(self):
        main_frame = ttk.Frame(self.root, padding=16)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # === 파일 선택 ===
        file_frame = ttk.LabelFrame(main_frame, text=" 파일 선택 ", padding=10)
        file_frame.grid(row=0, column=0, sticky=tk.EW, pady=(0, 10))
        file_frame.columnconfigure(1, weight=1)

        ttk.Label(file_frame, text="원본:").grid(row=0, column=0, sticky=tk.W, padx=(0, 8))
        ttk.Entry(file_frame, textvariable=self.original_path, state="readonly").grid(
            row=0, column=1, sticky=tk.EW, padx=(0, 8)
        )
        ttk.Button(file_frame, text="선택", command=self._select_original, width=6).grid(row=0, column=2)

        ttk.Label(file_frame, text="수정본:").grid(row=1, column=0, sticky=tk.W, padx=(0, 8), pady=(6, 0))
        ttk.Entry(file_frame, textvariable=self.modified_path, state="readonly").grid(
            row=1, column=1, sticky=tk.EW, padx=(0, 8), pady=(6, 0)
        )
        ttk.Button(file_frame, text="선택", command=self._select_modified, width=6).grid(row=1, column=2, pady=(6, 0))

        ttk.Label(file_frame, text="저장:").grid(row=2, column=0, sticky=tk.W, padx=(0, 8), pady=(6, 0))
        ttk.Entry(file_frame, textvariable=self.output_path, state="readonly").grid(
            row=2, column=1, sticky=tk.EW, padx=(0, 8), pady=(6, 0)
        )
        ttk.Button(file_frame, text="선택", command=self._select_output, width=6).grid(row=2, column=2, pady=(6, 0))

        # === 표시 옵션 ===
        opt_frame = ttk.LabelFrame(main_frame, text=" 표시 옵션 ", padding=10)
        opt_frame.grid(row=1, column=0, sticky=tk.EW, pady=(0, 10))
        opt_frame.columnconfigure(1, weight=1)

        # 삭제 표시
        ttk.Label(opt_frame, text="삭제된 부분:").grid(row=0, column=0, sticky=tk.NW, padx=(0, 8))
        del_outer = ttk.Frame(opt_frame)
        del_outer.grid(row=0, column=1, sticky=tk.W)

        del_row1 = ttk.Frame(del_outer)
        del_row1.pack(anchor=tk.W)
        ttk.Radiobutton(del_row1, text="취소선으로 표시", variable=self.deleted_mode_var, value="strike",
                         command=self._on_del_mode_change).pack(side=tk.LEFT)

        del_row1b = ttk.Frame(del_outer)
        del_row1b.pack(anchor=tk.W, padx=(20, 0), pady=(2, 0))
        ttk.Label(del_row1b, text="색상:").pack(side=tk.LEFT, padx=(0, 4))
        del_colors = ["(없음)", "빨간색 (FF0000)", "회색 (999999)", "사용자 지정..."]
        self.del_combo = ttk.Combobox(del_row1b, textvariable=self.deleted_color_var, values=del_colors, width=18, state="readonly")
        self.del_combo.pack(side=tk.LEFT)
        self.del_combo.bind("<<ComboboxSelected>>", self._on_del_color_change)
        self.del_color_preview = tk.Label(del_row1b, text="  ", bg="#FFFFFF", width=3, relief="sunken")
        self.del_color_preview.pack(side=tk.LEFT, padx=(6, 0))

        del_row2 = ttk.Frame(del_outer)
        del_row2.pack(anchor=tk.W, pady=(4, 0))
        ttk.Radiobutton(del_row2, text="완전 삭제 (비교본에 표시하지 않음)", variable=self.deleted_mode_var, value="hide",
                         command=self._on_del_mode_change).pack(side=tk.LEFT)

        # 추가 표시
        ttk.Label(opt_frame, text="추가된 부분:").grid(row=1, column=0, sticky=tk.W, padx=(0, 8), pady=(10, 0))
        add_inner = ttk.Frame(opt_frame)
        add_inner.grid(row=1, column=1, sticky=tk.W, pady=(10, 0))
        ttk.Label(add_inner, text="색상:").pack(side=tk.LEFT, padx=(0, 4))
        add_colors = list(COLOR_PRESETS.keys())
        add_combo = ttk.Combobox(add_inner, textvariable=self.added_color_var, values=add_colors, width=18, state="readonly")
        add_combo.pack(side=tk.LEFT)
        add_combo.bind("<<ComboboxSelected>>", self._on_add_color_change)
        self.add_color_preview = tk.Label(add_inner, text="  ", bg="#0000FF", width=3, relief="sunken")
        self.add_color_preview.pack(side=tk.LEFT, padx=(6, 0))

        # === 실행 ===
        btn_frame = ttk.Frame(main_frame)
        btn_frame.grid(row=2, column=0, pady=(0, 8))
        self.compare_btn = ttk.Button(btn_frame, text="비교 및 저장", command=self._run_compare)
        self.compare_btn.pack()

        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=1.0)
        self.progress_bar.grid(row=3, column=0, sticky=tk.EW, pady=(0, 8))

        ttk.Separator(main_frame, orient=tk.HORIZONTAL).grid(row=4, column=0, sticky=tk.EW, pady=4)
        ttk.Label(main_frame, textvariable=self.status_var, wraplength=530).grid(
            row=5, column=0, sticky=tk.W
        )

        main_frame.columnconfigure(0, weight=1)

    def _on_del_mode_change(self):
        is_strike = self.deleted_mode_var.get() == "strike"
        state = "readonly" if is_strike else "disabled"
        self.del_combo.config(state=state)

    def _on_del_color_change(self, event=None):
        val = self.deleted_color_var.get()
        if val == "(없음)":
            self.deleted_color_hex = ""
            self.del_color_preview.config(bg="#FFFFFF")
        elif val == "사용자 지정...":
            color = colorchooser.askcolor(title="삭제 텍스트 색상 선택")
            if color[1]:
                self.deleted_color_hex = color[1][1:].upper()
                self.del_color_preview.config(bg=color[1])
                self.deleted_color_var.set(f"#{self.deleted_color_hex}")
            else:
                self.deleted_color_var.set("(없음)")
                self.deleted_color_hex = ""
        elif "FF0000" in val:
            self.deleted_color_hex = "FF0000"
            self.del_color_preview.config(bg="#FF0000")
        elif "999999" in val:
            self.deleted_color_hex = "999999"
            self.del_color_preview.config(bg="#999999")

    def _on_add_color_change(self, event=None):
        val = self.added_color_var.get()
        if val == "사용자 지정...":
            color = colorchooser.askcolor(title="추가 텍스트 색상 선택")
            if color[1]:
                self.added_color_hex = color[1][1:].upper()
                self.add_color_preview.config(bg=color[1])
                self.added_color_var.set(f"#{self.added_color_hex}")
            else:
                self.added_color_var.set("파란색 (0000FF)")
                self.added_color_hex = "0000FF"
                self.add_color_preview.config(bg="#0000FF")
        elif val in COLOR_PRESETS:
            self.added_color_hex = COLOR_PRESETS[val]
            self.add_color_preview.config(bg=f"#{self.added_color_hex}")

    def _select_original(self):
        path = filedialog.askopenfilename(
            title="원본 문서 선택",
            filetypes=[("Word 문서", "*.docx"), ("모든 파일", "*.*")],
        )
        if path:
            self.original_path.set(path)
            if not self.output_path.get():
                base = path.rsplit(".", 1)[0] if "." in path else path
                self.output_path.set(f"{base}_비교본.docx")

    def _select_modified(self):
        path = filedialog.askopenfilename(
            title="수정본 문서 선택",
            filetypes=[("Word 문서", "*.docx"), ("모든 파일", "*.*")],
        )
        if path:
            self.modified_path.set(path)

    def _select_output(self):
        path = filedialog.asksaveasfilename(
            title="비교본 저장 위치",
            defaultextension=".docx",
            filetypes=[("Word 문서", "*.docx"), ("모든 파일", "*.*")],
        )
        if path:
            self.output_path.set(path)

    def _update_progress(self, value: float):
        self.progress_var.set(value)
        self.root.update_idletasks()

    def _run_compare(self):
        orig = self.original_path.get()
        mod = self.modified_path.get()
        out = self.output_path.get()

        if not orig:
            messagebox.showwarning("입력 오류", "원본 문서를 선택해 주세요.")
            return
        if not mod:
            messagebox.showwarning("입력 오류", "수정본 문서를 선택해 주세요.")
            return
        if not out:
            messagebox.showwarning("입력 오류", "저장 경로를 선택해 주세요.")
            return

        del_mode = self.deleted_mode_var.get()
        options = CompareOptions(
            deleted_mode=del_mode,
            deleted_color=self.deleted_color_hex if del_mode == "strike" else "",
            added_color=self.added_color_hex,
        )

        self.compare_btn.config(state="disabled")
        self.status_var.set("비교 중...")
        self.progress_var.set(0.0)
        self.root.update()

        def do_compare():
            try:
                build_comparison_document(
                    orig, mod, out,
                    options=options,
                    progress_callback=self._update_progress,
                )
                self.root.after(0, lambda: self._on_complete(out))
            except Exception as e:
                self.root.after(0, lambda: self._on_error(str(e)))

        thread = threading.Thread(target=do_compare, daemon=True)
        thread.start()

    def _on_complete(self, out_path: str):
        self.compare_btn.config(state="normal")
        self.progress_var.set(1.0)
        self.status_var.set(f"완료: {out_path}")
        messagebox.showinfo("완료", f"비교본이 저장되었습니다.\n{out_path}")

    def _on_error(self, error_msg: str):
        self.compare_btn.config(state="normal")
        self.progress_var.set(0.0)
        self.status_var.set(f"오류: {error_msg}")
        messagebox.showerror("오류", error_msg)

    def run(self):
        self.root.mainloop()
