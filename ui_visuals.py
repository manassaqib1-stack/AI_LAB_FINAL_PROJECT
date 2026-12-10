"""Interactive AI visualization canvases for Pipeline, Campus Map, ANN, and CSP."""

import math
import tkinter as tk
from smart_campus.navigation import COORDS, WEIGHTED_EDGES
from smart_campus.logic_kb import RESTRICTED
from smart_campus.csp import ROOMS, SLOTS
from smart_campus.ann import FEATURES, CLASSES
from ui_widgets import THEMES, blend_hex


PIPELINE_STAGES = [
    ("input", "Input", "Input & Preprocessing"),
    ("router", "Router", "Request Router"),
    ("ann", "ANN Model", "ANN Priority (Perceptron + MLP)"),
    ("logic", "Logic KB", "Logic / Knowledge Base"),
    ("csp", "CSP Sched", "CSP Scheduler"),
    ("nav", "Search Nav", "Search & Navigation"),
    ("final", "Response", "Final Response Layer"),
]


class PipelineStripCanvas(tk.Canvas):
    """Animated horizontal AI pipeline visualizer showing active, skipped, and halted stages."""

    def __init__(self, parent, theme=None):
        self.theme = theme or THEMES["dark"]
        super().__init__(parent, height=74, bg=self.theme["card"], highlightthickness=0, borderwidth=0)
        self._canvas_w = 760
        self._canvas_h = 74
        self._stage_states = {key: "idle" for key, _, _ in PIPELINE_STAGES}
        self._anim_jobs = []
        self.bind("<Configure>", self._on_resize)
        self.redraw()

    def _on_resize(self, event):
        if event.width > 120:
            self._canvas_w = event.width
            self._canvas_h = event.height
            self.redraw()

    def apply_theme(self, theme):
        self.theme = theme
        self.configure(bg=theme["card"])
        self.redraw()

    def set_preview(self, request_type):
        """Show which stages will run for the currently selected request_type before execution."""
        self._cancel_anims()
        will_run = {"input", "router", "final"}
        if request_type in {"urgent_service_request", "full_service_request"}:
            will_run.add("ann")
        if request_type in {"eligibility_check", "booking_or_scheduling", "urgent_service_request", "full_service_request"}:
            will_run.add("logic")
        if request_type in {"booking_or_scheduling", "full_service_request"}:
            will_run.add("csp")
        if request_type in {"navigation_only", "full_service_request"}:
            will_run.add("nav")

        for key, _, _ in PIPELINE_STAGES:
            self._stage_states[key] = "preview" if key in will_run else "skipped"
        self.redraw()

    def animate_execution(self, executed_names, rejected=False):
        """Animate stages lighting up sequentially after pipeline execution."""
        self._cancel_anims()
        executed_set = set(executed_names or [])
        ordered_keys = []
        for key, _, full_name in PIPELINE_STAGES:
            if full_name in executed_set:
                ordered_keys.append((key, "rejected" if (rejected and key == "logic") else "done"))
            else:
                self._stage_states[key] = "halted" if rejected and key in {"csp", "nav"} else "skipped"

        for key, target in ordered_keys:
            self._stage_states[key] = "pending"
        self.redraw()

        for idx, (key, target) in enumerate(ordered_keys):
            def step(k=key, t_state=target):
                self._stage_states[k] = t_state
                self.redraw()
            self._anim_jobs.append(self.after(idx * 85, step))

    def _cancel_anims(self):
        for job in self._anim_jobs:
            try:
                self.after_cancel(job)
            except tk.TclError:
                pass
        self._anim_jobs.clear()

    def _draw_round_rect(self, x1, y1, x2, y2, r, fill, outline, width=1.5):
        pts = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return self.create_polygon(pts, smooth=True, fill=fill, outline=outline, width=width)

    def redraw(self):
        self.delete("all")
        t = self.theme
        n = len(PIPELINE_STAGES)
        pad_x = 8
        gap = 14 if self._canvas_w >= 820 else 10
        usable_w = max(360, self._canvas_w - pad_x * 2)
        box_w = (usable_w - gap * (n - 1)) / n
        box_h = 44
        cy = self._canvas_h // 2
        compact = box_w < 105

        for idx, (key, short_label, _) in enumerate(PIPELINE_STAGES):
            state = self._stage_states.get(key, "idle")
            x1 = pad_x + idx * (box_w + gap)
            x2 = x1 + box_w
            y1 = cy - box_h // 2
            y2 = cy + box_h // 2

            if state == "done":
                fill, border, fg, dot = t["success_bg"], t["success"], t["text"], t["success"]
                sub, sub_fg = "EXECUTED", t["success"]
            elif state == "rejected":
                fill, border, fg, dot = t["danger_bg"], t["danger"], t["text"], t["danger"]
                sub, sub_fg = "REJECTED", t["danger"]
            elif state == "preview":
                fill, border, fg, dot = t["accent_bg"], t["accent"], t["text"], t["accent"]
                sub, sub_fg = "QUEUED", t["accent"]
            elif state == "pending":
                fill, border, fg, dot = t["purple_bg"], t["purple"], t["text"], t["purple"]
                sub, sub_fg = "RUNNING", t["purple"]
            elif state == "halted":
                fill, border, fg, dot = t["surface"], t["danger_bg"], t["text_dim"], t["danger"]
                sub, sub_fg = "HALTED", t["danger"]
            else:
                fill, border, fg, dot = t["surface"], t["border"], t["text_dim"], t["text_dim"]
                sub, sub_fg = "SKIPPED", t["text_dim"]

            # Connector arrow to next stage
            if idx < n - 1:
                nx1 = x2 + gap
                line_col = t["success"] if state == "done" else (t["accent"] if state == "preview" else t["border"])
                self.create_line(x2 + 2, cy, nx1 - 3, cy, fill=line_col, width=2, arrow=tk.LAST, arrowshape=(7, 8, 3))

            self._draw_round_rect(x1, y1, x2, y2, 10, fill=fill, outline=border, width=1.6)
            dot_x = x1 + (7 if compact else 9)
            self.create_oval(dot_x, y1 + 11, dot_x + 6, y1 + 17, fill=dot, outline="")
            self.create_text(
                dot_x + 10, y1 + 14, text=short_label, anchor="w",
                fill=fg, font=("Segoe UI", 7 if compact else 8, "bold")
            )
            self.create_text(
                dot_x + 10, y1 + 30, text=sub, anchor="w",
                fill=sub_fg, font=("Consolas", 6 if compact else 7, "bold")
            )


