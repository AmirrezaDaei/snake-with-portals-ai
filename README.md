# 🐍 Snake with Portals — AI Graph Search

A **Snake with Portals** project for an Artificial Intelligence course: a snake moves on a wrap-around grid (a torus), and two pairs of portals (`P` and `Q`) teleport it instantly. The goal is to eat every apple without hitting a wall or the snake's own body.

The project implements several **uninformed and informed search algorithms** (BFS, DFS, IDS, A\*, and Weighted A\*) and ships with a **web-based GUI** for manual play, running algorithms step by step, inspecting performance logs, and batch-testing every map.

---

## ✨ Features

- Full Snake game logic with wrap-around edges and bidirectional portals
- 5 search algorithms: **BFS**, **DFS**, **IDS**, **A\***, and **Weighted A\***
- 7 selectable heuristics for A\* (from the zero heuristic to a minimum spanning tree and a greedy tour)
- Single-file web UI with four tabs:
  - 🎮 **Manual Play** — play with arrow keys, `W/A/S/D`, or the on-screen D-pad
  - 🧠 **AI Solver** — pick an algorithm, heuristic, and weight; watch the solution animate on the board
  - 📊 **Logs** — table of runtime, visited nodes, path depth, and solve status
  - 🧪 **Batch Test** — run combinations of map × algorithm × heuristic × weight automatically
- Polished neon arcade visuals: animated snake with expressive eyes, glowing apples, spinning portals, rounded walls, confetti on victory, sound effects, and a sound toggle
- 10 ready-to-play maps in `maps/`
- Interactive `notebook.ipynb` with the implementation and step-by-step board rendering
- Per-search time limit (`time_limit`) to prevent runaway searches on large maps

---

## 🖼 Screenshots

