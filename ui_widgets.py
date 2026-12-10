"""Custom anti-aliased Tkinter + Pillow widgets and dual-theme palette."""

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageDraw, ImageTk


THEMES = {
    "dark": {
        "name": "dark",
        "bg": "#070b14",
        "bg_alt": "#0b1120",
        "card": "#11192c",
        "card_alt": "#152038",
        "card_hover": "#1a2845",
        "surface": "#0d1424",
        "input_bg": "#0a101d",
        "border": "#1e2d4a",
        "border_bright": "#334b7a",
        "text": "#f1f5f9",
        "text_muted": "#94a3b8",
        "text_dim": "#64748b",
        "accent": "#38bdf8",
        "accent_2": "#818cf8",
        "accent_dark": "#0284c7",
        "accent_bg": "#0f2942",
        "success": "#10b981",
        "success_bg": "#092920",
        "warning": "#f59e0b",
        "warning_bg": "#2b1d08",
        "danger": "#f43f5e",
        "danger_bg": "#2e101c",
        "purple": "#a855f7",
        "purple_bg": "#241236",
        "map_bg": "#080e1a",
        "grid_line": "#121d33",
        "edge": "#273a5e",
        "node_bg": "#15213a",
        "scroll_trough": "#0b1120",
        "scroll_thumb": "#243554",
    },
    "light": {
        "name": "light",
        "bg": "#edf2f8",
        "bg_alt": "#ffffff",
        "card": "#ffffff",
        "card_alt": "#f8fafd",
        "card_hover": "#f1f5f9",
        "surface": "#f3f6fb",
        "input_bg": "#f8fafc",
        "border": "#d6e0ec",
        "border_bright": "#aec1d9",
        "text": "#0f172a",
        "text_muted": "#475569",
        "text_dim": "#64748b",
        "accent": "#0284c7",
        "accent_2": "#4f46e5",
        "accent_dark": "#0369a1",
        "accent_bg": "#e0f2fe",
        "success": "#059669",
        "success_bg": "#d1fae5",
        "warning": "#d97706",
        "warning_bg": "#fef3c7",
        "danger": "#e11d48",
        "danger_bg": "#ffe4e6",
        "purple": "#7c3aed",
        "purple_bg": "#ede9fe",
        "map_bg": "#f6f9fd",
        "grid_line": "#e4ecf5",
        "edge": "#cbd8e8",
        "node_bg": "#ffffff",
        "scroll_trough": "#edf2f8",
        "scroll_thumb": "#c2d0e2",
    },
}


def hex_to_rgb(color):
    """Convert #RRGGBB hex string to an (R, G, B) tuple."""
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def blend_hex(c1, c2, t):
    """Linearly interpolate between two #RRGGBB colors by t in [0, 1]."""
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


def render_rounded_pill(width, height, radius, fill, outline=None, outline_width=1,
                        bg_color="#000000", gradient_to=None, scale=3):
    """Render an anti-aliased rounded rectangle (optionally gradient-filled) via Pillow."""
    w, h = max(4, int(width)), max(4, int(height))
    sw, sh = w * scale, h * scale
    sr = min(int(radius * scale), min(sw, sh) // 2)
    img = Image.new("RGBA", (sw, sh), hex_to_rgb(bg_color) + (255,))
    mask = Image.new("L", (sw, sh), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle((0, 0, sw - 1, sh - 1), radius=sr, fill=255)

    if gradient_to:
        grad = Image.new("RGBA", (sw, sh))
        gdraw = ImageDraw.Draw(grad)
        r1, g1, b1 = hex_to_rgb(fill)
        r2, g2, b2 = hex_to_rgb(gradient_to)
        for x in range(sw):
            t = x / max(1, sw - 1)
            col = (int(r1 + (r2 - r1) * t), int(g1 + (g2 - g1) * t), int(b1 + (b2 - b1) * t), 255)
            gdraw.line([(x, 0), (x, sh)], fill=col)
        fill_layer = grad
    else:
        fill_layer = Image.new("RGBA", (sw, sh), hex_to_rgb(fill) + (255,))

    img.paste(fill_layer, (0, 0), mask)

    if outline and outline_width > 0:
        draw = ImageDraw.Draw(img)
        ow = max(1, int(outline_width * scale))
        inset = ow // 2
        draw.rounded_rectangle(
            (inset, inset, sw - 1 - inset, sh - 1 - inset),
            radius=max(1, sr - inset),
            outline=hex_to_rgb(outline) + (255,),
            width=ow,
        )

    img = img.resize((w, h), Image.Resampling.LANCZOS)
    return ImageTk.PhotoImage(img)


def render_brand_emblem(size, theme):
    """Render a crisp anti-aliased AI neural-hex emblem for the app header."""
    scale = 4
    s = size * scale
    img = Image.new("RGBA", (s, s), hex_to_rgb(theme["bg_alt"]) + (255,))
    draw = ImageDraw.Draw(img)

    # Rounded square badge with gradient feel
    r = int(s * 0.26)
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, s - 1, s - 1), radius=r, fill=255)

    grad = Image.new("RGBA", (s, s))
    gdraw = ImageDraw.Draw(grad)
    r1, g1, b1 = hex_to_rgb(theme["accent"])
    r2, g2, b2 = hex_to_rgb(theme["accent_2"])
    for y in range(s):
        t = y / max(1, s - 1)
        col = (int(r1 + (r2 - r1) * t), int(g1 + (g2 - g1) * t), int(b1 + (b2 - b1) * t), 255)
        gdraw.line([(0, y), (s, y)], fill=col)
    img.paste(grad, (0, 0), mask)
    draw = ImageDraw.Draw(img)

    # Neural nodes + edges inside emblem
    nodes = [
        (s * 0.27, s * 0.30),
        (s * 0.27, s * 0.70),
        (s * 0.52, s * 0.50),
        (s * 0.74, s * 0.30),
        (s * 0.74, s * 0.70),
    ]
    edges = [(0, 2), (1, 2), (2, 3), (2, 4), (0, 3), (1, 4)]
    lw = max(2, int(s * 0.045))
    for i, j in edges:
        draw.line([nodes[i], nodes[j]], fill=(255, 255, 255, 195), width=lw)

    nr = s * 0.085
    for x, y in nodes:
        draw.ellipse((x - nr, y - nr, x + nr, y + nr), fill=(255, 255, 255, 255))

    img = img.resize((size, size), Image.Resampling.LANCZOS)
    return ImageTk.PhotoImage(img)