class CampusMapCanvas(tk.Canvas):
    """Interactive 2D Campus Graph with hover inspection, click-to-select, and animated route tracing."""

    def __init__(self, parent, origin_var, dest_var, weighted_var, on_pick=None, theme=None):
        self.theme = theme or THEMES["dark"]
        super().__init__(parent, bg=self.theme["map_bg"], highlightthickness=0, borderwidth=0)
        self.origin_var = origin_var
        self.dest_var = dest_var
        self.weighted_var = weighted_var
        self.on_pick = on_pick

        self._canvas_w = 680
        self._canvas_h = 400
        self._route_path = []
        self._route_algo = ""
        self._route_cost = None
        self._hover_node = None
        self._pulse_t = 0.0
        self._pulse_job = None
        self._node_positions = {}

        self.bind("<Configure>", self._on_resize)
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_left_click)
        self.bind("<Button-3>", self._on_right_click)
        self.origin_var.trace_add("write", lambda *_: self.redraw())
        self.dest_var.trace_add("write", lambda *_: self.redraw())
        self.weighted_var.trace_add("write", lambda *_: self.redraw())
        self.redraw()

    def apply_theme(self, theme):
        self.theme = theme
        self.configure(bg=theme["map_bg"])
        self.redraw()

    def set_route(self, route_result):
        """Highlight computed route and start smooth animated path pulse."""
        self._stop_pulse()
        if route_result and route_result.get("found"):
            self._route_path = list(route_result.get("path", []))
            self._route_algo = route_result.get("algorithm", "")
            self._route_cost = route_result.get("cost")
            if len(self._route_path) >= 2:
                self._pulse_t = 0.0
                self._animate_pulse()
        else:
            self._route_path = []
            self._route_algo = ""
            self._route_cost = None
        self.redraw()

    def clear_route(self):
        self._stop_pulse()
        self._route_path = []
        self._route_algo = ""
        self._route_cost = None
        self.redraw()

    def _stop_pulse(self):
        if self._pulse_job:
            try:
                self.after_cancel(self._pulse_job)
            except tk.TclError:
                pass
            self._pulse_job = None

    def _animate_pulse(self):
        self._pulse_t = (self._pulse_t + 0.025) % 1.0
        self._draw_pulse_dot()
        self._pulse_job = self.after(30, self._animate_pulse)

    def _on_resize(self, event):
        if event.width > 80 and event.height > 80:
            self._canvas_w = event.width
            self._canvas_h = event.height
            self.redraw()

    def _compute_positions(self):
        pad_x, pad_y = 68, 56
        xs = [c[0] for c in COORDS.values()]
        ys = [c[1] for c in COORDS.values()]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        uw = max(120, self._canvas_w - pad_x * 2)
        uh = max(120, self._canvas_h - pad_y * 2)
        pos = {}
        for name, (gx, gy) in COORDS.items():
            nx = pad_x + ((gx - min_x) / max(1, max_x - min_x)) * uw
            # Flip y so higher y is higher on screen
            ny = pad_y + ((max_y - gy) / max(1, max_y - min_y)) * uh
            pos[name] = (nx, ny)
        self._node_positions = pos
        return pos

    def _hit_node(self, x, y):
        for name, (nx, ny) in self._node_positions.items():
            if math.hypot(x - nx, y - ny) <= 20:
                return name
        return None

    def _on_motion(self, event):
        hit = self._hit_node(event.x, event.y)
        if hit != self._hover_node:
            self._hover_node = hit
            self.configure(cursor="hand2" if hit else "")
            self.redraw()

    def _on_leave(self, _e):
        if self._hover_node is not None:
            self._hover_node = None
            self.configure(cursor="")
            self.redraw()

    def _on_left_click(self, event):
        hit = self._hit_node(event.x, event.y)
        if not hit:
            return
        if event.state & 0x0001:  # Shift+Click sets destination
            self.dest_var.set(hit)
        else:
            self.origin_var.set(hit)
        if self.on_pick:
            self.on_pick()

    def _on_right_click(self, event):
        hit = self._hit_node(event.x, event.y)
        if hit:
            self.dest_var.set(hit)
            if self.on_pick:
                self.on_pick()

    def _draw_pulse_dot(self):
        self.delete("pulse")
        if len(self._route_path) < 2 or not self._node_positions:
            return
        t = self.theme
        segs = len(self._route_path) - 1
        scaled = self._pulse_t * segs
        idx = min(segs - 1, int(scaled))
        frac = scaled - idx
        p1 = self._node_positions.get(self._route_path[idx])
        p2 = self._node_positions.get(self._route_path[idx + 1])
        if not p1 or not p2:
            return
        px = p1[0] + (p2[0] - p1[0]) * frac
        py = p1[1] + (p2[1] - p1[1]) * frac
        self.create_oval(px - 10, py - 10, px + 10, py + 10,
                         fill=blend_hex(t["map_bg"], t["accent"], 0.35), outline="", tags="pulse")
        self.create_oval(px - 5, py - 5, px + 5, py + 5,
                         fill="#ffffff", outline=t["accent"], width=2, tags="pulse")

    def redraw(self):
        self.delete("all")
        t = self.theme
        pos = self._compute_positions()

        # Subtle background coordinate grid
        step = 36
        for gx in range(0, self._canvas_w, step):
            self.create_line(gx, 0, gx, self._canvas_h, fill=t["grid_line"], width=1)
        for gy in range(0, self._canvas_h, step):
            self.create_line(0, gy, self._canvas_w, gy, fill=t["grid_line"], width=1)

        route_edges = set()
        for i in range(len(self._route_path) - 1):
            a, b = self._route_path[i], self._route_path[i + 1]
            route_edges.add((a, b))
            route_edges.add((b, a))

        weighted = self.weighted_var.get()

        # Draw edges
        for u, v, cost in WEIGHTED_EDGES:
            x1, y1 = pos[u]
            x2, y2 = pos[v]
            in_route = (u, v) in route_edges
            if in_route:
                self.create_line(x1, y1, x2, y2, fill=blend_hex(t["map_bg"], t["accent"], 0.32), width=9, capstyle="round")
                self.create_line(x1, y1, x2, y2, fill=t["accent"], width=3.2, capstyle="round")
            else:
                self.create_line(x1, y1, x2, y2, fill=t["edge"], width=1.8, capstyle="round")

            # Edge weight label pill
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            lbl = str(cost if weighted else 1)
            pill_bg = t["accent_bg"] if in_route else t["card"]
            pill_fg = t["accent"] if in_route else t["text_dim"]
            pill_border = t["accent"] if in_route else t["border"]
            self.create_oval(mx - 9, my - 9, mx + 9, my + 9, fill=pill_bg, outline=pill_border, width=1)
            self.create_text(mx, my, text=lbl, fill=pill_fg, font=("Consolas", 7, "bold"))

        origin = self.origin_var.get()
        dest = self.dest_var.get()
        route_set = set(self._route_path)

        # Draw nodes
        for name, (nx, ny) in pos.items():
            is_origin = name == origin
            is_dest = name == dest
            is_on_route = name in route_set
            is_hover = name == self._hover_node
            is_restricted = name in RESTRICTED

            r = 14 if (is_origin or is_dest or is_hover) else 11
            if is_origin:
                halo, fill, outline = t["success"], t["success_bg"], t["success"]
            elif is_dest:
                halo, fill, outline = t["purple"], t["purple_bg"], t["purple"]
            elif is_on_route:
                halo, fill, outline = t["accent"], t["accent_bg"], t["accent"]
            elif is_restricted:
                halo, fill, outline = None, t["warning_bg"], t["warning"]
            else:
                halo, fill, outline = None, t["node_bg"], t["border_bright"]

            if halo or is_hover:
                hr = r + 5
                hc = halo or t["accent"]
                self.create_oval(nx - hr, ny - hr, nx + hr, ny + hr,
                                 fill=blend_hex(t["map_bg"], hc, 0.28), outline="")

            self.create_oval(nx - r, ny - r, nx + r, ny + r, fill=fill, outline=outline, width=2.2)

            # Icon / badge inside node
            tag = "S" if is_origin else ("D" if is_dest else ("!" if is_restricted else ""))
            if tag:
                self.create_text(nx, ny, text=tag, fill=outline, font=("Segoe UI", 8, "bold"))
            else:
                self.create_oval(nx - 3.5, ny - 3.5, nx + 3.5, ny + 3.5, fill=outline, outline="")

            # Label pill (smart placement so adjacent Bus_Stop / Medical_Center never collide)
            display = name.replace("_", " ")
            ly = ny - r - 12 if name == "Bus_Stop" else ny + r + 12
            tw = len(display) * 7 + 14
            self.create_rectangle(
                nx - tw / 2, ly - 8, nx + tw / 2, ly + 8,
                fill=t["card"], outline=outline if (is_origin or is_dest or is_on_route) else t["border"], width=1
            )
            self.create_text(
                nx, ly, text=display,
                fill=t["text"] if (is_origin or is_dest or is_on_route or is_hover) else t["text_muted"],
                font=("Segoe UI", 8, "bold" if (is_origin or is_dest or is_on_route) else "normal")
            )

        # Top-left HUD legend
        self.create_rectangle(10, 10, 290, 56, fill=t["card"], outline=t["border"], width=1)
        self.create_text(20, 23, anchor="w", text="CAMPUS GRAPH  (Left-Click: Origin  •  Right-Click: Dest)",
                         fill=t["accent"], font=("Segoe UI", 8, "bold"))
        if self._route_path:
            summary = f"{self._route_algo} Route • Cost: {self._route_cost} • {len(self._route_path)} nodes"
            self.create_text(20, 41, anchor="w", text=summary, fill=t["success"], font=("Consolas", 8, "bold"))
        else:
            mode_txt = "Weighted Graph (A* / UCS)" if weighted else "Unweighted Graph (BFS)"
            self.create_text(20, 41, anchor="w", text=f"Mode: {mode_txt} • 13 Nodes / 20 Edges",
                             fill=t["text_muted"], font=("Segoe UI", 8))

        # Hover tooltip
        if self._hover_node and self._hover_node in pos:
            hx, hy = pos[self._hover_node]
            gx, gy = COORDS[self._hover_node]
            neighbors = [f"{v if u == self._hover_node else u}({c})"
                         for u, v, c in WEIGHTED_EDGES if u == self._hover_node or v == self._hover_node]
            policy = "Restricted: Instructor / Staff only" if self._hover_node in RESTRICTED else (
                "FOL Lab Policy: Enrolled/Instructor/Staff" if self._hover_node == "AI_Lab" else "Open Campus Access"
            )
            tx = min(self._canvas_w - 220, max(12, hx + 18))
            ty = max(64, min(self._canvas_h - 68, hy - 28))
            self.create_rectangle(tx, ty, tx + 210, ty + 58, fill=t["card_alt"], outline=t["accent"], width=1.4)
            self.create_text(tx + 10, ty + 14, anchor="w", text=f"{self._hover_node}  ({gx}, {gy})",
                             fill=t["text"], font=("Segoe UI", 8, "bold"))
            self.create_text(tx + 10, ty + 30, anchor="w", text=policy,
                             fill=t["warning"] if self._hover_node in RESTRICTED else t["success"], font=("Segoe UI", 7))
            self.create_text(tx + 10, ty + 45, anchor="w", text="Links: " + ", ".join(neighbors[:3]),
                             fill=t["text_muted"], font=("Consolas", 7))

        if self._route_path:
            self._draw_pulse_dot()


