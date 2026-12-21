"""
Snake with Portals - AI search project

Standalone entry point: runs the local WebSocket server that powers the
browser UI (index.html) and solves the game with BFS / DFS / IDS / A* /
Weighted A*.

Run with:
    python main.py
"""

# needed libraries
import os
import json
import time
import heapq
import asyncio
import itertools
import webbrowser
from collections import deque
from functools import partial
from copy import deepcopy

import websockets
from game import *

try:
    from IPython.display import display, HTML
except ImportError:  # running outside Jupyter / IPython
    def display(*args, **kwargs):
        pass

    def HTML(*args, **kwargs):
        return ""


# ---------------
# Configs
map_dir_path = "maps"

DIRECTIONS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}

DFS_limit = None
IDS_max_depth = 1000
time_limit = 100.0

# ---------------
"""
Snake Needs Your HELP!!

step 1. define your state.

When traversing the game graph, a node is uniquely described by the
snake's body (ordered from head to tail) and the set of remaining apples.
"""


def _state_key(state):
    """Hashable representation of a search state."""
    return (state["snake"], state["apples"])


# ---------------
"""
step 2. now you need to calculate the next state.

Think in the game graph: when the snake makes a move, what would the next
child node be? Returns None if the move is illegal (wall / self collision).
"""


def next_state(state, board, action):
    """Return the next state according to the board and action, or None."""
    snake = list(state["snake"])
    apples = set(state["apples"])

    dr, dc = DIRECTIONS[action]
    head_r, head_c = snake[0]

    new_r = (head_r + dr) % board.height
    new_c = (head_c + dc) % board.width

    if (new_r, new_c) in board.portals:
        new_r, new_c = board.portals[(new_r, new_c)]

    new_head = (new_r, new_c)

    if new_head in apples:
        apples.remove(new_head)
    else:
        snake.pop()

    if new_head in board.walls or new_head in snake:
        return None

    snake.insert(0, new_head)

    return {"snake": tuple(snake), "apples": frozenset(apples)}


# ---------------
"""
step 3. implement solvers.

If the solver finds a path it returns (path, number of visited nodes).
If it cannot find a path or exceeds the time limit it returns ([], visited).
"""


def solve_bfs(game):
    start_time = time.perf_counter()
    board = game.board
    initial_state = game.get_initial_state()

    fringe = deque()
    fringe.append((initial_state, []))
    visited_states = set()

    while fringe:
        if time.perf_counter() - start_time > time_limit:
            return [], len(visited_states)

        expanded_state, path = fringe.popleft()
        key = _state_key(expanded_state)

        if key in visited_states:
            continue

        visited_states.add(key)

        if len(expanded_state["apples"]) == 0:
            return path, len(visited_states)

        for direction in DIRECTIONS:
            new_state = next_state(expanded_state, board, direction)
            if new_state is not None:
                fringe.append((new_state, path + [direction]))

    return [], len(visited_states)


def solve_dfs(game, DFS_limit=None):
    start_time = time.perf_counter()
    board = game.board
    initial_state = game.get_initial_state()

    fringe = []
    fringe.append((initial_state, []))
    visited_states = set()

    while fringe:
        if time.perf_counter() - start_time > time_limit:
            return [], len(visited_states)

        expanded_state, path = fringe.pop()
        key = _state_key(expanded_state)

        if key in visited_states:
            continue

        visited_states.add(key)

        if len(expanded_state["apples"]) == 0:
            return path, len(visited_states)

        if DFS_limit is not None and len(path) >= DFS_limit:
            continue

        for direction in DIRECTIONS:
            new_state = next_state(expanded_state, board, direction)
            if new_state is not None:
                fringe.append((new_state, path + [direction]))

    return [], len(visited_states)


def depth_limited_search(board, state, depth_limit, visited, total_visited_set):
    """Iterative depth-limited DFS used by IDS.

    Returns a path (list of moves) or None. `visited` maps a state key to the
    depth it was expanded at (a state reached again with a smaller depth is
    re-expanded), while `total_visited_set` counts every state touched during
    the whole iterative-deepening run.
    """
    stack = [(state, [], 0)]

    while stack:
        current_state, path, depth = stack.pop()
        key = _state_key(current_state)

        if key in visited and visited[key] <= depth:
            continue

        visited[key] = depth
        total_visited_set.add(key)

        if len(current_state["apples"]) == 0:
            return path

        if depth >= depth_limit:
            continue

        for direction in DIRECTIONS:
            new_state = next_state(current_state, board, direction)
            if new_state is not None:
                stack.append((new_state, path + [direction], depth + 1))

    return None


