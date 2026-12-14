"""main.py - Smart Exam Scheduler. Run:  python main.py

Builds the window with 4 tabs and connects the modules:
    1. Setup       load data and settings
    2. Visualizer  DSatur step by step
    3. Timetable   final schedule, student lookup, CSV export
    4. Compare     DSatur vs greedy
"""
import time
import tkinter as tk
from datetime import date
from tkinter import ttk, filedialog, messagebox

from dsatur import dsatur
from graph import EXAMPLE, Graph, count_conflicts, count_slots, generate_sample, read_csv
from greedy import greedy
from timetable import courses_by_slot, export_csv, slot_info, student_schedule
from visualizer import VisualizerTab, slot_color


def make_table(parent, columns, height=6):
    """A simple Treeview table with the given column titles."""
    table = ttk.Treeview(parent, columns=columns, show="headings", height=height)
    for col in columns:
        table.heading(col, text=col)
        table.column(col, width=110, anchor="center")
    return table


def fill_table(table, rows):
    table.delete(*table.get_children())
    for row in rows:
        table.insert("", "end", values=row)


def time_ms(function, graph, repeats=5):
    """Average running time of function(graph) in milliseconds."""
    start = time.perf_counter()
    for _ in range(repeats):
        function(graph)
    return (time.perf_counter() - start) / repeats * 1000


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Smart Exam Scheduler")
        self.geometry("1250x800")
        self.minsize(1100, 720)
        try:
            self.state("zoomed")   # start maximized (Windows)
        except tk.TclError:
            pass
        self.graph = None
        self.colors = None

        style = ttk.Style(self)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        style.configure("Big.TLabel", font=("Segoe UI", 20, "bold"), foreground="#1f4e79")

        header = tk.Label(self, text="Smart Exam Scheduler  -  conflict-free exams with DSatur",
                          bg="#1f4e79", fg="white", font=("Segoe UI", 15, "bold"),
                          anchor="w", padx=16, pady=10)
        header.pack(fill="x")

        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=8)
        self.visualizer = VisualizerTab(self.tabs)
        self.tabs.add(self.build_setup_tab(), text="1. Setup")
        self.tabs.add(self.visualizer, text="2. Visualizer", state="disabled")
        self.tabs.add(self.build_timetable_tab(), text="3. Timetable", state="disabled")
        self.tabs.add(self.build_compare_tab(), text="4. Compare", state="disabled")
        self.tabs.bind("<<NotebookTabChanged>>", lambda e: self.refresh_timetable())

    # ================= Screen 1: Setup =================

    def build_setup_tab(self):
        tab = ttk.Frame(self.tabs, padding=16)

        box = ttk.LabelFrame(tab, text="Load data", padding=12)
        box.pack(fill="x")
        ttk.Label(box, text="Upload a CSV file with the columns student_id,course_code").grid(
            row=0, column=0, columnspan=6, sticky="w")
        ttk.Button(box, text="Open CSV file...", command=self.open_csv).grid(row=1, column=0, pady=8, sticky="w")
        ttk.Button(box, text="Load 7-course example", command=self.load_example).grid(row=1, column=1, padx=8)

        ttk.Label(box, text="Or generate:  Students").grid(row=2, column=0, sticky="w")
        self.gen_students = tk.IntVar(value=300)
        ttk.Spinbox(box, from_=1, to=100000, width=8, textvariable=self.gen_students).grid(row=2, column=1, sticky="w")
        ttk.Label(box, text="Courses").grid(row=2, column=2, padx=(12, 4))
        self.gen_courses = tk.IntVar(value=25)
        ttk.Spinbox(box, from_=1, to=1000, width=8, textvariable=self.gen_courses).grid(row=2, column=3)
        ttk.Button(box, text="Generate", command=self.generate).grid(row=2, column=4, padx=8)

        self.message = ttk.Label(box, text="")
        self.message.grid(row=3, column=0, columnspan=6, sticky="w", pady=(10, 0))

        settings = ttk.LabelFrame(tab, text="Settings", padding=12)
        settings.pack(fill="x", pady=12)
        ttk.Label(settings, text="Slots per day").pack(side="left")
        self.slots_per_day = tk.IntVar(value=3)
        ttk.Spinbox(settings, from_=1, to=10, width=5, textvariable=self.slots_per_day).pack(side="left", padx=(4, 20))
        ttk.Label(settings, text="Exam start date (YYYY-MM-DD)").pack(side="left")
        self.start_date = tk.StringVar(value=date.today().isoformat())
        ttk.Entry(settings, width=12, textvariable=self.start_date).pack(side="left", padx=4)

        summary = ttk.LabelFrame(tab, text="Summary", padding=12)
        summary.pack(fill="x")
        self.summary_numbers = {}
        for name in ["Students", "Courses", "Conflicts (edges)"]:
            card = ttk.Frame(summary, padding=(0, 0, 50, 0))
            card.pack(side="left")
            self.summary_numbers[name] = ttk.Label(card, text="-", style="Big.TLabel")
            self.summary_numbers[name].pack(anchor="w")
            ttk.Label(card, text=name).pack(anchor="w")
        return tab

    def open_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if not path:
            return
        try:
            registrations, skipped, duplicates = read_csv(path)
        except (ValueError, OSError, UnicodeDecodeError) as err:
            self.message.config(text=str(err), foreground="#c0392b")
            return
        msg = f"Loaded {len(registrations)} registrations."
        if skipped:
            msg += f" Skipped {skipped} incomplete rows."
        if duplicates:
            msg += f" Ignored {duplicates} duplicate registrations."
        self.load_data(registrations, msg)

    def load_example(self):
        self.load_data(EXAMPLE, "Loaded the 7-course example from the project description.")

    def generate(self):
        try:
            students, courses = self.gen_students.get(), self.gen_courses.get()
        except tk.TclError:
            students = courses = 0
        if students < 1 or courses < 1:
            self.message.config(text="Enter at least 1 student and 1 course.", foreground="#c0392b")
            return
        self.load_data(generate_sample(students, courses),
                       f"Generated {students} students and {courses} courses.")

    def load_data(self, registrations, message):
        """Called whenever new data is loaded: build graph, run DSatur, update all tabs."""
        self.graph = Graph(registrations)
        self.colors, steps = dsatur(self.graph)

        self.message.config(text=message, foreground="#2e7d32")
        self.summary_numbers["Students"].config(text=len(self.graph.students))
        self.summary_numbers["Courses"].config(text=len(self.graph.courses))
        self.summary_numbers["Conflicts (edges)"].config(text=self.graph.edge_count)

        self.visualizer.load(self.graph, steps)
        fill_table(self.compare_table, [])
        self.student_result.config(text="")
        for i in range(1, 4):
            self.tabs.tab(i, state="normal")

    def settings(self):
        """(slots_per_day, start_date), or None if a setting is invalid."""
        try:
            return max(1, self.slots_per_day.get()), date.fromisoformat(self.start_date.get().strip())
        except (tk.TclError, ValueError):
            messagebox.showerror("Settings", "Check the settings: slots per day must be a number "
                                             "and the date must look like 2026-06-01.")
            return None

    # ================= Screen 3: Timetable =================

    def build_timetable_tab(self):
        tab = ttk.Frame(self.tabs, padding=16)

        top = ttk.Frame(tab)
        top.pack(fill="x")
        self.stats = ttk.Label(top, font=("Segoe UI", 12, "bold"), foreground="#1f4e79")
        self.stats.pack(side="left")
        ttk.Button(top, text="Export CSV...", command=self.export).pack(side="right")

        lookup = ttk.LabelFrame(tab, text="Student lookup", padding=10)
        lookup.pack(side="bottom", fill="x")   # always visible at the bottom
        ttk.Label(lookup, text="Student ID").pack(side="left")
        self.student_id = tk.StringVar()
        entry = ttk.Entry(lookup, width=12, textvariable=self.student_id)
        entry.pack(side="left", padx=6)
        entry.bind("<Return>", lambda e: self.lookup())
        ttk.Button(lookup, text="Search", command=self.lookup).pack(side="left")
        self.student_result = ttk.Label(lookup, font=("Consolas", 10), justify="left")
        self.student_result.pack(side="left", padx=20)

        # A read-only Text widget: each course is a colored "chip". Scrolls if long.
        self.grid_text = tk.Text(tab, font=("Segoe UI", 10), height=10, relief="flat",
                                 bg="white", padx=10, pady=10, wrap="word")
        scroll = ttk.Scrollbar(tab, command=self.grid_text.yview)
        self.grid_text.config(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y", pady=10)
        self.grid_text.pack(fill="both", expand=True, pady=10)
        return tab

    def refresh_timetable(self):
        if not self.graph:
            return
        settings = self.settings()
        if not settings:
            return
        per_day, start = settings
        total = count_slots(self.colors)
        days = -(-total // per_day)  # ceiling division
        self.stats.config(text=f"Exam slots: {total}     Exam days: {days}     "
                               f"Conflicts: {count_conflicts(self.graph, self.colors)}")

        text = self.grid_text
        text.config(state="normal")
        text.delete("1.0", "end")
        text.tag_configure("day", font=("Segoe UI", 11, "bold"), foreground="#1f4e79")
        by_slot = courses_by_slot(self.graph, self.colors)
        for d in range(days):
            day_date = slot_info(d * per_day + 1, per_day, start)[2]
            text.insert("end", f"Day {d + 1}   {day_date.strftime('%a %d %b %Y')}\n", "day")
            for p in range(1, per_day + 1):
                slot = d * per_day + p
                text.insert("end", f"    Period {p}:   ")
                text.tag_configure(f"slot{slot}", background=slot_color(slot), foreground="white")
                for c in by_slot.get(slot, []):
                    text.insert("end", f" {c} ", f"slot{slot}")
                    text.insert("end", "  ")
                text.insert("end", "\n")
            text.insert("end", "\n")
        text.config(state="disabled")

    def lookup(self):
        settings = self.settings()
        if not settings:
            return
        rows = student_schedule(self.graph, self.colors, self.student_id.get().strip(), *settings)
        if rows is None:
            self.student_result.config(text="No student with this ID.", foreground="#c0392b")
            return
        lines = [f"{'Course':<10}{'Date':<18}{'Day':<6}Period"]
        for course, day, period, d in rows:
            lines.append(f"{course:<10}{d.strftime('%a %d %b %Y'):<18}{day:<6}{period}")
        self.student_result.config(text="\n".join(lines), foreground="black")

    def export(self):
        settings = self.settings()
        if not settings:
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="exam-timetable.csv",
                                            filetypes=[("CSV files", "*.csv")])
        if path:
            export_csv(path, self.graph, self.colors, *settings)
            messagebox.showinfo("Export", f"Timetable saved to\n{path}")

    # ================= Screen 4: Compare =================

    def build_compare_tab(self):
        tab = ttk.Frame(self.tabs, padding=16)

        box = ttk.LabelFrame(tab, text="DSatur vs greedy on the current data", padding=12)
        box.pack(fill="x")
        ttk.Button(box, text="Run comparison", command=self.compare).pack(anchor="w")
        self.compare_table = make_table(box, ("Algorithm", "Slots used", "Conflicts", "Time (ms)"), height=2)
        self.compare_table.pack(anchor="w", pady=8)

        box = ttk.LabelFrame(tab, text="Benchmark on generated datasets", padding=12)
        box.pack(fill="x", pady=12)
        ttk.Button(box, text="Run benchmark", command=self.benchmark).pack(anchor="w")
        self.bench_table = make_table(box, ("Dataset", "Students", "Courses", "DSatur slots",
                                            "Greedy slots", "DSatur ms", "Greedy ms"), height=4)
        self.bench_table.pack(anchor="w", pady=8)
        return tab

    def compare(self):
        g = self.graph
        d_colors, _ = dsatur(g)
        g_colors = greedy(g)
        fill_table(self.compare_table, [
            ("DSatur", count_slots(d_colors), count_conflicts(g, d_colors), f"{time_ms(dsatur, g):.3f}"),
            ("Greedy", count_slots(g_colors), count_conflicts(g, g_colors), f"{time_ms(greedy, g):.3f}"),
        ])

    def benchmark(self):
        self.config(cursor="watch")
        self.update()
        rows = []
        for name, students, courses in [("Small", 100, 10), ("Medium", 500, 30),
                                        ("Large", 2000, 80), ("Very large", 10000, 200)]:
            g = Graph(generate_sample(students, courses))
            rows.append((name, students, courses,
                         count_slots(dsatur(g)[0]), count_slots(greedy(g)),
                         f"{time_ms(dsatur, g):.2f}", f"{time_ms(greedy, g):.2f}"))
        fill_table(self.bench_table, rows)
        self.config(cursor="")


if __name__ == "__main__":
    App().mainloop()
