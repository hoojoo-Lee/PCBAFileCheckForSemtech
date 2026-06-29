import customtkinter as ctk
from tkinter import filedialog, messagebox
from tkinterdnd2 import TkinterDnD, DND_FILES
import zipfile
import re
import os
import pandas as pd
import io
import json

CONFIG_FILE = "pcba_config.json"

class DnDCTk(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.TkdndVersion = TkinterDnD._require(self)

class PCBAFileCheckerApp:
    def __init__(self):
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.window = DnDCTk()
        self.window.title("PCBA输出文件合规检查器")
        self.window.geometry("1400x800")
        self.window.resizable(False, False)

        self.auto_check_passed = False
        
        self.builder_project_name = ctk.StringVar()
        self.builder_internal_pn = ctk.StringVar()
        self.builder_version = ctk.StringVar()
        
        self.builder_bom_path = ctk.StringVar()
        self.builder_sch_path = ctk.StringVar()
        self.builder_sch_pdf_path = ctk.StringVar()
        self.builder_layout_path = ctk.StringVar()
        self.builder_layout_pdf_path = ctk.StringVar()
        self.builder_gerber_path = ctk.StringVar()
        self.builder_panel_path = ctk.StringVar()
        self.builder_dxf_path = ctk.StringVar()
        
        self.center_window()
        self.setup_ui()
        self.load_dna_config()
        self.window.protocol("WM_DELETE_WINDOW", self.on_closing)

    def center_window(self):
        self.window.update_idletasks()
        screen_width = self.window.winfo_screenwidth()
        screen_height = self.window.winfo_height()
        x = (screen_width - 1400) // 2
        y = (screen_height - 800) // 2
        self.window.geometry(f"1400x800+{x}+{y}")

    def load_dna_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    if 'project_name' in config:
                        self.builder_project_name.set(config['project_name'])
                    if 'internal_pn' in config:
                        self.builder_internal_pn.set(config['internal_pn'])
                    if 'version' in config:
                        self.builder_version.set(config['version'])
            except Exception:
                pass

    def on_closing(self):
        config = {
            'project_name': self.builder_project_name.get(),
            'internal_pn': self.builder_internal_pn.get(),
            'version': self.builder_version.get()
        }
        try:
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(config, f)
        except Exception:
            pass
        self.window.destroy()

    def setup_ui(self):
        header_frame = ctk.CTkFrame(self.window, corner_radius=10)
        header_frame.pack(fill="x", padx=10, pady=(10, 5))
        
        header_top_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        header_top_frame.pack(fill="x", padx=20, pady=(10, 0))
        
        header_title = ctk.CTkLabel(
            header_top_frame,
            text="📋 项目 DNA 信息（必填）",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        header_title.pack(side="left", pady=(0, 8))
        
        reset_btn = ctk.CTkButton(
            header_top_frame,
            text="🔄 重置工作台",
            font=ctk.CTkFont(size=12),
            width=120,
            height=28,
            corner_radius=6,
            fg_color="transparent",
            hover_color="#E0E0E0",
            text_color="#666666",
            command=self.reset_workspace
        )
        reset_btn.pack(side="right", pady=(0, 8))
        
        dna_inputs_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        dna_inputs_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        dna_fields = [
            ("客户项目名", "如 SX939x_mLGA_9LD_HAST", self.builder_project_name),
            ("NexPCB料号", "如 JP04014802", self.builder_internal_pn),
            ("版本号", "如 Rev1", self.builder_version)
        ]
        
        for idx, (label_text, placeholder, var) in enumerate(dna_fields):
            entry_frame = ctk.CTkFrame(dna_inputs_frame, fg_color="transparent")
            entry_frame.pack(side="left", fill="x", expand=True, padx=(0, 20) if idx < len(dna_fields)-1 else 0)
            
            label = ctk.CTkLabel(
                entry_frame,
                text=label_text + ":",
                font=ctk.CTkFont(size=12),
                anchor="w"
            )
            label.pack(fill="x", pady=(0, 4))
            
            entry = ctk.CTkEntry(
                entry_frame,
                textvariable=var,
                placeholder_text=placeholder,
                font=ctk.CTkFont(size=12),
                height=32
            )
            entry.pack(fill="x")
        
        main_frame = ctk.CTkFrame(self.window, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=10, pady=(5, 10))
        
        col1_frame = ctk.CTkScrollableFrame(main_frame, corner_radius=10, width=550, scrollbar_button_color="#3B8ED0")
        col1_frame.pack(side="left", fill="y", padx=(0, 10), pady=5)
        
        manual_title = ctk.CTkLabel(
            col1_frame,
            text="� 需人工复核项 👇",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#CC3333"
        )
        manual_title.pack(pady=(5, 5))
        
        manual_check_items = [
            "【变更核对】本次是否已完全按照客户要求修改，且未引发其他走线/器件的意外变动？",
            "【分层显示】多层板是否已正确分层导出，且确认每一层均无遮挡、显示完整？",
            "【目检】Layout 和 原理图上是否彻底清理了未处理的杂线（Dangling traces）？",
            "【目检】铺铜与过角规范，且丝印无重叠、未被焊盘遮挡？",
            "【工艺与装配】是否已提供清晰的制板说明（板厚/材质/表面处理），且 BOM 中空贴件（DNP）已明确标识？",
            "【报告】EDA DRC 检查报告是否为 0 Error？"
        ]
        
        self.manual_vars = []
        for item in manual_check_items:
            item_frame = ctk.CTkFrame(col1_frame, fg_color="transparent")
            item_frame.pack(fill="x", pady=4, padx=5, anchor="nw")
            
            var = ctk.BooleanVar(value=False)
            self.manual_vars.append(var)
            
            checkbox = ctk.CTkCheckBox(
                item_frame,
                text="",
                width=24,
                variable=var,
                onvalue=True,
                offvalue=False,
                command=self.check_final_release_status
            )
            checkbox.pack(side="left", anchor="nw", padx=(5, 10), pady=2)
            
            label = ctk.CTkLabel(
                item_frame,
                text=item,
                font=ctk.CTkFont(size=13),
                wraplength=460,
                justify="left",
                anchor="nw"
            )
            label.pack(side="left", fill="both", expand=True, anchor="nw")
            
            def on_label_click(event, current_var=var):
                current_var.set(not current_var.get())
                self.check_final_release_status()
            
            label.bind("<Button-1>", on_label_click)
        
        divider1 = ctk.CTkFrame(col1_frame, height=2, fg_color="#E0E0E0")
        divider1.pack(fill="x", pady=(5, 5), padx=10)
        
        col1_title = ctk.CTkLabel(
            col1_frame,
            text="� 物料装填与合成",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        col1_title.pack(pady=(5, 5))
        
        slots_container = ctk.CTkFrame(col1_frame, fg_color="transparent")
        slots_container.pack(fill="x", pady=10, padx=5)
        
        slots_container.grid_columnconfigure((0, 3), weight=0)
        slots_container.grid_columnconfigure((1, 4), weight=1)
        slots_container.grid_columnconfigure((2, 5), weight=0)

        file_slots = [
            ("BOM 表:", self.builder_bom_path, "📂 选择", self.select_bom_file),
            ("原理图 PDF:", self.builder_sch_pdf_path, "📂 选择", self.select_sch_pdf_file),
            ("原理图源:", self.builder_sch_path, "📂 选择", self.select_sch_file),
            ("Layout PDF:", self.builder_layout_pdf_path, "📂 选择", self.select_layout_pdf_file),
            ("Layout源:", self.builder_layout_path, "📂 选择", self.select_layout_file),
            ("单板 Gerber:", self.builder_gerber_path, "📂 选择", self.select_gerber_file),
            ("结构 DXF:", self.builder_dxf_path, "📂 选择", self.select_dxf_file),
            ("拼板 Panel:", self.builder_panel_path, "📂 选择", self.select_panel_file)
        ]

        def on_drop(event, target_var):
            file_path = event.data
            if file_path.startswith('{') and file_path.endswith('}'):
                file_path = file_path[1:-1]
            target_var.set(file_path)

        for i, (label_text, var, btn_text, callback) in enumerate(file_slots):
            row_idx = i // 2
            col_offset = (i % 2) * 3
            
            lbl = ctk.CTkLabel(slots_container, text=label_text, font=ctk.CTkFont(size=11), width=70, anchor="w")
            lbl.grid(row=row_idx, column=col_offset, padx=(0, 5), pady=6, sticky="w")
            
            ent = ctk.CTkEntry(slots_container, textvariable=var, placeholder_text="未选择", font=ctk.CTkFont(size=10), state="readonly", height=26)
            ent.grid(row=row_idx, column=col_offset+1, padx=(0, 5), pady=6, sticky="ew")
            
            ent.drop_target_register(DND_FILES)
            ent.dnd_bind('<<Drop>>', lambda e, v=var: on_drop(e, v))
            
            btn = ctk.CTkButton(slots_container, text=btn_text, font=ctk.CTkFont(size=11), width=60, height=26, command=callback)
            btn.grid(row=row_idx, column=col_offset+2, padx=(0, 15) if col_offset==0 else (0, 0), pady=6, sticky="e")
        
        generate_btn = ctk.CTkButton(
            col1_frame,
            text="🔨 一键规范打包生成 ZIP",
            font=ctk.CTkFont(size=14, weight="bold"),
            height=45,
            corner_radius=8,
            fg_color="#3B8ED0",
            hover_color="#2B6EA0",
            command=self.generate_standard_zip
        )
        generate_btn.pack(pady=(15, 10), fill="x", padx=10)
        
        col2_frame = ctk.CTkScrollableFrame(main_frame, corner_radius=10, width=440, scrollbar_button_color="#3B8ED0")
        col2_frame.pack(side="left", fill="y", padx=(0, 10), pady=5)
        
        progress_title = ctk.CTkLabel(
            col2_frame,
            text="🔍 实时扫描进度",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        progress_title.pack(pady=(15, 15))
        
        step_data = [
            ("1. 外层文件名规范校验", "检查逻辑：排除日期与内部字眼，提取绝对标准前缀。"),
            ("2. 内部文件命名一致性比对", "检查逻辑：第一层所有文件的命名（除后缀和辅助说明词外）必须严格包含并匹配标准前缀。"),
            ("3. 源文件完整性扫描", "检查逻辑：寻找包含 sch 的源文件/PDF，以及包含 layout/brd/pcbdoc 的源文件/PDF。"),
            ("4. BOM 表必备字段识别", "检查逻辑：动态搜索表头，确认是否具备 Description / Designator / Mfg code 等必需列，含内部料号防伪校验。"),
            ("5. BOM 替代料混写排查", "检查逻辑：逐行排查 Mfg code 列内是否有未加 SUB/ALT 前缀的换行/逗号混写。"),
            ("6. Gerber/Panel 嵌套层数与目录规范检查", "检查逻辑：解压内部 ZIP，核对内部是否有且仅有一个同名标准根目录，并核对是否集齐光绘核心层。")
        ]
        
        self.progress_checkboxes = []
        for step_title, step_subtitle in step_data:
            step_frame = ctk.CTkFrame(col2_frame, fg_color="transparent")
            step_frame.pack(fill="x", pady=5, padx=10)
            
            var = ctk.BooleanVar(value=False)
            checkbox = ctk.CTkCheckBox(
                step_frame,
                text=step_title,
                variable=var,
                state="disabled",
                font=ctk.CTkFont(size=12, weight="bold")
            )
            checkbox.pack(anchor="nw", pady=(0, 2))
            
            subtitle_label = ctk.CTkLabel(
                step_frame,
                text=step_subtitle,
                font=ctk.CTkFont(size=10),
                text_color="gray",
                wraplength=350,
                justify="left",
                anchor="w"
            )
            subtitle_label.pack(fill="x", expand=True, padx=(28, 5), pady=(0, 4))
            
            self.progress_checkboxes.append(checkbox)
        
        self.select_button = ctk.CTkButton(
            col2_frame,
            text="📁 选择并检查 ZIP 文件",
            font=ctk.CTkFont(size=14, weight="bold"),
            height=45,
            width=260,
            corner_radius=8,
            command=self.select_zip_file
        )
        self.select_button.pack(pady=(40, 20), anchor="n")
        
        self.select_button.drop_target_register(DND_FILES)
        def on_zip_drop(event):
            file_path = event.data
            if file_path.startswith('{') and file_path.endswith('}'):
                file_path = file_path[1:-1]
            if file_path.lower().endswith('.zip'):
                self.clear_report()
                self.reset_progress()
                self.add_log("info", f"开始检查文件：{file_path}")
                self.select_button.configure(state="disabled")
                self.window.update()
                report = self.analyze_zip(file_path)
                self.display_report(report)
                self.select_button.configure(state="normal")
            else:
                from tkinter import messagebox
                messagebox.showerror("格式错误", "请拖拽合规的 ZIP 压缩包进行检查！")
                
        self.select_button.dnd_bind('<<Drop>>', on_zip_drop)
        
        col3_frame = ctk.CTkFrame(main_frame, corner_radius=10, fg_color="transparent")
        col3_frame.pack(side="right", fill="both", expand=True, pady=5)
        
        self.report_textbox = ctk.CTkTextbox(
            col3_frame,
            font=ctk.CTkFont(size=11),
            corner_radius=10,
            state="disabled"
        )
        self.report_textbox.pack(fill="both", expand=True, pady=(5, 15), padx=5)
        
        self.final_release_button = ctk.CTkButton(
            col3_frame,
            text="✅ 确认无误，盖章放行",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#33AA33",
            hover_color="#228822",
            height=45,
            width=260,
            corner_radius=8,
            state="disabled",
            command=self.handle_final_release
        )
        self.final_release_button.pack(pady=(0, 15))

    def check_final_release_status(self):
        auto_passed = self.auto_check_passed
        manual_all_checked = all(var.get() for var in self.manual_vars)

        if auto_passed and manual_all_checked:
            self.final_release_button.configure(state="normal")
        else:
            self.final_release_button.configure(state="disabled")

    def handle_final_release(self):
        self.add_log("pass", "[✅ 最终审核通过：机器与人工校验均无误，允许对外发送！]")
        self.final_release_button.configure(state="disabled")

    def update_progress(self, step_index, status):
        step_index -= 1
        if 0 <= step_index < len(self.progress_checkboxes):
            checkbox = self.progress_checkboxes[step_index]
            checkbox.select()
            if status == "pass":
                checkbox.configure(text_color="green")
            elif status == "fail":
                checkbox.configure(text_color="red")
            self.window.update()

    def reset_workspace(self):
        self.builder_bom_path.set("")
        self.builder_sch_path.set("")
        self.builder_sch_pdf_path.set("")
        self.builder_layout_path.set("")
        self.builder_layout_pdf_path.set("")
        self.builder_gerber_path.set("")
        self.builder_panel_path.set("")
        self.builder_dxf_path.set("")
        self.reset_progress()
        self.clear_report()

    def reset_progress(self):
        for checkbox in self.progress_checkboxes:
            checkbox.deselect()
            checkbox.configure(text_color=("black", "white"))

        for var in self.manual_vars:
            var.set(False)

        self.auto_check_passed = False
        self.final_release_button.configure(state="disabled")
        self.window.update()

    def select_zip_file(self):
        file_path = filedialog.askopenfilename(
            title="选择 ZIP 文件",
            filetypes=[("ZIP 文件", "*.zip"), ("所有文件", "*.*")]
        )

        if file_path:
            self.clear_report()
            self.reset_progress()
            self.add_log("info", f"开始检查文件：{file_path}")
            self.select_button.configure(state="disabled")
            self.window.update()

            report = self.analyze_zip(file_path)
            self.display_report(report)

            self.select_button.configure(state="normal")

    def clear_report(self):
        self.report_textbox.configure(state="normal")
        self.report_textbox.delete("1.0", "end")
        self.report_textbox.configure(state="disabled")

    def display_report(self, report):
        has_error = any(line_type == "error" for line_type, _ in report)
        self.report_textbox.configure(state="normal")

        for line_type, message in report:
            if line_type == "error":
                self.report_textbox.insert("end", message + "\n", "error")
            elif line_type == "warning":
                self.report_textbox.insert("end", message + "\n", "warning")
            elif line_type == "pass":
                self.report_textbox.insert("end", message + "\n", "pass")
            else:
                self.report_textbox.insert("end", message + "\n")

        self.report_textbox.tag_config("error", foreground="red")
        self.report_textbox.tag_config("warning", foreground="#CC9900")
        self.report_textbox.tag_config("pass", foreground="green")

        self.report_textbox.configure(state="disabled")

        if not has_error:
            self.auto_check_passed = True
        else:
            self.auto_check_passed = False

        self.check_final_release_status()

    def add_log(self, line_type, message):
        self.report_textbox.configure(state="normal")
        if line_type == "error":
            self.report_textbox.insert("end", message + "\n", "error")
        elif line_type == "warning":
            self.report_textbox.insert("end", message + "\n", "warning")
        elif line_type == "pass":
            self.report_textbox.insert("end", message + "\n", "pass")
        else:
            self.report_textbox.insert("end", message + "\n")
        self.report_textbox.tag_config("error", foreground="red")
        self.report_textbox.tag_config("warning", foreground="#CC9900")
        self.report_textbox.tag_config("pass", foreground="green")
        self.report_textbox.configure(state="disabled")

    def analyze_zip(self, filepath):
        report = []
        step1_has_error = False
        step2_has_error = False
        step3_has_error = False
        outer_name = os.path.basename(filepath)
        outer_name_no_ext = os.path.splitext(outer_name)[0]

        date_pattern = re.compile(r'[-_]?(\d{6}|\d{8})$')
        date_match = date_pattern.search(outer_name_no_ext)
        if date_match:
            report.append(("error", "[不合规] 外层文件名包含日期。💡 Semtech 合规建议：发布给客户的 ZIP 请仅保留项目代号和版本号（例：Project_Rev1.zip），请重命名。"))
            step1_has_error = True

        chinese_bad_pattern = re.compile(r'(内部|test|测试|临时|试行)', re.IGNORECASE)
        if chinese_bad_pattern.search(outer_name_no_ext):
            report.append(("error", "[不合规] 外层文件名包含内部/测试字眼。💡 Semtech 合规建议：发布文件严禁使用内部或测试代号，请重命名后重新打包。"))
            step1_has_error = True

        absolute_standard_prefix = date_pattern.sub('', outer_name_no_ext).rstrip('_-')

        self.update_progress(1, "fail" if step1_has_error else "pass")

        try:
            with zipfile.ZipFile(filepath, 'r') as zf:
                all_files = zf.namelist()
        except zipfile.BadZipFile:
            report.append(("error", "[不合规] 文件无法解压或已损坏。💡 Semtech 合规建议：请确认文件是有效的 ZIP 格式，勿使用压缩工具直接修改文件后缀。"))
            self.update_progress(2, "fail")
            self.update_progress(3, "fail")
            self.update_progress(4, "fail")
            self.update_progress(5, "fail")
            self.update_progress(6, "fail")
            return report

        valid_files = []
        for f in all_files:
            basename = os.path.basename(f)
            if basename and not basename.startswith('.'):
                valid_files.append(f)

        file_dict = {
            "BOM表": [],
            "原理图": [],
            "Layout": [],
            "Gerber": [],
            "坐标文件": [],
            "结构DXF": []
        }

        allowed_suffix_pattern = re.compile(
            r'^\s*[\-_]?(\(BOM\)|\(gerber\)|\(layout\)|\(Sch\)|set\s*panel)',
            re.IGNORECASE
        )

        nested_zip_list = []

        for f in valid_files:
            basename = os.path.basename(f)
            basename_lower = basename.lower()

            is_bom = basename_lower.endswith(('.xls', '.xlsx', '.csv'))
            is_sch = basename_lower.endswith(('.sch', '.schdoc')) or ('sch' in basename_lower and basename_lower.endswith('.pdf'))
            is_layout = basename_lower.endswith(('.pcbdoc', '.brd')) or ('layout' in basename_lower and basename_lower.endswith('.pdf'))
            is_nested_archive = ('gerber' in basename_lower or 'panel' in basename_lower) and (basename_lower.endswith('.zip') or basename_lower.endswith('.rar'))

            if not is_nested_archive:
                filename_no_ext = os.path.splitext(basename)[0]
                remaining_part = filename_no_ext

                if remaining_part.startswith(absolute_standard_prefix):
                    remaining_part = remaining_part[len(absolute_standard_prefix):]

                if not filename_no_ext.startswith(absolute_standard_prefix):
                    match = allowed_suffix_pattern.match(remaining_part)
                    if not match:
                        report.append(("error", f"[不合规] 严重错误：内部文件 {basename} 与外层项目信息不符！💡 Semtech 合规建议：严禁混入其他项目、板子或料号的文件，第一层所有文件前缀必须严格为 {absolute_standard_prefix}！"))
                        step2_has_error = True

            if is_bom:
                file_dict["BOM表"].append(f)
            if is_sch:
                file_dict["原理图"].append(basename)
            if is_layout:
                file_dict["Layout"].append(basename)
            if is_nested_archive:
                file_dict["Gerber"].append(f)
                nested_zip_list.append((f, basename))
            if ('pick' in basename_lower or 'place' in basename_lower) and basename_lower.endswith('.csv'):
                file_dict["坐标文件"].append(basename)
            if basename_lower.endswith('.dxf'):
                file_dict["结构DXF"].append(basename)

        self.update_progress(2, "fail" if step2_has_error else "pass")

        if not file_dict["BOM表"]:
            report.append(("error", "[不合规] 未检测到 BOM 表。💡 Semtech 合规建议：请在压缩包内包含 .xls/.xlsx 格式的 BOM 表，确保包含 Description、Designator、Mfg code 列。"))
            step3_has_error = True
        else:
            report.append(("pass", f"[Pass] BOM表：{', '.join([os.path.basename(f) for f in file_dict['BOM表']])}"))

        if not file_dict["原理图"]:
            report.append(("error", "[不合规] 未检测到原理图。💡 Semtech 合规建议：请确保压缩包内包含 .SchDoc 源文件或 PDF 原理图（文件名需包含 sch 字眼）。"))
            step3_has_error = True
        else:
            report.append(("pass", f"[Pass] 原理图：{', '.join([os.path.basename(f) for f in file_dict['原理图']])}"))

        if not file_dict["Layout"]:
            report.append(("error", "[不合规] 未检测到 Layout/光绘文件。💡 Semtech 合规建议：请确保压缩包内包含 .PcbDoc/.brd 源文件或包含 layout 字眼的 PDF 文件。"))
            step3_has_error = True
        else:
            report.append(("pass", f"[Pass] Layout：{', '.join([os.path.basename(f) for f in file_dict['Layout']])}"))

        if file_dict["Gerber"]:
            report.append(("pass", f"[Pass] Gerber文件：{', '.join([os.path.basename(f) for f in file_dict['Gerber']])}"))

        if not file_dict["坐标文件"]:
            report.append(("warning", "[提示] 未检测到 SMT 坐标文件。💡 （按 Semtech 保密合规要求，此文件已作为商业机密豁免）"))
        if not file_dict["结构DXF"]:
            report.append(("warning", "[提示] 未检测到结构 DXF 文件。💡 请确认是否已豁免此检查项。"))

        self.update_progress(3, "fail" if step3_has_error else "pass")

        step4_has_error = False
        step5_has_error = False

        if file_dict["BOM表"]:
            with zipfile.ZipFile(filepath, 'r') as zf:
                for bom_path in file_dict["BOM表"]:
                    bom_result = self.check_bom_table(zf, bom_path, absolute_standard_prefix)
                    bom_report, bom_step4_error, bom_step5_error = bom_result
                    report.extend(bom_report)
                    if bom_step4_error:
                        step4_has_error = True
                    if bom_step5_error:
                        step5_has_error = True
        else:
            step4_has_error = True
            step5_has_error = True

        self.update_progress(4, "fail" if step4_has_error else "pass")
        self.update_progress(5, "fail" if step5_has_error else "pass")

        step6_has_error = False

        if nested_zip_list:
            with zipfile.ZipFile(filepath, 'r') as zf:
                for nested_path, nested_name in nested_zip_list:
                    nested_report, nested_error = self.check_nested_zip(zf, nested_path, nested_name)
                    report.extend(nested_report)
                    if nested_error:
                        step6_has_error = True
        elif file_dict["Gerber"]:
            step6_has_error = True
        else:
            pass

        self.update_progress(6, "fail" if step6_has_error else "pass")

        return report

    def check_nested_zip(self, zf, nested_path, nested_name):
        report = []
        has_error = False
        try:
            with zf.open(nested_path) as nested_file:
                nested_content = nested_file.read()
        except Exception as e:
            report.append(("error", f"[不合规] 无法读取嵌套文件 {nested_name}。💡 Semtech 合规建议：请检查嵌套压缩包是否损坏，尝试重新压缩后重试。"))
            has_error = True
            return report, has_error

        try:
            with zipfile.ZipFile(io.BytesIO(nested_content), 'r') as nested_zf:
                nested_files = nested_zf.namelist()
                
                # === 新增：内部根目录合规性校验 ===
                expected_folder = os.path.splitext(nested_name)[0]
                top_level_dirs = set()
                
                for nf in nested_files:
                    parts = nf.split('/')
                    if len(parts) > 1:
                        top_level_dirs.add(parts[0])
                    else:
                        top_level_dirs.add("")
                
                if "" in top_level_dirs:
                    report.append(("error", f"[不合规] 嵌套文件 {nested_name} 解压后存在散落文件。💡 Semtech 合规要求：Gerber/Panel 内部必须将其包裹在一个与压缩包同名的标准文件夹中！"))
                    has_error = True
                elif len(top_level_dirs) > 1:
                    report.append(("error", f"[不合规] 嵌套文件 {nested_name} 解压后存在多个根目录。💡 Semtech 合规要求：内部必须有且仅有一个标准根文件夹。"))
                    has_error = True
                elif len(top_level_dirs) == 1:
                    actual_folder = list(top_level_dirs)[0]
                    if actual_folder != expected_folder:
                        report.append(("error", f"[不合规] 嵌套文件内部根目录命名错误（当前为 '{actual_folder}'）。💡 Semtech 合规要求：必须严格命名为 '{expected_folder}'。"))
                        has_error = True
                # ===================================
                
        except zipfile.BadZipFile:
            report.append(("error", f"[不合规] 嵌套文件 {nested_name} 不是有效的 ZIP 格式。💡 Semtech 合规建议：Gerber/Panel 文件必须使用标准 ZIP 格式打包，勿使用其他压缩格式。"))
            has_error = True
            return report, has_error

        valid_nested_files = []
        for nf in nested_files:
            basename = os.path.basename(nf)
            if basename and not basename.startswith('.'):
                valid_nested_files.append(basename)

        extensions = set()
        for nf in valid_nested_files:
            if '.' in nf:
                ext = '.' + nf.rsplit('.', 1)[-1].upper()
                extensions.add(ext)

        missing_layers = []

        required_layers = {
            '.GTL': False,
            '.GBL': False,
            '.GTS': False,
            '.GBS': False,
            '.GTP': False,
            '.GBP': False,
        }

        has_drill = False
        has_mechanical = False

        for ext in extensions:
            if ext in required_layers:
                required_layers[ext] = True
            if ext in ['.DRR', '.TXT', '.DRL', '.DRILL', '.NC']:
                has_drill = True
            if re.match(r'^\.GM\d+$', ext) or ext in ['.GM1', '.GM2', '.GM3', '.GM4', '.GBR']:
                has_mechanical = True

        for layer, found in required_layers.items():
            if not found:
                missing_layers.append(layer)

        if missing_layers:
            report.append(("error", f"[不合规] 嵌套文件 {nested_name} 缺失核心层：{', '.join(missing_layers)}。💡 Semtech 合规建议：请在 EDA 软件中重新输出完整的 CAM 数据，确保包含所有信号层、阻焊层、钢网层及钻孔文件。"))
            has_error = True

        has_gto = '.GTO' in extensions
        has_gbo = '.GBO' in extensions
        if has_gto and not has_gbo:
            report.append(("warning", "[提示] Gerber/Panel 缺少丝印底层 .GBO。💡 如有需要底部丝印，请补充输出。"))

        if not missing_layers and (has_drill or has_mechanical) and not has_error:
            report.append(("pass", f"[Pass] Gerber/Panel 文件 {nested_name} 层数校验通过。"))

        return report, has_error

    def check_bom_table(self, zf, bom_path, absolute_standard_prefix):
        report = []
        step4_error = False
        step5_error = False

        parts = absolute_standard_prefix.split('_')
        internal_pn = parts[-2] if len(parts) >= 2 else absolute_standard_prefix

        try:
            with zf.open(bom_path) as bom_file:
                file_content = bom_file.read()
        except Exception as e:
            report.append(("error", f"[不合规] 无法读取 BOM 表 {os.path.basename(bom_path)}。💡 Semtech 合规建议：请确认 BOM 文件未损坏，且文件扩展名与格式匹配。"))
            step4_error = True
            step5_error = True
            return report, step4_error, step5_error

        try:
            if bom_path.lower().endswith('.xlsx'):
                df_raw = pd.read_excel(io.BytesIO(file_content), header=None, engine='openpyxl')
            elif bom_path.lower().endswith('.xls'):
                df_raw = pd.read_excel(io.BytesIO(file_content), header=None, engine='xlrd')
            else:
                report.append(("error", f"[不合规] 不支持的 BOM 文件格式：{os.path.basename(bom_path)}。💡 Semtech 合规建议：请使用 .xlsx 或 .xls 格式的 BOM 表。"))
                step4_error = True
                step5_error = True
                return report, step4_error, step5_error
        except ImportError as e:
            missing_lib = str(e).split()[-1] if 'xlrd' in str(e).lower() or 'openpyxl' in str(e).lower() else 'xlrd openpyxl'
            report.append(("error", f"[环境配置缺失] 无法读取 Excel 文件。💡 请联系工程师在终端运行：pip install xlrd openpyxl"))
            step4_error = True
            step5_error = True
            return report, step4_error, step5_error
        except Exception as e:
            if 'xlrd' in str(e).lower() or 'openpyxl' in str(e).lower():
                report.append(("error", f"[环境配置缺失] 无法读取 Excel 文件。💡 请联系工程师在终端运行：pip install xlrd openpyxl"))
            else:
                report.append(("error", f"[不合规] BOM 表解析失败 {os.path.basename(bom_path)}。💡 Semtech 合规建议：请检查 BOM 表格式是否损坏，尝试重新导出。"))
            step4_error = True
            step5_error = True
            return report, step4_error, step5_error

        bom_text_content = ""
        for idx, row in df_raw.iterrows():
            if idx >= 10:
                break
            for val in row:
                if pd.notna(val):
                    bom_text_content += str(val) + " "

        if internal_pn.lower() not in bom_text_content.lower():
            report.append(("error", f"[不合规] 严重伪造：BOM 文件内部未找到料号 [{internal_pn}]！💡 Semtech 合规建议：严禁将旧项目 BOM 直接重命名充数，请确发表格内部的 PCB NO / 项目信息与外层文件名完全一致！"))
            step4_error = True
            step5_error = True
            return report, step4_error, step5_error

        header_row = None
        for idx, row in df_raw.iterrows():
            row_str = ' '.join([str(val).strip() for val in row if pd.notna(val)])
            if re.search(r'Description', row_str, re.IGNORECASE) and re.search(r'Designator', row_str, re.IGNORECASE):
                header_row = idx
                break

        if header_row is None:
            report.append(("error", "[不合规] BOM 表无法定位表头（缺少 Designator/Description）。💡 Semtech 合规建议：请确保 BOM 表包含标准表头行，表头行必须同时包含 Description 和 Designator 列。"))
            step4_error = True
            step5_error = True
            return report, step4_error, step5_error

        try:
            if bom_path.lower().endswith('.xlsx'):
                df = pd.read_excel(io.BytesIO(file_content), header=header_row, engine='openpyxl')
            else:
                df = pd.read_excel(io.BytesIO(file_content), header=header_row, engine='xlrd')
            df.columns = df.columns.str.strip()
        except Exception as e:
            report.append(("error", f"[不合规] BOM 表头解析失败。💡 Semtech 合规建议：请检查 BOM 表头是否有多余的空行或合并单元格，尝试清理后重新导出。"))
            step4_error = True
            step5_error = True
            return report, step4_error, step5_error

        col_description = None
        col_designator = None
        col_mfg_code = None

        for col in df.columns:
            col_lower = str(col).lower()
            if 'description' in col_lower:
                col_description = col
            if 'designator' in col_lower or 'designators' in col_lower:
                col_designator = col
            clean_col = re.sub(r'[^a-z0-9]', '', col_lower)
            if re.search(r'(mfgcode|mfgpartno|mfgpn|mpn|partno|partnum|partnumber|mfgpart)', clean_col) or clean_col in ['pn', 'mfg']:
                col_mfg_code = col

        missing_cols = []
        if col_description is None:
            missing_cols.append("Description")
        if col_designator is None:
            missing_cols.append("Designator")
        if col_mfg_code is None:
            missing_cols.append("Mfg code / PN")

        if missing_cols:
            report.append(("error", f"[不合规] BOM 缺少必需列：{', '.join(missing_cols)}。💡 Semtech 合规建议：请在 BOM 表中添加缺失的列，确保包含 Description、Designator 和 Mfg code / PN 列。"))
            step4_error = True
            step5_error = True
            return report, step4_error, step5_error

        report.append(("pass", f"[Pass] BOM 表 {os.path.basename(bom_path)} 格式校验通过（必需列完整），检测到物料号列：{col_mfg_code}。"))

        alt_indicator_pattern = re.compile(r'^(alternative|sub|alt|substitute|alternative\s*for|sub\s*for)', re.IGNORECASE)
        mixed_pattern = re.compile(r'[\n,]')

        for idx, row in df.iterrows():
            mfg_val = str(row[col_mfg_code]).strip() if pd.notna(row[col_mfg_code]) else ''
            if mfg_val and mfg_val.lower() not in ['nan', 'none', '']:
                if mixed_pattern.search(mfg_val) and not alt_indicator_pattern.match(mfg_val):
                    report.append(("error", f"[不合规] BOM 第 {idx + 2} 行 '{col_mfg_code}' 疑似混写替代料。💡 Semtech 合规建议：主料和替代料必须分离，替代料请移至 Alternates 列或添加 SUB/ALT/Alternative 等前缀标识。"))
                    step5_error = True

        return report, step4_error, step5_error
    
    def select_bom_file(self):
        file_path = filedialog.askopenfilename(
            title="选择 BOM 文件",
            filetypes=[("Excel 文件", "*.xlsx *.xls"), ("CSV 文件", "*.csv"), ("所有文件", "*.*")]
        )
        if file_path:
            self.builder_bom_path.set(file_path)
    
    def select_sch_file(self):
        file_path = filedialog.askopenfilename(
            title="选择原理图源文件",
            filetypes=[("原理图文件", "*.sch *.schdoc"), ("所有文件", "*.*")]
        )
        if file_path:
            self.builder_sch_path.set(file_path)
    
    def select_layout_file(self):
        file_path = filedialog.askopenfilename(
            title="选择 Layout 源文件",
            filetypes=[("Layout 文件", "*.pcbdoc *.brd"), ("所有文件", "*.*")]
        )
        if file_path:
            self.builder_layout_path.set(file_path)
    
    def select_gerber_file(self):
        file_path = filedialog.askopenfilename(
            title="选择单板 Gerber 压缩包",
            filetypes=[("压缩文件", "*.zip *.rar"), ("所有文件", "*.*")]
        )
        if file_path:
            self.builder_gerber_path.set(file_path)
    
    def select_sch_pdf_file(self):
        file_path = filedialog.askopenfilename(
            title="选择原理图 PDF",
            filetypes=[("PDF 文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if file_path:
            self.builder_sch_pdf_path.set(file_path)
    
    def select_layout_pdf_file(self):
        file_path = filedialog.askopenfilename(
            title="选择 Layout PDF",
            filetypes=[("PDF 文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if file_path:
            self.builder_layout_pdf_path.set(file_path)
    
    def select_panel_file(self):
        file_path = filedialog.askopenfilename(
            title="选择拼板 Panel 压缩包",
            filetypes=[("压缩文件", "*.zip *.rar"), ("所有文件", "*.*")]
        )
        if file_path:
            self.builder_panel_path.set(file_path)
    
    def select_dxf_file(self):
        file_path = filedialog.askopenfilename(
            title="选择结构 DXF 文件",
            filetypes=[("DXF 文件", "*.dxf"), ("所有文件", "*.*")]
        )
        if file_path:
            self.builder_dxf_path.set(file_path)
    
    def repack_zip_with_standard_folder(self, source_zip_path, standard_folder_name):
        import io
        import zipfile
        
        new_zip_buffer = io.BytesIO()
        
        with zipfile.ZipFile(source_zip_path, 'r') as src_zip:
            with zipfile.ZipFile(new_zip_buffer, 'w', zipfile.ZIP_DEFLATED) as dst_zip:
                all_paths = src_zip.namelist()
                top_level_dirs = set()
                for p in all_paths:
                    parts = p.split('/')
                    if len(parts) > 1:
                        top_level_dirs.add(parts[0])
                    else:
                        top_level_dirs.add("")
                
                has_single_root = len(top_level_dirs) == 1 and "" not in top_level_dirs
                root_to_remove = list(top_level_dirs)[0] + "/" if has_single_root else ""
                
                for item in src_zip.infolist():
                    if item.is_dir():
                        continue
                    
                    old_filename = item.filename
                    
                    if has_single_root and old_filename.startswith(root_to_remove):
                        new_filename = old_filename[len(root_to_remove):]
                    else:
                        new_filename = old_filename
                    
                    new_arcname = f"{standard_folder_name}/{new_filename}"
                    
                    content = src_zip.read(item.filename)
                    dst_zip.writestr(new_arcname, content)
        
        return new_zip_buffer.getvalue()

    def verify_bom_internal_pn(self, bom_path, internal_pn):
        try:
            if bom_path.lower().endswith('.xlsx'):
                df_bom = pd.read_excel(bom_path, header=None, engine='openpyxl')
            elif bom_path.lower().endswith('.xls'):
                df_bom = pd.read_excel(bom_path, header=None, engine='xlrd')
            else:
                return True
            
            bom_text = " ".join([str(val) for val in df_bom.head(15).values.flatten() if pd.notna(val)])
            
            if internal_pn.lower() not in bom_text.lower():
                return False
            
            return True
        except Exception as e:
            error_msg = str(e).lower()
            if "permission" in error_msg or "占用" in error_msg:
                messagebox.showerror("文件被占用", "读取 BOM 失败：文件正被 Excel 软件占用！\n\n💡 请先在 Excel 中关闭该文件，然后再点击打包。")
            elif "xlrd" in error_msg or "openpyxl" in error_msg or "importerror" in str(type(e).__name__).lower():
                messagebox.showerror("缺少运行组件", "读取 BOM 失败：缺少 Excel 解析库！\n\n💡 请在终端执行命令：pip install xlrd openpyxl")
            else:
                messagebox.showerror("未知异常", f"读取 BOM 时发生意外错误：\n{str(e)}")
            return "ERROR"
    
    def generate_standard_zip(self):
        project_name = self.builder_project_name.get().strip()
        internal_pn = self.builder_internal_pn.get().strip()
        version = self.builder_version.get().strip()
        
        bom_path = self.builder_bom_path.get().strip()
        sch_path = self.builder_sch_path.get().strip()
        sch_pdf_path = self.builder_sch_pdf_path.get().strip()
        layout_path = self.builder_layout_path.get().strip()
        layout_pdf_path = self.builder_layout_pdf_path.get().strip()
        gerber_path = self.builder_gerber_path.get().strip()
        panel_path = self.builder_panel_path.get().strip()
        dxf_path = self.builder_dxf_path.get().strip()
        
        if not all([project_name, internal_pn, version]):
            messagebox.showwarning("输入不完整", "请填写所有项目 DNA 信息字段！")
            return
        
        all_files = [bom_path, sch_path, sch_pdf_path, layout_path, layout_pdf_path, gerber_path, panel_path, dxf_path]
        if not all(all_files):
            messagebox.showwarning("文件未选择", "请选择所有必需的 8 个文件！")
            return
        
        for file_path in all_files:
            if not os.path.exists(file_path):
                messagebox.showerror("文件错误", f"文件不存在：{os.path.basename(file_path)}")
                return
        
        bom_check_result = self.verify_bom_internal_pn(bom_path, internal_pn)
        if bom_check_result == "ERROR":
            return
        elif bom_check_result == False:
            messagebox.showerror("打包失败！", "检测到 BOM 表内部未包含当前料号，严禁套用旧 BOM！")
            return
        
        prefix = f"{project_name}_{internal_pn}_{version}"
        
        save_path = filedialog.asksaveasfilename(
            title="保存规范化 ZIP 文件",
            defaultextension=".zip",
            initialfile=f"{prefix}.zip",
            filetypes=[("ZIP 文件", "*.zip"), ("所有文件", "*.*")]
        )
        
        if not save_path:
            return
        
        try:
            with zipfile.ZipFile(save_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                bom_ext = os.path.splitext(bom_path)[1]
                sch_ext = os.path.splitext(sch_path)[1]
                layout_ext = os.path.splitext(layout_path)[1]
                gerber_ext = os.path.splitext(gerber_path)[1]
                panel_ext = os.path.splitext(panel_path)[1]
                dxf_ext = os.path.splitext(dxf_path)[1]
                
                zf.write(bom_path, arcname=f"{prefix}_BOM{bom_ext}")
                zf.write(sch_path, arcname=f"{prefix}_Schematic{sch_ext}")
                zf.write(sch_pdf_path, arcname=f"{prefix}_Schematic.pdf")
                zf.write(layout_path, arcname=f"{prefix}_Layout{layout_ext}")
                zf.write(layout_pdf_path, arcname=f"{prefix}_Layout.pdf")
                
                # === 写入 Gerber（智能重组内部目录） ===
                gerber_standard_name = f"{prefix}_Gerber"
                if gerber_path.lower().endswith('.zip'):
                    gerber_bytes = self.repack_zip_with_standard_folder(gerber_path, gerber_standard_name)
                    zf.writestr(f"{gerber_standard_name}.zip", gerber_bytes)
                else:
                    zf.write(gerber_path, arcname=f"{gerber_standard_name}{gerber_ext}")
                
                # === 写入 Panel（智能重组内部目录） ===
                panel_standard_name = f"{prefix}_Panelization"
                if panel_path.lower().endswith('.zip'):
                    panel_bytes = self.repack_zip_with_standard_folder(panel_path, panel_standard_name)
                    zf.writestr(f"{panel_standard_name}.zip", panel_bytes)
                else:
                    zf.write(panel_path, arcname=f"{panel_standard_name}{panel_ext}")
                
                zf.write(dxf_path, arcname=f"{prefix}_DXF{dxf_ext}")
            
            messagebox.showinfo("打包成功！", "打包成功！已生成绝对合规的 PCBA 发件包。")
            
            import subprocess
            abs_save_path = os.path.normpath(save_path)
            try:
                subprocess.Popen(f'explorer /select,"{abs_save_path}"')
            except Exception:
                pass
            
            self.builder_project_name.set("")
            self.builder_internal_pn.set("")
            self.builder_version.set("")
            self.builder_bom_path.set("")
            self.builder_sch_path.set("")
            self.builder_sch_pdf_path.set("")
            self.builder_layout_path.set("")
            self.builder_layout_pdf_path.set("")
            self.builder_gerber_path.set("")
            self.builder_panel_path.set("")
            self.builder_dxf_path.set("")
            
        except Exception as e:
            messagebox.showerror("打包失败", f"打包过程中发生错误：\n{str(e)}")

    def run(self):
        self.window.mainloop()


if __name__ == "__main__":
    app = PCBAFileCheckerApp()
    app.run()