class NeuralNetCanvas(tk.Canvas):
    """Live Perceptron threshold gauge + 7-4-4-4 MLP neural architecture visualizer."""

    def __init__(self, parent, theme=None):
        self.theme = theme or THEMES["dark"]
        super().__init__(parent, bg=self.theme["map_bg"], highlightthickness=0, borderwidth=0)
        self._canvas_w = 680
        self._canvas_h = 400
        self._features = [0.25, 1.0, 0.8, 0.9, 0.5, 0.3, 1.0]
        self._perceptron = {}
        self._priority = {}
        self._is_preview = True
        self.bind("<Configure>", self._on_resize)
        self.redraw()

    def apply_theme(self, theme):
        self.theme = theme
        self.configure(bg=theme["map_bg"])
        self.redraw()

    def update_state(self, features, perceptron=None, priority=None, is_preview=False):
        self._features = list(features or [0.0] * 7)
        self._perceptron = perceptron or {}
        self._priority = priority or {}
        self._is_preview = is_preview
        self.redraw()

    def _on_resize(self, event):
        if event.width > 80 and event.height > 80:
            self._canvas_w = event.width
            self._canvas_h = event.height
            self.redraw()

    def redraw(self):
        self.delete("all")
        t = self.theme

        # Top Perceptron threshold card
        pad = 16
        card_h = 74
        self.create_rectangle(pad, pad, self._canvas_w - pad, pad + card_h, fill=t["card"], outline=t["border"], width=1)
        self.create_text(pad + 14, pad + 18, anchor="w", text="PERCEPTRON CLASSIFIER",
                         fill=t["accent"], font=("Segoe UI", 9, "bold"))

        score = self._perceptron.get("score")
        pred = self._perceptron.get("prediction")
        if score is not None:
            is_urgent = pred == "Urgent"
            badge_col = t["danger"] if is_urgent else t["success"]
            self.create_text(self._canvas_w - pad - 14, pad + 18, anchor="e",
                             text=f"{pred.upper()}  (score {score:.4f} ≥ 0.50)",
                             fill=badge_col, font=("Consolas", 9, "bold"))
            bar_x0, bar_x1 = pad + 14, self._canvas_w - pad - 14
            bar_y = pad + 50
            self.create_line(bar_x0, bar_y, bar_x1, bar_y, fill=t["border"], width=8, capstyle="round")
            # Map score in [-0.5, 2.0] to bar
            norm = max(0.0, min(1.0, (float(score) + 0.5) / 2.5))
            thresh_x = bar_x0 + ((0.5 + 0.5) / 2.5) * (bar_x1 - bar_x0)
            fill_x = bar_x0 + norm * (bar_x1 - bar_x0)
            self.create_line(bar_x0, bar_y, fill_x, bar_y, fill=badge_col, width=8, capstyle="round")
            self.create_line(thresh_x, bar_y - 9, thresh_x, bar_y + 9, fill=t["warning"], width=2)
            self.create_text(thresh_x, bar_y - 14, text="0.50", fill=t["warning"], font=("Consolas", 7, "bold"))
        else:
            msg = "Live feature preview active — run Full Service or Urgent Service to evaluate Perceptron + MLP."
            self.create_text(pad + 14, pad + 44, anchor="w", text=msg, fill=t["text_muted"], font=("Segoe UI", 9))

        # MLP 7 -> 4 -> 4 -> 4 Diagram
        top_y = pad + card_h + 16
        bot_y = self._canvas_h - pad
        self.create_rectangle(pad, top_y, self._canvas_w - pad, bot_y, fill=t["card"], outline=t["border"], width=1)
        header_txt = "MULTILAYER PERCEPTRON  (7 Inputs  →  Hidden 4  →  Hidden 4  →  4 Priority Classes)"
        self.create_text(pad + 14, top_y + 18, anchor="w", text=header_txt,
                         fill=t["accent_2"], font=("Segoe UI", 9, "bold"))

        layer_sizes = [7, 4, 4, 4]
        x_fracs = [0.22, 0.45, 0.65, 0.84]
        usable_w = self._canvas_w - pad * 2
        net_top = top_y + 42
        net_bot = bot_y - 24
        net_h = max(140, net_bot - net_top)

        positions = []
        for li, count in enumerate(layer_sizes):
            lx = pad + x_fracs[li] * usable_w
            pts = []
            for ni in range(count):
                ly = net_top + ((ni + 0.5) / count) * net_h
                pts.append((lx, ly))
            positions.append(pts)

        # Synaptic connections
        probs = self._priority.get("probabilities", {})
        winner = self._priority.get("priority", "")

        for li in range(len(positions) - 1):
            for idx_a, (x1, y1) in enumerate(positions[li]):
                val_a = self._features[idx_a] if li == 0 and idx_a < len(self._features) else 0.55
                for idx_b, (x2, y2) in enumerate(positions[li + 1]):
                    active_edge = (li == 0 and val_a >= 0.5) or (li == 2 and probs and CLASSES[idx_b] == winner)
                    col = t["accent"] if active_edge else t["border"]
                    w = 1.6 if active_edge else 1.0
                    self.create_line(x1, y1, x2, y2, fill=col, width=w)

        # Input Layer (7 nodes + live labels)
        feat_names = ["Role", "Req Type", "Severity", "Time Sens.", "Crowd", "Distance", "Eligible"]
        for i, (nx, ny) in enumerate(positions[0]):
            val = self._features[i] if i < len(self._features) else 0.0
            r = 10
            node_col = blend_hex(t["surface"], t["accent"], val)
            self.create_oval(nx - r, ny - r, nx + r, ny + r, fill=node_col, outline=t["accent"], width=1.6)
            self.create_text(nx - 16, ny, anchor="e", text=f"{feat_names[i]} ({val:.2f})",
                             fill=t["text_muted"], font=("Consolas", 8))

        # Hidden Layers
        for li, label in [(1, "H1 (Sigmoid)"), (2, "H2 (Sigmoid)")]:
            hx = positions[li][0][0]
            self.create_text(hx, net_bot + 10, text=label, fill=t["text_dim"], font=("Segoe UI", 8))
            for nx, ny in positions[li]:
                r = 12
                self.create_oval(nx - r, ny - r, nx + r, ny + r,
                                 fill=t["accent_bg"], outline=t["accent_2"], width=1.8)
                self.create_text(nx, ny, text="σ", fill=t["accent_2"], font=("Segoe UI", 9, "bold"))

        # Output Layer (4 classes + probability bars)
        ox = positions[3][0][0]
        self.create_text(ox, net_bot + 10, text="Softmax Output", fill=t["text_dim"], font=("Segoe UI", 8))
        class_colors = {
            "Critical": t["danger"],
            "High": t["warning"],
            "Normal": t["accent"],
            "Low": t["success"],
        }
        for i, (nx, ny) in enumerate(positions[3]):
            cls_name = CLASSES[i]
            prob = float(probs.get(cls_name, 0.0)) if probs else 0.0
            is_win = cls_name == winner and bool(probs)
            col = class_colors.get(cls_name, t["accent"])
            r = 14 if is_win else 11
            if is_win:
                self.create_oval(nx - r - 5, ny - r - 5, nx + r + 5, ny + r + 5,
                                 fill=blend_hex(t["card"], col, 0.28), outline="")
            self.create_oval(nx - r, ny - r, nx + r, ny + r,
                             fill=blend_hex(t["card"], col, 0.25 if is_win else 0.08),
                             outline=col, width=2.2 if is_win else 1.4)

            # Label + bar on right
            bx = nx + 20
            bar_w = max(48, self._canvas_w - pad - bx - 16)
            pct_txt = f"{cls_name:<8} {prob * 100:5.1f}%" if probs else f"{cls_name:<8}  --"
            self.create_text(bx, ny - 9, anchor="w", text=pct_txt,
                             fill=col if is_win else t["text_muted"],
                             font=("Consolas", 8, "bold" if is_win else "normal"))
            self.create_line(bx, ny + 6, bx + bar_w, ny + 6, fill=t["border"], width=6, capstyle="round")
            if probs and prob > 0:
                self.create_line(bx, ny + 6, bx + bar_w * prob, ny + 6, fill=col, width=6, capstyle="round")


