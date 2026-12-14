"""visualizer.py - replays the steps recorded by dsatur() on the graph,
the saturation table and the pseudocode panel.

Each step is shown in two moments:
    "select" - the course is picked (red outline, not colored yet)
    "assign" - the course gets its slot
"""
import colorsys
import math
import tkinter as tk
from tkinter import ttk

from graph import count_slots

PSEUDOCODE = [
    "DSatur(G):",
    "  for each v in V:",
    "      color[v] = NONE",
    "      sat[v] = 0",
    "  while there are uncolored vertices:",
    "      v = uncolored vertex with max sat[v]",
    "          (tie -> max degree, then course code)",
    "      used = { color[u] : u in neighbors(v), color[u] != NONE }",
    "      c = 1",
    "      while c in used: c = c + 1",
    "      color[v] = c",
    "      for each uncolored neighbor u of v:",
    "          sat[u] = distinct colors among neighbors(u)",
    "  return color",
]

SLOT_COLORS = ["#4a90e2", "#f2a541", "#5cb85c", "#d9534f", "#9b59b6",
               "#1abc9c", "#e67e22", "#34495e", "#e84393", "#7f8c8d"]


def slot_color(slot):
    if slot <= len(SLOT_COLORS):
        return SLOT_COLORS[slot - 1]
    r, g, b = colorsys.hsv_to_rgb((slot * 0.381) % 1, 0.6, 0.8)
    return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"


