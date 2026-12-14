"""test_dsatur.py - correctness tests. Run:  python test_dsatur.py"""
from dsatur import dsatur
from graph import EXAMPLE, Graph, count_conflicts, count_slots, generate_sample
from greedy import greedy


def graph_from_edges(edges):
    """One fake student per edge, taking both courses."""
    registrations = []
    for i, (a, b) in enumerate(edges):
        registrations += [(f"s{i}", a), (f"s{i}", b)]
    return Graph(registrations)


def test_worked_example():
    colors, steps = dsatur(Graph(EXAMPLE))
    order = [(s["picked"], s["assigned"]) for s in steps]
    assert order == [("CS316", 1), ("CS322", 2), ("FAC101", 3), ("BUS102", 2),
                     ("CS351", 2), ("CS326", 1), ("MGT200", 1)], order
    assert count_slots(colors) == 3


def test_known_graphs():
    odd_cycle = graph_from_edges([("A", "B"), ("B", "C"), ("C", "D"), ("D", "E"), ("E", "A")])
    assert count_slots(dsatur(odd_cycle)[0]) == 3

    letters = "ABCDEF"
    complete = graph_from_edges([(a, b) for i, a in enumerate(letters) for b in letters[i + 1:]])
    assert count_slots(dsatur(complete)[0]) == 6

    bipartite = graph_from_edges([(a, b) for a in "ABCD" for b in "WXYZ"])
    assert count_slots(dsatur(bipartite)[0]) == 2


def test_edge_cases():
    single = Graph([("1", "CS101")])
    assert dsatur(single)[0] == {"CS101": 1}

    no_conflicts = Graph([("1", "A"), ("2", "B"), ("3", "C")])
    assert count_slots(dsatur(no_conflicts)[0]) == 1

    empty = Graph([])
    assert dsatur(empty) == ({}, [])


def test_always_zero_conflicts():
    for students, courses in [(100, 10), (500, 30), (2000, 80)]:
        g = Graph(generate_sample(students, courses))
        d = dsatur(g)[0]
        assert count_conflicts(g, d) == 0
        assert count_conflicts(g, greedy(g)) == 0


if __name__ == "__main__":
    for test in [test_worked_example, test_known_graphs, test_edge_cases, test_always_zero_conflicts]:
        test()
        print("PASS", test.__name__)
