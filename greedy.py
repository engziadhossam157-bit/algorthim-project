"""greedy.py - basic greedy coloring, used only to compare with DSatur.

Visits courses in a fixed order (by course code) and gives each one the
smallest slot not used by a neighbour.

Time:  O(n + m)
Space: O(n + m)
"""


def greedy(graph):
    color = {}
    for v in graph.courses:
        used = {color[u] for u in graph.adj[v] if u in color}
        c = 1
        while c in used:
            c += 1
        color[v] = c
    return color
