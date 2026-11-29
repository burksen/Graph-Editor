"""Where graphs come from, and how a finished graph is laid out.

Edit this file for: the import menu, named graphs, trees, Prüfer codes,
the line graph, complements, and Arrange.

Mixin: LibraryMixin
Writes vertices and edges through _insert_named_graph and _add_edge.
Reads the current selection through _active_subgraph in app.py.
"""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import messagebox, simpledialog

from .popups import acquire
from .widgets import GRID, flat_button


class LibraryMixin:
    def _import_common_dialog(self):
        win, fill = acquire(self, "import-graphs", "Import graphs", width=780, height=320)
        if not fill:
            return win
        specs = [
            ("K_mn", "Complete bipartite K_m,n"), ("Petersen", "Petersen graph"),
            ("Q_k", "Hypercube Q_k"), ("C_k", "Cycle C_k"), ("K_n", "Complete graph K_n"),
            ("P_n", "Path P_n"), ("kreg", "k-regular graph"), ("tree", "Tree"),
            ("seq", "Graphic sequence"),
            ("utrees", "Import Unique Spanning Trees"),
        ]
        host = tk.Frame(win, bg="white")
        host.pack(fill="both", expand=True, padx=8, pady=8)
        widgets = []
        for key, lab in specs:
            widgets.append(flat_button(host, text=lab, fg="black", bg="white",
                                     command=lambda k=key, w=win: self._import_choice(k, w)))
        widgets.append(flat_button(host, text="Cancel", fg="black", bg="white", command=win.destroy))
        self._reflow_widgets(win, host, widgets, 240)
        return win
    def _import_choice(self, key, parent):
        parent.destroy()
        if key == "Petersen":
            self._insert_named_graph(*self._petersen()); return
        if key == "K_mn":
            vals = self._ask_ints([("m", 3), ("n", 3)], "K_m,n")
            if vals: self._insert_named_graph(*self._k_mn(vals["m"], vals["n"]))
            return
        if key == "Q_k":
            vals = self._ask_ints([("k", 3)], "Q_k")
            if vals:
                if not 1 <= vals["k"] <= 6:
                    messagebox.showerror("Q_k", "Use k from 1 to 6."); return
                self._insert_named_graph(*self._hypercube(vals["k"]))
            return
        if key == "C_k":
            vals = self._ask_ints([("k", 5)], "C_k")
            if vals:
                if vals["k"] < 3:
                    messagebox.showerror("C_k", "k must be at least 3."); return
                self._insert_named_graph(*self._cycle(vals["k"]))
            return
        if key == "K_n":
            vals = self._ask_ints([("n", 4)], "K_n")
            if vals and vals["n"] >= 1:
                self._insert_named_graph(*self._complete(vals["n"]))
            return
        if key == "P_n":
            vals = self._ask_ints([("n", 4)], "P_n")
            if vals and vals["n"] >= 1:
                self._insert_named_graph(*self._path(vals["n"]))
            return
        if key == "kreg":
            vals = self._ask_ints([("n", 6), ("k", 3)], "k-regular")
            if not vals: return
            built = self._k_regular(vals["n"], vals["k"])
            if built is None:
                messagebox.showerror("k-regular graph", "Need 0 ≤ k < n and n·k even."); return
            self._insert_named_graph(*built); return
        if key == "tree":
            self._import_tree_dialog(); return
        if key == "utrees":
            self._unique_trees_dialog(); return
        if key == "seq":
            raw = simpledialog.askstring("Graphic sequence", "e.g. 3 3 2 2 2", parent=self)
            if raw is None: return
            try:
                seq = [int(x) for x in raw.replace(",", " ").split()]
            except ValueError:
                messagebox.showerror("Invalid Graphic Sequence", "Invalid Graphic Sequence"); return
            built = self._from_graphic_sequence(seq)
            if built is None:
                messagebox.showerror("Invalid Graphic Sequence", "Invalid Graphic Sequence"); return
            self._insert_named_graph(*built)
    def _ask_ints(self, fields, title):
        win = tk.Toplevel(self); win.title(title); win.configure(bg="white"); win.transient(self); win.grab_set()
        entries = {}
        for name, default in fields:
            row = tk.Frame(win, bg="white"); row.pack(padx=12, pady=6, anchor="w")
            tk.Label(row, text=f"{name} =", fg="black", bg="white").pack(side="left")
            e = tk.Entry(row, fg="black", bg="white", width=8); e.insert(0, str(default)); e.pack(side="left", padx=6)
            entries[name] = e
        out = {}
        def ok():
            try:
                for name, e in entries.items():
                    out[name] = int(e.get().strip())
            except ValueError:
                messagebox.showerror("Input", "Enter whole numbers.", parent=win); return
            win.destroy()
        def cancel():
            out.clear(); win.destroy()
        bar = tk.Frame(win, bg="white"); bar.pack(pady=8)
        flat_button(bar, text="OK", fg="black", bg="white", command=ok).pack(side="left", padx=6)
        flat_button(bar, text="Cancel", fg="black", bg="white", command=cancel).pack(side="left")
        win.wait_window()
        return out or None
    def _insert_named_graph(self, positions, edge_pairs):
        self._freeze_weights()
        base = max((v["x"] for v in self.vertices), default=0) + 3 * GRID if self.vertices else 0
        ids = []
        for x, y in positions:
            self.vertices.append({"id": self.next_vid, "x": base + x, "y": y,
                                  "label": self.default_label_for_new(),
                                  "kind": "integer" if not self.labels_wiped else None})
            self._assign_sig(self.vertices[-1], self.vertices[-1].get("label") or "")
            ids.append(self.next_vid); self.next_vid += 1
        for a, b in edge_pairs:
            self._add_edge(ids[a], ids[b], directed=False)
        self.commit(); self.redraw()
    def _cycle(self, k):
        r = max(2.0, k * 0.35) * GRID
        pos = [(r * math.cos(2 * math.pi * i / k + math.pi / 2),
                r * math.sin(2 * math.pi * i / k + math.pi / 2)) for i in range(k)]
        return pos, [(i, (i + 1) % k) for i in range(k)]
    def _path(self, n):
        return [((i - (n - 1) / 2) * GRID, 0.0) for i in range(n)], [(i, i + 1) for i in range(n - 1)]
    def _complete(self, n):
        if n == 1: pos = [(0, 0)]
        elif n == 2: pos = [(-GRID, 0), (GRID, 0)]
        else: pos, _ = self._cycle(n)
        return pos[:n], [(i, j) for i in range(n) for j in range(i + 1, n)]
    def _k_regular(self, n, k):
        if n < 1 or k < 0 or k >= n or (n * k) % 2 == 1:
            return None
        pos, _ = self._cycle(max(n, 3))
        if n == 1: pos = [(0.0, 0.0)]
        if n == 2: pos = [(-GRID, 0.0), (GRID, 0.0)]
        edges, seen = [], set()
        half = k // 2
        for i in range(n):
            for d in range(1, half + 1):
                j = (i + d) % n
                a, b = min(i, j), max(i, j)
                if (a, b) not in seen:
                    seen.add((a, b)); edges.append((a, b))
            if k % 2 == 1:
                j = (i + n // 2) % n
                a, b = min(i, j), max(i, j)
                if a != b and (a, b) not in seen:
                    seen.add((a, b)); edges.append((a, b))
        return pos[:n], edges
    def _k_mn(self, m, n):
        pos = [(-2 * GRID, (i - (m - 1) / 2) * GRID) for i in range(m)]
        pos += [(2 * GRID, (j - (n - 1) / 2) * GRID) for j in range(n)]
        return pos, [(i, m + j) for i in range(m) for j in range(n)]
    def _hypercube(self, k):
        n = 1 << k
        g = GRID * 1.35
        axes = [(g, 0.0), (0.0, g), (0.55 * g, 0.55 * g), (2.15 * g, 0.18 * g), (0.25 * g, 2.15 * g), (2.4 * g, 2.05 * g)]
        pos = []
        for i in range(n):
            x = y = 0.0
            for b in range(k):
                if (i >> b) & 1:
                    ax, ay = axes[b] if b < len(axes) else ((b + 1) * g, 0.35 * b * g)
                    x += ax; y += ay
            pos.append((x, y))
        edges = [(i, i ^ (1 << b)) for i in range(n) for b in range(k) if i < (i ^ (1 << b))]
        return pos, edges
    def _petersen(self):
        pos = []
        for r in (3.2 * GRID, 1.5 * GRID):
            for i in range(5):
                ang = 2 * math.pi * i / 5 + math.pi / 2
                pos.append((r * math.cos(ang), r * math.sin(ang)))
        edges = []
        for i in range(5):
            edges.append((i, (i + 1) % 5)); edges.append((i, i + 5)); edges.append((i + 5, ((i + 2) % 5) + 5))
        return pos, edges
    def _from_graphic_sequence(self, seq):
        n = len(seq)
        if any(d < 0 or d >= n for d in seq) or sum(seq) % 2 == 1:
            return None
        remaining = [(seq[i], i) for i in range(n)]
        adj = {i: set() for i in range(n)}
        edges = []
        while True:
            remaining = [(d, i) for d, i in remaining if d > 0]
            remaining.sort(reverse=True)
            if not remaining:
                break
            d, i = remaining[0]
            if d > len(remaining) - 1:
                return None
            for j in range(1, d + 1):
                dj, v = remaining[j]
                if dj <= 0:
                    return None
                adj[i].add(v); adj[v].add(i); edges.append((i, v))
                remaining[j] = (dj - 1, v)
            remaining[0] = (0, i)
        pos, _ = self._cycle(max(n, 3))
        if n == 1: pos = [(0, 0)]
        elif n == 2: pos = [(-GRID, 0), (GRID, 0)]
        return pos[:n], edges
    def _on_return(self, ev=None):
        w = self.focus_get()
        if w is not None and w.winfo_class() in ("Entry", "Text", "Spinbox"):
            return
        if self.tool == "linegraph" or self.linegraph_armed:
            self._build_line_graph()
    def _linegraph_tool(self):
        if self.selected_v or self.selected_e:
            self._build_line_graph(); return
        self.linegraph_armed = True
        self.status.config(text="Line Graph: highlight a graph, then press Enter.")
    def _build_line_graph(self):
        self.linegraph_armed = False
        verts, edges = self._active_subgraph()
        if not self.selected_v and not self.selected_e:
            messagebox.showerror("Line Graph", "Highlight a graph first, then press Enter."); return
        if not edges:
            messagebox.showerror("Line Graph", "error"); return
        try:
            pos = []
            for e in edges:
                u, w = self.v_by_id(e["u"]), self.v_by_id(e["v"])
                pos.append(((u["x"] + w["x"]) / 2, (u["y"] + w["y"]) / 2))
            pairs = []
            for i, a in enumerate(edges):
                sa = {a["u"], a["v"]}
                for j in range(i + 1, len(edges)):
                    if sa & {edges[j]["u"], edges[j]["v"]}:
                        pairs.append((i, j))
            self._insert_named_graph(pos, pairs)
        except Exception:
            messagebox.showerror("Line Graph", "error")
    def _import_tree_dialog(self):
        win = tk.Toplevel(self); win.title("Import tree"); win.configure(bg="white")
        fields = {}
        for name in ("Vertices", "Leaves", "maximum degree"):
            row = tk.Frame(win, bg="white"); row.pack(anchor="w", padx=12, pady=4)
            tk.Label(row, text=name + "?", fg="black", bg="white").pack(side="left")
            e = tk.Entry(row, width=8, fg="black", bg="white"); e.pack(side="left", padx=6)
            fields[name] = e
        rooted = tk.StringVar(value="unrooted")
        tk.Radiobutton(win, text="Rooted", variable=rooted, value="rooted", fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        tk.Radiobutton(win, text="Unrooted", variable=rooted, value="unrooted", fg="black", bg="white", selectcolor="white").pack(anchor="w", padx=12)
        def go():
            raw = {k: fields[k].get().strip() for k in fields}
            if any(not raw[k] for k in raw):
                messagebox.showerror("Import tree", "Invalid selection", parent=win); return
            try:
                n, L, D = int(raw["Vertices"]), int(raw["Leaves"]), int(raw["maximum degree"])
            except ValueError:
                messagebox.showerror("Import tree", "Invalid selection", parent=win); return
            built = self._make_tree(n, L, D, rooted.get() == "rooted")
            if built is None:
                messagebox.showerror("Import tree", "Invalid selection", parent=win); return
            pos, ed, root = built
            self._insert_named_graph(pos, ed)
            if root is not None:
                rv = self.vertices[-n + root]
                rv["label"] = ((rv.get("label") or "") + " R").strip()
                self._assign_sig(rv, rv["label"])
            win.destroy()
        flat_button(win, text="Import", fg="black", bg="white", command=go).pack(pady=8)
    def _make_tree(self, n, L, D, rooted):
        if n < 1 or L < 0 or D < 0: return None
        if n == 1:
            return ([(0.0, 0.0)], [], 0 if rooted else None) if L in (0, 1) else None
        if n == 2:
            return ([(-GRID, 0), (GRID, 0)], [(0, 1)], 0 if rooted else None) if L == 2 and D >= 1 else None
        if L < 2 or L > n - 1 or D < 2: return None
        internal = n - L; remain = 2 * (n - 1) - L
        if remain < 2 * internal or remain > D * internal: return None
        degs = [1] * L + [2] * internal
        extra = remain - 2 * internal; i = L
        while extra > 0 and i < n:
            take = min(D - degs[i], extra); degs[i] += take; extra -= take; i += 1
        if extra != 0: return None
        need = degs[:]; edges = []
        pending = [i for i in range(n) if need[i] == 1]
        internals = [i for i in range(n) if need[i] >= 2]
        while pending and internals:
            leaf = pending.pop(); internals.sort(key=lambda i: -need[i]); parent = internals[0]
            edges.append((leaf, parent)); need[leaf] -= 1; need[parent] -= 1
            if need[parent] == 1:
                internals.pop(0); pending.append(parent)
            elif need[parent] <= 0:
                internals.pop(0)
        left = [i for i in range(n) if need[i] > 0]
        for a, b in zip(left, left[1:]):
            edges.append((a, b)); need[a] -= 1; need[b] -= 1
        if len(edges) != n - 1: return None
        if rooted:
            root = max(range(n), key=lambda i: degs[i])
            adj = {i: [] for i in range(n)}
            for a, b in edges:
                adj[a].append(b); adj[b].append(a)
            layer = {root: 0}; q = [root]
            while q:
                u = q.pop(0)
                for v in adj[u]:
                    if v not in layer:
                        layer[v] = layer[u] + 1; q.append(v)
            buckets = {}
            for i, lev in layer.items():
                buckets.setdefault(lev, []).append(i)
            xy = {}
            for lev, ids in buckets.items():
                for j, i in enumerate(ids):
                    xy[i] = ((j - (len(ids) - 1) / 2) * 1.6 * GRID, -lev * 1.6 * GRID)
            return [xy[i] for i in range(n)], edges, root
        pos, _ = self._cycle(max(n, 3))
        return pos[:n], edges, None
    def _make_complement(self):
        verts, edges = self._active_subgraph(); ids = [v["id"] for v in verts]
        present = {tuple(sorted((e["u"], e["v"]))) for e in edges if e["u"] != e["v"]}
        pos = [(self.v_by_id(i)["x"], self.v_by_id(i)["y"]) for i in ids]
        pairs = [(a, b) for a in range(len(ids)) for b in range(a + 1, len(ids)) if tuple(sorted((ids[a], ids[b]))) not in present]
        self._insert_named_graph(pos, pairs)
    def _make_spanning(self):
        verts, _ = self._active_subgraph(); nb = self._undirected_neighbors(); ids = [v["id"] for v in verts]
        seen, pairs, idx = set(), [], {vid: i for i, vid in enumerate(ids)}
        for s in ids:
            if s in seen: continue
            seen.add(s); q = [s]
            while q:
                u = q.pop(0)
                for v in nb.get(u, []):
                    if v not in seen:
                        seen.add(v); pairs.append((idx[u], idx[v])); q.append(v)
        pos = [(self.v_by_id(i)["x"], self.v_by_id(i)["y"]) for i in ids]
        self._insert_named_graph(pos, pairs)
    def _arrange_dialog(self):
        win, fill = acquire(self, "arrange-graph", "Arrange graph", width=420, height=220)
        if not fill:
            return win
        tk.Label(win, text="Arrange graph", fg="black", bg="white",
                 font=("Helvetica", 12, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        flat_button(win, text="Arrange Tree", fg="black", bg="white",
                  command=lambda: self._arrange_tree_dialog(win)).pack(fill="x", padx=12, pady=4)
        flat_button(win, text="Extremal representation", fg="black", bg="white",
                  command=lambda: self._arrange_extremal() and win.destroy()).pack(fill="x", padx=12, pady=4)
        flat_button(win, text="Close", fg="black", bg="white", command=win.destroy).pack(pady=8)
    def _arrange_tree_dialog(self, parent):
        win, fill = acquire(self, "arrange-tree", "Arrange tree", width=420, height=280)
        if not fill:
            return win
        deg = tk.StringVar(value="high"); rooted = tk.StringVar(value="rooted")
        box = tk.LabelFrame(win, text="Arrange Tree:", fg="black", bg="white"); box.pack(fill="x", padx=12, pady=6)
        tk.Radiobutton(box, text="Highest degree on top", variable=deg, value="high", fg="black", bg="white", selectcolor="white").pack(anchor="w")
        tk.Radiobutton(box, text="Lowest degree on top", variable=deg, value="low", fg="black", bg="white", selectcolor="white").pack(anchor="w")
        tk.Radiobutton(box, text="Rooted", variable=rooted, value="rooted", fg="black", bg="white", selectcolor="white").pack(anchor="w")
        tk.Radiobutton(box, text="Unrooted", variable=rooted, value="unrooted", fg="black", bg="white", selectcolor="white").pack(anchor="w")
        flat_button(win, text="Arrange", fg="black", bg="white",
                  command=lambda: self._arrange_tree(deg.get()=="high", rooted.get()=="rooted") and win.destroy()).pack(pady=8)
    def _arrange_tree(self, high_on_top, rooted):
        verts, edges = self._active_subgraph()
        if not verts:
            messagebox.showerror("Arrange", "Highlight a tree first."); return False
        nb = self._undirected_neighbors(); ids = [v["id"] for v in verts]
        seen, comps, cyclic = set(), 0, False
        def dfs(u, p):
            nonlocal cyclic
            seen.add(u)
            for w in nb.get(u, []):
                if w == p: continue
                if w in seen: cyclic = True
                else: dfs(w, u)
        for i in ids:
            if i not in seen:
                comps += 1; dfs(i, None)
        if cyclic or comps != 1:
            messagebox.showerror("Arrange", "The highlight must be a single tree."); return False
        deg = {i: len(nb.get(i, [])) for i in ids}
        root = (max if high_on_top else min)(ids, key=lambda i: (deg[i], i))
        layer = {root: 0}; q = [root]
        while q:
            u = q.pop(0)
            kids = [w for w in nb.get(u, []) if w not in layer]
            kids.sort(key=lambda w: (-deg[w], w) if high_on_top else (deg[w], w))
            for w in kids:
                layer[w] = layer[u] + 1; q.append(w)
        buckets = {}
        for i, lev in layer.items():
            buckets.setdefault(lev, []).append(i)
        cx = sum(self.v_by_id(i)["x"] for i in ids) / len(ids)
        cy = sum(self.v_by_id(i)["y"] for i in ids) / len(ids)
        maxlev = max(layer.values()) if layer else 0
        for lev, group in buckets.items():
            for j, i in enumerate(group):
                v = self.v_by_id(i)
                v["x"] = cx + (j - (len(group) - 1) / 2) * 1.7 * GRID
                v["y"] = cy + (maxlev / 2 - lev) * 1.7 * GRID
        if rooted:
            rv = self.v_by_id(root)
            lab = (rv.get("label") or "").replace(" R", "").strip()
            rv["label"] = (lab + " R").strip() if lab else "R"
            self._assign_sig(rv, rv["label"])
        self._drop_lod()
        self.tool = "mouse"; self._paint_tools(); self.commit(); self.redraw(); return True
    def convert_graph_dialog(self):
        win, fill = acquire(self, "convert-graph", "Convert graph", width=640, height=220)
        if not fill:
            return win
        tk.Label(win, text="Convert graph", fg="black", bg="white", font=("Helvetica", 12, "bold")).pack(padx=12, pady=8)
        host = tk.Frame(win, bg="white")
        host.pack(fill="both", expand=True, padx=8, pady=8)
        widgets = [
            flat_button(host, text="Convert to line graph", fg="black", bg="white",
                      command=lambda: (win.destroy(), self._build_line_graph())),
            flat_button(host, text="Convert graph to matrix", fg="black", bg="white",
                      command=lambda: (win.destroy(), self.convert_matrix())),
            flat_button(host, text="Prüfer sequence", fg="black", bg="white",
                      command=lambda: (win.destroy(), self._prufer_dialog())),
        ]
        self._reflow_widgets(win, host, widgets, 200)
    def _prufer_dialog(self):
        win, fill = acquire(self, "prufer", "Prüfer sequence", width=360, height=160)
        if not fill:
            return win
        flat_button(win, text="Graph to sequence", fg="black", bg="white",
                  command=lambda: (win.destroy(), self._prufer_from_graph())).pack(fill="x", padx=12, pady=6)
        flat_button(win, text="Sequence to graph", fg="black", bg="white",
                  command=lambda: (win.destroy(), self._prufer_to_graph())).pack(fill="x", padx=12, pady=6)
    def _prufer_from_graph(self):
        verts, edges = self._active_subgraph()
        if not self.selected_v and not self.selected_e:
            messagebox.showerror("Prüfer sequence", "Highlight a tree first."); return
        ids = [v["id"] for v in verts]
        nb = {i: set() for i in ids}
        for e in edges:
            if e["u"] != e["v"] and e["u"] in nb and e["v"] in nb:
                nb[e["u"]].add(e["v"]); nb[e["v"]].add(e["u"])
        if len(ids) < 2 or sum(len(s) for s in nb.values()) // 2 != len(ids) - 1:
            messagebox.showerror("Prüfer sequence", "The highlight must be a tree."); return
        labels = {i: self._vsig(self.v_by_id(i)) for i in ids}
        def leaf_key(i):
            lab = labels[i]
            try: return (0, int(lab.split()[0]))
            except ValueError: return (1, lab)
        adj = {i: set(nb[i]) for i in ids}; remaining = set(ids); code = []
        while len(remaining) > 2:
            leaves = [i for i in remaining if len(adj[i]) == 1]
            if not leaves:
                messagebox.showerror("Prüfer sequence", "The highlight must be a tree."); return
            leaf = min(leaves, key=leaf_key); nbr = next(iter(adj[leaf]))
            code.append(labels[nbr]); adj[nbr].discard(leaf); remaining.remove(leaf)
        text = "P={" + ",".join(str(x) for x in code) + "}"
        xs = [self.v_by_id(i)["x"] for i in ids]
        ys = [self.v_by_id(i)["y"] for i in ids]
        z = max(self.zoom, 0.05)
        screen_w, screen_h = 80.0, 28.0
        left = max(xs) + GRID
        self.texts.append({
            "id": self.next_tid,
            "x": left + (screen_w / z) / 2.0,
            "y": sum(ys) / len(ys),
            "text": text, "size": 12 / z, "font": "Helvetica",
            "fill": self._palette()["fg"],
            "w": screen_w / z, "h": screen_h / z, "lock_w": False,
        })
        self._fit_text_box(self.texts[-1])
        self.next_tid += 1
        self.commit()
        self.redraw()
    def _prufer_to_graph(self):
        raw = simpledialog.askstring("Prüfer sequence", "Enter a sequence, e.g. 2,2,1", parent=self)
        if raw is None or not raw.strip(): return
        parts = [p.strip() for p in raw.replace("{", "").replace("}", "").replace("P=", "").replace(",", " ").split() if p.strip()]
        if not parts:
            messagebox.showerror("Prüfer sequence", "Invalid selection"); return
        n = len(parts) + 2
        labels = [str(i) for i in range(1, n + 1)]
        code = []
        for p in parts:
            try:
                if 1 <= int(p) <= n: code.append(str(int(p))); continue
            except ValueError:
                pass
            messagebox.showerror("Prüfer sequence", "Invalid selection"); return
        deg = {lab: 1 for lab in labels}
        for a in code: deg[a] += 1
        edges = []; live = set(labels)
        for a in code:
            leaf = min((x for x in live if deg[x] == 1), key=lambda x: int(x))
            edges.append((labels.index(leaf), labels.index(a)))
            deg[leaf] -= 1; deg[a] -= 1; live.discard(leaf)
        left = sorted(live, key=lambda x: int(x))
        if len(left) == 2:
            edges.append((labels.index(left[0]), labels.index(left[1])))
        pos, _ = self._cycle(max(n, 3))
        self._insert_named_graph(pos[:n], edges)
    def _unique_trees_dialog(self):
        win = tk.Toplevel(self)
        win.title("Unique spanning trees")
        win.configure(bg="white")
        win.transient(self)
        win.grab_set()
        chosen = {"orders": None}
        row = tk.Frame(win, bg="white")
        row.pack(padx=12, pady=(12, 4), anchor="w")
        tk.Label(row, text="import n =", fg="black", bg="white").pack(side="left")
        entry = tk.Entry(row, width=8, fg="black", bg="white")
        entry.insert(0, "6")
        entry.pack(side="left", padx=6)
        entry.focus_set()

        def import_one():
            try:
                n = int(entry.get().strip())
            except ValueError:
                messagebox.showerror("Unique spanning trees", "Enter a whole number from 1 to 20.", parent=win)
                return
            chosen["orders"] = [n]
            win.destroy()

        flat_button(win, text="OK", fg="black", bg="white", command=import_one).pack(pady=(4, 2))
        extra = tk.Frame(win, bg="white")

        def reveal():
            more_btn.pack_forget()
            tk.Label(extra, text="Import these orders", fg="black", bg="white").pack(anchor="w", padx=12, pady=(8, 2))
            grid = tk.Frame(extra, bg="white")
            grid.pack(padx=12, anchor="w")
            boxes = []
            for n in range(1, 21):
                var = tk.IntVar(value=1)
                tk.Checkbutton(
                    grid, text=str(n), variable=var, fg="black", bg="white", selectcolor="white",
                ).grid(row=(n - 1) // 5, column=(n - 1) % 5, padx=6, pady=2)
                boxes.append((n, var))

            def import_checked():
                orders = [n for n, var in boxes if var.get()]
                if not orders:
                    messagebox.showerror("Unique spanning trees", "Choose at least one order from 1 to 20.", parent=win)
                    return
                chosen["orders"] = orders
                win.destroy()

            flat_button(extra, text="Import selected", fg="black", bg="white", command=import_checked).pack(pady=8)
            extra.pack(fill="x", before=cancel)

        more_btn = flat_button(win, text="Import More", fg="black", bg="white", command=reveal)
        more_btn.pack(pady=(2, 8))
        cancel = flat_button(win, text="Cancel", fg="black", bg="white", command=win.destroy)
        cancel.pack(pady=(0, 10))
        win.protocol("WM_DELETE_WINDOW", win.destroy)
        win.wait_window()
        orders = chosen["orders"]
        if not orders:
            return
        if len(orders) == 1:
            self._import_unique_trees(orders[0])
        else:
            self._import_unique_tree_sets(orders)
    def _import_unique_trees(self, n):
        if n < 1 or n > 20:
            messagebox.showerror("Unique spanning trees", "Use a positive integer from 1 to 20.")
            return
        graphs = self._checked_free_trees(n)
        if graphs is None:
            return
        self._place_tree_gallery(graphs, n)
        messagebox.showinfo("Unique spanning trees", f"Imported {len(graphs)} unique trees on {n} vertices.")
    def _import_unique_tree_sets(self, orders):
        orders = [n for n in orders if 1 <= n <= 20]
        if not orders:
            messagebox.showerror("Unique spanning trees", "Use whole numbers from 1 to 20.")
            return
        built = []
        for n in orders:
            graphs = self._checked_free_trees(n)
            if graphs is None:
                return
            built.append((n, graphs))
        self._place_tree_groups(built)
        total = sum(len(graphs) for _, graphs in built)
        names = ", ".join(str(n) for n, _ in built)
        messagebox.showinfo("Unique spanning trees", f"Imported {total} trees for n = {names}.")
    def _checked_free_trees(self, n):
        expected = {
            1: 1, 2: 1, 3: 1, 4: 2, 5: 3, 6: 6, 7: 11, 8: 23, 9: 47, 10: 106,
            11: 235, 12: 551, 13: 1301, 14: 3159, 15: 7741, 16: 19320,
            17: 48629, 18: 123867, 19: 317955, 20: 823065,
        }
        graphs, sigs = self._unique_free_trees(n)
        if len(graphs) != expected[n] or len(sigs) != len(graphs):
            messagebox.showerror("Unique spanning trees", "Uniqueness check failed. Nothing was imported.")
            return None
        return graphs
    def _unique_free_trees(self, n):
        cache = getattr(self, "_free_tree_cache", None)
        if cache and n in cache:
            return cache[n]
        memo = {}

        def rooted(k):
            if k in memo:
                return memo[k]
            if k == 1:
                memo[k] = [()]
                return memo[k]
            out = []

            def compose(remain, max_key, acc):
                if remain == 0:
                    out.append(tuple(acc))
                    return
                for sz in range(1, remain + 1):
                    for child in rooted(sz):
                        key = (sz, child)
                        if key > max_key:
                            continue
                        compose(remain - sz, key, acc + [child])

            compose(k - 1, (k, ()), [])
            memo[k] = out
            return out

        def expand(tree):
            edges = []

            def walk(node, parent):
                me = walk.n
                walk.n += 1
                if parent is not None:
                    edges.append((parent, me))
                for child in node:
                    walk(child, me)

            walk.n = 0
            walk(tree, None)
            return edges

        def canonical(edges):
            adj = {i: [] for i in range(n)}
            for a, b in edges:
                adj[a].append(b)
                adj[b].append(a)
            if n == 1:
                return "()"
            deg = {i: len(adj[i]) for i in adj}
            leaves = [i for i in adj if deg[i] <= 1]
            remain = n
            while remain > 2:
                nxt = []
                for u in leaves:
                    remain -= 1
                    for v in adj[u]:
                        deg[v] -= 1
                        if deg[v] == 1:
                            nxt.append(v)
                leaves = nxt

            def name(root, blocked):
                def rec(u, p):
                    kids = [rec(v, u) for v in adj[u] if v != p and v != blocked]
                    kids.sort()
                    return "(" + "".join(kids) + ")"
                return rec(root, None)

            if len(leaves) == 1:
                return name(leaves[0], None)
            a, b = leaves[0], leaves[1]
            return "(" + "".join(sorted([name(a, b), name(b, a)])) + ")"

        seen = {}
        for tree in rooted(n):
            edges = expand(tree)
            seen.setdefault(canonical(edges), edges)
        result = list(seen.values()), set(seen)
        if getattr(self, "_free_tree_cache", None) is None:
            self._free_tree_cache = {}
        self._free_tree_cache[n] = result
        return result
    def _bulk_label_state(self):
        """One pass of the names already on the board. A catalog then takes the next names in order."""
        return {
            "n": 1,
            "labels": {v.get("label") for v in self.vertices if v.get("label") is not None},
            "sigs": {v.get("sig") for v in self.vertices if v.get("sig")},
        }
    def _bulk_take_label(self, state):
        if self.labels_wiped:
            return None
        n = state["n"]
        labels = state["labels"]
        while str(n) in labels:
            n += 1
        label = str(n)
        labels.add(label)
        state["n"] = n + 1
        return label
    def _bulk_take_sig(self, state, v, display):
        base = (display or "").strip() or f"id{v['id']}"
        sigs = state["sigs"]
        if base not in sigs:
            v["sig"] = base
            sigs.add(base)
            return
        k = 2
        while f"{base}{k}" in sigs:
            k += 1
        sig = f"{base}{k}"
        v["sig"] = sig
        sigs.add(sig)
    def _stamp_tree(self, n, edges, ox, oy, state=None):
        ids = []
        for x, y in self._tree_positions(n, edges):
            if state is None:
                label = self.default_label_for_new()
            else:
                label = self._bulk_take_label(state)
            self.vertices.append({"id": self.next_vid, "x": ox + x, "y": oy + y,
                                  "label": label,
                                  "kind": "integer" if not self.labels_wiped else None})
            if state is None:
                self._assign_sig(self.vertices[-1], self.vertices[-1].get("label") or "")
            else:
                self._bulk_take_sig(state, self.vertices[-1], self.vertices[-1].get("label") or "")
            ids.append(self.next_vid)
            self.next_vid += 1
        for a, b in edges:
            self._add_edge(ids[a], ids[b], directed=False)
        return ids
    def _caption(self, x, y, text):
        z = max(self.zoom, 0.05)
        self.texts.append({
            "id": self.next_tid, "x": x, "y": y, "text": text,
            "size": 14 / z, "font": "Helvetica", "fill": self._palette()["fg"],
            "w": 90 / z, "h": 28 / z, "lock_w": False,
        })
        self._fit_text_box(self.texts[-1])
        self.next_tid += 1
    def _place_tree_gallery(self, graphs, n):
        self._freeze_weights()
        v0 = len(self.vertices)
        t0 = len(self.texts)
        state = self._bulk_label_state()
        cols = max(1, math.ceil(math.sqrt(len(graphs))))
        span = (n + 2.2) * GRID
        origin = max((v["x"] for v in self.vertices), default=-span) + span
        for index, edges in enumerate(graphs):
            ox = origin + (index % cols) * span
            oy = - (index // cols) * span
            self._stamp_tree(n, edges, ox, oy, state)
        self._frame_added(v0, t0)
        self.commit()
        self.redraw()
    def _place_tree_groups(self, groups):
        """Stack each order in its own block, with a gap and an n = label."""
        self._freeze_weights()
        v0 = len(self.vertices)
        t0 = len(self.texts)
        state = self._bulk_label_state()
        span_for = lambda n: (n * 1.5 + 3.0) * GRID
        origin_x = max((v["x"] for v in self.vertices), default=-GRID) + span_for(max(n for n, _ in groups))
        cursor_y = max((v["y"] for v in self.vertices), default=0.0)
        for n, graphs in groups:
            span = span_for(n)
            cols = max(1, math.ceil(math.sqrt(len(graphs))))
            rows = math.ceil(len(graphs) / cols)
            self._caption(origin_x, cursor_y + 1.6 * GRID, f"n = {n}")
            for index, edges in enumerate(graphs):
                ox = origin_x + (index % cols) * span
                oy = cursor_y - (index // cols) * span
                self._stamp_tree(n, edges, ox, oy, state)
            cursor_y -= rows * span + 2.4 * GRID
        self._frame_added(v0, t0)
        self.commit()
        self.redraw()
    def _tree_positions(self, n, edges):
        adj = {i: [] for i in range(n)}
        for a, b in edges:
            adj[a].append(b)
            adj[b].append(a)
        root = 0
        if n > 1:
            deg = {i: len(adj[i]) for i in adj}
            leaves = [i for i in adj if deg[i] <= 1]
            remain = n
            while remain > 2 and leaves:
                nxt = []
                for u in leaves:
                    remain -= 1
                    for v in adj[u]:
                        deg[v] -= 1
                        if deg[v] == 1:
                            nxt.append(v)
                leaves = nxt
            root = leaves[0] if leaves else 0
        layer = {root: 0}
        parent = {root: None}
        order = [root]
        for u in order:
            for v in adj[u]:
                if v not in layer:
                    layer[v] = layer[u] + 1
                    parent[v] = u
                    order.append(v)
        buckets = {}
        for i, lev in layer.items():
            buckets.setdefault(lev, []).append(i)
        pos = {}
        for lev, ids in buckets.items():
            for j, i in enumerate(ids):
                pos[i] = ((j - (len(ids) - 1) / 2) * 1.35 * GRID, -lev * 1.35 * GRID)
        return [pos[i] for i in range(n)]
    def _longest_path(self, nb, ids):
        if not ids:
            return []
        if len(ids) == 1:
            return [ids[0]]
        seen, cyclic = set(), False

        def dfs(u, p):
            nonlocal cyclic
            seen.add(u)
            for v in nb.get(u, []):
                if v == p:
                    continue
                if v in seen:
                    cyclic = True
                else:
                    dfs(v, u)

        for i in ids:
            if i not in seen:
                dfs(i, None)
        if not cyclic:
            def farthest(start):
                dist = {start: 0}
                parent = {start: None}
                q = [start]
                while q:
                    u = q.pop(0)
                    for v in nb.get(u, []):
                        if v not in dist and v in nb:
                            dist[v] = dist[u] + 1
                            parent[v] = u
                            q.append(v)
                end = max(dist, key=dist.get)
                return end, parent
            start = ids[0]
            a, _ = farthest(start)
            b, parent = farthest(a)
            path = []
            while b is not None:
                path.append(b)
                b = parent.get(b)
            return list(reversed(path))
        best = []
        steps = [0]

        def walk(u, path, used):
            if steps[0] > 40000:
                return
            steps[0] += 1
            if len(path) > len(best):
                best[:] = path
            for v in nb.get(u, []):
                if v in used:
                    continue
                used.add(v)
                path.append(v)
                walk(v, path, used)
                path.pop()
                used.remove(v)

        for s in ids:
            walk(s, [s], {s})
            if steps[0] > 40000:
                break
        return best or [ids[0]]
    def _arrange_extremal(self):
        verts, _edges = self._active_subgraph()
        if not verts:
            messagebox.showerror("Extremal representation", "Highlight a graph first.")
            return False
        nb = self._undirected_neighbors()
        ids = [v["id"] for v in verts]
        seen, comps = set(), []
        for start_id in ids:
            if start_id in seen:
                continue
            comp, q = [], [start_id]
            seen.add(start_id)
            while q:
                u = q.pop()
                comp.append(u)
                for v in nb.get(u, []):
                    if v not in seen:
                        seen.add(v)
                        q.append(v)
            comps.append(comp)
        placed = []
        for comp in comps:
            nodes = [self.v_by_id(i) for i in comp]
            ax = sum(node["x"] for node in nodes) / len(nodes)
            ay = sum(node["y"] for node in nodes) / len(nodes)
            self._layout_extremal_one(comp, nb)
            nodes = [self.v_by_id(i) for i in comp]
            dx = sum(node["x"] for node in nodes) / len(nodes) - ax
            dy = sum(node["y"] for node in nodes) / len(nodes) - ay
            for node in nodes:
                node["x"] -= dx
                node["y"] -= dy
            relx = [node["x"] - ax for node in nodes]
            rely = [node["y"] - ay for node in nodes]
            placed.append({
                "ids": comp, "ax": ax, "ay": ay,
                "min_dx": min(relx), "max_dx": max(relx),
                "min_dy": min(rely), "max_dy": max(rely),
            })
        gap = 0.5 * GRID
        scales = [1.0] * len(placed)
        for i in range(len(placed)):
            for j in range(i + 1, len(placed)):
                fit = self._extremal_fit_scale(placed[i], placed[j], gap)
                if fit < scales[i]:
                    scales[i] = fit
                if fit < scales[j]:
                    scales[j] = fit
        for item, scale in zip(placed, scales):
            if scale >= 0.999:
                continue
            for vid in item["ids"]:
                node = self.v_by_id(vid)
                node["x"] = item["ax"] + (node["x"] - item["ax"]) * scale
                node["y"] = item["ay"] + (node["y"] - item["ay"]) * scale
        self._drop_lod()
        self.tool = "mouse"
        self._paint_tools()
        self.commit()
        self.redraw()
        return True
    def _extremal_clear(self, a, b, sa, sb, gap):
        """True when the scaled drawings do not meet on at least one axis."""
        def clear(origin_a, min_a, max_a, origin_b, min_b, max_b):
            a0 = origin_a + sa * min_a
            a1 = origin_a + sa * max_a
            b0 = origin_b + sb * min_b
            b1 = origin_b + sb * max_b
            return a1 + gap <= b0 or b1 + gap <= a0
        return clear(a["ax"], a["min_dx"], a["max_dx"], b["ax"], b["min_dx"], b["max_dx"]) or clear(
            a["ay"], a["min_dy"], a["max_dy"], b["ay"], b["min_dy"], b["max_dy"])
    def _extremal_fit_scale(self, a, b, gap):
        """Largest shared scale at which these two drawings stay apart.
        The centroid stays inside each drawing, so a smaller scale cannot create a new overlap.
        """
        if self._extremal_clear(a, b, 1.0, 1.0, gap):
            return 1.0
        if not self._extremal_clear(a, b, 0.0, 0.0, gap):
            return 1.0
        lo, hi = 0.0, 1.0
        for _ in range(24):
            mid = (lo + hi) / 2.0
            if self._extremal_clear(a, b, mid, mid, gap):
                lo = mid
            else:
                hi = mid
        return lo
    def _layout_extremal_one(self, ids, nb):
        path = self._longest_path(nb, ids)
        if not path:
            return
        cx = sum(self.v_by_id(i)["x"] for i in ids) / len(ids)
        cy = sum(self.v_by_id(i)["y"] for i in ids) / len(ids)
        gap = 1.45 * GRID
        span = (len(path) - 1) * gap
        for i, vid in enumerate(path):
            node = self.v_by_id(vid)
            node["x"] = cx - span / 2 + i * gap
            node["y"] = cy
        on_path = set(path)
        used = set(on_path)
        side = 1
        for pid in path:
            anchor = self.v_by_id(pid)
            branch_i = 0
            for nbr in list(nb.get(pid, [])):
                if nbr not in ids or nbr in used:
                    continue
                comp = []
                q = [nbr]
                used.add(nbr)
                while q:
                    u = q.pop(0)
                    comp.append(u)
                    for w in nb.get(u, []):
                        if w in ids and w not in used and w not in on_path:
                            used.add(w)
                            q.append(w)
                layer = {nbr: 1}
                order = [nbr]
                for u in order:
                    kids = [w for w in comp if w in nb.get(u, []) and w not in layer]
                    for w in kids:
                        layer[w] = layer[u] + 1
                        order.append(w)
                buckets = {}
                for u, lev in layer.items():
                    buckets.setdefault(lev, []).append(u)
                for lev, group in buckets.items():
                    for j, u in enumerate(group):
                        node = self.v_by_id(u)
                        node["x"] = anchor["x"] + (j - (len(group) - 1) / 2) * gap + branch_i * 0.35 * GRID
                        node["y"] = cy + side * lev * gap
                side *= -1
                branch_i += 1
