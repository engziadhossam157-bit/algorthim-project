# Smart Exam Scheduler

Conflict-free exam timetabling with the DSatur graph coloring algorithm.
Python 3 + Tkinter only (no packages to install).

## Run

    python main.py          # the app
    python test_dsatur.py   # correctness tests

## Files

| File             | What it does                                                 |
|------------------|--------------------------------------------------------------|
| `graph.py`       | Reads the CSV, generates sample data, builds the conflict graph |
| `dsatur.py`      | The DSatur algorithm + one recorded step per decision        |
| `greedy.py`      | Basic greedy coloring (for comparison)                       |
| `timetable.py`   | Slot -> day/period/date, student lookup, CSV export          |
| `visualizer.py`  | The step-by-step visualizer tab                              |
| `main.py`        | The window and the Setup, Timetable and Compare tabs         |
| `test_dsatur.py` | Tests: worked example, known graphs, edge cases              |
| `data/sample.csv`| The 7-course example from the project description            |

## CSV format

    student_id,course_code
    1001,CS316
    1001,CS322
