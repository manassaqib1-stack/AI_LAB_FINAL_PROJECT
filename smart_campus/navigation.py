"""Campus navigation using BFS, Uniform Cost Search and A*."""
from collections import deque
import heapq
import math

COORDS = {
    "Main_Gate": (0,4), "Bus_Stop": (0,1), "Medical_Center": (1,1), "Hostel": (2,0),
    "Parking": (2,4), "Admin_Block": (3,5), "Cafeteria": (4,1), "Student_Services": (6,5),
    "Library": (6,2), "Exam_Hall": (8,5), "Science_Block": (7,1), "AI_Lab": (9,2), "Seminar_Room": (10,4)
}
# Edge weights transcribed from the campus weighted-graph illustration on page 6 where legible.
WEIGHTED_EDGES = [
    ("Main_Gate", "Admin_Block", 4), ("Admin_Block", "Student_Services", 1),
    ("Admin_Block", "Exam_Hall", 2), ("Main_Gate", "Parking", 2),
    ("Main_Gate", "Bus_Stop", 1), ("Bus_Stop", "Parking", 2),
    ("Bus_Stop", "Medical_Center", 2), ("Medical_Center", "Hostel", 1),
    ("Parking", "Science_Block", 3), ("Hostel", "Cafeteria", 2),
    ("Cafeteria", "Science_Block", 3), ("Cafeteria", "Library", 2),
    ("Student_Services", "Library", 2), ("Library", "Science_Block", 3),
    ("Library", "AI_Lab", 3), ("Exam_Hall", "Science_Block", 3),
    ("Exam_Hall", "Seminar_Room", 1), ("Science_Block", "Seminar_Room", 2),
    ("Science_Block", "AI_Lab", 1), ("Main_Gate", "Hostel", 6)
]


def build_graph(weighted=True):
    """Build an undirected campus adjacency list, using unit edges for BFS or stated costs for weighted search."""
    graph = {node: [] for node in COORDS}
    for left, right, cost in WEIGHTED_EDGES:
        graph[left].append((right, cost if weighted else 1))
        graph[right].append((left, cost if weighted else 1))
    return graph


def bfs(start, goal):
    """Find a minimum-edge route on the unweighted campus graph using breadth-first search."""
    graph, queue, parent = build_graph(False), deque([start]), {start: None}
    while queue:
        node = queue.popleft()
        if node == goal: break
        for neighbor, _ in graph[node]:
            if neighbor not in parent:
                parent[neighbor] = node
                queue.append(neighbor)
    return _route_result(parent, start, goal, 1)


def _route_result(parent, start, goal, cost):
    """Reconstruct a path from a parent map and return a consistent route result object."""
    if goal not in parent:
        return {"found": False, "path": [], "cost": None, "algorithm": "No route"}
    path, current = [], goal
    while current is not None:
        path.append(current); current = parent[current]
    path.reverse()
    return {"found": True, "path": path, "cost": cost, "algorithm": ""}


def ucs(start, goal):
    """Find the least-cost route with Uniform Cost Search when no suitable heuristic is available."""
    graph, frontier, best, parent = build_graph(True), [(0, start)], {start: 0}, {start: None}
    while frontier:
        cost, node = heapq.heappop(frontier)
        if cost != best[node]: continue
        if node == goal:
            result = _route_result(parent, start, goal, cost); result["algorithm"] = "UCS"; return result
        for neighbor, edge in graph[node]:
            new_cost = cost + edge
            if new_cost < best.get(neighbor, math.inf):
                best[neighbor], parent[neighbor] = new_cost, node
                heapq.heappush(frontier, (new_cost, neighbor))
    result = _route_result(parent, start, goal, None); result["algorithm"] = "UCS"; return result


def _heuristic(node, goal):
    """Return a conservative scaled Euclidean distance heuristic for A* on weighted edges."""
    x1, y1 = COORDS[node]; x2, y2 = COORDS[goal]
    return 0.1 * math.hypot(x1-x2, y1-y2)


def astar(start, goal, heuristic_available=True):
    """Find a least-cost weighted route using A*; fall back to UCS if no heuristic is available."""
    if not heuristic_available:
        return ucs(start, goal)
    graph, frontier = build_graph(True), [( _heuristic(start, goal), 0, start)]
    best, parent = {start: 0}, {start: None}
    while frontier:
        _, cost, node = heapq.heappop(frontier)
        if cost != best[node]: continue
        if node == goal:
            result = _route_result(parent, start, goal, cost); result["algorithm"] = "A*"; return result
        for neighbor, edge in graph[node]:
            new_cost = cost + edge
            if new_cost < best.get(neighbor, math.inf):
                best[neighbor], parent[neighbor] = new_cost, node
                heapq.heappush(frontier, (new_cost + _heuristic(neighbor, goal), new_cost, neighbor))
    result = _route_result(parent, start, goal, None); result["algorithm"] = "A*"; return result


def find_route(start, goal, weighted=True, heuristic_available=True):
    """Select BFS for unweighted routes, A* for weighted routes with a heuristic, or UCS fallback."""
    if start not in COORDS or goal not in COORDS:
        raise ValueError("Unknown campus location. Choose a location from the campus map.")
    if not weighted:
        result = bfs(start, goal); result["algorithm"] = "BFS"; result["cost"] = len(result["path"])-1 if result["found"] else None
        return result
    return astar(start, goal, heuristic_available)
