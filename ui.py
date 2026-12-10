"""Next-generation AI Command Center GUI for the Smart Campus AI system."""

import ctypes
import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from smart_campus.router import route_request
from smart_campus.logic_kb import CAMPUS_NODES, RULES
from smart_campus.ann import encode_request
from ui_widgets import (
    THEMES,
    PillButton,
    ToggleSwitch,
    ModernSlider,
    ScrollableFrame,
    render_brand_emblem,
)
from ui_visuals import (
    PipelineStripCanvas,
    CampusMapCanvas,
    NeuralNetCanvas,
    CspTimetableCanvas,
)


REQUEST_OPTIONS = {
    "Full Service": "full_service_request",
    "Urgent Service": "urgent_service_request",
    "Booking": "booking_or_scheduling",
    "Scheduling": "booking_or_scheduling",
    "Navigation": "navigation_only",
    "Eligibility": "eligibility_check",
}

PRESETS = {
    "Full Service": {
        "request_id": "SC-1001",
        "request_type": "Full Service",
        "role": "student",
        "origin": "Main_Gate",
        "destination": "AI_Lab",
        "eligible": True,
        "completed": True,
        "enrolled": True,
        "teaches": False,
        "severity": "8",
        "sensitivity": "9",
        "crowd": "5",
        "distance": "6",
        "activities": "Advising, Lab_Session, Project_Meeting",
        "weighted": True,
        "heuristic": True,
    },
    "Urgent": {
        "request_id": "SC-1005",
        "request_type": "Urgent Service",
        "role": "student",
        "origin": "Main_Gate",
        "destination": "Medical_Center",
        "eligible": True,
        "completed": True,
        "enrolled": False,
        "teaches": False,
        "severity": "10",
        "sensitivity": "10",
        "crowd": "4",
        "distance": "2",
        "activities": "Advising, Lab_Session, Project_Meeting",
        "weighted": True,
        "heuristic": True,
    },
    "CSP Booking": {
        "request_id": "SC-1004",
        "request_type": "Booking",
        "role": "instructor",
        "origin": "Admin_Block",
        "destination": "AI_Lab",
        "eligible": True,
        "completed": True,
        "enrolled": False,
        "teaches": True,
        "severity": "3",
        "sensitivity": "4",
        "crowd": "3",
        "distance": "4",
        "activities": "Advising, Lab_Session, Project_Meeting",
        "weighted": True,
        "heuristic": True,
    },
    "Nav (BFS)": {
        "request_id": "SC-1002",
        "request_type": "Navigation",
        "role": "student",
        "origin": "Main_Gate",
        "destination": "AI_Lab",
        "eligible": True,
        "completed": True,
        "enrolled": True,
        "teaches": False,
        "severity": "2",
        "sensitivity": "2",
        "crowd": "3",
        "distance": "8",
        "activities": "",
        "weighted": False,
        "heuristic": True,
    },
    "Eligibility": {
        "request_id": "SC-1003",
        "request_type": "Eligibility",
        "role": "student",
        "origin": "Main_Gate",
        "destination": "Exam_Hall",
        "eligible": True,
        "completed": True,
        "enrolled": True,
        "teaches": False,
        "severity": "2",
        "sensitivity": "2",
        "crowd": "2",
        "distance": "5",
        "activities": "",
        "weighted": True,
        "heuristic": True,
    },
}