class PillButton(tk.Canvas):
    """Anti-aliased rounded pill button with hover states and optional gradient."""

    def __init__(self, parent, text, command=None, width=140, height=36, radius=10,
                 variant="secondary", font=("Segoe UI", 9, "bold"), theme=None, parent_bg=None):
        self.theme = theme or THEMES["dark"]
        self._parent_bg = parent_bg or self.theme["card"]
        super().__init__(
            parent, width=width, height=height,
            bg=self._parent_bg, highlightthickness=0, borderwidth=0, cursor="hand2"
        )
        self._text = text
        self._command = command
        self._btn_w = width
        self._btn_h = height
        self._radius = radius
        self._variant = variant
        self._font = font
        self._hover = False
        self._pressed = False
        self._active = False
        self._photo = None

        self.bind("<Configure>", self._on_resize)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.redraw()

    def set_text(self, text):
        self._text = text
        self.redraw()

    def set_active(self, active):
        self._active = bool(active)
        self.redraw()

    def apply_theme(self, theme, parent_bg=None):
        self.theme = theme
        if parent_bg is not None:
            self._parent_bg = parent_bg
        self.configure(bg=self._parent_bg)
        self.redraw()

    def _on_resize(self, event):
        if event.width > 8 and event.height > 8:
            if abs(event.width - self._btn_w) > 1 or abs(event.height - self._btn_h) > 1:
                self._btn_w = event.width
                self._btn_h = event.height
                self.redraw()

    def _on_enter(self, _e):
        self._hover = True
        self.redraw()

    def _on_leave(self, _e):
        self._hover = False
        self._pressed = False
        self.redraw()

    def _on_press(self, _e):
        self._pressed = True
        self.redraw()

    def _on_release(self, event):
        was_pressed = self._pressed
        self._pressed = False
        self.redraw()
        if was_pressed and 0 <= event.x <= self._btn_w and 0 <= event.y <= self._btn_h:
            if self._command:
                self._command()

    def _colors(self):
        t = self.theme
        if self._variant == "primary":
            c1 = t["accent"] if not self._hover else blend_hex(t["accent"], "#ffffff", 0.14)
            c2 = t["accent_2"] if not self._hover else blend_hex(t["accent_2"], "#ffffff", 0.14)
            if self._pressed:
                c1 = blend_hex(t["accent"], "#000000", 0.12)
                c2 = blend_hex(t["accent_2"], "#000000", 0.12)
            return c1, c2, None, "#ffffff"
        if self._variant == "pill":
            if self._active:
                c1 = t["accent_bg"]
                outline = t["accent"]
                fg = t["accent"] if t["name"] == "dark" else t["accent_dark"]
            else:
                c1 = t["card_hover"] if self._hover else t["surface"]
                outline = t["border_bright"] if self._hover else t["border"]
                fg = t["text"] if self._hover else t["text_muted"]
            return c1, None, outline, fg
        if self._variant == "danger":
            c1 = t["danger_bg"] if not self._hover else blend_hex(t["danger_bg"], t["danger"], 0.25)
            return c1, None, t["danger"], t["danger"]
        # secondary / chip
        c1 = t["card_hover"] if self._hover else t["surface"]
        if self._pressed:
            c1 = t["border"]
        outline = t["accent"] if self._hover else t["border"]
        fg = t["text"]
        return c1, None, outline, fg

    def redraw(self):
        self.delete("all")
        fill, grad, outline, fg = self._colors()
        self._photo = render_rounded_pill(
            self._btn_w, self._btn_h, self._radius, fill=fill, outline=outline,
            outline_width=1.2 if (outline and self._active) else 1.0,
            bg_color=self._parent_bg, gradient_to=grad, scale=3
        )
        self.create_image(0, 0, anchor="nw", image=self._photo)
        self.create_text(self._btn_w // 2, self._btn_h // 2, text=self._text, fill=fg, font=self._font)


class ToggleSwitch(tk.Frame):
    """Sleek animated toggle switch row bound to a tk.BooleanVar."""

    def __init__(self, parent, label, variable, theme=None, subtitle=None, on_change=None):
        self.theme = theme or THEMES["dark"]
        super().__init__(parent, bg=self.theme["card"], cursor="hand2")
        self.variable = variable
        self.on_change = on_change
        self._anim_pos = 1.0 if variable.get() else 0.0
        self._anim_job = None

        self.columnconfigure(0, weight=1)
        text_frame = tk.Frame(self, bg=self.theme["card"], cursor="hand2")
        text_frame.grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.text_frame = text_frame

        self.label_widget = tk.Label(
            text_frame, text=label, bg=self.theme["card"], fg=self.theme["text"],
            font=("Segoe UI", 9, "bold" if subtitle else "normal"), anchor="w", cursor="hand2"
        )
        self.label_widget.pack(anchor="w")

        self.sub_widget = None
        if subtitle:
            self.sub_widget = tk.Label(
                text_frame, text=subtitle, bg=self.theme["card"], fg=self.theme["text_dim"],
                font=("Segoe UI", 8), anchor="w", cursor="hand2"
            )
            self.sub_widget.pack(anchor="w")

        self.switch_w, self.switch_h = 44, 24
        self.canvas = tk.Canvas(
            self, width=self.switch_w, height=self.switch_h,
            bg=self.theme["card"], highlightthickness=0, borderwidth=0, cursor="hand2"
        )
        self.canvas.grid(row=0, column=1, sticky="e")

        for w in (self, text_frame, self.label_widget, self.canvas):
            w.bind("<Button-1>", self._toggle)
        if self.sub_widget:
            self.sub_widget.bind("<Button-1>", self._toggle)

        self.variable.trace_add("write", lambda *_: self._sync_to_var())
        self._draw_switch()

    def _toggle(self, _event=None):
        self.variable.set(not self.variable.get())
        if self.on_change:
            self.on_change()

    def _sync_to_var(self):
        target = 1.0 if self.variable.get() else 0.0
        self._animate_to(target)

    def _animate_to(self, target):
        if self._anim_job:
            self.after_cancel(self._anim_job)
            self._anim_job = None
        diff = target - self._anim_pos
        if abs(diff) < 0.08:
            self._anim_pos = target
            self._draw_switch()
            return
        self._anim_pos += diff * 0.42
        self._draw_switch()
        self._anim_job = self.after(16, lambda: self._animate_to(target))

    def _draw_switch(self):
        self.canvas.delete("all")
        t = self.theme
        track_color = blend_hex(t["border_bright"], t["accent"], self._anim_pos)
        self._track_img = render_rounded_pill(
            self.switch_w, self.switch_h, self.switch_h // 2,
            fill=track_color, outline=None, bg_color=t["card"], scale=3
        )
        self.canvas.create_image(0, 0, anchor="nw", image=self._track_img)

        pad = 3
        d = self.switch_h - pad * 2
        x = pad + self._anim_pos * (self.switch_w - d - pad * 2)
        self.canvas.create_oval(x, pad, x + d, pad + d, fill="#ffffff", outline="")

    def apply_theme(self, theme):
        self.theme = theme
        bg = theme["card"]
        self.configure(bg=bg)
        self.text_frame.configure(bg=bg)
        self.label_widget.configure(bg=bg, fg=theme["text"])
        if self.sub_widget:
            self.sub_widget.configure(bg=bg, fg=theme["text_dim"])
        self.canvas.configure(bg=bg)
        self._draw_switch()


class ModernSlider(tk.Frame):
    """Interactive color-coded slider with live value pill bound to a StringVar."""

    def __init__(self, parent, label, variable, min_val=0, max_val=10, theme=None, on_change=None):
        self.theme = theme or THEMES["dark"]
        super().__init__(parent, bg=self.theme["card"])
        self.variable = variable
        self.min_val = min_val
        self.max_val = max_val
        self.on_change = on_change
        self._slider_w = 240

        self.columnconfigure(0, weight=1)
        top = tk.Frame(self, bg=self.theme["card"])
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(0, weight=1)
        self.top = top

        self.lbl = tk.Label(
            top, text=label, bg=self.theme["card"], fg=self.theme["text_muted"],
            font=("Segoe UI", 9), anchor="w"
        )
        self.lbl.grid(row=0, column=0, sticky="w")

        self.val_badge = tk.Label(
            top, text=self.variable.get(), bg=self.theme["accent_bg"], fg=self.theme["accent"],
            font=("Consolas", 9, "bold"), padx=7, pady=1
        )
        self.val_badge.grid(row=0, column=1, sticky="e")

        self.canvas = tk.Canvas(
            self, height=22, bg=self.theme["card"], highlightthickness=0, borderwidth=0, cursor="hand2"
        )
        self.canvas.grid(row=1, column=0, sticky="ew", pady=(2, 0))
        self.canvas.bind("<Configure>", self._on_resize)
        self.canvas.bind("<Button-1>", self._on_drag)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.variable.trace_add("write", lambda *_: self._redraw())
        self._redraw()

    def _current_ratio(self):
        try:
            v = float(self.variable.get())
        except (ValueError, TypeError):
            v = self.min_val
        v = max(self.min_val, min(self.max_val, v))
        return (v - self.min_val) / max(1e-6, self.max_val - self.min_val), v

    def _color_for_ratio(self, r):
        t = self.theme
        if r >= 0.75:
            return t["danger"], t["danger_bg"]
        if r >= 0.45:
            return t["warning"], t["warning_bg"]
        return t["success"], t["success_bg"]

    def _on_resize(self, event):
        if event.width > 20:
            self._slider_w = event.width
            self._redraw()

    def _on_drag(self, event):
        pad = 9
        usable = max(1, self._slider_w - pad * 2)
        ratio = max(0.0, min(1.0, (event.x - pad) / usable))
        val = int(round(self.min_val + ratio * (self.max_val - self.min_val)))
        self.variable.set(str(val))
        if self.on_change:
            self.on_change()

    def _redraw(self):
        self.canvas.delete("all")
        t = self.theme
        ratio, val = self._current_ratio()
        accent_fg, accent_bg = self._color_for_ratio(ratio)
        self.val_badge.configure(text=f"{int(val)}/{self.max_val}", fg=accent_fg, bg=accent_bg)

        pad = 9
        cy = 11
        x0, x1 = pad, max(pad + 10, self._slider_w - pad)
        fill_x = x0 + ratio * (x1 - x0)

        self.canvas.create_line(x0, cy, x1, cy, fill=t["border"], width=6, capstyle="round")
        if fill_x > x0:
            self.canvas.create_line(x0, cy, fill_x, cy, fill=accent_fg, width=6, capstyle="round")
        r = 7
        self.canvas.create_oval(fill_x - r - 2, cy - r - 2, fill_x + r + 2, cy + r + 2,
                                fill=t["card"], outline="")
        self.canvas.create_oval(fill_x - r, cy - r, fill_x + r, cy + r,
                                fill="#ffffff", outline=accent_fg, width=2)

    def apply_theme(self, theme):
        self.theme = theme
        bg = theme["card"]
        self.configure(bg=bg)
        self.top.configure(bg=bg)
        self.lbl.configure(bg=bg, fg=theme["text_muted"])
        self.canvas.configure(bg=bg)
        self._redraw()


class ScrollableFrame(tk.Frame):
    """Mousewheel-scrollable container with clean themed scrollbar."""

    def __init__(self, parent, theme=None, bg_key="card"):
        self.theme = theme or THEMES["dark"]
        self._bg_key = bg_key
        bg = self.theme[bg_key]
        super().__init__(parent, bg=bg)

        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, borderwidth=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns")

        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")

        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind("<Enter>", self._bind_wheel)
        self.canvas.bind("<Leave>", self._unbind_wheel)

    def _on_inner_configure(self, _e=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfigure(self._win_id, width=event.width)

    def _bind_wheel(self, _e=None):
        self.canvas.bind_all("<MouseWheel>", self._on_wheel)
        self.canvas.bind_all("<Button-4>", self._on_wheel_linux)
        self.canvas.bind_all("<Button-5>", self._on_wheel_linux)

    def _unbind_wheel(self, _e=None):
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _on_wheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def _on_wheel_linux(self, event):
        self.canvas.yview_scroll(-1 if event.num == 4 else 1, "units")

    def apply_theme(self, theme):
        self.theme = theme
        bg = theme[self._bg_key]
        self.configure(bg=bg)
        self.canvas.configure(bg=bg)
        self.inner.configure(bg=bg)