![Manual Play](https://cdn.jsdelivr.net/gh/AmirrezaDaei/snake-with-portals-ai@93507f0/screenshots/manual-play.png?v=1)

![AI Solver](https://cdn.jsdelivr.net/gh/AmirrezaDaei/snake-with-portals-ai@93507f0/screenshots/ai-solver.png?v=1)

---

## 🗂 Project Structure

```text
.
├── main.py            # Entry point: search algorithms, heuristics, WebSocket server
├── game.py            # Map, Snake, and Game classes (game rules and state)
├── index.html         # Web UI (HTML/CSS/JS in a single file)
├── notebook.ipynb     # Interactive notebook version of the implementation
├── maps/
│   ├── map01.txt
│   ├── ...
│   └── map10.txt      # 10 maps of different sizes and difficulty
├── fonts/             # YekanBakh web font used by the UI
├── screenshots/       # UI screenshots used in this README
├── requirements.txt   # Python dependencies
├── .gitignore
├── LICENSE            # MIT License
└── README.md
```

---

## 🚀 Getting Started

### Requirements

- Python 3.10 or newer
- A modern web browser (Chrome / Firefox / Edge)

### Install and Run

```bash
# 1) Install dependencies (using a virtual environment is recommended)
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2) Start the app
python main.py
```

What happens next:

1. A local WebSocket server starts on port `8765`.
2. `index.html` opens automatically in your browser.
3. If the browser does not open automatically, open `index.html` manually (it must stay next to `main.py`).

> Closing the browser tab stops the server.

### Notebook

Open `notebook.ipynb` in Jupyter Notebook or VS Code and run the cells in order. It contains the same algorithms in an interactive form, along with text-based board rendering in the terminal/output.

---

## 🎮 Game Rules

| Map symbol | Meaning |
| :---: | --- |
| `S` | Snake's starting position (initial length is 1 cell) |
| `A` | Apple |
| `W` | Wall |
| `P` | First portal pair (exactly 2 cells) |
| `Q` | Second portal pair (exactly 2 cells) |
| `.` | Empty cell |

- Moving into a wall or into the snake's own body results in **`LOSS`**.
- Eating an apple increases the snake's length and score; otherwise the tail cell is removed.
- Eating all apples results in **`WIN`**.
- The board is a torus: stepping off one edge wraps around to the opposite edge.
- Entering a portal instantly moves the snake to the matching portal of the same type.

---

## 🧠 AI Implementation

### 1) State

Each node of the game graph is represented by a dictionary:

```python
state = {
    "snake": tuple([(r1, c1), (r2, c2), ...]),  # snake body from head to tail
    "apples": frozenset({(r, c), ...}),          # remaining apples
}
```

### 2) Transition Function (`next_state`)

Given a `state`, the `board`, and a move from `U`/`D`/`L`/`R`, it returns the next state, or `None` if the move hits a wall or the snake itself.

### 3) Algorithms

| Algorithm | Function | Characteristics |
| --- | --- | --- |
| **BFS** | `solve_bfs` | Complete and optimal in number of moves; memory-heavy on large maps |
| **DFS** | `solve_dfs` | Memory-light but incomplete/non-optimal; optional depth cap (`DFS_limit`) |
| **IDS** | `solve_ids` | Combines DFS and BFS; complete and optimal with linear memory, but slower |
| **A\*** | `solve_a_star` | Informed search using `g + h`; optimal when the heuristic is admissible |
| **Weighted A\*** | `solve_a_star` with weight | `g + w·h` with `w > 1`; faster, but the path may be suboptimal |

Every solver returns `(moves, visited_nodes)` and returns `([], visited_nodes)` if no path is found or the `time_limit` is exceeded.

### 4) Heuristics

| Function | Description |
| --- | --- |
| `dummy_heuristic` | Always 0 (turns A\* into uniform-cost search) |
| `apples_distance_from_head` | Sum of Manhattan distances from the head to all apples |
| `apples_distance_from_head_including_portals` | Sum of portal- and wrap-around-aware distances to all apples |
| `nearest_apple` | Wrap-around Manhattan distance to the closest apple |
| `nearest_apple_including_portals` | Portal-aware distance to the closest apple |
| `mst` | Closest apple to the head + minimum spanning tree over all apples (portal-aware) |
| `shortest_path_dijkstra` | Length of a greedy nearest-apple tour |

> Add or remove functions in the `heuristics` list in `main.py`; the UI and batch tester pick them up automatically.

### 5) Configuration

At the top of `main.py`:

```python
map_dir_path = "maps"   # directory containing the maps
DFS_limit = None        # DFS depth cap (None = unlimited)
IDS_max_depth = 1000    # maximum IDS depth
time_limit = 100.0      # per-search time limit in seconds
```

---

## 🖥 UI Guide

- **Map selector** and **sound toggle** (top right): switch between `map01.txt` … `map10.txt` and enable/disable sound effects.
- **Manual Play**: move the snake with the arrow keys, `W/A/S/D`, or the on-screen D-pad. Score and state are shown above the board.
- **AI Solver**: choose an algorithm. For A\* and Weighted A\*, heuristic and weight fields appear. After solving, the found path is animated on the board.
- **Logs**: every run on the selected map is recorded in a table (algorithm, heuristic, weight, time in ms, steps, visited nodes, and solved status).
- **Batch Test**: select maps, algorithms, heuristics, and weights; all combinations run automatically and results appear in a table per map. When running from the terminal (`python main.py`), the **Print logs to server console** buttons appear under the tables.

---

## 📓 Notebook

`notebook.ipynb` is the step-by-step educational version of the project:

1. Playing the game and moving the snake (`render_notebook` and `show_path`)
2. Defining the state and `next_state`
3. Implementing BFS, DFS, IDS, A\*, and Weighted A\*
4. Defining heuristics and the `heuristics` list
5. Running the server and UI from notebook cells

---

## 📄 Notes and Limitations

- Uninformed algorithms (BFS/DFS/IDS) can be very slow on large maps, which is why `time_limit` exists.
- A\* optimality depends on the heuristic being admissible; the heuristics in this project are not guaranteed to be admissible, and Weighted A\* with a weight greater than 1 may return a non-optimal path.
- The game state is kept in memory inside `Game`, and the server is single-user.
- `IPython` is optional and only used to print logs inside Jupyter; the app runs fine in a terminal without it.

---

## 📜 License

This project is licensed under the **MIT License**. See the [`LICENSE`](LICENSE) file for details.
