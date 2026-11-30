# Graph Editor

A desktop program for drawing a graph and asking questions about it. Vertices and edges go on a board. Analyze reports the usual invariants. Common graphs can be imported instead of drawn by hand. Learn mode and Quiz mode follow West, Introduction to Graph Theory, chapters 1–7, with visual proofs and a large set of practice questions.

## Download and run

The repository is public. On the GitHub page, Code then Download ZIP works with no account. git clone works the same way. The ZIP unpacks to a folder named Graph-Editor-main.

Python 3.10 or newer, with Tk, is required. The python.org installers for macOS and Windows include Tk. Linux package names, Homebrew Tk, and conda are under Requirements and Install.

From the unpacked folder, or from the clone:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 graph_editor_25.py
```

On Windows, in a command prompt:

```bash
py -3 -m venv .venv
.venv\Scripts\activate
py -3 -m pip install -r requirements.txt
py -3 graph_editor_25.py
```

requirements.txt installs PyMuPDF and NetworkX. Drawing and Analyze run without them. PyMuPDF is only needed to show the lecture PDFs in Learn mode. Without it, the notes pane shows an install message and the program keeps running. NetworkX is only for the quiz-bank checker. If Tk is missing, the program says so and stops.

## Requirements

Python 3.10 or newer, with Tk. Tk is not a pip package. It comes with the python.org installers on macOS and Windows, and with the `python3-tk` package on Linux. In conda, the `tk` package supplies it.

Learn mode draws the lecture notes with PyMuPDF. The rest of the program runs without it. Checking the quiz bank needs NetworkX. Neither is required to draw a graph or run Analyze.

## Install

From this folder.

### macOS

Use the Python from [python.org](https://www.python.org/downloads/macos/). That installer includes Tk. Homebrew Python does not, until Tk is installed separately:

```bash
brew install python-tk
```

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

### Windows

Use the Python installer from [python.org](https://www.python.org/downloads/windows/). It includes Tk. In a command prompt:

```bash
py -3 -m venv .venv
.venv\Scripts\activate
py -3 -m pip install -r requirements.txt
```

### Linux

```bash
sudo apt install python3 python3-tk python3-venv python3-pip
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

### conda

```bash
conda env create -f environment.yml
conda activate graph-editor
```

## Launch

```bash
python3 graph_editor_25.py
```

On Windows, `py -3 graph_editor_25.py` does the same thing. Run it from this folder. If Tk is missing, the program says so and stops.

## What it does

Hold E and drag from a vertex to draw an edge. The other tools add vertices, arrows, and weights, and they edit labels. Text boxes and freehand drawings sit on the board. Night mode switches the colors.

Import graphs brings in complete graphs, complete bipartite graphs, cycles, paths, hypercubes, the Petersen graph, regular graphs, trees, a graphic sequence, and the unique trees on a given number of vertices. Arrange lays out a highlighted graph. Physics pushes the highlighted vertices around. Red vertices stay pinned.

Analyze opens one window of checks, grouped by topic. A check that belongs to a textbook section is labeled like `1.1: Name`. The list covers counts, connectivity, paths and distance, trees, matchings, coloring, planarity, edge coloring, Hamiltonian and Eulerian questions, flows, and subgraphs. Algorithms are listed twice: once under Algorithms, and again under their subject.

Convert graph turns the highlight into a line graph, an adjacency matrix, or a Prüfer sequence. Visualize matrix also builds the degree matrix, the Laplacian, the signless Laplacian, and the normalized Laplacian, and it can open a 3D view.

Learn Mode opens a second board with the chapter list. A lesson walks through a statement and its proof on the graph. The notes pane shows the chapter PDFs. Quiz Mode, beside it, runs a section quiz, a chapter test, or an exam from the chapters that are checked. A finished round writes a study report under `quiz_results/`, `test_results/`, or `exam_results/`.

Undo, redo, save, and open are on the side panel. A saved graph is a JSON file.

## Tests

These need a display, because they open the real windows:

```bash
python3 tests/check_analyze.py
python3 tests/check_learn_mode.py
python3 tests/check_quiz_mode.py
python3 tests/check_drag_edge.py
python3 tests/check_text_box_zoom.py
```

On macOS that is the whole command. The same is true on Windows. On a Linux machine with no display, including CI, put `xvfb-run -a` in front:

```bash
xvfb-run -a python3 tests/check_analyze.py
```

The quiz-bank checker is separate and needs NetworkX:

```bash
python3 quiz_mode/tools/validate.py
```
