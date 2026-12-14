"""dsatur.py - the DSatur graph coloring algorithm (Brelaz, 1979).

It never touches the GUI: it returns the final colors plus one step record
per decision, which the visualizer replays.

Time:  O(n^2 + m)   (array scan to pick the next vertex)
Space: O(n + m)
"""


def dsatur(graph):
    color = {v: 0 for v in graph.courses}               # 0 = not colored yet
    neighbour_colors = {v: set() for v in graph.courses}  # slots used by neighbours

    def sat(v):                                         # saturation degree
        return len(neighbour_colors[v])

    steps = []
    for step in range(1, len(graph.courses) + 1):
        # 1. Pick the uncolored course with the highest saturation.
        #    Tie -> highest degree. Still tied -> first course code
        #    (courses are sorted, so we keep the first one we met).
        picked = None
        for v in graph.courses:
            if color[v]:
                continue
            if picked is None or (sat(v), graph.degree[v]) > (sat(picked), graph.degree[picked]):
                picked = v

        # 2. Give it the smallest slot not used by any neighbour.
        used = neighbour_colors[picked]
        c = 1
        while c in used:
            c += 1
        color[picked] = c

        # 3. Record the step.
        steps.append({
            "step": step,
            "picked": picked,
            "saturation": sat(picked),
            "degree": graph.degree[picked],
            "neighbor_colors": sorted(used),
            "assigned": c,
            "reason": pick_reason(graph, color, picked, sat),
        })

        # 4. Update the saturation of its uncolored neighbours.
        for u in graph.adj[picked]:
            if color[u] == 0:
                neighbour_colors[u].add(c)

    return color, steps


def pick_reason(graph, color, picked, sat):
    """Explains in words why this course was picked (for the visualizer)."""
    others = [v for v in graph.courses if color[v] == 0 and v != picked]
    same_sat = [v for v in others if sat(v) == sat(picked)]
    if not same_sat:
        return "highest saturation"
    same_deg = [v for v in same_sat if graph.degree[v] == graph.degree[picked]]
    if not same_deg:
        return "tied on saturation, highest degree"
    return "tied on saturation and degree, first by course code"
