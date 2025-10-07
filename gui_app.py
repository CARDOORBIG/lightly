# gui_app.py

import os
import glob
import cv2
import json
import datetime
import threading
import time
import random
import shutil
import queue
import re
import csv
import ctypes
from tkinter import (Frame, Label, Menu, filedialog, simpledialog,
                     messagebox, Canvas, Listbox, Scrollbar,
                     BooleanVar, HORIZONTAL, VERTICAL, ANCHOR, END, StringVar,
                     Toplevel, Entry, Button)
from tkinter import ttk
from PIL import Image, ImageTk
from ultralytics import YOLO

try:
    import openpyxl
except ImportError:
    openpyxl = None

# Import from other modules
from config import *
from dialogs import LoginDialog, ClassSettingsDialog
from utils import (save_to_temp_excel, sanitize_windows_path, _clean_component,
                   safe_makedirs, CATEGORY_TO_TOOL, DEFAULT_TOOL_PART,
                   open_capture_best)


class YOLOv8_GUI:
    def __init__(self, root):
        # --- Initialize instance variables ---
        self.model = None
        self.source_paths = []
        self.current_index = -1
        self.current_raw_frame = None
        self.current_photo_image = None
        self.all_detection_results = []
        self.conf_threshold = 0.45
        self.box_thickness = 2
        self.class_filters = {}
        self.is_camera_mode = False
        self.is_video_mode = False
        self.camera_index = 0
        self.toggle_all_classes_state = True
        self.class_definitions = []
        self.current_user = None
        self.current_lang = "en"
        self.ui_elements = {}
        self.product_folder_name = None
        self.last_checked_model_path = None
        self.order_file_location = MODEL_MONITOR_PATH
        self.base_save_dir = r"\\thserver11\制造部\暂存：每周五下班前清空（TEMP：CLEAR EVERY FRIDAY）\!!aze\RX"
        self._last_inspect_mtime = None
        self.passwords = {"Engineer": "12345", "OP": "OP"}
        self.force_login_password = "qazwsx123"
        self.is_ai_enabled_var = BooleanVar(value=True)
        self.resolution_var = StringVar()
        self.resolution_map = {
            "Original": None, "1080p (FHD)": (1920, 1080), "720p (HD)": (1280, 720),
            "480p": (854, 480), "240p": (426, 240)
        }
        self.resolution_var.set("720p (HD)")
        self.frame_skip_rate = 1
        self.frame_skip_options = {"Every Frame": 1, "Every 2nd Frame": 2, "Every 3rd Frame": 5, "Every 5th Frame": 5}
        self.inference_input_queue = queue.Queue(maxsize=1)
        self.inference_output_queue = queue.Queue(maxsize=1)
        self.inference_thread = None
        self.capture_thread = None
        self.stop_threads = threading.Event()
        self.last_display_time = time.time()
        self.display_fps = 0
        self.capture_fps = 0
        self.root = root
        self.zoom_level = 1.0
        self.min_zoom = 0.1
        self.max_zoom = 5.0
        
        self.model_status_light = None
        self.model_status_indicator = None

        self._create_all_widgets()
        self.root.after(100, self._initialize_app_logic)

    def _create_all_widgets(self):
        """Creates and configures all GUI elements."""
        self.root.title(WINDOW_TITLE)
        self.root.geometry(f'{WINDOW_W}x{WINDOW_H}')
        self.root.state("zoomed")
        self.root.configure(bg=THEME_COLOR_BG)
        self.root.minsize(1024, 700)
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        self.root.bind('<Right>', self._navigate_next)
        self.root.bind('<Left>', self._navigate_back)

        self._apply_theme("Dark Gray")
        self._create_menu()
        self._create_main_layout()
        self._update_ui_text()
        self._update_ui_for_role()

    def _initialize_app_logic(self):
        """Runs the application's starting logic after the GUI is built."""
        self._initial_auto_load_model()
        if self.model is None:
            self._set_status_light('red')
            
        self.root.after(100, self._periodic_gui_update)
        self.root.after(MONITOR_INTERVAL_MS, self._monitor_model_folder)

    def _apply_theme(self, theme_name):
        global THEME_COLOR_BG, THEME_COLOR_FRAME, THEME_COLOR_WIDGET_BG, THEME_COLOR_FG
        global THEME_COLOR_BTN, THEME_COLOR_BTN_HOVER, THEME_COLOR_ACCENT, COLOR_TOOLBAR_HEADER_FG

        theme = THEMES.get(theme_name, THEMES["Dark Gray"])
        THEME_COLOR_BG = theme["BG"]
        THEME_COLOR_FRAME = theme["FRAME"]
        THEME_COLOR_WIDGET_BG = theme["WIDGET_BG"]
        THEME_COLOR_FG = theme["FG"]
        THEME_COLOR_BTN = theme["BTN"]
        THEME_COLOR_BTN_HOVER = theme["BTN_HOVER"]
        THEME_COLOR_ACCENT = theme["ACCENT"]
        COLOR_TOOLBAR_HEADER_FG = theme["TOOLBAR_HEADER_FG"]

        self._restyle_widgets()

    def _restyle_widgets(self):
        self._setup_styles()
        self.root.config(bg=THEME_COLOR_BG)

        if hasattr(self, 'menu_bar'):
            self.menu_bar.config(bg=THEME_COLOR_FRAME, fg=THEME_COLOR_FG)
        if 'menu_file' in self.ui_elements:
            for menu in ['menu_file', 'menu_user', 'menu_lang', 'menu_setting', 'menu_theme']:
                if menu in self.ui_elements:
                    self.ui_elements[menu].config(bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG)

        if hasattr(self, 'main_container'):
            for child in self.main_container.winfo_children():
                if isinstance(child, Frame):
                    child.config(bg=THEME_COLOR_FRAME)

        if hasattr(self, 'canvas'):
            self.canvas.config(bg=THEME_COLOR_BG)
        if hasattr(self, 'file_list_widget'):
            self.file_list_widget.config(bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG, selectbackground=THEME_COLOR_BTN)
        if hasattr(self, 'detection_list_canvas'):
            self.detection_list_canvas.config(bg=THEME_COLOR_WIDGET_BG)

        if self.ui_elements:
            self._update_ui_text()

    def _set_status_light(self, color):
        if hasattr(self, 'model_status_light') and self.model_status_light:
            self.model_status_light.itemconfig(self.model_status_indicator, fill=color)

    def _poll_vb_enter(self):
        try:
            log_dir = os.path.join(self.order_file_location, "InspectEnterLogs")
            if not os.path.isdir(log_dir): return

            all_files = glob.glob(os.path.join(log_dir, "InspectEnter*.*"))
            if not all_files: return

            latest_file = max(all_files, key=os.path.getmtime)
            mtime = os.path.getmtime(latest_file)

            if self._last_inspect_mtime is not None and mtime <= self._last_inspect_mtime: return

            self._last_inspect_mtime = mtime
            product_path = self._get_path_from_inspect_log()
            if not product_path: return

            folder_name = os.path.basename(product_path)
            if not re.search(r'\d{8,10}', folder_name): return

            product_folder_path = os.path.join(self.order_file_location, folder_name)
            if not os.path.isdir(product_folder_path): return

            model_files = glob.glob(os.path.join(product_folder_path, "*.pt"))
            if not model_files: return

            self._load_model_by_path(model_files[0])
        except Exception as e:
            print(f"[VB ENTER POLL] error: {e}")

    def _resize_for_live_view(self):
        try:
            self.root.update_idletasks()
            total_w = self.main_pane.winfo_width()
            if total_w > 1:
                new_pos = int(total_w * LIVE_LEFT_RATIO)
                self.main_pane.sashpos(0, new_pos)
        except Exception as e:
            print(f"Resize for live view failed: {e}")

    def _monitor_model_folder(self):
        try:
            if os.path.isdir(MODEL_MONITOR_PATH):
                pt_files = glob.glob(os.path.join(MODEL_MONITOR_PATH, "*.pt"))
                if pt_files:
                    latest_model_path = max(pt_files, key=os.path.getmtime)
                    if latest_model_path != self.last_checked_model_path:
                        print(f"🚀 New model detected: {os.path.basename(latest_model_path)}")
                        self.last_checked_model_path = latest_model_path
                        self._load_model_by_path(latest_model_path)
        except Exception as e:
            print(f"❌ Error during model monitoring: {e}")
        finally:
            self.root.after(MONITOR_INTERVAL_MS, self._monitor_model_folder)

    def _(self, text_key):
        return TRANSLATIONS.get(self.current_lang, TRANSLATIONS["en"]).get(text_key, text_key)

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure(".", background=THEME_COLOR_FRAME, foreground=THEME_COLOR_FG, font=FONT_BODY, borderwidth=0)
        style.configure("TFrame", background=THEME_COLOR_FRAME)
        style.configure("TLabel", background=THEME_COLOR_FRAME, foreground=THEME_COLOR_FG)
        style.configure("Header.TLabel", font=FONT_HEADER)
        style.configure("ToolbarHeader.TLabel", font=FONT_TOOLBAR_HEADER, foreground=COLOR_TOOLBAR_HEADER_FG, background=THEME_COLOR_FRAME)
        style.configure("TButton", font=FONT_BOLD, padding=5, relief='flat', background=THEME_COLOR_WIDGET_BG)
        style.map("TButton", background=[('active', THEME_COLOR_BTN_HOVER)])
        style.configure("Toggle.TButton", background=THEME_COLOR_WIDGET_BG, padding=5, font=FONT_BOLD)
        style.map("Toggle.TButton", background=[('selected', THEME_COLOR_BTN), ('active', THEME_COLOR_BTN_HOVER)])
        style.configure("TPanedwindow", background=THEME_COLOR_BG)
        
        style.configure("TLabelFrame", background=THEME_COLOR_FRAME, borderwidth=1, relief="groove")
        style.configure("TLabelFrame.Label", background=THEME_COLOR_FRAME, foreground=THEME_COLOR_ACCENT, font=FONT_BOLD)
        
        style.configure("TCheckbutton", background=THEME_COLOR_FRAME, indicatorcolor=THEME_COLOR_WIDGET_BG)
        style.map("TCheckbutton", indicatorcolor=[('selected', THEME_COLOR_BTN)])
        style.configure("Horizontal.TScale", background=THEME_COLOR_FRAME, troughcolor=THEME_COLOR_WIDGET_BG)
        
        style.configure("Status.TFrame", background=THEME_COLOR_FRAME, relief='flat', borderwidth=0)
        style.configure("Status.TLabel", background=THEME_COLOR_FRAME, foreground=THEME_COLOR_FG, font=FONT_STATUS_BAR)
        style.configure("StatusHeader.TLabel", background=THEME_COLOR_FRAME, foreground=THEME_COLOR_ACCENT, font=FONT_BOLD)
        
        style.configure("Dropdown.TButton", font=FONT_BOLD, padding=5, relief='flat', background=THEME_COLOR_ACCENT, foreground='white')
        style.map("Dropdown.TButton", background=[('active', THEME_COLOR_BTN_HOVER)])

    def _create_menu(self):
        self.menu_bar = Menu(self.root, bg=THEME_COLOR_FRAME, fg=THEME_COLOR_FG, tearoff=0)
        self.root.config(menu=self.menu_bar)

        self.ui_elements['menu_file'] = Menu(self.menu_bar, tearoff=0, bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG)
        self.menu_bar.add_cascade(label=self._("File"), menu=self.ui_elements['menu_file'])

        self.ui_elements['menu_user'] = Menu(self.menu_bar, tearoff=0, bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG)
        self.menu_bar.add_cascade(label=self._("User"), menu=self.ui_elements['menu_user'])

        self.ui_elements['menu_theme'] = Menu(self.menu_bar, tearoff=0, bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG)
        self.menu_bar.add_cascade(label=self._("Theme"), menu=self.ui_elements['menu_theme'])

        self.ui_elements['menu_lang'] = Menu(self.menu_bar, tearoff=0, bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG)
        self.menu_bar.add_cascade(label=self._("Language"), menu=self.ui_elements['menu_lang'])

        self.ui_elements['menu_setting'] = Menu(self.menu_bar, tearoff=0, bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG)
        self.menu_bar.add_cascade(label=self._("Setting"), menu=self.ui_elements['menu_setting'], state='disabled')

    def _update_ui_text(self):
        self.root.title(WINDOW_TITLE)
        if not hasattr(self, 'menu_bar'): return

        self.menu_bar.entryconfig(0, label=self._("File"))
        self.menu_bar.entryconfig(1, label=self._("User"))
        self.menu_bar.entryconfig(2, label=self._("Theme"))
        self.menu_bar.entryconfig(3, label=self._("Language"))
        self.menu_bar.entryconfig(4, label=self._("Setting"))

        self.ui_elements['menu_file'].delete(0, END)
        self.ui_elements['menu_file'].add_command(label=self._("Open Dir"), command=self._load_sources)
        self.ui_elements['menu_file'].add_separator()
        self.ui_elements['menu_file'].add_command(label=self._("Exit"), command=self._on_closing)

        self.ui_elements['menu_user'].delete(0, END)
        self.ui_elements['menu_user'].add_command(label=self._("Login Engineer"), command=lambda: self._login("Engineer"))
        self.ui_elements['menu_user'].add_command(label=self._("Login Operator"), command=lambda: self._login("Operator"))
        self.ui_elements['menu_user'].add_command(label=self._("Logout"), command=self._logout)
        self.ui_elements['menu_user'].add_separator()
        self.ui_elements['menu_user'].add_command(label=self._("Change Password"), command=self._change_password)
        self.ui_elements['menu_user'].add_command(label=self._("Reset Defaults"), command=self._reset_passwords)

        self.ui_elements['menu_theme'].delete(0, END)
        for theme_name in THEMES.keys():
            self.ui_elements['menu_theme'].add_command(label=theme_name, command=lambda t=theme_name: self._apply_theme(t))

        self.ui_elements['menu_lang'].delete(0, END)
        self.ui_elements['menu_lang'].add_command(label="English", command=lambda: self._set_language("en"))
        self.ui_elements['menu_lang'].add_command(label="ไทย", command=lambda: self._set_language("th"))
        self.ui_elements['menu_lang'].add_command(label="中文", command=lambda: self._set_language("zh"))

        self.ui_elements['menu_setting'].delete(0, END)
        self.ui_elements['menu_setting'].add_command(label=self._("Load Model"), command=self._load_model)
        self.ui_elements['menu_setting'].add_command(label=self._("Browse Order File Location"), command=self._browse_order_file_location)

        self._populate_inference_toolbar()
        
        if hasattr(self, 'ui_elements'):
            if 'frame_file_list' in self.ui_elements:
                self.ui_elements['frame_file_list'].config(text=self._("File List"))
            if 'frame_detections' in self.ui_elements:
                self.ui_elements['frame_detections'].config(text=self._("Detections & Filters"))
            if 'status_header_label' in self.ui_elements:
                self.ui_elements['status_header_label'].config(text=self._("Application Status"))
            if 'lbl_box_thickness' in self.ui_elements:
                self.ui_elements['lbl_box_thickness'].config(text=self._("Box Thickness"))

            status_headers_present = all(f'lbl_{key}_header' in self.ui_elements for key in ['status', 'model', 'user', 'fps', 'mouse_coords'])

            if status_headers_present:
                self.ui_elements['lbl_status_header'].config(text=self._("Status:"))
                self.ui_elements['lbl_model_header'].config(text=self._("Model:"))
                self.ui_elements['lbl_user_header'].config(text=self._("User:"))
                self.ui_elements['lbl_mouse_coords_header'].config(text=self._("Mouse Coords:"))
                self.ui_elements['lbl_fps_header'].config(text=self._("FPS:"))

    def _create_main_layout(self):
        self.main_container = ttk.Frame(self.root, style="TFrame")
        self.main_container.grid(row=0, column=0, sticky="nsew")
        
        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        content_frame = ttk.Frame(self.main_container, style="TFrame")
        content_frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        content_frame.grid_rowconfigure(0, weight=1)
        content_frame.grid_columnconfigure(1, weight=1)

        toolbar = Frame(content_frame, bg=THEME_COLOR_FRAME, width=150)
        toolbar.grid(row=0, column=0, sticky="ns", padx=(0, 5))
        toolbar.grid_propagate(False)
        self.ui_elements['toolbar_infer'] = toolbar

        self._create_shared_widgets(content_frame)
        self.main_pane.grid(row=0, column=1, sticky="nsew")
        
        self._populate_inference_toolbar()

    def _create_shared_widgets(self, parent):
        self.main_pane = ttk.PanedWindow(parent, orient=HORIZONTAL)

        display_panel = ttk.Frame(self.main_pane, style="TFrame")
        display_panel.grid_rowconfigure(0, weight=1)
        display_panel.grid_columnconfigure(0, weight=1)
        self.canvas = Canvas(display_panel, bg=THEME_COLOR_BG, highlightthickness=0)
        self.v_scrollbar = ttk.Scrollbar(display_panel, orient=VERTICAL, command=self.canvas.yview)
        self.h_scrollbar = ttk.Scrollbar(display_panel, orient=HORIZONTAL, command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=self.v_scrollbar.set, xscrollcommand=self.h_scrollbar.set)
        
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.v_scrollbar.grid(row=0, column=1, sticky="ns")
        self.h_scrollbar.grid(row=1, column=0, sticky="ew")
        self.canvas_image_id = self.canvas.create_image(0, 0, anchor='nw')
        self.canvas.bind("<ButtonPress-1>", self.canvas.scan_mark)
        self.canvas.bind("<B1-Motion>", self.canvas.scan_dragto)
        self.canvas.bind("<Motion>", self._on_canvas_mouse_move)
        self.canvas.bind("<Control-MouseWheel>", self._on_zoom)
        self.canvas.bind("<Control-Button-4>", self._on_zoom)
        self.canvas.bind("<Control-Button-5>", self._on_zoom)
        self.main_pane.add(display_panel, weight=4)

        right_panel_container = ttk.Frame(self.main_pane, style="TFrame")
        self.main_pane.add(right_panel_container, weight=1)

        right_panel_container.grid_columnconfigure(0, weight=1)
        right_panel_container.grid_rowconfigure(0, weight=0)
        right_panel_container.grid_rowconfigure(1, weight=1)
        right_panel_container.grid_rowconfigure(2, weight=1)

        self._create_status_bar_content(right_panel_container)
        self.ui_elements['status_container'].grid(row=0, column=0, sticky='new', padx=5, pady=(0, 5))
        
        self.ui_elements['frame_file_list'] = ttk.LabelFrame(right_panel_container, text=self._("File List"))
        self.ui_elements['frame_file_list'].grid(row=1, column=0, sticky='nsew', padx=5, pady=(0, 5))
        
        self.file_list_widget = Listbox(self.ui_elements['frame_file_list'], bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG, selectbackground=THEME_COLOR_BTN, highlightthickness=0, borderwidth=0, exportselection=False)
        self.file_list_widget.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        file_scrollbar = ttk.Scrollbar(self.ui_elements['frame_file_list'], orient=VERTICAL, command=self.file_list_widget.yview)
        file_scrollbar.pack(side='right', fill='y', pady=5, padx=(0,5))
        self.file_list_widget.config(yscrollcommand=file_scrollbar.set)
        self.file_list_widget.bind('<<ListboxSelect>>', self._on_file_select)

        # --- PERFORMANCE FIX: Create the detection panel structure once ---
        self._create_detection_panel_widgets(right_panel_container)

    def _create_detection_panel_widgets(self, parent):
        """Creates the static structure for the Detections & Filters panel."""
        self.ui_elements['frame_detections'] = ttk.LabelFrame(parent, text=self._("Detections & Filters"))
        self.ui_elements['frame_detections'].grid(row=2, column=0, sticky='nsew', padx=5, pady=(0, 5))

        # This outer frame will hold both settings and the scrollable list
        outer_frame = ttk.Frame(self.ui_elements['frame_detections'], style="TFrame")
        outer_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # --- Settings Panel (Thickness, Filters) ---
        settings_panel = ttk.Frame(outer_frame, style="TFrame")
        settings_panel.pack(fill='x', anchor='n')

        # Box Thickness
        thickness_frame = ttk.Frame(settings_panel)
        thickness_frame.pack(fill='x', pady=(5, 0))
        self.ui_elements['lbl_box_thickness'] = ttk.Label(thickness_frame, text=self._("Box Thickness"))
        self.ui_elements['lbl_box_thickness'].pack(side='left')
        self.thickness_label = ttk.Label(thickness_frame, text=f"{self.box_thickness}px")
        self.thickness_label.pack(side='right')
        self.thickness_scale = ttk.Scale(settings_panel, from_=1, to=10, orient=HORIZONTAL, command=self._on_thickness_change)
        self.thickness_scale.set(self.box_thickness)
        self.thickness_scale.pack(fill='x', pady=(0, 10))

        # Class Filters placeholder frame
        self.ui_elements['lbl_class_filters'] = ttk.Label(settings_panel, text=self._("Class Filters"))
        self.ui_elements['lbl_class_filters'].pack(fill='x', pady=(5, 0))
        self.class_filter_frame = ttk.Frame(settings_panel, style="TFrame")
        self.class_filter_frame.pack(fill='x', expand=True, pady=5)
        self._populate_class_filters() # Initial population with placeholder

        ttk.Separator(outer_frame).pack(fill='x', pady=5)
        
        # --- Detections List (Scrollable) ---
        ttk.Label(outer_frame, text=self._("Filtered Detections"), style="StatusHeader.TLabel").pack(fill='x')
        
        # This frame will be cleared and repopulated on each update
        self.detection_list_container = ttk.Frame(outer_frame, style="TFrame")
        self.detection_list_container.pack(fill='both', expand=True, pady=(5,0))

    def _create_status_bar_content(self, parent):
        status_container = ttk.Frame(parent, relief='groove', borderwidth=1, style="TFrame")
        self.ui_elements['status_container'] = status_container
        
        self.ui_elements['status_header_label'] = ttk.Label(status_container, text=self._("Application Status"), style="TLabelFrame.Label", anchor='w')
        self.ui_elements['status_header_label'].pack(fill='x', padx=5, pady=(2, 2))
        
        status_bar = ttk.Frame(status_container, style="Status.TFrame", padding=(5, 5))
        status_bar.pack(fill='x', expand=True, padx=2, pady=(0, 2))

        status_bar.grid_columnconfigure(1, weight=1)
        status_bar.grid_columnconfigure(2, weight=0)

        def create_status_row(header_key, label_attr, row_index):
            header = ttk.Label(status_bar, text=self._(header_key), style="StatusHeader.TLabel")
            self.ui_elements[f'lbl_{header_key.lower().replace(":", "").replace(" ", "_")}_header'] = header
            header.grid(row=row_index, column=0, sticky='w', padx=(0, 5))
            
            label = ttk.Label(status_bar, text="-", style="Status.TLabel", anchor='w')
            label.grid(row=row_index, column=1, sticky='ew')
            setattr(self, label_attr, label)

        create_status_row("Status:", 'status_label', 0)
        create_status_row("Model:", 'model_status_label', 1)
        create_status_row("User:", 'user_status_label', 2)
        create_status_row("FPS:", 'fps_label', 3)
        create_status_row("Mouse Coords:", 'coords_label', 4)

        self.model_status_light = Canvas(status_bar, width=15, height=15, bg=THEME_COLOR_FRAME, highlightthickness=0)
        self.model_status_indicator = self.model_status_light.create_oval(2, 2, 14, 14, fill='red', outline=THEME_COLOR_FG)
        self.model_status_light.grid(row=1, column=2, sticky='e', padx=5)

        self.status_label.config(text=self._("Idle"))
        self.model_status_label.config(text=self._("None"))
        self.user_status_label.config(text=self._("None"))
        self.coords_label.config(text="X: -, Y: -")

    def _populate_inference_toolbar(self):
        toolbar = self.ui_elements['toolbar_infer']
        for widget in toolbar.winfo_children(): widget.destroy()
        pady, padx = 5, 5

        ttk.Label(toolbar, text=self._("FILE"), style="ToolbarHeader.TLabel").pack(fill='x', pady=(pady,0), padx=padx)
        ttk.Button(toolbar, text=self._("Open Dir"), command=self._load_sources).pack(fill='x', pady=pady, padx=padx)
        
        ttk.Label(toolbar, text=self._("VIEW"), style="ToolbarHeader.TLabel").pack(fill='x', pady=(pady*2,0), padx=padx)
        ttk.Button(toolbar, text=self._("Prev"), command=self._navigate_back).pack(fill='x', pady=pady, padx=padx)
        ttk.Button(toolbar, text=self._("Next"), command=self._navigate_next).pack(fill='x', pady=pady, padx=padx)

        ttk.Label(toolbar, text=self._("SETTINGS"), style="ToolbarHeader.TLabel").pack(fill='x', pady=(pady*2,0), padx=padx)
        self._create_settings_dropdown(toolbar, padx, pady)
        
        self.toggle_ai_btn_infer = ttk.Checkbutton(toolbar, text=self._("Toggle AI"), style="Toggle.TButton", variable=self.is_ai_enabled_var, command=self._on_ai_toggle)
        self.toggle_ai_btn_infer.pack(fill='x', pady=pady, padx=padx)

        ttk.Label(toolbar, text=self._("CAMERA"), style="ToolbarHeader.TLabel").pack(fill='x', pady=(pady*2,0), padx=padx)
        self.camera_toggle_btn_infer = ttk.Checkbutton(toolbar, text=self._("Toggle Cam"), style="Toggle.TButton", command=self._toggle_camera)
        self.camera_toggle_btn_infer.pack(fill='x', pady=pady, padx=padx)
        ttk.Button(toolbar, text=self._("Select Cam"), command=self._select_camera).pack(fill='x', pady=pady, padx=padx)
        ttk.Button(toolbar, text=self._("Capture"), command=self._capture_image).pack(fill='x', pady=pady, padx=padx)
        ttk.Button(toolbar, text=self._("Back"), command=self._back_to_vb).pack(fill='x', pady=pady, padx=padx)

    def _create_settings_dropdown(self, parent, padx, pady):
        dropdown_menu = Menu(parent, tearoff=0, bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG)
        
        dropdown_menu.add_command(label=self._("Class Settings (Edit Colors)"), command=self._open_class_settings)
        dropdown_menu.add_command(label=self._("Load Model"), command=self._load_model)
        dropdown_menu.add_command(label=self._("Browse Order File Location"), command=self._browse_order_file_location)
        dropdown_menu.add_separator()
        
        resolution_menu = Menu(dropdown_menu, tearoff=0, bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG)
        for res_text in self.resolution_map.keys():
            resolution_menu.add_radiobutton(label=res_text, variable=self.resolution_var, command=self._on_resolution_change_menu)
        dropdown_menu.add_cascade(label=self._("Resolution"), menu=resolution_menu)

        self.ui_elements['settings_dropdown_menu'] = dropdown_menu

        def open_dropdown(event):
            is_engineer = self.current_user == "Engineer"
            dropdown_menu.entryconfig(self._("Browse Order File Location"), state='normal' if is_engineer else 'disabled')
            dropdown_menu.tk_popup(event.x_root, event.y_root)

        dropdown_btn = ttk.Button(parent, text=self._("Settings"), style="TButton")
        dropdown_btn.pack(fill='x', pady=pady, padx=padx)
        dropdown_btn.bind("<Button-1>", open_dropdown)

    def _open_resolution_settings(self):
        options = list(self.resolution_map.keys())
        current = self.resolution_var.get()
        new_res = simpledialog.askstring(self._("Select Resolution"), self._("Enter desired resolution (e.g., 720p (HD)):\nOptions: ") + ", ".join(options), parent=self.root, initialvalue=current)
        if new_res in self.resolution_map:
            self.resolution_var.set(new_res)
            self._on_resolution_change_menu()
        elif new_res is not None:
            messagebox.showerror(self._("Error"), self._("Invalid resolution selected."))
            
    def _open_frameskip_settings(self):
        options = list(self.frame_skip_options.keys())
        current = [k for k,v in self.frame_skip_options.items() if v == self.frame_skip_rate][0]
        new_skip = simpledialog.askstring(self._("Select Frame Skipping"), self._("Enter desired frame skip rate:\nOptions: ") + ", ".join(options), parent=self.root, initialvalue=current)
        if new_skip in self.frame_skip_options:
            self.frame_skip_rate = self.frame_skip_options[new_skip]
            print(f"Frame skip rate set to: {self.frame_skip_rate}")
        elif new_skip is not None:
            messagebox.showerror(self._("Error"), self._("Invalid frame skip option."))

    def _update_ui_for_role(self):
        is_engineer = self.current_user == "Engineer"
        self.ui_elements['menu_user'].entryconfig(self._("Change Password"), state='normal' if is_engineer else 'disabled')
        self.ui_elements['menu_user'].entryconfig(self._("Reset Defaults"), state='normal' if is_engineer else 'disabled')
        
        setting_menu = self.ui_elements.get('menu_setting')
        if setting_menu:
            self.menu_bar.entryconfig(self._("Setting"), state='normal')
            setting_menu.entryconfig(self._("Load Model"), state='normal')
            setting_menu.entryconfig(self._("Browse Order File Location"), state='normal' if is_engineer else 'disabled')
        
    def _login(self, role):
        dialog = LoginDialog(self.root, role, self._, self)
        if dialog.result:
            self.current_user = dialog.result
            messagebox.showinfo(self._("Login Successful"), f"{self._('Welcome')} {self.current_user}")
            self.user_status_label.config(text=self._(f"{self.current_user}"))
            self._update_ui_for_role()
            if not self.model:
                self._initial_auto_load_model()

    def _logout(self):
        self.current_user = None
        messagebox.showinfo(self._("Logged Out"), self._("You have been logged out."))
        self.user_status_label.config(text=self._("None"))
        self._update_ui_for_role()

    def _change_password(self):
        if self.current_user != "Engineer":
            messagebox.showerror("Permission Denied", "Only Engineers can change passwords.", parent=self.root)
            return
        
        new_pass = simpledialog.askstring("Change Password", "Enter new password:", show='*', parent=self.root)
        if new_pass:
            confirm_pass = simpledialog.askstring("Confirm Password", "Confirm new password:", show='*', parent=self.root)
            if new_pass == confirm_pass:
                self.passwords["Engineer"] = new_pass
                messagebox.showinfo("Success", "Password changed successfully.", parent=self.root)
            else:
                messagebox.showerror("Error", "Passwords do not match.", parent=self.root)

    def _reset_passwords(self):
        if self.current_user != "Engineer":
            messagebox.showerror("Permission Denied", "Only Engineers can perform this action.", parent=self.root)
            return
        auth_pass = simpledialog.askstring("Authentication", "Enter Force Login Password to confirm reset:", show='*', parent=self.root)
        if auth_pass == self.force_login_password:
            self.passwords = {"Engineer": "1qazwsx123", "Operator": "OP"}
            messagebox.showinfo("Success", "All user passwords have been reset to default.", parent=self.root)
        else:
            messagebox.showerror("Authentication Failed", "Incorrect password.", parent=self.root)
        
    def _load_sources(self):
        folder = filedialog.askdirectory(title="Select Image/Video Folder")
        if not folder: return
        self._stop_live_processing()

        types = ('*.jpg', '*.jpeg', '*.png', '*.bmp', '*.webp', '*.mp4', '*.avi', '*.mov')
        self.source_paths = sorted([f for t in types for f in glob.glob(os.path.join(folder, t))])

        if not self.source_paths:
            messagebox.showwarning("No Sources", "No supported image or video files found.")
            return

        self.file_list_widget.delete(0, END)
        for path in self.source_paths:
            self.file_list_widget.insert(END, os.path.basename(path))

        if self.source_paths:
            self.file_list_widget.selection_set(0)
            self._on_file_select(None)
            
    def _browse_order_file_location(self):
        path = filedialog.askdirectory(
            title="Select Folder for Order Files",
            initialdir=self.order_file_location
        )
        if path:
            self.order_file_location = path
            messagebox.showinfo("Path Updated", f"Order file location set to:\n{path}")

    def _on_ai_toggle(self):
        status_text = "AI Enabled" if self.is_ai_enabled_var.get() else "AI Disabled"
        self.status_label.config(text=status_text)
        if self.current_index >= 0 and not self.is_camera_mode and not self.is_video_mode:
            self._update_image_view()

    def _on_resolution_change_menu(self):
        print(f"Inference resolution changed to: {self.resolution_var.get()}")
        if self.current_index >= 0 and not self.is_camera_mode and not self.is_video_mode:
            self._update_image_view()
    
    def _periodic_gui_update(self):
        try:
            result = self.inference_output_queue.get_nowait()
            frame, detections, capture_fps = result
            self.current_raw_frame = frame
            self.all_detection_results = detections
            self.capture_fps = capture_fps
            self._update_display()
            self._fit_canvas_to_image()
            self._resize_for_live_view()
            now = time.time()
            if (now - self.last_display_time) > 0:
                self.display_fps = 1 / (now - self.last_display_time)
            self.last_display_time = now
            self.fps_label.config(text=f"Capture: {self.capture_fps:.1f} | Display: {self.display_fps:.1f}")
        except queue.Empty:
            pass
        finally:
            self.root.after(15, self._periodic_gui_update)
            self.root.after(MONITOR_INTERVAL_MS, self._poll_vb_enter)

    def _draw_boxes_on_frame(self, frame, detections):
        if not detections:
            return frame
        for det in detections:
            x1, y1, x2, y2 = [int(c) for c in det['bbox']]
            try:
                class_name = det.get('name')
                color_hex = '#0000FF'
                for cd in self.class_definitions:
                    if cd['name'] == class_name:
                        color_hex = cd['color']
                        break
                
                color_bgr = tuple(int(color_hex.lstrip('#')[i:i+2], 16) for i in (4, 2, 0))
            except Exception:
                color_bgr = (0, 0, 255)
    
            cv2.rectangle(frame, (x1, y1), (x2, y2), color_bgr, self.box_thickness)
            label = f"{det['name']} {det.get('conf', 1.0):.2f}"
            (text_width, text_height), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(frame, (x1, y1 - text_height - baseline), (x1 + text_width, y1), color_bgr, -1)
            cv2.putText(frame, label, (x1, y1 - baseline), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        return frame
        
    def _inference_worker(self, source):
        cap = open_capture_best(source, w=1280, h=720, fps=30)[0] if isinstance(source, int) else cv2.VideoCapture(source)
        if not cap.isOpened():
            error_msg = f"Cannot open source: {source}."
            self.root.after(0, lambda: messagebox.showerror("Camera/Video Error", error_msg))
            self.root.after(10, self._stop_live_processing)
            return

        frame_count = 0
        last_time = time.time()
        while not self.stop_threads.is_set():
            ret, frame = cap.read()
            if not ret: break
            
            frame_count += 1
            if frame_count % self.frame_skip_rate == 0:
                try:
                    # Drop the oldest frame if the queue is full, to process the newest one
                    if not self.inference_input_queue.empty():
                        self.inference_input_queue.get_nowait()
                    self.inference_input_queue.put_nowait(frame)
                except queue.Full:
                    pass

            now = time.time()
            if now - last_time >= 1.0:
                self.capture_fps = frame_count / (now - last_time)
                frame_count = 0
                last_time = now
        
        cap.release()
        print("Capture thread finished.")

    def _start_inference_thread(self):
        if self.inference_thread is None:
            self.stop_threads.clear()
            self.inference_thread = threading.Thread(target=self._inference_worker_loop, daemon=True)
            self.inference_thread.start()
            print("Inference thread started.")

    def _stop_inference_thread(self):
        if self.inference_thread is not None:
            self.stop_threads.set()
            with self.inference_input_queue.mutex: self.inference_input_queue.queue.clear()
            with self.inference_output_queue.mutex: self.inference_output_queue.queue.clear()
            self.inference_thread.join(timeout=1)
            self.inference_thread = None
            print("Inference thread stopped.")
            
    def _inference_worker_loop(self):
        while not self.stop_threads.is_set():
            try:
                original_frame = self.inference_input_queue.get(timeout=1)
                detections = self._run_inference_on_frame(original_frame)
                result_package = (original_frame, detections, self.capture_fps)
                
                if not self.inference_output_queue.empty():
                    self.inference_output_queue.get_nowait()
                self.inference_output_queue.put(result_package)
            except queue.Empty:
                continue
        print("Inference worker loop finished.")

    def _start_live_processing(self, is_camera=False, is_video=False):
        self._stop_live_processing()
        self.is_camera_mode = is_camera
        self.is_video_mode = is_video
        self._resize_for_live_view()
        
        if is_camera:
            source = self.camera_index
            self.status_label.config(text=f"Starting Camera {source}...")
        elif is_video:
            if self.current_index < 0: return
            source = self.source_paths[self.current_index]
            self.status_label.config(text=f"Playing {os.path.basename(source)}...")
        else:
            return

        self.stop_threads.clear()
        self.capture_thread = threading.Thread(target=self._inference_worker, args=(source,), daemon=True)
        self.capture_thread.start()
        self._start_inference_thread()
        if is_camera:
            self.camera_toggle_btn_infer.state(['selected'])

    def _stop_live_processing(self):
        if not (self.is_camera_mode or self.is_video_mode):
            return
        was_camera_mode = self.is_camera_mode
        self.status_label.config(text="Stopping...")
        self.root.update_idletasks()
        self.stop_threads.set()
        self._stop_inference_thread()
        if self.capture_thread and self.capture_thread.is_alive():
            self.capture_thread.join(timeout=1.0)
        self.capture_thread = None
        self.is_camera_mode = False
        self.is_video_mode = False
        self.camera_toggle_btn_infer.state(['!selected'])
        self.fps_label.config(text="-")
        if was_camera_mode:
            self._clear_canvas_to_black()
        elif self.current_index >= 0:
            self._update_image_view()
        self.status_label.config(text="Idle")

    def _on_closing(self):
        self._stop_live_processing()
        self.root.destroy()

    def _set_language(self, lang_code):
        self.current_lang = lang_code
        self._update_ui_text()
        self._update_ui_for_role()

    def _capture_image(self):
        if self.current_raw_frame is None:
            messagebox.showwarning(self._("Capture Error"), self._("Camera or video mode must be active to capture an image."), parent=self.root)
            return
        if not self.model:
            messagebox.showwarning("Model Not Loaded", "Please load a YOLOv8 model first.", parent=self.root)
            return
        
        try:
            self._ask_save_label_gui(self.current_raw_frame.copy())
        except Exception as e:
            messagebox.showerror("Capture Error", f"Failed to capture: {e}", parent=self.root)

    def _ask_save_label_gui(self, image_to_save):
        win = Toplevel(self.root)
        win.title("บันทึกภาพ")
        win.geometry("500x600")
        win.configure(bg=THEME_COLOR_FRAME)
        win.grab_set()

        class_names = [cd['name'] for cd in self.class_definitions]
        if not class_names:
            messagebox.showwarning("No Classes", "Model has no defined classes. Cannot save.", parent=win)
            win.destroy()
            return
            
        Label(win, text="เลือกประเภท Class:", bg=THEME_COLOR_FRAME, fg=THEME_COLOR_FG, font=FONT_BOLD).pack(pady=(20, 5))
        content_frame = Frame(win, bg=THEME_COLOR_FRAME)
        content_frame.pack(pady=5, padx=20, fill='x', expand=True)

        def _build_info_form(label_class):
            for widget in content_frame.winfo_children():
                widget.destroy()
            win.title(f"บันทึกภาพ - {label_class}")

            Label(content_frame, text="รหัสพนักงาน (6 ตัวอักษร):", bg=THEME_COLOR_FRAME, fg=THEME_COLOR_FG, font=FONT_BOLD).pack(pady=(15, 5), anchor='w')
            emp_var = StringVar()
            emp_entry = Entry(content_frame, textvariable=emp_var, bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG, insertbackground=THEME_COLOR_FG)
            emp_entry.pack(pady=5, fill='x')
            emp_entry.focus_set()

            Label(content_frame, text="รหัสเครื่องจักร (ไม่เกิน 8 ตัวอักษร):", bg=THEME_COLOR_FRAME, fg=THEME_COLOR_FG, font=FONT_BOLD).pack(pady=(15, 5), anchor='w')
            mach_var = StringVar()
            Entry(content_frame, textvariable=mach_var, bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG, insertbackground=THEME_COLOR_FG).pack(pady=5, fill='x')
            
            Label(content_frame, text="PP Tool Category:", bg=THEME_COLOR_FRAME, fg=THEME_COLOR_FG, font=FONT_BOLD).pack(pady=(15, 5), anchor='w')
            pp_tool_categories = list(CATEGORY_TO_TOOL.keys())
            category_var = StringVar(value=pp_tool_categories[0])
            category_combo = ttk.Combobox(content_frame, textvariable=category_var, state="readonly", values=pp_tool_categories)
            category_combo.pack(pady=5, fill='x', ipadx=4, ipady=2)
            
            Label(content_frame, text="Tool Part Number:", bg=THEME_COLOR_FRAME, fg=THEME_COLOR_FG, font=FONT_BOLD).pack(pady=(15, 5), anchor='w')
            tool_part_var = StringVar(value=CATEGORY_TO_TOOL.get(category_var.get(), DEFAULT_TOOL_PART))
            Label(content_frame, textvariable=tool_part_var, bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG, relief="groove", bd=1, padx=8, pady=6, anchor="w").pack(pady=5, fill='x')
            
            def on_category_change(event=None):
                tool_part_var.set(CATEGORY_TO_TOOL.get(category_var.get(), DEFAULT_TOOL_PART))
            category_combo.bind("<<ComboboxSelected>>", on_category_change)

            def submit_info(event=None):
                emp = emp_var.get().strip()
                mach = mach_var.get().strip()
                if not emp or len(emp) != 6:
                    messagebox.showerror("ข้อผิดพลาด", "รหัสพนักงานต้องมีความยาว 6 ตัวอักษรพอดี", parent=win)
                    return
                if not mach or not (1 <= len(mach) <= 8):
                    messagebox.showerror("ข้อผิดพลาด", "รหัสเครื่องจักรต้องมีความยาวไม่เกิน 8 ตัวอักษร", parent=win)
                    return

                now = datetime.datetime.now()
                timestamp = now.strftime("%Y%m%d_%H%M%S")
                shift = "Day" if 8 <= now.hour < 20 else "Night"
                
                try:
                    model_status_text = self.model_status_label.cget("text")
                    model_sub_path = model_status_text.replace('-', '\\')
                    
                    image_save_dir = os.path.join(self.base_save_dir, model_sub_path, "dataset", label_class)
                    safe_makedirs(image_save_dir)

                    file_name = f"{label_class.upper()}_{_clean_component(mach)}_{timestamp}.jpg"
                    final_save_path = sanitize_windows_path(os.path.join(image_save_dir, file_name))
                    cv2.imwrite(final_save_path, image_to_save)
                    
                    save_to_temp_excel(timestamp, _clean_component(emp), _clean_component(mach), tool_part_var.get().strip(),
                                         final_save_path, "DA", shift, category_var.get().strip(),
                                         os.path.join(self.base_save_dir, model_sub_path))

                    messagebox.showinfo("บันทึกสำเร็จ", f"บันทึกรูปภาพเรียบร้อยที่:\n{final_save_path}", parent=win)
                    win.destroy()
                except Exception as e:
                    messagebox.showerror("ข้อผิดพลาดในการบันทึก", f"ไม่สามารถบันทึกภาพหรือข้อมูล LOG ได้:\n{e}", parent=win)

            Button(content_frame, text="บันทึก", command=submit_info, bg=THEME_COLOR_BTN, fg='white', font=FONT_BOLD, width=20, height=2).pack(pady=20, ipady=8)
            win.bind("<Return>", submit_info)

        for cname in class_names:
            Button(content_frame, text=cname, command=lambda cn=cname: _build_info_form(cn), bg=THEME_COLOR_BTN, fg='white', font=FONT_BOLD, width=20, height=3).pack(pady=5)

    def _initial_auto_load_model(self):
        self._trigger_auto_load_with_retry()

    def _trigger_auto_load_with_retry(self):
        retry_count = 0
        while retry_count < 3:
            product_path = self._get_path_from_inspect_log()
            if product_path:
                folder_name = os.path.basename(product_path)
                print(f"[DEBUG] InspectEnter folder_name = {folder_name}")

                if re.match(r'^\d{8,10}', folder_name):
                    self.product_folder_name = folder_name
                    print("[DEBUG] Path and folder name are valid. Attempting to load model...")
                    
                    if self._auto_load_model_from_product_folder(self.product_folder_name):
                        break
                    else:
                        if not messagebox.askretrycancel("Model Not Found", "Could not find a valid model (.pt) in the specified folder. Retry?"):
                            print("[DEBUG] User cancelled model loading.")
                            break
                else:
                    messagebox.showerror(
                        "Invalid Folder Name",
                        f"Folder name from log must start with 8–10 digits.\nInvalid Name: '{folder_name}'",
                        parent=self.root
                    )
                    break
            else:
                if not messagebox.askretrycancel(
                    "Could Not Read Path",
                    "Could not find a valid path in the latest InspectEnter log.\nCheck the file and retry.",
                    parent=self.root
                ):
                    print("[DEBUG] User cancelled model loading.")
                    break
            retry_count += 1
        else:
            print("[DEBUG] Auto-load cancelled after 3 retries.")
            
    def _auto_load_model_from_product_folder(self, product_folder_name):
        if not product_folder_name: return False

        product_folder_path = os.path.join(self.order_file_location, product_folder_name)
        print(f"[DEBUG] Checking product_folder_path = {product_folder_path}")

        if not os.path.isdir(product_folder_path):
            messagebox.showwarning("Auto-load Failed", f"Product folder not found:\n{product_folder_path}", parent=self.root)
            return False

        model_files = glob.glob(os.path.join(product_folder_path, "*.pt"))
        if not model_files:
            print(f"[DEBUG] No .pt file found in {product_folder_path}")
            return False

        model_path = model_files[0]
        print(f"[DEBUG] Found .pt file, attempting to load: {model_path}")
        return self._load_model_by_path(model_path)

    def _get_path_from_inspect_log(self):
        log_dir = os.path.join(self.order_file_location, "InspectEnterLogs")
        if not os.path.isdir(log_dir):
            print(f"[DEBUG] Log directory not found: {log_dir}")
            return None

        all_log_files = glob.glob(os.path.join(log_dir, "InspectEnter*.*"))
        if not all_log_files:
            print(f"[DEBUG] No InspectEnter log files in: {log_dir}")
            return None

        latest_file = max(all_log_files, key=os.path.getmtime)
        print(f"[DEBUG] Latest InspectEnter log file = {latest_file}")

        try:
            if latest_file.lower().endswith('.xlsx'):
                if openpyxl is None:
                    print("[DEBUG] openpyxl not available to read Excel file.")
                    return None

                workbook = openpyxl.load_workbook(latest_file, read_only=False, data_only=True)
                sheet = workbook.active
                print(f"[DEBUG] Opened Excel sheet: {sheet.title}, rows={sheet.max_row}")

                for row_num in range(sheet.max_row, 0, -1):
                    col_b = sheet.cell(row=row_num, column=2).value
                    link_obj = sheet.cell(row=row_num, column=2).hyperlink

                    path_candidate = None
                    if link_obj and hasattr(link_obj, "target") and link_obj.target:
                        path_candidate = link_obj.target.strip()
                    elif col_b and isinstance(col_b, str):
                        path_candidate = col_b.strip()
                    else:
                        continue

                    if "暂存:" in path_candidate:
                        path_candidate = path_candidate.replace(":", "：", 1)

                    if os.path.isdir(path_candidate):
                        print(f"[DEBUG] ✅ Valid path found at row {row_num}: {path_candidate}")
                        return path_candidate
                    else:
                        print(f"[DEBUG] ❌ Invalid path at row {row_num}: {path_candidate}")

            elif latest_file.lower().endswith('.csv'):
                with open(latest_file, 'r', encoding='utf-8', errors='ignore') as f:
                    all_rows = list(csv.reader(f))
                    print(f"[DEBUG] CSV rows read = {len(all_rows)}")
                    for row in reversed(all_rows):
                        if len(row) > 1:
                            path_candidate = row[1].strip()
                            if "暂存:" in path_candidate:
                                path_candidate = path_candidate.replace(":", "：", 1)
                            
                            if os.path.isdir(path_candidate):
                                print(f"[DEBUG] ✅ Valid path found in CSV: {path_candidate}")
                                return path_candidate
            else:
                print("[DEBUG] Unsupported log file format.")
        except Exception as e:
            messagebox.showerror("Inspect Log Error", f"Could not read inspect log:\n{latest_file}\n\nError: {e}", parent=self.root)
            print(f"[DEBUG] Exception while reading InspectEnter log: {e}")

        print("[DEBUG] ⚠️ No valid path found in the log file.")
        return None
    
    def _load_model_by_path(self, model_path):
        try:
            print(f"[DEBUG] Loading model from: {model_path}")
            self.model = YOLO(model_path)
            self.last_checked_model_path = model_path

            self.class_definitions = [{"name": name, "color": f"#{random.randint(0, 0xFFFFFF):06x}"} for name in self.model.names.values()]

            parent_dir_name = os.path.basename(os.path.dirname(model_path))
            self.model_status_label.config(text=f"{parent_dir_name}")
            self.status_label.config(text=f"Model Loaded")
            self._set_status_light('green')
            self._populate_class_filters() # Re-populate the filter checkboxes
            
            if self.current_raw_frame is not None and not self.is_camera_mode and not self.is_video_mode:
                self._process_image(self.current_raw_frame.copy())

            print("[DEBUG] Model loaded successfully.")
            return True
        except Exception as e:
            messagebox.showerror("Model Load Error", f"Failed to load model:\n{model_path}\n\nError: {e}", parent=self.root)
            self.model = None
            self.model_status_label.config(text="Load Failed")
            self._set_status_light('red')
            print(f"[DEBUG] Error loading model: {e}")
            return False
    
    def _load_model(self):
        path = filedialog.askopenfilename(title="Select YOLOv8 Model", filetypes=[("PyTorch Models", "*.pt"), ("All Files", "*.*")])
        if path:
            print(f"[DEBUG] Manual model load selected: {path}")
            self.product_folder_name = None
            self._load_model_by_path(path)
        elif self.model is None:
            self._set_status_light('red')

    def _clear_canvas_to_black(self):
        self.canvas.delete("all")
        self.current_raw_frame = None
        self.current_photo_image = None
        self.canvas_image_id = self.canvas.create_image(0, 0, anchor='nw')
        self.coords_label.config(text="X: -, Y: -")

    def _open_class_settings(self):
        if not self.class_definitions:
            messagebox.showinfo("No Classes", "Please load a model first.", parent=self.root)
            return
        dialog = ClassSettingsDialog(self.root, self.class_definitions, self._)
        if dialog.result is not None:
            self.class_definitions = dialog.result
            self._populate_class_filters()
            self._update_display()
            self.status_label.config(text="Class settings updated.")

    def _show_placeholder(self):
        self.canvas.delete("all")
        self.canvas.after(100, lambda: self.canvas.create_text(self.canvas.winfo_width()/2, self.canvas.winfo_height()/2, text="Load a model and open an image/video source to begin.", fill=THEME_COLOR_FG, font=FONT_BODY, anchor='center'))
        self.canvas_image_id = self.canvas.create_image(0, 0, anchor='nw')

    def _run_inference_on_frame(self, original_frame):
        if not self.model or not self.is_ai_enabled_var.get(): return []
        orig_h, orig_w = original_frame.shape[:2]
        target_dims = self.resolution_map.get(self.resolution_var.get())
        inference_frame = cv2.resize(original_frame, target_dims, interpolation=cv2.INTER_AREA) if target_dims else original_frame
        infer_h, infer_w = inference_frame.shape[:2]
        
        results = self.model(inference_frame, verbose=False, conf=self.conf_threshold)
        
        scale_x, scale_y = orig_w / infer_w, orig_h / infer_h
        detections = []
        for r in results:
            for b in r.boxes:
                x1, y1, x2, y2 = b.xyxy[0].cpu().numpy().tolist()
                detections.append({
                    'bbox': [x1 * scale_x, y1 * scale_y, x2 * scale_x, y2 * scale_y],
                    'class_id': int(b.cls[0]),
                    'name': self.model.names[int(b.cls[0])],
                    'conf': float(b.conf[0])
                })
        return detections

    def _process_image(self, frame):
        self.current_raw_frame = frame.copy()
        self.all_detection_results = self._run_inference_on_frame(frame)
        self._update_display()

    def _get_filtered_detections(self):
        if not self.all_detection_results: return []
        all_dets = self.all_detection_results
        if not self.class_filters: return all_dets
        enabled_classes = {name for name, var in self.class_filters.items() if var.get()}
        return [d for d in all_dets if d['name'] in enabled_classes]

    def _update_display(self):
        if self.current_raw_frame is None:
            self._show_placeholder()
            return

        frame_with_boxes = self._draw_boxes_on_frame(self.current_raw_frame.copy(), self._get_filtered_detections())
        h, w = frame_with_boxes.shape[:2]
        canvas_w, canvas_h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if canvas_w <= 1 or canvas_h <= 1:
            self.root.after(50, self._update_display)
            return

        self.scale_factor = self.zoom_level
        new_w, new_h = int(w * self.scale_factor), int(h * self.scale_factor)
        
        resized_frame = cv2.resize(frame_with_boxes, (new_w, new_h), interpolation=cv2.INTER_AREA)
        img = Image.fromarray(cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB))
        self.current_photo_image = ImageTk.PhotoImage(image=img)

        self.canvas.itemconfig(self.canvas_image_id, image=self.current_photo_image)
        self.canvas.configure(scrollregion=(0, 0, new_w, new_h))
        self._update_detections_list()

    def _update_detections_list(self):
        """PERFORMANCE FIX: This function now ONLY updates the list of text labels, not the whole settings UI."""
        # Clear only the container for the detection labels
        for widget in self.detection_list_container.winfo_children():
            widget.destroy()
        
        # Repopulate with new detection labels
        for det in self._get_filtered_detections():
            row_frame = ttk.Frame(self.detection_list_container, style="TFrame")
            row_frame.pack(fill='x')
            label_text = f"{det['name']} ({det['conf']:.2f})"
            ttk.Label(row_frame, text=label_text).pack(side='left', padx=5, pady=2)

    def _update_image_view(self):
        if not self.source_paths or self.current_index < 0: return
        path = self.source_paths[self.current_index]
        self.status_label.config(text=f"Loading {os.path.basename(path)}...")
        self.root.update_idletasks()
        try:
            frame = cv2.imread(path)
            if frame is None: raise IOError(f"Failed to load image: {path}")
            self._process_image(frame)
            self.status_label.config(text=f"Idle | {os.path.basename(path)} [{self.current_index + 1}/{len(self.source_paths)}]")
        except Exception as e:
            messagebox.showerror("Processing Error", f"An error occurred: {e}", parent=self.root)
            self.status_label.config(text="Error")

    def _on_canvas_mouse_move(self, event):
        if self.current_raw_frame is None or not hasattr(self, 'scale_factor'): return
        canvas_x, canvas_y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        img_x, img_y = int(canvas_x / self.scale_factor), int(canvas_y / self.scale_factor)
        img_w, img_h = self.current_raw_frame.shape[1], self.current_raw_frame.shape[0]
        if 0 <= img_x < img_w and 0 <= img_y < img_h:
            self.coords_label.config(text=f"X: {img_x}, Y: {img_y}")
        else:
            self.coords_label.config(text="X: -, Y: -")

    def _on_file_select(self, event):
        selected_indices = self.file_list_widget.curselection()
        if not selected_indices or (self.current_index == selected_indices[0] and not self.is_video_mode): return
        self.current_index = selected_indices[0]
        path = self.source_paths[self.current_index]
        if path.lower().endswith(('.mp4', '.avi', '.mov')):
            self._start_live_processing(is_video=True)
        else:
            self._stop_live_processing()
            self._update_image_view()

    def _navigate_next(self, event=None):
        if self.source_paths and self.current_index < len(self.source_paths) - 1:
            self.file_list_widget.selection_clear(0, END)
            self.file_list_widget.selection_set(self.current_index + 1)
            self._on_file_select(None)
            self.file_list_widget.see(self.current_index)

    def _navigate_back(self, event=None):
        if self.source_paths and self.current_index > 0:
            self.file_list_widget.selection_clear(0, END)
            self.file_list_widget.selection_set(self.current_index - 1)
            self._on_file_select(None)
            self.file_list_widget.see(self.current_index)

    def _populate_class_filters(self):
        """Populates the class filter checkboxes. Should be called only when a model is loaded."""
        frame = self.class_filter_frame
        for widget in frame.winfo_children(): widget.destroy()
        
        # Clear old filters when loading a new model
        self.class_filters.clear()

        if self.class_definitions:
            toggle_btn = ttk.Button(frame, text=self._("Toggle All"), command=self._toggle_all_classes, style="TButton")
            toggle_btn.pack(fill='x', padx=5, pady=(0,5))
            
            for cd in self.class_definitions:
                name = cd['name']
                var = BooleanVar(value=True)
                self.class_filters[name] = var
                
                cb = ttk.Checkbutton(frame, text=name, variable=var, command=self._on_filter_change)
                cb.pack(anchor='w', padx=5)
        else:
            ttk.Label(frame, text=self._("Load a model to see filters.")).pack()

    def _toggle_all_classes(self):
        for var in self.class_filters.values():
            var.set(self.toggle_all_classes_state)
        self.toggle_all_classes_state = not self.toggle_all_classes_state
        self._on_filter_change()

    def _on_filter_change(self):
        if self.current_raw_frame is not None:
            self._update_display()

    def _on_thickness_change(self, value):
        self.box_thickness = int(float(value))
        self.thickness_label.config(text=f"{self.box_thickness}px")
        if self.current_raw_frame is not None:
            self._update_display()

    def _toggle_camera(self):
        if self.is_camera_mode:
            self._stop_live_processing()
        else:
            self._start_live_processing(is_camera=True)

    def _select_camera(self):
        if self.is_camera_mode:
            messagebox.showwarning("Camera Active", "Please stop the camera before selecting a new one.", parent=self.root)
            return
        idx = simpledialog.askinteger("Select Camera", "Enter Camera Index:", initialvalue=self.camera_index, minvalue=0, parent=self.root)
        if idx is not None:
            self.camera_index = idx
            messagebox.showinfo("Camera Selected", f"Camera index set to {self.camera_index}.", parent=self.root)

    def _fit_canvas_to_image(self):
        if self.current_raw_frame is None: return
        h, w = self.current_raw_frame.shape[:2]
        canvas_w, canvas_h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if w > 0 and h > 0 and canvas_w > 1 and canvas_h > 1:
            self.zoom_level = min(canvas_w / w, canvas_h / h)
            self._update_display()

    def _on_zoom(self, event):
        if self.current_raw_frame is None: return
        if event.num == 4 or event.delta > 0: self.zoom_level *= 1.1
        elif event.num == 5 or event.delta < 0: self.zoom_level /= 1.1
        self.zoom_level = max(self.min_zoom, min(self.zoom_level, self.max_zoom))
        self._update_display()

    def _enum_windows(self):
        user32 = ctypes.windll.user32
        EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        hwnds = []
        def callback(hwnd, lParam):
            if user32.IsWindowVisible(hwnd):
                length = user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buff = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buff, length + 1)
                    title = buff.value
                    if any(key.lower() in title.lower() for key in VB_WINDOW_TITLES):
                        hwnds.append(hwnd)
            return True
        user32.EnumWindows(EnumWindowsProc(callback), 0)
        return hwnds

    def _activate_hwnd(self, hwnd):
        user32 = ctypes.windll.user32
        user32.ShowWindow(hwnd, 9)
        user32.SetForegroundWindow(hwnd)

    def _back_to_vb(self):
        try:
            self.root.iconify()
            self.root.update_idletasks()
            hwnds = self._enum_windows()
            if hwnds:
                self._activate_hwnd(hwnds[0])
                return
            if VB_EXE_PATH:
                os.startfile(VB_EXE_PATH)
                self.root.after(1500, lambda: self._activate_hwnd(self._enum_windows()[0]) if self._enum_windows() else messagebox.showwarning("VB Not Found", "Could not find VB window after launch."))
            else:
                messagebox.showwarning("VB Not Found", "Could not find the VB window.")
        except Exception as e:
            messagebox.showerror("Back Error", f"Failed to switch to VB program:\n{e}")