def _enable_dpi_awareness():
    """Enable crisp high-DPI rendering on Windows without failing on other OSes."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


class SmartCampusApp:
    """Interactive AI Command Center GUI for Smart Campus Decision Support."""

    def __init__(self, root):
        self.root = root
        self.theme_name = "dark"
        self.theme = THEMES[self.theme_name]

        self.root.title("Smart Campus AI  |  Neural Decision & Automation Command Center")
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        win_w = min(1560, max(1080, sw - 48))
        win_h = min(920, max(720, sh - 72))
        pos_x = max(8, (sw - win_w) // 2)
        pos_y = max(8, (sh - win_h) // 2 - 12)
        self.root.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self.root.minsize(1040, 680)
        self.root.configure(bg=self.theme["bg"])

        self._last_result = None
        self._history = []
        self._report_mode = "formatted"
        self._active_tab = "overview"
        self._request_id = "SC-LOCAL-001"
        self._themed_containers = []
        self._themed_labels = []
        self._themed_cards = []

        self._create_variables()
        self._configure_ttk_styles()
        self._build_interface()
        self._bind_shortcuts()
        self._on_form_change()

    def _bind_shortcuts(self):
        self.root.bind("<F5>", lambda _e: self.run_request())
        self.root.bind("<Control-Return>", lambda _e: self.run_request())
        self.root.bind("<Control-l>", lambda _e: self.clear_result())
        self.root.bind("<Control-t>", lambda _e: self.toggle_theme())

    def _create_variables(self):
        self.request_type = tk.StringVar(value="Full Service")
        self.role = tk.StringVar(value="student")
        self.origin = tk.StringVar(value="Main_Gate")
        self.destination = tk.StringVar(value="AI_Lab")

        self.eligible = tk.BooleanVar(value=True)
        self.completed = tk.BooleanVar(value=True)
        self.enrolled = tk.BooleanVar(value=True)
        self.teaches = tk.BooleanVar(value=False)

        self.severity = tk.StringVar(value="8")
        self.sensitivity = tk.StringVar(value="9")
        self.crowd = tk.StringVar(value="5")
        self.distance = tk.StringVar(value="6")

        self.activities = tk.StringVar(value="Advising, Lab_Session, Project_Meeting")
        self.weighted = tk.BooleanVar(value=True)
        self.heuristic = tk.BooleanVar(value=True)
        self.status = tk.StringVar(value="ENGINE READY  •  Select a preset or configure parameters")

        for var in (self.request_type, self.role, self.eligible, self.severity,
                    self.sensitivity, self.crowd, self.distance):
            var.trace_add("write", lambda *_: self._on_form_change())

    def _configure_ttk_styles(self):
        t = self.theme
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Vertical.TScrollbar",
            background=t["scroll_thumb"],
            troughcolor=t["scroll_trough"],
            bordercolor=t["scroll_trough"],
            arrowcolor=t["text_muted"],
            relief="flat",
        )
        style.map("Vertical.TScrollbar", background=[("active", t["accent"])])
        style.configure(
            "Modern.TCombobox",
            fieldbackground=t["input_bg"],
            background=t["card_alt"],
            foreground=t["text"],
            arrowcolor=t["accent"],
            bordercolor=t["border"],
            lightcolor=t["border"],
            darkcolor=t["border"],
            padding=6,
        )
        style.map(
            "Modern.TCombobox",
            fieldbackground=[("readonly", t["input_bg"])],
            foreground=[("readonly", t["text"])],
            selectbackground=[("readonly", t["accent_bg"])],
            selectforeground=[("readonly", t["text"])],
        )

    def _build_interface(self):
        t = self.theme
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        self._build_header()

        self.main_body = tk.Frame(self.root, bg=t["bg"], padx=16, pady=12)
        self.main_body.grid(row=1, column=0, sticky="nsew")
        self.main_body.grid_rowconfigure(0, weight=1)
        self.main_body.grid_columnconfigure(0, weight=0, minsize=440)
        self.main_body.grid_columnconfigure(1, weight=1)

        self._build_left_sidebar(self.main_body)
        self._build_right_workspace(self.main_body)

    def _build_header(self):
        t = self.theme
        self.header = tk.Frame(
            self.root, bg=t["bg_alt"], padx=18, pady=10,
            highlightthickness=1, highlightbackground=t["border"]
        )
        self.header.grid(row=0, column=0, sticky="ew")
        self.header.grid_columnconfigure(1, weight=1)

        # Left brand emblem + title
        self._emblem_img = render_brand_emblem(40, t)
        self.emblem_lbl = tk.Label(self.header, image=self._emblem_img, bg=t["bg_alt"])
        self.emblem_lbl.grid(row=0, column=0, rowspan=2, padx=(0, 12))

        self.title_lbl = tk.Label(
            self.header, text="SMART CAMPUS AI", bg=t["bg_alt"], fg=t["text"],
            font=("Segoe UI", 16, "bold")
        )
        self.title_lbl.grid(row=0, column=1, sticky="w")

        self.subtitle_lbl = tk.Label(
            self.header,
            text="AL2002 AI Command Center  •  ANN + FOL + CSP + Search",
            bg=t["bg_alt"], fg=t["text_muted"], font=("Segoe UI", 8)
        )
        self.subtitle_lbl.grid(row=1, column=1, sticky="w")

        # Middle presets strip
        self.presets_frame = tk.Frame(self.header, bg=t["bg_alt"])
        self.presets_frame.grid(row=0, column=2, rowspan=2, padx=(12, 10))
        self.presets_lbl = tk.Label(
            self.presets_frame, text="QUICK SCENARIOS", bg=t["bg_alt"],
            fg=t["text_dim"], font=("Segoe UI", 7, "bold")
        )
        self.presets_lbl.pack(anchor="w", pady=(0, 3))

        btns_row = tk.Frame(self.presets_frame, bg=t["bg_alt"])
        btns_row.pack()
        self.presets_btns_row = btns_row
        self.preset_buttons = []
        for name in PRESETS:
            w = 104 if len(name) >= 10 else 86
            btn = PillButton(
                btns_row, text=name, width=w, height=28, radius=8,
                variant="pill", font=("Segoe UI", 8, "bold"),
                theme=t, parent_bg=t["bg_alt"],
                command=lambda n=name: self.load_preset(n, auto_run=True),
            )
            btn.pack(side="left", padx=2)
            self.preset_buttons.append((name, btn))

        # Right tools: Import JSON, Export, Theme toggle
        self.tools_frame = tk.Frame(self.header, bg=t["bg_alt"])
        self.tools_frame.grid(row=0, column=3, rowspan=2, sticky="e")

        self.import_btn = PillButton(
            self.tools_frame, text="Import", width=76, height=30, radius=8,
            variant="secondary", font=("Segoe UI", 8, "bold"),
            theme=t, parent_bg=t["bg_alt"], command=self.import_json,
        )
        self.import_btn.pack(side="left", padx=2)

        self.export_btn = PillButton(
            self.tools_frame, text="Export", width=76, height=30, radius=8,
            variant="secondary", font=("Segoe UI", 8, "bold"),
            theme=t, parent_bg=t["bg_alt"], command=self.export_report,
        )
        self.export_btn.pack(side="left", padx=2)

        self.theme_btn = PillButton(
            self.tools_frame, text="Light Mode", width=102, height=30, radius=8,
            variant="secondary", font=("Segoe UI", 8, "bold"),
            theme=t, parent_bg=t["bg_alt"], command=self.toggle_theme,
        )
        self.theme_btn.pack(side="left", padx=(2, 0))

    def _make_card(self, parent, padx=14, pady=12):
        t = self.theme
        card = tk.Frame(
            parent, bg=t["card"], padx=padx, pady=pady,
            highlightthickness=1, highlightbackground=t["border"]
        )
        self._themed_cards.append(card)
        return card

    def _build_left_sidebar(self, parent):
        t = self.theme
        self.sidebar = tk.Frame(
            parent, bg=t["card"], highlightthickness=1, highlightbackground=t["border"]
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        self.sidebar.grid_rowconfigure(1, weight=1)
        self.sidebar.grid_columnconfigure(0, weight=1)

        # Sidebar Top Title
        self.sb_head = tk.Frame(self.sidebar, bg=t["card"], padx=16, pady=12)
        self.sb_head.grid(row=0, column=0, sticky="ew")
        self.sb_title = tk.Label(
            self.sb_head, text="REQUEST CONFIGURATION", bg=t["card"], fg=t["accent"],
            font=("Segoe UI", 10, "bold")
        )
        self.sb_title.pack(anchor="w")
        self.sb_sub = tk.Label(
            self.sb_head, text="Configure parameters or click a scenario above",
            bg=t["card"], fg=t["text_dim"], font=("Segoe UI", 8)
        )
        self.sb_sub.pack(anchor="w")

        # Scrollable form body
        self.scroll_form = ScrollableFrame(self.sidebar, theme=t, bg_key="card")
        self.scroll_form.grid(row=1, column=0, sticky="nsew", padx=(6, 4))
        form = self.scroll_form.inner
        form.configure(padx=10, pady=4)
        form.columnconfigure(0, weight=1)

        self._build_form_controls(form)

        # Sticky bottom CTA bar
        self.sb_footer = tk.Frame(
            self.sidebar, bg=t["card_alt"], padx=14, pady=12,
            highlightthickness=1, highlightbackground=t["border"]
        )
        self.sb_footer.grid(row=2, column=0, sticky="ew")
        self.sb_footer.grid_columnconfigure(0, weight=1)

        self.run_btn = PillButton(
            self.sb_footer, text="EXECUTE AI PIPELINE", width=250, height=40, radius=10,
            variant="primary", font=("Segoe UI", 10, "bold"),
            theme=t, parent_bg=t["card_alt"], command=self.run_request,
        )
        self.run_btn.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.clear_btn = PillButton(
            self.sb_footer, text="Reset", width=84, height=40, radius=10,
            variant="secondary", font=("Segoe UI", 9, "bold"),
            theme=t, parent_bg=t["card_alt"], command=self.clear_result,
        )
        self.clear_btn.grid(row=0, column=1, sticky="e")

    def _section_label(self, parent, row, text):
        t = self.theme
        lbl = tk.Label(
            parent, text=text, bg=t["card"], fg=t["accent"],
            font=("Segoe UI", 8, "bold"), anchor="w"
        )
        lbl.grid(row=row, column=0, sticky="ew", pady=(10, 5))
        self._themed_labels.append((lbl, "card", "accent"))
        return lbl

    def _build_form_controls(self, form):
        t = self.theme
        r = 0

        # 1. Request Type Pills
        self._section_label(form, r, "1. AI REQUEST PIPELINE"); r += 1
        req_grid = tk.Frame(form, bg=t["card"])
        req_grid.grid(row=r, column=0, sticky="ew"); r += 1
        req_grid.columnconfigure((0, 1), weight=1)
        self._themed_containers.append((req_grid, "card"))

        self.req_pills = {}
        display_types = ["Full Service", "Urgent Service", "Booking", "Navigation", "Eligibility"]
        for idx, name in enumerate(display_types):
            btn = PillButton(
                req_grid, text=name, width=165, height=31, radius=8,
                variant="pill", font=("Segoe UI", 8, "bold"),
                theme=t, parent_bg=t["card"],
                command=lambda n=name: self._select_request_type(n),
            )
            btn.grid(row=idx // 2, column=idx % 2, sticky="ew", padx=3, pady=3)
            self.req_pills[name] = btn

        # 2. User Role Pills
        self._section_label(form, r, "2. USER ROLE"); r += 1
        role_row = tk.Frame(form, bg=t["card"])
        role_row.grid(row=r, column=0, sticky="ew"); r += 1
        role_row.columnconfigure((0, 1, 2), weight=1)
        self._themed_containers.append((role_row, "card"))

        self.role_pills = {}
        for idx, role_name in enumerate(["student", "instructor", "staff"]):
            btn = PillButton(
                role_row, text=role_name.title(), width=105, height=30, radius=8,
                variant="pill", font=("Segoe UI", 8, "bold"),
                theme=t, parent_bg=t["card"],
                command=lambda rn=role_name: self._select_role(rn),
            )
            btn.grid(row=0, column=idx, sticky="ew", padx=3)
            self.role_pills[role_name] = btn

        # 3. Locations
        self._section_label(form, r, "3. CAMPUS ORIGIN & DESTINATION"); r += 1
        loc_box = tk.Frame(form, bg=t["card"])
        loc_box.grid(row=r, column=0, sticky="ew"); r += 1
        loc_box.columnconfigure(0, weight=1)
        loc_box.columnconfigure(2, weight=1)
        self._themed_containers.append((loc_box, "card"))

        lbl_o = tk.Label(loc_box, text="Origin", bg=t["card"], fg=t["text_muted"], font=("Segoe UI", 8))
        lbl_o.grid(row=0, column=0, sticky="w")
        self._themed_labels.append((lbl_o, "card", "text_muted"))

        lbl_d = tk.Label(loc_box, text="Destination", bg=t["card"], fg=t["text_muted"], font=("Segoe UI", 8))
        lbl_d.grid(row=0, column=2, sticky="w")
        self._themed_labels.append((lbl_d, "card", "text_muted"))

        nodes = sorted(CAMPUS_NODES)
        self.origin_cb = ttk.Combobox(
            loc_box, textvariable=self.origin, values=nodes, state="readonly",
            width=14, style="Modern.TCombobox"
        )
        self.origin_cb.grid(row=1, column=0, sticky="ew", pady=(2, 0))

        self.swap_btn = PillButton(
            loc_box, text="<->", width=38, height=30, radius=8,
            variant="secondary", font=("Consolas", 8, "bold"),
            theme=t, parent_bg=t["card"], command=self._swap_locations,
        )
        self.swap_btn.grid(row=1, column=1, padx=5)

        self.dest_cb = ttk.Combobox(
            loc_box, textvariable=self.destination, values=nodes,
            width=14, style="Modern.TCombobox"
        )
        self.dest_cb.grid(row=1, column=2, sticky="ew", pady=(2, 0))

        # 4. Priority Indicators (Sliders)
        self._section_label(form, r, "4. ANN PRIORITY INDICATORS"); r += 1
        self.sliders = []
        for label, var, mx in [
            ("Severity", self.severity, 10),
            ("Time Sensitivity", self.sensitivity, 10),
            ("Crowd Level", self.crowd, 10),
            ("Distance", self.distance, 20),
        ]:
            sl = ModernSlider(form, label, var, 0, mx, theme=t)
            sl.grid(row=r, column=0, sticky="ew", pady=4)
            self.sliders.append(sl)
            r += 1

        # 5. Knowledge-Base & Eligibility Switches
        self._section_label(form, r, "5. KNOWLEDGE BASE & FOL FACTS"); r += 1
        self.switches = []
        for label, sub, var in [
            ("Service Eligible", "Base campus service eligibility", self.eligible),
            ("Completed Programming Fund.", "Derives Eligible(x, AI) via R1", self.completed),
            ("Enrolled in AI Course", "Grants Lab1 access via R3", self.enrolled),
            ("Teaches AI Course", "Derives Instructor(x, AI) via R2", self.teaches),
        ]:
            sw = ToggleSwitch(form, label, var, theme=t, subtitle=sub)
            sw.grid(row=r, column=0, sticky="ew", pady=4)
            self.switches.append(sw)
            r += 1

        # 6. Scheduling & Search Options
        self._section_label(form, r, "6. SCHEDULING & ROUTING OPTIONS"); r += 1
        act_lbl = tk.Label(form, text="Activities (comma-separated)", bg=t["card"],
                           fg=t["text_muted"], font=("Segoe UI", 8), anchor="w")
        act_lbl.grid(row=r, column=0, sticky="w"); r += 1
        self._themed_labels.append((act_lbl, "card", "text_muted"))

        self.activities_entry = tk.Entry(
            form, textvariable=self.activities, bg=t["input_bg"], fg=t["text"],
            insertbackground=t["accent"], relief="flat", font=("Segoe UI", 9),
            highlightthickness=1, highlightbackground=t["border"], highlightcolor=t["accent"]
        )
        self.activities_entry.grid(row=r, column=0, sticky="ew", ipady=6, pady=(2, 6)); r += 1

        for label, sub, var in [
            ("Use Weighted Graph", "ON: A* / UCS  |  OFF: BFS unit hops", self.weighted),
            ("A* Heuristic Available", "ON: A* search  |  OFF: UCS fallback", self.heuristic),
        ]:
            sw = ToggleSwitch(form, label, var, theme=t, subtitle=sub)
            sw.grid(row=r, column=0, sticky="ew", pady=4)
            self.switches.append(sw)
            r += 1

        self._refresh_pill_states()

    def _build_right_workspace(self, parent):
        t = self.theme
        self.right_pane = tk.Frame(parent, bg=t["bg"])
        self.right_pane.grid(row=0, column=1, sticky="nsew")
        self.right_pane.grid_rowconfigure(3, weight=1)
        self.right_pane.grid_columnconfigure(0, weight=1)

        # Row 0: Pipeline Strip Card
        self.pipe_card = self._make_card(self.right_pane, padx=12, pady=8)
        self.pipe_card.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self.pipe_card.grid_columnconfigure(0, weight=1)

        pipe_top = tk.Frame(self.pipe_card, bg=t["card"])
        pipe_top.grid(row=0, column=0, sticky="ew")
        pipe_top.grid_columnconfigure(0, weight=1)
        self._themed_containers.append((pipe_top, "card"))

        p_title = tk.Label(pipe_top, text="LIVE AI PIPELINE ARCHITECTURE", bg=t["card"],
                           fg=t["text_muted"], font=("Segoe UI", 8, "bold"))
        p_title.grid(row=0, column=0, sticky="w")
        self._themed_labels.append((p_title, "card", "text_muted"))

        self.status_lbl = tk.Label(pipe_top, textvariable=self.status, bg=t["card"],
                                   fg=t["accent"], font=("Consolas", 8, "bold"))
        self.status_lbl.grid(row=0, column=1, sticky="e")

        self.pipeline_canvas = PipelineStripCanvas(self.pipe_card, theme=t)
        self.pipeline_canvas.grid(row=1, column=0, sticky="ew", pady=(4, 0))

        # Row 1: 4 Hero KPI Cards
        self.kpi_row = tk.Frame(self.right_pane, bg=t["bg"])
        self.kpi_row.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.kpi_row.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="kpis")

        self.kpi_cards = {}
        kpi_defs = [
            ("decision", "SYSTEM STATUS", "READY", "Awaiting execution"),
            ("priority", "ANN PRIORITY", "--", "Perceptron + MLP"),
            ("route", "CAMPUS ROUTE", "--", "BFS / UCS / A*"),
            ("schedule", "CSP SCHEDULE", "--", "Room & Slot Matrix"),
        ]
        for idx, (key, title, val, sub) in enumerate(kpi_defs):
            card = tk.Frame(
                self.kpi_row, bg=t["card"], padx=14, pady=10,
                highlightthickness=1, highlightbackground=t["border"]
            )
            card.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 6, 0))
            t_lbl = tk.Label(card, text=title, bg=t["card"], fg=t["text_dim"], font=("Segoe UI", 7, "bold"))
            t_lbl.pack(anchor="w")
            v_lbl = tk.Label(card, text=val, bg=t["card"], fg=t["text"], font=("Segoe UI", 14, "bold"))
            v_lbl.pack(anchor="w", pady=(2, 1))
            s_lbl = tk.Label(card, text=sub, bg=t["card"], fg=t["text_muted"], font=("Segoe UI", 7))
            s_lbl.pack(anchor="w")
            self.kpi_cards[key] = (card, t_lbl, v_lbl, s_lbl)

        # Row 2: Tab Bar
        self.tab_bar = tk.Frame(self.right_pane, bg=t["bg"])
        self.tab_bar.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        self.tab_buttons = {}
        tabs = [
            ("overview", "Overview"),
            ("map", "Campus Map"),
            ("ann", "Neural Net (MLP)"),
            ("csp_fol", "CSP & FOL Proof"),
            ("report", "Report & History"),
        ]
        for idx, (key, label) in enumerate(tabs):
            self.tab_bar.grid_columnconfigure(idx, weight=1)
            btn = PillButton(
                self.tab_bar, text=label, width=130, height=33, radius=9,
                variant="pill", font=("Segoe UI", 9, "bold"),
                theme=t, parent_bg=t["bg"],
                command=lambda k=key: self._switch_tab(k),
            )
            btn.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 5, 0))
            self.tab_buttons[key] = btn

        # Row 3: Tab Content Host
        self.tab_host = tk.Frame(
            self.right_pane, bg=t["card"], highlightthickness=1, highlightbackground=t["border"]
        )
        self.tab_host.grid(row=3, column=0, sticky="nsew")
        self.tab_host.grid_rowconfigure(0, weight=1)
        self.tab_host.grid_columnconfigure(0, weight=1)

        self.tab_frames = {}
        self._build_overview_tab()
        self._build_map_tab()
        self._build_ann_tab()
        self._build_csp_fol_tab()
        self._build_report_tab()

        self._switch_tab("overview")

    def _build_overview_tab(self):
        t = self.theme
        tab = ScrollableFrame(self.tab_host, theme=t, bg_key="card")
        tab.grid(row=0, column=0, sticky="nsew")
        self.tab_frames["overview"] = tab

        inner = tab.inner
        inner.configure(padx=16, pady=16)
        inner.grid_columnconfigure((0, 1), weight=1, uniform="ov_cols")

        # Final Decision Banner
        self.banner_card = tk.Frame(
            inner, bg=t["surface"], padx=16, pady=14,
            highlightthickness=1, highlightbackground=t["border"]
        )
        self.banner_card.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))
        self.banner_title = tk.Label(
            self.banner_card, text="READY FOR AI EXECUTION", bg=t["surface"],
            fg=t["accent"], font=("Segoe UI", 10, "bold")
        )
        self.banner_title.pack(anchor="w")
        self.banner_msg = tk.Label(
            self.banner_card,
            text="Select a Quick Scenario in the top bar or configure parameters on the left and click EXECUTE AI PIPELINE.",
            bg=t["surface"], fg=t["text"], font=("Segoe UI", 10), wraplength=760, justify="left"
        )
        self.banner_msg.pack(anchor="w", pady=(4, 0))

        # Card A: ANN Priority Breakdown
        self.ov_ann_card = tk.Frame(
            inner, bg=t["surface"], padx=14, pady=12,
            highlightthickness=1, highlightbackground=t["border"]
        )
        self.ov_ann_card.grid(row=1, column=0, sticky="nsew", padx=(0, 7), pady=(0, 12))
        self.ov_ann_title = tk.Label(
            self.ov_ann_card, text="ANN PRIORITY CONFIDENCE", bg=t["surface"],
            fg=t["accent"], font=("Segoe UI", 9, "bold")
        )
        self.ov_ann_title.pack(anchor="w", pady=(0, 8))
        self.ov_ann_canvas = tk.Canvas(
            self.ov_ann_card, height=150, bg=t["surface"], highlightthickness=0, borderwidth=0
        )
        self.ov_ann_canvas.pack(fill="both", expand=True)
        self.ov_ann_canvas.bind("<Configure>", lambda _e: self._draw_ov_ann(self._last_result))

        # Card B: FOL / Knowledge Base
        self.ov_logic_card = tk.Frame(
            inner, bg=t["surface"], padx=14, pady=12,
            highlightthickness=1, highlightbackground=t["border"]
        )
        self.ov_logic_card.grid(row=1, column=1, sticky="nsew", padx=(7, 0), pady=(0, 12))
        self.ov_logic_title = tk.Label(
            self.ov_logic_card, text="LOGIC & KNOWLEDGE BASE INFERENCE", bg=t["surface"],
            fg=t["accent_2"], font=("Segoe UI", 9, "bold")
        )
        self.ov_logic_title.pack(anchor="w", pady=(0, 6))
        self.ov_logic_reason = tk.Label(
            self.ov_logic_card, text="Waiting for Knowledge Base evaluation.",
            bg=t["surface"], fg=t["text_muted"], font=("Segoe UI", 9), wraplength=350, justify="left"
        )
        self.ov_logic_reason.pack(anchor="w", pady=(0, 8))
        self.ov_facts_frame = tk.Frame(self.ov_logic_card, bg=t["surface"])
        self.ov_facts_frame.pack(fill="both", expand=True)

        # Card C: Route Summary
        self.ov_route_card = tk.Frame(
            inner, bg=t["surface"], padx=14, pady=12,
            highlightthickness=1, highlightbackground=t["border"]
        )
        self.ov_route_card.grid(row=2, column=0, sticky="nsew", padx=(0, 7))
        r_head = tk.Frame(self.ov_route_card, bg=t["surface"])
        r_head.pack(fill="x", pady=(0, 8))
        self.ov_route_head = r_head
        self.ov_route_title = tk.Label(
            r_head, text="CAMPUS NAVIGATION PATH", bg=t["surface"],
            fg=t["success"], font=("Segoe UI", 9, "bold")
        )
        self.ov_route_title.pack(side="left")
        self.open_map_btn = PillButton(
            r_head, text="Open Map ->", width=96, height=24, radius=7,
            variant="secondary", font=("Segoe UI", 8, "bold"),
            theme=t, parent_bg=t["surface"], command=lambda: self._switch_tab("map"),
        )
        self.open_map_btn.pack(side="right")
        self.ov_route_canvas = tk.Canvas(
            self.ov_route_card, height=110, bg=t["surface"], highlightthickness=0, borderwidth=0
        )
        self.ov_route_canvas.pack(fill="both", expand=True)
        self.ov_route_canvas.bind("<Configure>", lambda _e: self._draw_ov_route(self._last_result))

        # Card D: CSP Schedule Summary
        self.ov_csp_card = tk.Frame(
            inner, bg=t["surface"], padx=14, pady=12,
            highlightthickness=1, highlightbackground=t["border"]
        )
        self.ov_csp_card.grid(row=2, column=1, sticky="nsew", padx=(7, 0))
        c_head = tk.Frame(self.ov_csp_card, bg=t["surface"])
        c_head.pack(fill="x", pady=(0, 8))
        self.ov_csp_head = c_head
        self.ov_csp_title = tk.Label(
            c_head, text="CSP RESOURCE ALLOCATION", bg=t["surface"],
            fg=t["purple"], font=("Segoe UI", 9, "bold")
        )
        self.ov_csp_title.pack(side="left")
        self.open_csp_btn = PillButton(
            c_head, text="Open Matrix ->", width=102, height=24, radius=7,
            variant="secondary", font=("Segoe UI", 8, "bold"),
            theme=t, parent_bg=t["surface"], command=lambda: self._switch_tab("csp_fol"),
        )
        self.open_csp_btn.pack(side="right")
        self.ov_csp_list = tk.Frame(self.ov_csp_card, bg=t["surface"])
        self.ov_csp_list.pack(fill="both", expand=True)

        self._render_overview_cards(None)

    def _build_map_tab(self):
        t = self.theme
        tab = tk.Frame(self.tab_host, bg=t["card"])
        tab.grid(row=0, column=0, sticky="nsew")
        tab.grid_rowconfigure(1, weight=1)
        tab.grid_columnconfigure(0, weight=1)
        self.tab_frames["map"] = tab

        bar = tk.Frame(tab, bg=t["card_alt"], padx=14, pady=8)
        bar.grid(row=0, column=0, sticky="ew")
        self.map_bar = bar

        self.map_info_lbl = tk.Label(
            bar, text="Left-Click Node: Origin  •  Right-Click Node: Destination  •  Hover: Inspect",
            bg=t["card_alt"], fg=t["text_muted"], font=("Segoe UI", 8)
        )
        self.map_info_lbl.pack(side="left")

        self.map_run_btn = PillButton(
            bar, text="Compute Route Now", width=182, height=30, radius=8,
            variant="primary", font=("Segoe UI", 8, "bold"),
            theme=t, parent_bg=t["card_alt"], command=self.run_request,
        )
        self.map_run_btn.pack(side="right")

        self.campus_map = CampusMapCanvas(
            tab, self.origin, self.destination, self.weighted,
            on_pick=self._on_map_pick, theme=t
        )
        self.campus_map.grid(row=1, column=0, sticky="nsew")

    def _build_ann_tab(self):
        t = self.theme
        tab = tk.Frame(self.tab_host, bg=t["card"])
        tab.grid(row=0, column=0, sticky="nsew")
        tab.grid_rowconfigure(0, weight=1)
        tab.grid_columnconfigure(0, weight=1)
        self.tab_frames["ann"] = tab

        self.neural_canvas = NeuralNetCanvas(tab, theme=t)
        self.neural_canvas.grid(row=0, column=0, sticky="nsew")

    def _build_csp_fol_tab(self):
        t = self.theme
        tab = ScrollableFrame(self.tab_host, theme=t, bg_key="card")
        tab.grid(row=0, column=0, sticky="nsew")
        self.tab_frames["csp_fol"] = tab

        inner = tab.inner
        inner.configure(padx=16, pady=14)
        inner.grid_columnconfigure(0, weight=1)

        self.csp_matrix_lbl = tk.Label(
            inner, text="CSP TIMETABLE MATRIX  (ROOMS × TIME SLOTS)", bg=t["card"],
            fg=t["accent"], font=("Segoe UI", 9, "bold")
        )
        self.csp_matrix_lbl.grid(row=0, column=0, sticky="w", pady=(0, 6))

        self.csp_canvas = CspTimetableCanvas(inner, theme=t)
        self.csp_canvas.grid(row=1, column=0, sticky="ew", pady=(0, 16))

        self.fol_title_lbl = tk.Label(
            inner, text="FIRST-ORDER LOGIC KNOWLEDGE BASE & RULES", bg=t["card"],
            fg=t["accent_2"], font=("Segoe UI", 9, "bold")
        )
        self.fol_title_lbl.grid(row=2, column=0, sticky="w", pady=(0, 8))

        self.fol_panel = tk.Frame(
            inner, bg=t["surface"], padx=14, pady=12,
            highlightthickness=1, highlightbackground=t["border"]
        )
        self.fol_panel.grid(row=3, column=0, sticky="ew")
        self._render_fol_panel(None)

    def _build_report_tab(self):
        t = self.theme
        tab = tk.Frame(self.tab_host, bg=t["card"], padx=14, pady=12)
        tab.grid(row=0, column=0, sticky="nsew")
        tab.grid_rowconfigure(1, weight=1)
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=0, minsize=230)
        self.tab_frames["report"] = tab

        toolbar = tk.Frame(tab, bg=t["card"])
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        self.report_toolbar = toolbar

        self.fmt_btn = PillButton(
            toolbar, text="Formatted Report", width=160, height=30, radius=8,
            variant="pill", font=("Segoe UI", 8, "bold"),
            theme=t, parent_bg=t["card"], command=lambda: self._set_report_mode("formatted"),
        )
        self.fmt_btn.pack(side="left", padx=(0, 6))
        self.fmt_btn.set_active(True)

        self.json_btn = PillButton(
            toolbar, text="Raw JSON", width=110, height=30, radius=8,
            variant="pill", font=("Segoe UI", 8, "bold"),
            theme=t, parent_bg=t["card"], command=lambda: self._set_report_mode("json"),
        )
        self.json_btn.pack(side="left", padx=(0, 6))

        self.copy_btn = PillButton(
            toolbar, text="Copy Output", width=122, height=30, radius=8,
            variant="secondary", font=("Segoe UI", 8, "bold"),
            theme=t, parent_bg=t["card"], command=self._copy_output,
        )
        self.copy_btn.pack(side="right")

        # Text viewer
        txt_wrap = tk.Frame(tab, bg=t["input_bg"], highlightthickness=1, highlightbackground=t["border"])
        txt_wrap.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        txt_wrap.grid_rowconfigure(0, weight=1)
        txt_wrap.grid_columnconfigure(0, weight=1)
        self.txt_wrap = txt_wrap

        self.output = tk.Text(
            txt_wrap, wrap="word", font=("Consolas", 10),
            bg=t["input_bg"], fg=t["text"], insertbackground=t["accent"],
            relief="flat", padx=14, pady=12, undo=False
        )
        sb = ttk.Scrollbar(txt_wrap, orient="vertical", command=self.output.yview)
        self.output.configure(yscrollcommand=sb.set)
        self.output.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")

        # Execution History side panel
        self.hist_panel = tk.Frame(
            tab, bg=t["surface"], padx=10, pady=10,
            highlightthickness=1, highlightbackground=t["border"]
        )
        self.hist_panel.grid(row=1, column=1, sticky="nsew")
        self.hist_title = tk.Label(
            self.hist_panel, text="RUN HISTORY", bg=t["surface"],
            fg=t["accent"], font=("Segoe UI", 8, "bold")
        )
        self.hist_title.pack(anchor="w", pady=(0, 8))
        self.hist_list = tk.Frame(self.hist_panel, bg=t["surface"])
        self.hist_list.pack(fill="both", expand=True)
        self._render_history()

        self._set_output(
            "Welcome to Smart Campus AI Command Center.\n\n"
            "Click any Quick Scenario in the top bar or configure parameters on the left "
            "and press EXECUTE AI PIPELINE."
        )

    # ------------------------------------------------------------------
    # Interactive Actions & State Sync
    # ------------------------------------------------------------------

    def _select_request_type(self, name):
        self.request_type.set(name)
        self._refresh_pill_states()

    def _select_role(self, role_name):
        self.role.set(role_name)
        self._refresh_pill_states()

    def _refresh_pill_states(self):
        cur_req = self.request_type.get()
        for name, btn in self.req_pills.items():
            btn.set_active(name == cur_req or (cur_req == "Scheduling" and name == "Booking"))
        cur_role = self.role.get()
        for rname, btn in self.role_pills.items():
            btn.set_active(rname == cur_role)

    def _swap_locations(self):
        o, d = self.origin.get(), self.destination.get()
        self.origin.set(d)
        self.destination.set(o)

    def _on_map_pick(self):
        if self._last_result and self.request_type.get() in {"Navigation", "Full Service"}:
            self.run_request()

    def _on_form_change(self):
        if not hasattr(self, "pipeline_canvas"):
            return
        req_key = REQUEST_OPTIONS.get(self.request_type.get(), "full_service_request")
        self.pipeline_canvas.set_preview(req_key)
        try:
            feats = encode_request(self._build_request())
            if self._last_result is None:
                self.neural_canvas.update_state(feats, is_preview=True)
        except Exception:
            pass

    def _switch_tab(self, tab_key):
        self._active_tab = tab_key
        for k, frame in self.tab_frames.items():
            if k == tab_key:
                frame.tkraise()
        for k, btn in self.tab_buttons.items():
            btn.set_active(k == tab_key)

    def load_preset(self, name, auto_run=False):
        data = PRESETS.get(name)
        if not data:
            return
        self._request_id = data["request_id"]
        self.request_type.set(data["request_type"])
        self.role.set(data["role"])
        self.origin.set(data["origin"])
        self.destination.set(data["destination"])
        self.eligible.set(data["eligible"])
        self.completed.set(data["completed"])
        self.enrolled.set(data["enrolled"])
        self.teaches.set(data["teaches"])
        self.severity.set(data["severity"])
        self.sensitivity.set(data["sensitivity"])
        self.crowd.set(data["crowd"])
        self.distance.set(data["distance"])
        self.activities.set(data["activities"])
        self.weighted.set(data["weighted"])
        self.heuristic.set(data["heuristic"])
        self._refresh_pill_states()
        for p_name, p_btn in self.preset_buttons:
            p_btn.set_active(p_name == name)
        if auto_run:
            self.run_request()

    def import_json(self):
        initial = Path("data") if Path("data").exists() else Path(".")
        path = filedialog.askopenfilename(
            parent=self.root,
            title="Import Smart Campus JSON Request",
            initialdir=str(initial),
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            raw = json.loads(Path(path).read_text(encoding="utf-8"))
            rev_req = {
                "full_service_request": "Full Service",
                "urgent_service_request": "Urgent Service",
                "booking_or_scheduling": "Booking",
                "navigation_only": "Navigation",
                "eligibility_check": "Eligibility",
            }
            self._request_id = raw.get("request_id", "SC-JSON-001")
            if raw.get("request_type") in rev_req:
                self.request_type.set(rev_req[raw["request_type"]])
            if raw.get("role"):
                self.role.set(raw["role"])
            if raw.get("origin"):
                self.origin.set(raw["origin"])
            if raw.get("destination"):
                self.destination.set(raw["destination"])
            self.eligible.set(bool(raw.get("eligible", True)))
            self.completed.set("ProgrammingFundamentals" in raw.get("completed_courses", []))
            self.enrolled.set("AI" in raw.get("enrolled_courses", []))
            self.teaches.set("AI" in raw.get("teaches_courses", []))
            self.severity.set(str(raw.get("severity", 5)))
            self.sensitivity.set(str(raw.get("time_sensitivity", 5)))
            self.crowd.set(str(raw.get("crowd_level", 3)))
            self.distance.set(str(raw.get("distance", 4)))
            acts = raw.get("activities", [])
            self.activities.set(", ".join(acts) if isinstance(acts, list) else str(acts))
            self.weighted.set(bool(raw.get("weighted_route", True)))
            self.heuristic.set(bool(raw.get("heuristic_available", True)))
            self._refresh_pill_states()
            self.run_request()
        except Exception as err:
            messagebox.showerror("Import failed", f"Could not load JSON request:\n{err}", parent=self.root)

    def export_report(self):
        if not self._last_result:
            messagebox.showinfo("Nothing to export", "Run an AI request first before exporting.", parent=self.root)
            return
        path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Export Smart Campus Report",
            defaultextension=".txt" if self._report_mode == "formatted" else ".json",
            filetypes=[("Text Report", "*.txt"), ("JSON File", "*.json")],
        )
        if not path:
            return
        content = (
            json.dumps(self._last_result, indent=2, ensure_ascii=False)
            if path.endswith(".json")
            else self._format_result(self._last_result)
        )
        Path(path).write_text(content, encoding="utf-8")
        self.status.set(f"EXPORTED  •  Saved to {Path(path).name}")

    def _copy_output(self):
        text = self.output.get("1.0", "end-1c")
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status.set("COPIED  •  Output copied to clipboard")

    def _set_report_mode(self, mode):
        self._report_mode = mode
        self.fmt_btn.set_active(mode == "formatted")
        self.json_btn.set_active(mode == "json")
        if self._last_result:
            self._refresh_text_output()

    def _refresh_text_output(self):
        if not self._last_result:
            return
        if self._report_mode == "json":
            self._set_output(json.dumps(self._last_result, indent=2, ensure_ascii=False))
        else:
            self._set_output(self._format_result(self._last_result))

    # ------------------------------------------------------------------
    # Request Building & Execution (Preserves Backend Contract)
    # ------------------------------------------------------------------

    def _build_request(self):
        request_type = REQUEST_OPTIONS[self.request_type.get()]
        request = {
            "request_id": self._request_id,
            "role": self.role.get(),
            "request_type": request_type,
            "eligible": self.eligible.get(),
            "severity": self.severity.get(),
            "time_sensitivity": self.sensitivity.get(),
            "crowd_level": self.crowd.get(),
            "distance": self.distance.get(),
            "origin": self.origin.get(),
            "destination": self.destination.get(),
            "weighted_route": self.weighted.get(),
            "heuristic_available": self.heuristic.get(),
            "activities": [item.strip() for item in self.activities.get().split(",") if item.strip()],
        }
        if self.completed.get():
            request["completed_courses"] = ["ProgrammingFundamentals"]
        if self.enrolled.get():
            request["enrolled_courses"] = ["AI"]
        if self.teaches.get():
            request["teaches_courses"] = ["AI"]
        if request_type == "navigation_only":
            request.pop("activities", None)
        return request

    def run_request(self):
        try:
            request = self._build_request()
            result = route_request(request)
            self._last_result = result
            self._history.insert(0, result)
            self._history = self._history[:8]

            rejected = result.get("status") == "rejected"
            self.pipeline_canvas.animate_execution(result.get("pipeline", []), rejected=rejected)
            self._update_kpis(result)
            self._render_overview_cards(result)
            self.campus_map.set_route(result.get("results", {}).get("route"))

            features = encode_request(request)
            res_dict = result.get("results", {})
            self.neural_canvas.update_state(
                features,
                perceptron=res_dict.get("perceptron"),
                priority=res_dict.get("priority"),
                is_preview=False,
            )
            self.csp_canvas.set_schedule(res_dict.get("schedule"))
            self._render_fol_panel(res_dict.get("logic"))
            self._refresh_text_output()
            self._render_history()

            st = str(result.get("status", "completed")).upper()
            self.status.set(f"{self.request_type.get().upper()}  •  STATUS: {st}  •  ID: {result.get('request_id')}")
        except (ValueError, TypeError, KeyError) as error:
            messagebox.showerror("Invalid request", str(error), parent=self.root)
            self.status.set("INVALID INPUT  •  Check form values")
        except Exception as error:
            messagebox.showerror("System error", f"An unexpected error occurred:\n{error}", parent=self.root)
            self.status.set("SYSTEM ERROR  •  See details")

    def clear_result(self):
        self._last_result = None
        self._request_id = "SC-LOCAL-001"
        for _, btn in self.preset_buttons:
            btn.set_active(False)
        req_key = REQUEST_OPTIONS.get(self.request_type.get(), "full_service_request")
        self.pipeline_canvas.set_preview(req_key)
        self.campus_map.clear_route()
        self.csp_canvas.set_schedule(None)
        self._render_fol_panel(None)
        self._update_kpis(None)
        self._render_overview_cards(None)
        self._on_form_change()
        self._set_output("No request has been executed yet.")
        self.status.set("ENGINE READY  •  Select a preset or configure parameters")

    # ------------------------------------------------------------------
    # Dashboard Visual Updates
    # ------------------------------------------------------------------

    def _update_kpis(self, result):
        t = self.theme
        if not result:
            defaults = {
                "decision": ("READY", "Awaiting execution", t["text"]),
                "priority": ("--", "Perceptron + MLP", t["text"]),
                "route": ("--", "BFS / UCS / A*", t["text"]),
                "schedule": ("--", "Room & Slot Matrix", t["text"]),
            }
            for k, (val, sub, col) in defaults.items():
                _, _, v_lbl, s_lbl = self.kpi_cards[k]
                v_lbl.configure(text=val, fg=col)
                s_lbl.configure(text=sub)
            return

        res = result.get("results", {})
        status = str(result.get("status", "unknown")).upper()
        req_id = result.get("request_id", "SC-LOCAL-001")
        st_col = t["success"] if status == "SUCCESS" else t["danger"]
        st_txt = "APPROVED" if status == "SUCCESS" else status
        self.kpi_cards["decision"][2].configure(text=st_txt, fg=st_col)
        self.kpi_cards["decision"][3].configure(text=f"{req_id} • {result.get('request_type', '')}")

        prio = res.get("priority", {})
        perc = res.get("perceptron", {})
        if prio:
            p_name = prio.get("priority", "--")
            p_col = {
                "Critical": t["danger"], "High": t["warning"],
                "Normal": t["accent"], "Low": t["success"]
            }.get(p_name, t["text"])
            prob = prio.get("probabilities", {}).get(p_name, 0.0)
            self.kpi_cards["priority"][2].configure(text=f"{p_name.upper()} ({prob*100:.0f}%)", fg=p_col)
            self.kpi_cards["priority"][3].configure(
                text=f"Perceptron: {perc.get('prediction', 'N/A')} ({perc.get('score', '--')})"
            )
        else:
            self.kpi_cards["priority"][2].configure(text="NOT RUN", fg=t["text_dim"])
            self.kpi_cards["priority"][3].configure(text="Skipped")

        route = res.get("route", {})
        if route and route.get("found"):
            hops = max(0, len(route.get("path", [])) - 1)
            self.kpi_cards["route"][2].configure(text=f"{route.get('algorithm')} • Cost {route.get('cost')}", fg=t["accent"])
            self.kpi_cards["route"][3].configure(text=f"{hops} hops • {self.origin.get()} -> {self.destination.get()}")
        elif route:
            self.kpi_cards["route"][2].configure(text="NO ROUTE", fg=t["danger"])
            self.kpi_cards["route"][3].configure(text="Path unavailable")
        else:
            self.kpi_cards["route"][2].configure(text="NOT RUN", fg=t["text_dim"])
            self.kpi_cards["route"][3].configure(text="Skipped")

        sched = res.get("schedule", {})
        if sched:
            count = len(sched.get("assignments", []))
            ok = sched.get("success", False)
            self.kpi_cards["schedule"][2].configure(
                text=f"{count} ASSIGNED" if ok else "CONFLICT",
                fg=t["purple"] if ok else t["danger"]
            )
            self.kpi_cards["schedule"][3].configure(text="Conflict-free schedule" if ok else "No feasible schedule")
        else:
            self.kpi_cards["schedule"][2].configure(text="NOT RUN", fg=t["text_dim"])
            self.kpi_cards["schedule"][3].configure(text="Scheduling not executed")

    def _render_overview_cards(self, result):
        t = self.theme
        res = result.get("results", {}) if result else {}

        # Banner
        if not result:
            self.banner_card.configure(highlightbackground=t["border"])
            self.banner_title.configure(text="READY FOR AI EXECUTION", fg=t["accent"])
            self.banner_msg.configure(
                text="Select a Quick Scenario in the top bar or configure parameters on the left and click EXECUTE AI PIPELINE."
            )
        else:
            ok = result.get("status") == "success"
            col = t["success"] if ok else t["danger"]
            self.banner_card.configure(highlightbackground=col)
            self.banner_title.configure(
                text="PIPELINE EXECUTION COMPLETE — APPROVED" if ok else "PIPELINE HALTED — ACCESS / ELIGIBILITY REJECTED",
                fg=col
            )
            self.banner_msg.configure(text=result.get("final_message", ""))

        # Card A: ANN Bars
        self._draw_ov_ann(result)

        # Card B: Logic Facts
        for w in self.ov_facts_frame.winfo_children():
            w.destroy()
        logic = res.get("logic", {})
        if logic:
            allowed = logic.get("allowed", False)
            self.ov_logic_reason.configure(
                text=logic.get("reason", ""),
                fg=t["success"] if allowed else t["danger"]
            )
            facts = logic.get("inferred_facts", {})
            for idx, (fname, fval) in enumerate(facts.items()):
                row_f = tk.Frame(self.ov_facts_frame, bg=t["surface"])
                row_f.pack(fill="x", pady=1)
                tk.Label(row_f, text=fname, bg=t["surface"], fg=t["text_muted"],
                         font=("Consolas", 8)).pack(side="left")
                badge_fg = t["success"] if fval else t["text_dim"]
                badge_bg = t["success_bg"] if fval else t["card"]
                tk.Label(row_f, text="TRUE" if fval else "FALSE", bg=badge_bg, fg=badge_fg,
                         font=("Consolas", 7, "bold"), padx=6, pady=1).pack(side="right")
        else:
            self.ov_logic_reason.configure(
                text="Logic / Knowledge Base was not required for this request.", fg=t["text_dim"]
            )

        # Card C: Route Summary Canvas
        self._draw_ov_route(result)

        # Card D: CSP List
        for w in self.ov_csp_list.winfo_children():
            w.destroy()
        sched = res.get("schedule", {})
        if sched and sched.get("assignments"):
            for item in sched["assignments"]:
                card = tk.Frame(
                    self.ov_csp_list, bg=t["card"], padx=10, pady=6,
                    highlightthickness=1, highlightbackground=t["border"]
                )
                card.pack(fill="x", pady=3)
                tk.Label(card, text=item.get("activity", ""), bg=t["card"], fg=t["text"],
                         font=("Segoe UI", 9, "bold")).pack(side="left")
                tk.Label(card, text=f"{item.get('room')}  •  {item.get('slot')}",
                         bg=t["purple_bg"], fg=t["purple"], font=("Consolas", 8, "bold"),
                         padx=8, pady=2).pack(side="right")
        else:
            msg = sched.get("message") if sched else "CSP Scheduler was not executed for this request."
            tk.Label(self.ov_csp_list, text=msg, bg=t["surface"], fg=t["text_dim"],
                     font=("Segoe UI", 9), wraplength=320, justify="left").pack(anchor="w", pady=16)

    def _draw_ov_ann(self, result):
        t = self.theme
        c = self.ov_ann_canvas
        c.delete("all")
        w = max(240, c.winfo_width())
        res = result.get("results", {}) if result else {}
        prio = res.get("priority", {})
        perc = res.get("perceptron", {})
        if prio:
            probs = prio.get("probabilities", {})
            cols = {"Critical": t["danger"], "High": t["warning"], "Normal": t["accent"], "Low": t["success"]}
            bar_x0 = 86
            bar_x1 = max(bar_x0 + 40, w - 68)
            y = 14
            for cls_name in ["Critical", "High", "Normal", "Low"]:
                p = float(probs.get(cls_name, 0.0))
                bar_col = cols[cls_name]
                c.create_text(4, y + 6, anchor="w", text=cls_name, fill=t["text"], font=("Segoe UI", 9, "bold"))
                c.create_text(w - 6, y + 6, anchor="e", text=f"{p*100:5.1f}%", fill=bar_col, font=("Consolas", 9, "bold"))
                c.create_line(bar_x0, y + 6, bar_x1, y + 6, fill=t["border"], width=8, capstyle="round")
                if p > 0:
                    c.create_line(bar_x0, y + 6, bar_x0 + (bar_x1 - bar_x0) * p, y + 6,
                                  fill=bar_col, width=8, capstyle="round")
                y += 28
            c.create_text(4, 134, anchor="w",
                          text=f"Perceptron: {perc.get('prediction', 'N/A')} (score {perc.get('score', '--')})",
                          fill=t["text_muted"], font=("Consolas", 8))
        else:
            c.create_text(w // 2, 72, text="ANN Priority not part of this pipeline.",
                          fill=t["text_dim"], font=("Segoe UI", 9))

    def _draw_ov_route(self, result):
        t = self.theme
        rc = self.ov_route_canvas
        rc.delete("all")
        w = max(240, rc.winfo_width())
        res = result.get("results", {}) if result else {}
        route = res.get("route", {})
        if route and route.get("found"):
            path = route.get("path", [])
            rc.create_text(4, 14, anchor="w",
                           text=f"Algorithm: {route.get('algorithm')}   •   Cost: {route.get('cost')}   •   Steps: {len(path)-1}",
                           fill=t["accent"], font=("Consolas", 9, "bold"))
            x, y = 4, 46
            for i, node in enumerate(path):
                label = node.replace("_", " ")
                bw = len(label) * 7 + 16
                if x + bw > w - 16:
                    x = 4
                    y += 32
                col = t["success"] if i == 0 else (t["purple"] if i == len(path) - 1 else t["accent"])
                rc.create_rectangle(x, y - 11, x + bw, y + 11, fill=t["card"], outline=col, width=1.4)
                rc.create_text(x + bw / 2, y, text=label, fill=t["text"], font=("Segoe UI", 8, "bold"))
                x += bw + 16
                if i < len(path) - 1:
                    rc.create_text(x - 8, y, text="->", fill=t["text_muted"], font=("Consolas", 8, "bold"))
        else:
            rc.create_text(w // 2, 52, text="Navigation was not executed for this request.",
                           fill=t["text_dim"], font=("Segoe UI", 9))

    def _render_fol_panel(self, logic):
        t = self.theme
        for w in self.fol_panel.winfo_children():
            w.destroy()

        if logic:
            allowed = logic.get("allowed", False)
            hdr = tk.Label(
                self.fol_panel,
                text=f"DECISION: {'ALLOWED' if allowed else 'REJECTED'}  —  {logic.get('reason', '')}",
                bg=t["surface"], fg=t["success"] if allowed else t["danger"],
                font=("Segoe UI", 9, "bold"), wraplength=760, justify="left"
            )
            hdr.pack(anchor="w", pady=(0, 10))

            facts = logic.get("inferred_facts", {})
            if facts:
                grid = tk.Frame(self.fol_panel, bg=t["surface"])
                grid.pack(fill="x", pady=(0, 12))
                for idx, (fname, fval) in enumerate(facts.items()):
                    pill = tk.Frame(
                        grid, bg=t["success_bg"] if fval else t["card"], padx=10, pady=5,
                        highlightthickness=1, highlightbackground=t["success"] if fval else t["border"]
                    )
                    pill.grid(row=idx // 2, column=idx % 2, sticky="ew", padx=4, pady=3)
                    grid.columnconfigure((0, 1), weight=1)
                    tk.Label(pill, text=fname, bg=pill["bg"], fg=t["text"], font=("Consolas", 8)).pack(side="left")
                    tk.Label(
                        pill, text="TRUE" if fval else "FALSE", bg=pill["bg"],
                        fg=t["success"] if fval else t["text_dim"], font=("Consolas", 8, "bold")
                    ).pack(side="right")

        tk.Label(self.fol_panel, text="ACTIVE CAMPUS AXIOMS & POLICIES", bg=t["surface"],
                 fg=t["text_muted"], font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(4, 4))
        for rule in RULES:
            tk.Label(self.fol_panel, text=f"•  {rule}", bg=t["surface"], fg=t["text_muted"],
                     font=("Consolas", 8), anchor="w", wraplength=760, justify="left").pack(anchor="w", pady=1)

    def _render_history(self):
        t = self.theme
        for w in self.hist_list.winfo_children():
            w.destroy()
        if not self._history:
            tk.Label(self.hist_list, text="No runs yet.", bg=t["surface"],
                     fg=t["text_dim"], font=("Segoe UI", 8)).pack(anchor="w")
            return
        for idx, item in enumerate(self._history):
            ok = item.get("status") == "success"
            col = t["success"] if ok else t["danger"]
            btn = tk.Frame(
                self.hist_list, bg=t["card"], padx=8, pady=6, cursor="hand2",
                highlightthickness=1, highlightbackground=t["border"]
            )
            btn.pack(fill="x", pady=3)
            l1 = tk.Label(btn, text=f"{item.get('request_id')}  •  {'OK' if ok else 'NO'}",
                          bg=t["card"], fg=col, font=("Consolas", 8, "bold"), cursor="hand2")
            l1.pack(anchor="w")
            l2 = tk.Label(btn, text=item.get("request_type", ""), bg=t["card"],
                          fg=t["text_muted"], font=("Segoe UI", 8), cursor="hand2")
            l2.pack(anchor="w")
            for w in (btn, l1, l2):
                w.bind("<Button-1>", lambda _e, res=item: self._inspect_history_item(res))

    def _inspect_history_item(self, result):
        self._last_result = result
        rejected = result.get("status") == "rejected"
        self.pipeline_canvas.animate_execution(result.get("pipeline", []), rejected=rejected)
        self._update_kpis(result)
        self._render_overview_cards(result)
        self.campus_map.set_route(result.get("results", {}).get("route"))
        res_dict = result.get("results", {})
        self.csp_canvas.set_schedule(res_dict.get("schedule"))
        self._render_fol_panel(res_dict.get("logic"))
        self._refresh_text_output()

    # ------------------------------------------------------------------
    # Theme Switching
    # ------------------------------------------------------------------

    def toggle_theme(self):
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        self.theme = THEMES[self.theme_name]
        t = self.theme
        self.theme_btn.set_text("Dark Mode" if self.theme_name == "light" else "Light Mode")
        self._configure_ttk_styles()

        self.root.configure(bg=t["bg"])
        self.main_body.configure(bg=t["bg"])
        self.right_pane.configure(bg=t["bg"])
        self.kpi_row.configure(bg=t["bg"])
        self.tab_bar.configure(bg=t["bg"])

        # Header
        self.header.configure(bg=t["bg_alt"], highlightbackground=t["border"])
        self._emblem_img = render_brand_emblem(40, t)
        self.emblem_lbl.configure(image=self._emblem_img, bg=t["bg_alt"])
        self.title_lbl.configure(bg=t["bg_alt"], fg=t["text"])
        self.subtitle_lbl.configure(bg=t["bg_alt"], fg=t["text_muted"])
        self.presets_frame.configure(bg=t["bg_alt"])
        self.presets_lbl.configure(bg=t["bg_alt"], fg=t["text_dim"])
        self.presets_btns_row.configure(bg=t["bg_alt"])
        self.tools_frame.configure(bg=t["bg_alt"])
        for _, btn in self.preset_buttons:
            btn.apply_theme(t, t["bg_alt"])
        for btn in (self.import_btn, self.export_btn, self.theme_btn):
            btn.apply_theme(t, t["bg_alt"])

        # Sidebar
        self.sidebar.configure(bg=t["card"], highlightbackground=t["border"])
        self.sb_head.configure(bg=t["card"])
        self.sb_title.configure(bg=t["card"], fg=t["accent"])
        self.sb_sub.configure(bg=t["card"], fg=t["text_dim"])
        self.scroll_form.apply_theme(t)
        self.sb_footer.configure(bg=t["card_alt"], highlightbackground=t["border"])
        self.run_btn.apply_theme(t, t["card_alt"])
        self.clear_btn.apply_theme(t, t["card_alt"])

        for w, key in self._themed_containers:
            w.configure(bg=t[key])
        for lbl, bg_k, fg_k in self._themed_labels:
            lbl.configure(bg=t[bg_k], fg=t[fg_k])
        for btn in self.req_pills.values():
            btn.apply_theme(t, t["card"])
        for btn in self.role_pills.values():
            btn.apply_theme(t, t["card"])
        self.swap_btn.apply_theme(t, t["card"])
        for sl in self.sliders:
            sl.apply_theme(t)
        for sw in self.switches:
            sw.apply_theme(t)
        self.activities_entry.configure(
            bg=t["input_bg"], fg=t["text"], insertbackground=t["accent"],
            highlightbackground=t["border"], highlightcolor=t["accent"]
        )

        # Right workspace cards & canvases
        for card in self._themed_cards:
            card.configure(bg=t["card"], highlightbackground=t["border"])
        self.status_lbl.configure(bg=t["card"], fg=t["accent"])
        self.pipeline_canvas.apply_theme(t)

        for card, t_lbl, v_lbl, s_lbl in self.kpi_cards.values():
            card.configure(bg=t["card"], highlightbackground=t["border"])
            t_lbl.configure(bg=t["card"], fg=t["text_dim"])
            v_lbl.configure(bg=t["card"])
            s_lbl.configure(bg=t["card"], fg=t["text_muted"])

        for btn in self.tab_buttons.values():
            btn.apply_theme(t, t["bg"])
        self.tab_host.configure(bg=t["card"], highlightbackground=t["border"])

        # Overview tab
        self.tab_frames["overview"].apply_theme(t)
        self.banner_card.configure(bg=t["surface"], highlightbackground=t["border"])
        self.banner_title.configure(bg=t["surface"])
        self.banner_msg.configure(bg=t["surface"], fg=t["text"])
        for c in (self.ov_ann_card, self.ov_logic_card, self.ov_route_card, self.ov_csp_card):
            c.configure(bg=t["surface"], highlightbackground=t["border"])
        self.ov_ann_title.configure(bg=t["surface"], fg=t["accent"])
        self.ov_ann_canvas.configure(bg=t["surface"])
        self.ov_logic_title.configure(bg=t["surface"], fg=t["accent_2"])
        self.ov_logic_reason.configure(bg=t["surface"])
        self.ov_facts_frame.configure(bg=t["surface"])
        self.ov_route_head.configure(bg=t["surface"])
        self.ov_route_title.configure(bg=t["surface"], fg=t["success"])
        self.open_map_btn.apply_theme(t, t["surface"])
        self.ov_route_canvas.configure(bg=t["surface"])
        self.ov_csp_head.configure(bg=t["surface"])
        self.ov_csp_title.configure(bg=t["surface"], fg=t["purple"])
        self.open_csp_btn.apply_theme(t, t["surface"])
        self.ov_csp_list.configure(bg=t["surface"])

        # Map / ANN / CSP-FOL / Report tabs
        self.tab_frames["map"].configure(bg=t["card"])
        self.map_bar.configure(bg=t["card_alt"])
        self.map_info_lbl.configure(bg=t["card_alt"], fg=t["text_muted"])
        self.map_run_btn.apply_theme(t, t["card_alt"])
        self.campus_map.apply_theme(t)

        self.tab_frames["ann"].configure(bg=t["card"])
        self.neural_canvas.apply_theme(t)

        self.tab_frames["csp_fol"].apply_theme(t)
        self.csp_matrix_lbl.configure(bg=t["card"], fg=t["accent"])
        self.csp_canvas.apply_theme(t)
        self.fol_title_lbl.configure(bg=t["card"], fg=t["accent_2"])
        self.fol_panel.configure(bg=t["surface"], highlightbackground=t["border"])

        self.tab_frames["report"].configure(bg=t["card"])
        self.report_toolbar.configure(bg=t["card"])
        self.fmt_btn.apply_theme(t, t["card"])
        self.json_btn.apply_theme(t, t["card"])
        self.copy_btn.apply_theme(t, t["card"])
        self.txt_wrap.configure(bg=t["input_bg"], highlightbackground=t["border"])
        self.output.configure(bg=t["input_bg"], fg=t["text"], insertbackground=t["accent"])
        self.hist_panel.configure(bg=t["surface"], highlightbackground=t["border"])
        self.hist_title.configure(bg=t["surface"], fg=t["accent"])
        self.hist_list.configure(bg=t["surface"])

        self._update_kpis(self._last_result)
        self._render_overview_cards(self._last_result)
        self._render_fol_panel(self._last_result.get("results", {}).get("logic") if self._last_result else None)
        self._render_history()

    # ------------------------------------------------------------------
    # Report Formatting
    # ------------------------------------------------------------------

    def _set_output(self, text):
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)
        self.output.configure(state="disabled")

    def _format_result(self, result):
        lines = []
        status = str(result.get("status", "unknown")).upper()
        lines.extend([
            "=" * 54,
            "            SMART CAMPUS AI - REQUEST REPORT",
            "=" * 54,
            f"Status       : {status}",
            f"Request ID   : {result.get('request_id', 'N/A')}",
            f"Request Type : {result.get('request_type', 'N/A')}",
            "",
            "1. AI PIPELINE EXECUTED",
            "-" * 54,
        ])
        for index, module in enumerate(result.get("pipeline", []), start=1):
            lines.append(f"  {index}. {module}")

        results = result.get("results", {})
        lines.extend(["", "2. ANN PRIORITY PREDICTION", "-" * 54])
        perceptron = results.get("perceptron", {})
        priority = results.get("priority", {})
        if perceptron:
            lines.append(f"  Perceptron prediction : {perceptron.get('prediction', 'N/A')}")
            if perceptron.get("score") is not None:
                lines.append(f"  Perceptron score      : {perceptron.get('score')}")
        if priority:
            lines.append(f"  Final priority        : {priority.get('priority', 'N/A')}")
            for label, prob in priority.get("probabilities", {}).items():
                lines.append(f"    - {label:<12}: {float(prob) * 100:.2f}%")
        if not perceptron and not priority:
            lines.append("  ANN prediction was not part of this request.")

        lines.extend(["", "3. LOGIC / KNOWLEDGE BASE", "-" * 54])
        logic = results.get("logic", {})
        if logic:
            lines.append(f"  Request allowed : {logic.get('allowed', 'N/A')}")
            lines.append(f"  Reason          : {logic.get('reason', 'N/A')}")
            for fact, truth in logic.get("inferred_facts", {}).items():
                lines.append(f"    - {fact}: {truth}")
        else:
            lines.append("  Logic/KB result was not returned.")

        lines.extend(["", "4. CSP SCHEDULING / RESOURCE ALLOCATION", "-" * 54])
        schedule = results.get("schedule", {})
        if schedule:
            lines.append(f"  Scheduling successful : {schedule.get('success', 'N/A')}")
            for item in schedule.get("assignments", []):
                lines.append(f"    - {item.get('activity')} | Room: {item.get('room')} | Slot: {item.get('slot')}")
            if schedule.get("message"):
                lines.append(f"  Message: {schedule['message']}")
        else:
            lines.append("  Scheduling was not required or no schedule was returned.")

        lines.extend(["", "5. SEARCH & CAMPUS NAVIGATION", "-" * 54])
        route = results.get("route", {})
        if route:
            lines.append(f"  Route found : {route.get('found', 'N/A')}")
            if route.get("path"):
                lines.append("  Path        : " + " -> ".join(map(str, route["path"])))
            lines.append(f"  Algorithm   : {route.get('algorithm', 'N/A')}")
            lines.append(f"  Total cost  : {route.get('cost', 'N/A')}")
        else:
            lines.append("  Navigation was not required or no route was returned.")

        lines.extend(["", "6. FINAL RESPONSE", "-" * 54])
        lines.append(result.get("final_message", "No final message was returned."))
        lines.extend(["", "=" * 54, "END OF REQUEST REPORT", "=" * 54])
        return "\n".join(lines)


def main():
    """Create and run the Smart Campus AI desktop application."""
    _enable_dpi_awareness()
    root = tk.Tk()
    SmartCampusApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