def solve_ids(game, max_depth=IDS_max_depth):
    """Iterative Deepening Search up to max_depth."""
    start_time = time.perf_counter()
    board = game.board
    initial_state = game.get_initial_state()
    total_visited_set = set()

    for depth in range(max_depth + 1):
        if time.perf_counter() - start_time > time_limit:
            return [], len(total_visited_set)

        visited = {}
        path = depth_limited_search(
            board, initial_state, depth, visited, total_visited_set
        )

        if path:
            return path, len(total_visited_set)

    return [], len(total_visited_set)


"""
DO NOT FORGET TO ADD YOUR HEURISTIC FUNCTIONS' NAME TO THE heuristics LIST BELOW,
OTHERWISE THE GUI WOULDN'T RECOGNIZE IT."""


def dummy_heuristic(state, board):
    return 0


def manhattan_distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def manhattan_distance_including_borders(a, b, board):
    return (
        min(abs(a[0] - b[0]), board.height - abs(a[0] - b[0]))
        + min(abs(a[1] - b[1]), board.width - abs(a[1] - b[1]))
    )


def least_distance(a, b, board):
    direct = manhattan_distance_including_borders(a, b, board)

    via_portal = float("inf")
    for entry, exit_ in board.portals.items():
        d1 = (
            manhattan_distance_including_borders(a, entry, board)
            + manhattan_distance_including_borders(exit_, b, board)
        )
        d2 = (
            manhattan_distance_including_borders(a, exit_, board)
            + manhattan_distance_including_borders(entry, b, board)
        )
        via_portal = min(via_portal, d1, d2)

    return min(direct, via_portal)


def apples_distance_from_head(state, board):
    snake_head = state["snake"][0]
    apples = state["apples"]
    return sum(manhattan_distance(snake_head, apple) for apple in apples)


def apples_distance_from_head_including_portals(state, board):
    snake_head = state["snake"][0]
    apples = state["apples"]
    return sum(least_distance(snake_head, apple, board) for apple in apples)


def nearest_apple(state, board):
    snake_head = state["snake"][0]
    apples = state["apples"]

    if not apples:
        return 0

    return min(
        manhattan_distance_including_borders(snake_head, apple, board)
        for apple in apples
    )


def nearest_apple_including_portals(state, board):
    snake_head = state["snake"][0]
    apples = state["apples"]

    if not apples:
        return 0

    return min(least_distance(snake_head, apple, board) for apple in apples)


def mst(state, board):
    """Minimum spanning tree over apples + head-to-tree connection."""
    apples = state["apples"]
    if not apples:
        return 0

    head = state["snake"][0]
    min_head_to_apple = min(least_distance(head, apple, board) for apple in apples)

    unvisited = set(apples)
    current = next(iter(unvisited))
    unvisited.remove(current)

    mst_cost = 0
    distance = {apple: float("inf") for apple in apples}

    while unvisited:
        for apple in unvisited:
            d = least_distance(current, apple, board)
            distance[apple] = min(distance[apple], d)

        next_ = min(unvisited, key=lambda x: distance[x])
        mst_cost += distance[next_]
        unvisited.remove(next_)
        current = next_

    return min_head_to_apple + mst_cost


def shortest_path_dijkstra(state, board):
    """Greedy nearest-apple tour length using the portal-aware distance."""
    current_position = state["snake"][0]
    apples = set(state["apples"])

    total_distance = 0

    while apples:
        best_apple = None
        best_distance = float("inf")

        for apple in apples:
            d = least_distance(current_position, apple, board)
            if d < best_distance:
                best_distance = d
                best_apple = apple

        if best_apple is None:
            break

        total_distance += best_distance
        current_position = best_apple
        apples.remove(best_apple)

    return total_distance


heuristics = [
    dummy_heuristic,
    apples_distance_from_head,
    apples_distance_from_head_including_portals,
    nearest_apple,
    nearest_apple_including_portals,
    mst,
    shortest_path_dijkstra,
]
heuristic_map = {func.__name__: func for func in heuristics}