class CspTimetableCanvas(tk.Canvas):
    """Visual CSP Time-Slot x Room Matrix displaying conflict-free scheduled assignments."""

    def __init__(self, parent, theme=None):
        self.theme = theme or THEMES["dark"]
        super().__init__(parent, height=230, bg=self.theme["card"], highlightthickness=0, borderwidth=0)
        self._canvas_w = 640
        self._canvas_h = 230
        self._schedule = {}
        self.bind("<Configure>", self._on_resize)
        self.redraw()

    def apply_theme(self, theme):
        self.theme = theme
        self.configure(bg=theme["card"])
        self.redraw()

    def set_schedule(self, schedule):
        self._schedule = schedule or {}
        self.redraw()

    def _on_resize(self, event):
        if event.width > 120 and event.height > 100:
            self._canvas_w = event.width
            self._canvas_h = event.height
            self.redraw()

    def redraw(self):
        self.delete("all")
        t = self.theme
        pad_l, pad_t, pad_r, pad_b = 76, 42, 16, 16
        cols = len(ROOMS)
        rows = len(SLOTS)
        grid_w = max(200, self._canvas_w - pad_l - pad_r)
        grid_h = max(120, self._canvas_h - pad_t - pad_b)
        cw = grid_w / cols
        rh = grid_h / rows

        # Column headers (Rooms)
        for c, room in enumerate(ROOMS):
            cx = pad_l + (c + 0.5) * cw
            self.create_text(cx, pad_t - 18, text=room.replace("_", " "),
                             fill=t["accent"], font=("Segoe UI", 9, "bold"))

        # Row headers (Slots) + cells
        assignments = self._schedule.get("assignments", []) if self._schedule else []
        cell_map = {(a.get("slot"), a.get("room")): a.get("activity") for a in assignments}
        palette = [t["accent"], t["purple"], t["success"], t["warning"]]

        for r, slot in enumerate(SLOTS):
            ry = pad_t + r * rh
            self.create_text(pad_l - 12, ry + rh / 2, anchor="e", text=slot,
                             fill=t["text_muted"], font=("Consolas", 9, "bold"))
            for c, room in enumerate(ROOMS):
                rx = pad_l + c * cw
                x1, y1 = rx + 4, ry + 4
                x2, y2 = rx + cw - 4, ry + rh - 4
                act = cell_map.get((slot, room))
                if act:
                    idx = sum(ord(ch) for ch in act) % len(palette)
                    col = palette[idx]
                    self.create_rectangle(x1, y1, x2, y2, fill=blend_hex(t["card"], col, 0.22),
                                          outline=col, width=1.8)
                    self.create_text((x1 + x2) / 2, (y1 + y2) / 2 - 6,
                                     text=act.replace("_", " "), fill=t["text"], font=("Segoe UI", 9, "bold"))
                    self.create_text((x1 + x2) / 2, (y1 + y2) / 2 + 10,
                                     text=f"{slot} • {room}", fill=col, font=("Consolas", 7))
                else:
                    self.create_rectangle(x1, y1, x2, y2, fill=t["surface"], outline=t["border"], width=1)
                    self.create_text((x1 + x2) / 2, (y1 + y2) / 2, text="Available",
                                     fill=t["text_dim"], font=("Segoe UI", 8))
