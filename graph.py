"""graph.py - reads registration data and builds the course conflict graph.

    vertex = course
    edge   = two courses share at least one student
    weight = number of shared students
"""
import csv
import random

# The 7-course worked example from the project description.
EXAMPLE = [
    ("1001", "CS316"), ("1001", "CS322"), ("1001", "FAC101"),
    ("1002", "CS316"), ("1002", "BUS102"),
    ("1003", "BUS102"), ("1003", "FAC101"),
    ("1004", "CS316"), ("1004", "CS351"),
    ("1005", "CS322"), ("1005", "CS326"),
    ("1006", "CS326"), ("1006", "CS351"),
    ("1007", "CS351"), ("1007", "MGT200"),
    ("1008", "CS316"), ("1008", "CS322"),
]


def read_csv(path):
    """Reads a CSV with columns student_id,course_code.

    Returns (registrations, skipped_rows, duplicate_rows).
    Raises ValueError with a clear message if the file is not valid.
    """
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    if not rows:
        raise ValueError("The file is empty.")

    header = [h.strip().lower() for h in rows[0]]
    if "student_id" not in header or "course_code" not in header:
        raise ValueError("The CSV must have the columns student_id and course_code.")
    s_col = header.index("student_id")
    c_col = header.index("course_code")

    registrations = []
    seen = set()
    skipped = duplicates = 0
    for row in rows[1:]:
        if not any(cell.strip() for cell in row):
            continue                                   # empty row
        student = row[s_col].strip() if s_col < len(row) else ""
        course = row[c_col].strip().upper() if c_col < len(row) else ""
        if not student or not course:
            skipped += 1                               # missing value
            continue
        if (student, course) in seen:
            duplicates += 1                            # duplicate registration
            continue
        seen.add((student, course))
        registrations.append((student, course))

    if not registrations:
        raise ValueError("The CSV has no registrations.")
    return registrations, skipped, duplicates


DEPARTMENTS = ["CS", "BUS", "MGT", "FAC", "ENG", "MTH"]


def generate_sample(num_students, num_courses):
    """Random but realistic data: each student takes 3 courses from their
    own department and sometimes 1 elective from the next department."""
    num_depts = min(len(DEPARTMENTS), max(1, num_courses // 3))
    by_dept = [[] for _ in range(num_depts)]
    for i in range(num_courses):
        d = i % num_depts
        by_dept[d].append(f"{DEPARTMENTS[d]}{101 + i}")

    registrations = []
    for s in range(num_students):
        student = str(1001 + s)
        d = s % num_depts
        courses = random.sample(by_dept[d], min(3, len(by_dept[d])))
        if random.random() < 0.3:
            elective = random.choice(by_dept[(d + 1) % num_depts])
            if elective not in courses:
                courses.append(elective)
        registrations += [(student, c) for c in courses]
    return registrations


class Graph:
    """Conflict graph stored as an adjacency list with edge weights.

    Building it costs O(S * c^2): S students, c courses per student.
    """

    def __init__(self, registrations):
        self.students = {}   # student_id -> [course, ...]
        self.adj = {}        # course -> {neighbour: shared_students}

        for student, course in registrations:
            self.students.setdefault(student, []).append(course)
            self.adj.setdefault(course, {})

        # Every pair of courses taken by the same student is a conflict.
        for courses in self.students.values():
            for i in range(len(courses)):
                for j in range(i + 1, len(courses)):
                    a, b = courses[i], courses[j]
                    self.adj[a][b] = self.adj[a].get(b, 0) + 1
                    self.adj[b][a] = self.adj[b].get(a, 0) + 1

        self.courses = sorted(self.adj)
        self.degree = {c: len(self.adj[c]) for c in self.courses}
        self.edge_count = sum(self.degree.values()) // 2


def count_slots(colors):
    """Number of slots used (slots are 1, 2, 3, ...)."""
    return max(colors.values(), default=0)


def count_conflicts(graph, colors):
    """Number of edges whose two courses share a slot. Must be 0."""
    return sum(1 for a in graph.courses for b in graph.adj[a]
               if a < b and colors[a] == colors[b])
