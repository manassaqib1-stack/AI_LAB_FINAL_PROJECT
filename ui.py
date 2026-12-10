"""Scrollable, responsive Tkinter GUI for the Smart Campus AI system."""

import json
import tkinter as tk
from tkinter import ttk, messagebox

from smart_campus.router import route_request
from smart_campus.logic_kb import CAMPUS_NODES


REQUEST_OPTIONS = {
    "Eligibility": "eligibility_check",
    "Navigation": "navigation_only",
    "Scheduling": "booking_or_scheduling",
    "Booking": "booking_or_scheduling",
    "Urgent Service": "urgent_service_request",
    "Full Service": "full_service_request",
}


class SmartCampusApp:
    """Display a scrollable request form beside a resizable system-response panel."""

    def __init__(self, root):
        """Initialize the application window, styles, variables and interface."""
        self.root = root
        self.root.title("Smart Campus AI | Decision Support & Automation")
        self.root.geometry("1180x820")
        self.root.minsize(820, 600)
        self.root.configure(bg="#eef2f7")

        self._create_variables()
        self._configure_styles()
        self._build_interface()

    def _create_variables(self):
        """Create Tk variables used by the request form."""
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
        self.status = tk.StringVar(value="Ready. Select a request type and submit your request.")

    def _configure_styles(self):
        """Set consistent colors, fonts and control spacing."""
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#eef2f7")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("TLabel", background="#eef2f7", foreground="#182334",
                        font=("Segoe UI", 10))
        style.configure("Title.TLabel", background="#eef2f7", foreground="#142d4e",
                        font=("Segoe UI", 23, "bold"))
        style.configure("Subtitle.TLabel", background="#eef2f7", foreground="#64748b",
                        font=("Segoe UI", 10))
        style.configure("CardTitle.TLabel", background="#ffffff", foreground="#142d4e",
                        font=("Segoe UI", 13, "bold"))
        style.configure("Section.TLabel", background="#ffffff", foreground="#1769aa",
                        font=("Segoe UI", 10, "bold"))
        style.configure("Field.TLabel", background="#ffffff", foreground="#263548",
                        font=("Segoe UI", 9))
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=(10, 8))
        style.configure("Accent.TButton", background="#1769aa", foreground="#ffffff")
        style.map("Accent.TButton", background=[("active", "#0f548c")])
        style.configure("TCombobox", padding=6)
        style.configure("TEntry", padding=6)

    def _build_interface(self):
        """Build the header, scrollable form, response panel and action buttons."""
        header = ttk.Frame(self.root, padding=(22, 18, 22, 12))
        header.pack(fill="x")
        ttk.Label(header, text="SMART CAMPUS AI", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Decision Support & Automation System  |  AL2002 Artificial Intelligence Lab",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(3, 0))

        # The content area expands with the window. The form itself scrolls vertically.
        content = ttk.Frame(self.root, padding=(16, 8, 16, 16))
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=0, minsize=390)
        content.columnconfigure(1, weight=1, minsize=320)
        content.rowconfigure(0, weight=1)

        form_card = ttk.Frame(content, style="Card.TFrame", padding=0)
        form_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        form_card.rowconfigure(1, weight=1)
        form_card.columnconfigure(0, weight=1)

        ttk.Label(form_card, text="Create a campus request", style="CardTitle.TLabel").grid(
            row=0, column=0, sticky="w", padx=18, pady=(16, 8)
        )

        self.form_canvas = tk.Canvas(form_card, bg="#ffffff", highlightthickness=0, borderwidth=0)
        form_scrollbar = ttk.Scrollbar(form_card, orient="vertical", command=self.form_canvas.yview)
        self.form_canvas.configure(yscrollcommand=form_scrollbar.set)
        self.form_canvas.grid(row=1, column=0, sticky="nsew", padx=(12, 0), pady=(0, 12))
        form_scrollbar.grid(row=1, column=1, sticky="ns", pady=(0, 12), padx=(0, 8))

        self.form_inner = ttk.Frame(self.form_canvas, style="Card.TFrame", padding=(6, 4, 14, 16))
        self.form_window = self.form_canvas.create_window((0, 0), window=self.form_inner, anchor="nw")
        self.form_inner.bind("<Configure>", self._update_scroll_region)
        self.form_canvas.bind("<Configure>", self._resize_form_content)
        self.form_canvas.bind("<Enter>", self._bind_mousewheel)
        self.form_canvas.bind("<Leave>", self._unbind_mousewheel)

        self._build_form_fields()
        self._build_response_panel(content)

    def _build_form_fields(self):
        """Add all request selectors, checkboxes, numeric fields and submit controls."""
        form = self.form_inner
        form.columnconfigure(1, weight=1)
        row = 0

        self._section(form, row, "REQUEST DETAILS")
        row += 1
        self._add_field(form, row, "Request type", ttk.Combobox(
            form, textvariable=self.request_type, values=list(REQUEST_OPTIONS), state="readonly"
        )); row += 1
        self._add_field(form, row, "User role", ttk.Combobox(
            form, textvariable=self.role, values=["student", "instructor", "staff"], state="readonly"
        )); row += 1
        self._add_field(form, row, "Starting location", ttk.Combobox(
            form, textvariable=self.origin, values=sorted(CAMPUS_NODES), state="readonly"
        )); row += 1
        self._add_field(form, row, "Destination / resource", ttk.Combobox(
            form, textvariable=self.destination, values=sorted(CAMPUS_NODES)
        )); row += 1

        self._separator(form, row); row += 1
        self._section(form, row, "ELIGIBILITY & KNOWLEDGE-BASE FACTS"); row += 1
        for label, variable in [
            ("Eligible for requested service", self.eligible),
            ("Completed Programming Fundamentals", self.completed),
            ("Enrolled in AI course", self.enrolled),
            ("Teaches AI course", self.teaches),
        ]:
            self._add_check(form, row, label, variable)
            row += 1

        self._separator(form, row); row += 1
        self._section(form, row, "PRIORITY INDICATORS"); row += 1
        ttk.Label(form, text="Severity, time sensitivity and crowd level: 0–10. Distance: 0–20.",
                  style="Field.TLabel", wraplength=330).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(0, 6)
        ); row += 1
        for label, variable in [
            ("Severity (0–10)", self.severity),
            ("Time sensitivity (0–10)", self.sensitivity),
            ("Crowd level (0–10)", self.crowd),
            ("Distance (0–20)", self.distance),
        ]:
            self._add_field(form, row, label, ttk.Entry(form, textvariable=variable)); row += 1

        self._separator(form, row); row += 1
        self._section(form, row, "SCHEDULING & NAVIGATION OPTIONS"); row += 1
        self._add_field(form, row, "Activities (comma-separated)", ttk.Entry(
            form, textvariable=self.activities
        )); row += 1
        self._add_check(form, row, "Use weighted route", self.weighted); row += 1
        self._add_check(form, row, "A* heuristic is available", self.heuristic); row += 1

        button_frame = ttk.Frame(form, style="Card.TFrame")
        button_frame.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(16, 8))
        button_frame.columnconfigure(0, weight=1)
        ttk.Button(button_frame, text="Run AI Request", style="Accent.TButton",
                   command=self.run_request).grid(row=0, column=0, sticky="ew", pady=(0, 7))
        ttk.Button(button_frame, text="Clear Result", command=self.clear_result).grid(
            row=1, column=0, sticky="ew"
        )

    def _build_response_panel(self, parent):
        """Create the resizable panel that displays the integrated system response."""
        response = ttk.Frame(parent, style="Card.TFrame", padding=16)
        response.grid(row=0, column=1, sticky="nsew")
        response.rowconfigure(3, weight=1)
        response.columnconfigure(0, weight=1)

        ttk.Label(response, text="System response", style="CardTitle.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            response,
            text="The selected request is processed by the appropriate AI pipeline.",
            style="Subtitle.TLabel", wraplength=600,
        ).grid(row=1, column=0, sticky="w", pady=(4, 12))
        ttk.Label(response, textvariable=self.status, background="#ffffff",
                  foreground="#1769aa", font=("Segoe UI", 9, "bold"),
                  wraplength=600).grid(row=2, column=0, sticky="w", pady=(0, 10))

        output_frame = ttk.Frame(response, style="Card.TFrame")
        output_frame.grid(row=3, column=0, sticky="nsew")
        output_frame.rowconfigure(0, weight=1)
        output_frame.columnconfigure(0, weight=1)
        self.output = tk.Text(
            output_frame, wrap="word", font=("Consolas", 10),
            bg="#f7f9fc", fg="#1e293b", relief="flat",
            padx=12, pady=12, undo=False,
        )
        output_scrollbar = ttk.Scrollbar(output_frame, orient="vertical", command=self.output.yview)
        self.output.configure(yscrollcommand=output_scrollbar.set)
        self.output.grid(row=0, column=0, sticky="nsew")
        output_scrollbar.grid(row=0, column=1, sticky="ns")
        self._set_output(
            "Welcome to Smart Campus AI.\n\n"
            "1. Choose a request type from the left menu.\n"
            "2. Enter the required request details.\n"
            "3. Scroll down in the left panel to view all options.\n"
            "4. Click Run AI Request.\n\n"
            "The result will appear here, including the modules used and their outputs."
        )

    def _section(self, parent, row, title):
        """Insert a clearly separated section heading into the form."""
        ttk.Label(parent, text=title, style="Section.TLabel").grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(7, 7)
        )

    def _separator(self, parent, row):
        """Insert a horizontal separator between form sections."""
        ttk.Separator(parent, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=9
        )

    def _add_field(self, parent, row, label, widget):
        """Place a label and an expanding input control on one form row."""
        ttk.Label(parent, text=label, style="Field.TLabel", wraplength=160).grid(
            row=row, column=0, sticky="w", padx=(0, 8), pady=5
        )
        widget.grid(row=row, column=1, sticky="ew", pady=5)

    def _add_check(self, parent, row, label, variable):
        """Place a checkbox for a boolean request attribute."""
        ttk.Checkbutton(parent, text=label, variable=variable).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=3
        )

    def _update_scroll_region(self, _event=None):
        """Update the canvas scrollable area whenever the form changes size."""
        self.form_canvas.configure(scrollregion=self.form_canvas.bbox("all"))

    def _resize_form_content(self, event):
        """Keep the embedded form the same width as its visible canvas."""
        self.form_canvas.itemconfigure(self.form_window, width=event.width)

    def _bind_mousewheel(self, _event=None):
        """Enable mouse-wheel scrolling while the pointer is over the request form."""
        self.form_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.form_canvas.bind_all("<Button-4>", self._on_mousewheel_linux)
        self.form_canvas.bind_all("<Button-5>", self._on_mousewheel_linux)

    def _unbind_mousewheel(self, _event=None):
        """Disable form mouse-wheel bindings when the pointer leaves the form."""
        self.form_canvas.unbind_all("<MouseWheel>")
        self.form_canvas.unbind_all("<Button-4>")
        self.form_canvas.unbind_all("<Button-5>")

    def _on_mousewheel(self, event):
        """Scroll the request form using the Windows or macOS mouse wheel."""
        self.form_canvas.yview_scroll(int(-event.delta / 120), "units")

    def _on_mousewheel_linux(self, event):
        """Scroll the request form using Linux wheel-up and wheel-down events."""
        self.form_canvas.yview_scroll(-1 if event.num == 4 else 1, "units")

    def _build_request(self):
        """Convert the form selections into the structured backend request dictionary."""
        request_type = REQUEST_OPTIONS[self.request_type.get()]
        request = {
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

    def _set_output(self, text):
        """Replace the response text while keeping the output panel read-only."""
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)
        self.output.configure(state="disabled")

    def _format_result(self, result):
        """Format the integrated AI result as readable sections instead of raw JSON."""
        lines = []

        status = str(result.get("status", "unknown")).upper()
        lines.extend([
            "=" * 64,
            "                 SMART CAMPUS AI - REQUEST REPORT",
            "=" * 64,
            f"Status       : {status}",
            f"Request ID   : {result.get('request_id', 'N/A')}",
            f"Request Type : {result.get('request_type', 'N/A')}",
            "",
            "1. AI PIPELINE EXECUTED",
            "-" * 64,
        ])

        pipeline = result.get("pipeline", [])
        if pipeline:
            for index, module in enumerate(pipeline, start=1):
                lines.append(f"  {index}. {module}")
        else:
            lines.append("  Pipeline details were not returned.")

        results = result.get("results", {})

        # ANN: Perceptron and MLP priority predictions.
        lines.extend(["", "2. ANN PRIORITY PREDICTION", "-" * 64])
        perceptron = results.get("perceptron", {})
        priority = results.get("priority", {})
        if perceptron:
            lines.append(
                f"  Perceptron prediction : {perceptron.get('prediction', 'N/A')}"
            )
            score = perceptron.get("score")
            if score is not None:
                lines.append(f"  Perceptron score      : {score}")
        if priority:
            lines.append(f"  Final priority        : {priority.get('priority', 'N/A')}")
            probabilities = priority.get("probabilities", {})
            if probabilities:
                lines.append("  Class probabilities:")
                for label, probability in probabilities.items():
                    try:
                        percent = float(probability) * 100
                        lines.append(f"    - {label:<12}: {percent:.2f}%")
                    except (TypeError, ValueError):
                        lines.append(f"    - {label:<12}: {probability}")
        if not perceptron and not priority:
            lines.append("  ANN prediction was not part of this request.")

        # First-Order Logic / Knowledge Base decision.
        lines.extend(["", "3. LOGIC / KNOWLEDGE BASE", "-" * 64])
        logic = results.get("logic", {})
        if logic:
            lines.append(f"  Request allowed : {logic.get('allowed', 'N/A')}")
            lines.append(f"  Reason          : {logic.get('reason', 'N/A')}")
            facts = logic.get("inferred_facts", {})
            if facts:
                lines.append("  Inferred facts:")
                for fact, truth in facts.items():
                    lines.append(f"    - {fact}: {truth}")
        else:
            lines.append("  Logic/KB result was not returned.")

        # CSP scheduling allocations.
        lines.extend(["", "4. CSP SCHEDULING / RESOURCE ALLOCATION", "-" * 64])
        schedule = results.get("schedule", {})
        if schedule:
            lines.append(f"  Scheduling successful : {schedule.get('success', 'N/A')}")
            assignments = schedule.get("assignments", [])
            if assignments:
                lines.append("  Assignments:")
                for item in assignments:
                    lines.append(
                        "    - {activity} | Room: {room} | Slot: {slot}".format(
                            activity=item.get("activity", "N/A"),
                            room=item.get("room", "N/A"),
                            slot=item.get("slot", "N/A"),
                        )
                    )
            if schedule.get("message"):
                lines.append(f"  Message: {schedule['message']}")
        else:
            lines.append("  Scheduling was not required or no schedule was returned.")

        # Search / campus navigation.
        lines.extend(["", "5. SEARCH & CAMPUS NAVIGATION", "-" * 64])
        route = results.get("route", {})
        if route:
            lines.append(f"  Route found : {route.get('found', 'N/A')}")
            path = route.get("path", [])
            if path:
                lines.append("  Path        : " + " -> ".join(map(str, path)))
            lines.append(f"  Algorithm   : {route.get('algorithm', 'N/A')}")
            lines.append(f"  Total cost  : {route.get('cost', 'N/A')}")
        else:
            lines.append("  Navigation was not required or no route was returned.")

        # Final user-facing response.
        lines.extend(["", "6. FINAL RESPONSE", "-" * 64])
        lines.append(result.get("final_message", "No final message was returned."))

        # Keep any additional backend fields visible rather than silently dropping them.
        known_keys = {"status", "request_id", "request_type", "pipeline", "results", "final_message"}
        extra = {key: value for key, value in result.items() if key not in known_keys}
        if extra:
            lines.extend(["", "7. ADDITIONAL INFORMATION", "-" * 64])
            lines.append(json.dumps(extra, indent=2, ensure_ascii=False))

        lines.extend(["", "=" * 64, "END OF REQUEST REPORT", "=" * 64])
        return "\n".join(lines)

    def run_request(self):
        """Validate the selected request, run its AI pipeline and show a structured report."""
        try:
            request = self._build_request()
            result = route_request(request)
            self._set_output(self._format_result(result))
            result_status = result.get("status", "completed")
            self.status.set(
                f"{self.request_type.get()} processed. Status: {str(result_status).upper()}"
            )
        except (ValueError, TypeError, KeyError) as error:
            messagebox.showerror("Invalid request", str(error), parent=self.root)
            self.status.set("Request could not be processed. Check the entered values and try again.")
        except Exception as error:
            messagebox.showerror(
                "System error",
                f"An unexpected error occurred:\n{error}\n\nCheck the terminal for details.",
                parent=self.root,
            )
            self.status.set("System error. Please review the request and try again.")

    def clear_result(self):
        """Clear the response panel without changing the current form selections."""
        self._set_output("No request has been executed yet.")
        self.status.set("Ready. Select a request type and submit your request.")


def main():
    """Create and run the Smart Campus AI desktop application."""
    root = tk.Tk()
    SmartCampusApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
