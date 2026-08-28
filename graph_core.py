"""
graph_core.py
Finite undirected graph representation for the sandpile / chip-firing explorer.

Wraps networkx.Graph with:
  - standard family constructors (paths, cycles, complete, complete bipartite)
  - vertex/edge editing
  - sink selection
  - reduced Laplacian construction
  - spanning tree count via the Matrix-Tree theorem
"""

from __future__ import annotations
import itertools
import networkx as nx
import numpy as np
import sympy as sp


class SandpileGraph:
    """A finite connected undirected graph with a distinguished sink vertex."""

    def __init__(self):
        self.G = nx.Graph()
        self.sink = None

    # ---------- family constructors ----------

    @classmethod
    def path(cls, n: int) -> "SandpileGraph":
        sg = cls()
        sg.G = nx.path_graph(n)
        sg.sink = 0
        return sg

    @classmethod
    def cycle(cls, n: int) -> "SandpileGraph":
        if n < 3:
            raise ValueError("Cycle needs at least 3 vertices.")
        sg = cls()
        sg.G = nx.cycle_graph(n)
        sg.sink = 0
        return sg

    @classmethod
    def complete(cls, n: int) -> "SandpileGraph":
        sg = cls()
        sg.G = nx.complete_graph(n)
        sg.sink = 0
        return sg

    @classmethod
    def complete_bipartite(cls, m: int, n: int) -> "SandpileGraph":
        sg = cls()
        sg.G = nx.complete_bipartite_graph(m, n)
        sg.sink = 0
        return sg

    @classmethod
    def empty(cls) -> "SandpileGraph":
        """Start from nothing, for user-built graphs."""
        return cls()

    @classmethod
    def random_connected(cls, n: int, extra_edge_prob: float = 0.3, seed=None) -> "SandpileGraph":
        """A random connected graph: random spanning tree + extra random edges."""
        rng = np.random.default_rng(seed)
        sg = cls()
        # random tree first, guarantees connectivity
        nodes = list(range(n))
        rng.shuffle(nodes)
        G = nx.Graph()
        G.add_nodes_from(range(n))
        for i in range(1, n):
            j = nodes[rng.integers(0, i)]
            G.add_edge(nodes[i], j)
        # sprinkle extra edges
        for u, v in itertools.combinations(range(n), 2):
            if not G.has_edge(u, v) and rng.random() < extra_edge_prob:
                G.add_edge(u, v)
        sg.G = G
        sg.sink = 0
        return sg

    # ---------- editing ----------

    def add_vertex(self, v=None):
        if v is None:
            v = max(self.G.nodes, default=-1) + 1
        self.G.add_node(v)
        if self.sink is None:
            self.sink = v
        return v

    def remove_vertex(self, v):
        if v == self.sink:
            raise ValueError("Cannot remove the sink. Choose a new sink first.")
        self.G.remove_node(v)

    def add_edge(self, u, v):
        if u == v:
            raise ValueError("Self-loops are not supported.")
        self.G.add_edge(u, v)

    def remove_edge(self, u, v):
        self.G.remove_edge(u, v)

    def set_sink(self, v):
        if v not in self.G.nodes:
            raise ValueError("Vertex not in graph.")
        self.sink = v

    # ---------- queries ----------

    def vertices(self):
        return list(self.G.nodes)

    def non_sink_vertices(self):
        return [v for v in self.G.nodes if v != self.sink]

    def edges(self):
        return list(self.G.edges)

    def degree(self, v):
        return self.G.degree(v)

    def neighbors(self, v):
        return list(self.G.neighbors(v))

    def is_connected(self):
        if len(self.G.nodes) == 0:
            return False
        return nx.is_connected(self.G)

    def validate(self):
        """Raises with a clear message if the graph isn't usable for chip-firing."""
        if self.sink is None or self.sink not in self.G.nodes:
            raise ValueError("No valid sink is set.")
        if len(self.G.nodes) < 2:
            raise ValueError("Graph needs at least 2 vertices (a sink and one more).")
        if not self.is_connected():
            raise ValueError("Graph must be connected — the sandpile group is only "
                              "defined for connected graphs.")
        if any(self.G.degree(v) == 0 for v in self.G.nodes):
            raise ValueError("Every vertex must have degree >= 1.")

    # ---------- linear algebra ----------

    def full_laplacian(self, order=None) -> sp.Matrix:
        order = order or list(self.G.nodes)
        L = sp.zeros(len(order), len(order))
        idx = {v: i for i, v in enumerate(order)}
        for v in order:
            L[idx[v], idx[v]] = self.G.degree(v)
        for u, v in self.G.edges:
            L[idx[u], idx[v]] -= 1
            L[idx[v], idx[u]] -= 1
        return L

    def reduced_laplacian(self):
        """Returns (L~, ordering of non-sink vertices) with the sink row/col removed."""
        order = [self.sink] + self.non_sink_vertices()
        L = self.full_laplacian(order)
        L_tilde = L[1:, 1:]
        return L_tilde, order[1:]

    def spanning_tree_count(self) -> int:
        """Matrix-Tree theorem: tau(G) = det(reduced Laplacian)."""
        L_tilde, _ = self.reduced_laplacian()
        return int(round(float(L_tilde.det())))