class VisualizerTab(ttk.Frame):
    SIZE = 560  # canvas width and height

    def __init__(self, parent):
        super().__init__(parent, padding=10)
        self.graph = None
        self.steps = []
        self.pos = 0          # 0 = start, then 2 positions per step
        self.playing = False
        self.after_id = None

        # Controls
        bar = ttk.Frame(self)
        bar.pack(fill="x")
        ttk.Button(bar, text="Reset", command=self.reset).pack(side="left", padx=2)
        ttk.Button(bar, text="< Back", command=self.back).pack(side="left", padx=2)
        self.play_button = ttk.Button(bar, text="Play", command=self.toggle_play)
        self.play_button.pack(side="left", padx=2)
        ttk.Button(bar, text="Next >", command=self.next_clicked).pack(side="left", padx=2)
        ttk.Label(bar, text="   Speed").pack(side="left")
        self.speed = ttk.Scale(bar, from_=100, to=1500, length=150)
        self.speed.set(900)
        self.speed.pack(side="left", padx=4)
        self.counter = ttk.Label(bar)
        self.counter.pack(side="left", padx=12)

        # Explanation bar
        self.explanation = tk.Label(self, anchor="w", justify="left", bg="#fff8e1",
                                    font=("Segoe UI", 11), padx=10, pady=8)
        self.explanation.pack(fill="x", pady=8)

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)

        # Graph panel
        self.canvas = tk.Canvas(body, width=self.SIZE, height=self.SIZE, bg="white",
                                highlightthickness=1, highlightbackground="#dde3ea")
        self.canvas.pack(side="left", anchor="n")

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))

        # Pseudocode panel
        self.code = tk.Text(right, height=len(PSEUDOCODE), width=52, font=("Consolas", 10),
                            relief="flat", bg="white")
        self.code.insert("1.0", "\n".join(PSEUDOCODE))
        self.code.tag_configure("active", background="#fff3b0", font=("Consolas", 10, "bold"))
        self.code.config(state="disabled")
        self.code.pack(fill="x")

        # Saturation table
        table_frame = ttk.Frame(right)
        table_frame.pack(fill="both", expand=True, pady=(10, 0))
        self.table = ttk.Treeview(table_frame, columns=("course", "degree", "sat", "slot"),
                                  show="headings", height=14)
        for col, title in [("course", "Course"), ("degree", "Degree"),
                           ("sat", "Saturation"), ("slot", "Slot")]:
            self.table.heading(col, text=title)
            self.table.column(col, width=80, anchor="center")
        self.table.tag_configure("current", background="#fdecea")
        scroll = ttk.Scrollbar(table_frame, command=self.table.yview)
        self.table.config(yscrollcommand=scroll.set)
        self.table.pack(side="left", fill="both", expand=True)
        scroll.pack(side="left", fill="y")

    # ---- Data ----

    def load(self, graph, steps):
        self.pause()
        self.graph = graph
        self.steps = steps
        self.pos = 0
        self.render()

    def last_pos(self):
        return len(self.steps) * 2

    def state(self):
        """Colors, current step and phase for position self.pos."""
        colors = {}
        if self.pos == 0:
            return colors, None, "init"
        index = (self.pos - 1) // 2
        phase = "select" if (self.pos - 1) % 2 == 0 else "assign"
        for s in self.steps[:index]:
            colors[s["picked"]] = s["assigned"]
        step = self.steps[index]
        if phase == "assign":
            colors[step["picked"]] = step["assigned"]
        return colors, step, phase

    # ---- Drawing ----

    def render(self):
        colors, step, phase = self.state()
        current = step["picked"] if step else None
        done = self.pos == self.last_pos()

        self.draw_graph(colors, current)
        self.draw_table(colors, current)

        # Highlight pseudocode lines (0-based line numbers).
        lines = {"init": [1, 2, 3], "select": [4, 5, 6], "assign": [7, 8, 9, 10, 11, 12]}[phase]
        if done:
            lines = lines + [13]
        self.code.config(state="normal")
        self.code.tag_remove("active", "1.0", "end")
        for i in lines:
            self.code.tag_add("active", f"{i + 1}.0", f"{i + 1}.end")
        self.code.config(state="disabled")

        # Plain-language explanation.
        if phase == "init":
            text = "Every course starts uncolored with saturation 0. Press Play or Next."
        elif phase == "select":
            text = (f"Step {step['step']}: picked {step['picked']}: {step['reason']} "
                    f"(saturation {step['saturation']}, degree {step['degree']}).")
        else:
            used = step["neighbor_colors"]
            used = "slots " + ", ".join(map(str, used)) if used else "no slots"
            text = (f"Step {step['step']}: neighbors of {step['picked']} use {used}, "
                    f"so it gets slot {step['assigned']}.")
        if done:
            text += f"  Done: all courses scheduled in {count_slots(colors)} slots."
        self.explanation.config(text=text)
        self.counter.config(text=f"Step {step['step'] if step else 0} of {len(self.steps)}")

    def draw_graph(self, colors, current):
        """Draws the courses on a circle, conflicts as lines."""
        cv = self.canvas
        cv.delete("all")
        courses = self.graph.courses
        n = len(courses)
        center = self.SIZE / 2
        radius = 0 if n == 1 else center - 40
        r = 10 if n > 40 else 16 if n > 20 else 24        # node radius
        font_size = 0 if n > 40 else 7 if n > 20 else 9    # 0 = no labels

        pos = {}
        for i, c in enumerate(courses):
            angle = 2 * math.pi * i / n - math.pi / 2
            pos[c] = (center + radius * math.cos(angle), center + radius * math.sin(angle))

        for a in courses:
            for b, weight in self.graph.adj[a].items():
                if a < b:  # draw each edge once
                    touches = current in (a, b)
                    cv.create_line(*pos[a], *pos[b],
                                   fill="#c0392b" if touches else "#b8c2cc",
                                   width=min(1 + weight * 0.5, 6))  # thicker = more students

        for c in courses:
            x, y = pos[c]
            cv.create_oval(x - r, y - r, x + r, y + r,
                           fill=slot_color(colors[c]) if c in colors else "#e8edf2",
                           outline="#c0392b" if c == current else "#1f4e79",
                           width=4 if c == current else 1.5)
            if font_size:
                cv.create_text(x, y, text=c, font=("Segoe UI", font_size, "bold"),
                               fill="white" if c in colors else "#1f4e79")

    def draw_table(self, colors, current):
        self.table.delete(*self.table.get_children())
        for c in self.graph.courses:
            saturation = len({colors[u] for u in self.graph.adj[c] if u in colors})
            slot = f"Slot {colors[c]}" if c in colors else "-"
            tags = ("current",) if c == current else ()
            self.table.insert("", "end", values=(c, self.graph.degree[c], saturation, slot), tags=tags)

    # ---- Controls ----

    def next_step(self):
        if self.pos < self.last_pos():
            self.pos += 1
            self.render()

    def next_clicked(self):
        self.pause()
        self.next_step()

    def back(self):
        self.pause()
        if self.pos > 0:
            self.pos -= 1
            self.render()

    def reset(self):
        self.pause()
        self.pos = 0
        self.render()

    def toggle_play(self):
        if self.playing:
            self.pause()
            return
        if self.pos == self.last_pos():
            self.pos = 0  # replay from the start
        self.playing = True
        self.play_button.config(text="Pause")
        self.tick()

    def tick(self):
        self.next_step()
        if self.pos == self.last_pos():
            self.pause()
        else:
            delay = int(1600 - self.speed.get())
            self.after_id = self.after(delay, self.tick)

    def pause(self):
        self.playing = False
        if self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None
        self.play_button.config(text="Play")
