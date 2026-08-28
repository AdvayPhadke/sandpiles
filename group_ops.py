"""
group_ops.py
The algebraic side: the sandpile group K(G) = Z^(n-1) / im(L~), its Smith
Normal Form decomposition, recurrent configurations as group elements, and
the group operation a*b = stab(a+b).

Enumeration of recurrent configurations is exponential in the worst case
(bounded by prod(deg(v)) over non-sink v), so it's capped and meant for
small demonstration graphs, exactly as scoped in Phase 6/8. Each candidate
is tested with Dhar's burning algorithm (linear time) rather than by
simulating reachability, which is what keeps this tractable at all.
"""

from __future__ import annotations
import itertools
from typing import Dict, List, Tuple

import sympy as sp
from sympy.matrices.normalforms import smith_normal_form as _snf

from graph_core import SandpileGraph
from sandpile import (
    Config, is_recurrent, is_stable, stabilize, config_add, max_stable_config,
)

ENUMERATION_CAP = 200_000  # safety cap on prod(deg(v)) before we refuse to enumerate


def smith_normal_form(sg: SandpileGraph):
    """Returns (S, invariant_factors) where S is the SNF of the reduced Laplacian
    and invariant_factors is the list of nontrivial diagonal entries d_i > 1
    (the d_i with d_i | d_{i+1}, so that K(G) = Z/d_1 x ... x Z/d_r)."""
    L_tilde, order = sg.reduced_laplacian()
    S = _snf(L_tilde)
    n = S.shape[0]
    diag = [S[i, i] for i in range(n)]
    invariant_factors = [int(d) for d in diag if d != 1]
    # SNF should have exactly one 0 for a connected graph's reduced Laplacian... actually
    # for a *reduced* Laplacian of a connected graph it's nonsingular, so no zero entries.
    return S, invariant_factors, order


def group_order(sg: SandpileGraph) -> int:
    """|K(G)| via product of invariant factors (equals det of reduced Laplacian
    up to sign, i.e. equals the spanning tree count — this is the built-in
    correctness check for Phase 10)."""
    _, factors, _ = smith_normal_form(sg)
    order = 1
    for f in factors:
        order *= f
    return order


def enumeration_feasible(sg: SandpileGraph) -> Tuple[bool, int]:
    space_size = 1
    for v in sg.non_sink_vertices():
        space_size *= sg.degree(v)
    return space_size <= ENUMERATION_CAP, space_size


def enumerate_recurrent_configs(sg: SandpileGraph) -> List[Config]:
    """
    Every recurrent configuration is stable, so it lives in the box
    0 <= c(v) <= deg(v)-1 for every non-sink v. We enumerate that whole box
    and keep exactly the configs that pass Dhar's burning test. There are
    |K(G)| = tau(G) of them.
    """
    feasible, size = enumeration_feasible(sg)
    if not feasible:
        raise ValueError(
            f"Stable-configuration space has size {size:,}, which is above the "
            f"enumeration cap ({ENUMERATION_CAP:,}). Use a smaller graph."
        )
    verts = sg.non_sink_vertices()
    ranges = [range(sg.degree(v)) for v in verts]
    recurrent = []
    for combo in itertools.product(*ranges):
        cfg = dict(zip(verts, combo))
        if is_recurrent(sg, cfg):
            recurrent.append(cfg)
    return recurrent


def group_multiply(sg: SandpileGraph, a: Config, b: Config) -> Config:
    """a * b := stab(a + b). Assumes a, b are recurrent; the result is recurrent too."""
    summed = config_add(a, b)
    return stabilize(sg, summed).final_config


def identity_element(sg: SandpileGraph) -> Config:
    """The identity of K(G) is the recurrent configuration stab(2 * max_stable_config)."""
    m = max_stable_config(sg)
    doubled = config_add(m, m)
    return stabilize(sg, doubled).final_config


def config_key(cfg: Config, verts: List) -> Tuple:
    """A hashable, order-stable key for a configuration, for dict/set use."""
    return tuple(cfg.get(v, 0) for v in verts)


def verify_matrix_tree(sg: SandpileGraph) -> Dict:
    """Cross-check: |K(G)| (from SNF) must equal tau(G) (from det of reduced Laplacian)
    must equal the count of recurrent configurations, when enumeration is feasible."""
    tau = sg.spanning_tree_count()
    order = group_order(sg)
    result = {"spanning_trees": tau, "group_order": order, "match": tau == order}
    feasible, size = enumeration_feasible(sg)
    if feasible:
        recurrent = enumerate_recurrent_configs(sg)
        result["recurrent_count"] = len(recurrent)
        result["all_match"] = (tau == order == len(recurrent))
    return result
