"""timetable.py - turns slot numbers into days, periods and dates,
looks up a student's exams, and exports the timetable to CSV."""
import csv
from datetime import timedelta


def slot_info(slot, slots_per_day, start_date):
    """Slot 1..k -> (day number, period number, date)."""
    day = (slot - 1) // slots_per_day
    period = (slot - 1) % slots_per_day + 1
    return day + 1, period, start_date + timedelta(days=day)


def courses_by_slot(graph, colors):
    """{slot: [course, ...]}"""
    result = {}
    for c in graph.courses:
        result.setdefault(colors[c], []).append(c)
    return result


def student_schedule(graph, colors, student_id, slots_per_day, start_date):
    """A student's exams as (course, day, period, date). None if not found.
    Time: O(c log c), c = courses of this student."""
    courses = graph.students.get(student_id)
    if courses is None:
        return None
    return [(c, *slot_info(colors[c], slots_per_day, start_date))
            for c in sorted(courses, key=lambda c: colors[c])]


def export_csv(path, graph, colors, slots_per_day, start_date):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["course_code", "slot", "day", "period", "date"])
        for c in sorted(graph.courses, key=lambda c: colors[c]):
            day, period, date = slot_info(colors[c], slots_per_day, start_date)
            writer.writerow([c, colors[c], day, period, date.isoformat()])