def solve_a_star(game, heuristic, weight=1):
    if heuristic is None:
        heuristic = dummy_heuristic

    start_time = time.perf_counter()
    board = game.board
    initial_state = game.get_initial_state()

    counter = itertools.count()

    initial_g = 0
    initial_f = weight * heuristic(initial_state, board)

    fringe = []
    heapq.heappush(
        fringe, (initial_f, initial_g, next(counter), initial_state, [])
    )
    visited_states = set()

    while fringe:
        if time.perf_counter() - start_time > time_limit:
            return [], len(visited_states)

        f, g, _, expanded_state, path = heapq.heappop(fringe)
        key = _state_key(expanded_state)

        if key in visited_states:
            continue

        visited_states.add(key)

        if len(expanded_state["apples"]) == 0:
            return path, len(visited_states)

        for direction in DIRECTIONS:
            new_state = next_state(expanded_state, board, direction)
            if new_state is not None:
                new_g = g + 1
                new_f = new_g + weight * heuristic(new_state, board)
                heapq.heappush(
                    fringe,
                    (new_f, new_g, next(counter), new_state, path + [direction]),
                )

    return [], len(visited_states)


# ---------------
"""
Time to see our snake!
"""


def is_running_in_jupyter():
    try:
        shell = get_ipython().__class__.__name__

        if shell == "ZMQInteractiveShell":
            return True
        elif shell == "TerminalInteractiveShell":
            return False
        else:
            return False

    except NameError:
        return False


async def handler(websocket, game, shutdown_event):
    print("Browser connected.")

    await websocket.send(
        json.dumps(
            {"type": "env", "env": "jupyter" if is_running_in_jupyter() else "shell"}
        )
    )

    try:
        async for message in websocket:
            data = json.loads(message)
            msg_type = data.get("type")

            if msg_type == "init":
                game.reset(os.path.join(map_dir_path, data.get("map")))
                await websocket.send(json.dumps(game.get_state_dict()))

            elif msg_type == "move":
                key = data.get("key")
                game.move(key)
                await websocket.send(json.dumps(game.get_state_dict()))

            elif msg_type == "solve_ai":
                algo = data.get("algorithm")
                heuristic_name = heuristic_map.get(data.get("heuristic"))
                weight = None
                try:
                    weight = float(data.get("weight"))
                except (TypeError, ValueError):
                    pass

                game.reset(os.path.join(map_dir_path, data.get("map")))
                await websocket.send(json.dumps(game.get_state_dict()))

                moves = []
                visited_nodes = 0
                start_time = time.perf_counter()

                if algo == "BFS":
                    moves, visited_nodes = solve_bfs(game)
                elif algo == "DFS":
                    moves, visited_nodes = solve_dfs(game, DFS_limit)
                elif algo == "IDS":
                    moves, visited_nodes = solve_ids(game, IDS_max_depth)
                elif algo == "A_STAR":
                    moves, visited_nodes = solve_a_star(game, heuristic_name, 1)
                elif algo == "WEIGHTED_A_STAR":
                    moves, visited_nodes = solve_a_star(
                        game, heuristic_name, weight if weight is not None else 1
                    )

                end_time = time.perf_counter()
                execution_time_ms = (end_time - start_time) * 1000

                await websocket.send(
                    json.dumps(
                        {
                            "type": "ai_solution",
                            "moves": moves,
                            "executionTimeMs": execution_time_ms,
                            "visitedNodes": visited_nodes,
                        }
                    )
                )

            elif msg_type == "get-maps":
                map_files = [
                    f for f in os.listdir(map_dir_path) if f.endswith(".txt")
                ]
                await websocket.send(json.dumps({"type": "maps", "maps": map_files}))

            elif msg_type == "get-heuristics":
                await websocket.send(
                    json.dumps(
                        {"type": "heuristics", "heuristics": list(heuristic_map.keys())}
                    )
                )

            elif msg_type == "print-logs":
                log_text = data.get("text")
                display(HTML(log_text))

    except websockets.exceptions.ConnectionClosed:
        print("Browser closed.")
        shutdown_event.set()
    finally:
        print("Browser closed.")
        shutdown_event.set()


async def run_ui(game):
    file_path = os.path.abspath("index.html")
    if not os.path.isfile(file_path):
        print("index.html not found!!, make sure it's in the same path as this file")

    shutdown_event = asyncio.Event()
    bound_handler = partial(handler, game=game, shutdown_event=shutdown_event)

    print("Running server on port 8765...")
    async with websockets.serve(bound_handler, "localhost", 8765):
        webbrowser.open(f"file://{file_path}")
        await shutdown_event.wait()


def main():
    map_file_path = os.path.join(map_dir_path, "map01.txt")

    print("Welcome to Snake Portals!")
    game_instance = Game(map_file_path)
    asyncio.run(run_ui(game_instance))


if __name__ == "__main__":
    main()
