"""
sandpile.py
Chip-firing dynamics on a SandpileGraph: configurations, the firing rule,
stabilization, and Dhar's burning algorithm for recognizing recurrent
configurations without brute-force enumeration.
"""

from __future__ import annotations
import random
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from graph_core import SandpileGraph

Config = Dict  # vertex -> int, defined on non-sink vertices


def zero_config(sg: SandpileGraph) -> Config:
    return {v: 0 for v in sg.non_sink_vertices()}


def random_config(sg: SandpileGraph, max_extra: int = 2, seed=None) -> Config:
    """A random (not necessarily stable) configuration."""
    rng = random.Random(seed)
    cfg = {}
    for v in sg.non_sink_vertices():
        cfg[v] = rng.randint(0, sg.degree(v) - 1 + max_extra)
    return cfg


def is_unstable(sg: SandpileGraph, cfg: Config, v) -> bool:
    return cfg.get(v, 0) >= sg.degree(v)


def unstable_vertices(sg: SandpileGraph, cfg: Config) -> List:
    return [v for v in sg.non_sink_vertices() if is_unstable(sg, cfg, v)]


def fire(sg: SandpileGraph, cfg: Config, v) -> Config:
    """Fire vertex v: lose deg(v) chips, each neighbor gains 1 (sink absorbs and discards)."""
    if v == sg.sink:
        raise ValueError("The sink is never fired.")
    new_cfg = dict(cfg)
    new_cfg[v] = new_cfg.get(v, 0) - sg.degree(v)
    for u in sg.neighbors(v):
        if u == sg.sink:
            continue
        new_cfg[u] = new_cfg.get(u, 0) + 1
    return new_cfg


@dataclass
class StabilizationResult:
    final_config: Config
    firing_sequence: List = field(default_factory=list)  # list of vertices fired, in order

    @property
    def firing_count(self) -> int:
        return len(self.firing_sequence)

    def firing_vector(self, sg: SandpileGraph) -> Dict:
        """How many times each vertex fired (this is the 'firing vector')."""
        out = {v: 0 for v in sg.non_sink_vertices()}
        for v in self.firing_sequence:
            out[v] += 1
        return out


def stabilize(sg: SandpileGraph, cfg: Config, order: str = "least-index",
              max_steps: int = 200000) -> StabilizationResult:
    """
    Repeatedly fire unstable vertices until stable.
    `order` controls which unstable vertex is picked each step:
      - "least-index": deterministic, lowest vertex label first
      - "random": random choice among currently unstable vertices
    This is only for *demonstrating* the abelian property — the final
    stable configuration and total firing count do not depend on this choice.
    """
    cur = dict(cfg)
    seq = []
    steps = 0
    while True:
        unstable = unstable_vertices(sg, cur)
        if not unstable:
            break
        steps += 1
        if steps > max_steps:
            raise RuntimeError("Stabilization did not terminate — check the graph/config.")
        if order == "random":
            v = random.choice(unstable)
        else:
            v = min(unstable)
        cur = fire(sg, cur, v)
        seq.append(v)
    return StabilizationResult(final_config=cur, firing_sequence=seq)


def stabilize_step(sg: SandpileGraph, cfg: Config, v=None) -> Tuple[Config, object, bool]:
    """
    Fire a single vertex (the given one, or the least-index unstable one if v is None).
    Returns (new_config, vertex_fired_or_None, is_now_stable).
    """
    unstable = unstable_vertices(sg, cfg)
    if not unstable:
        return cfg, None, True
    if v is None:
        v = min(unstable)
    elif v not in unstable:
        raise ValueError(f"Vertex {v} is not currently unstable.")
    new_cfg = fire(sg, cfg, v)
    still_unstable = unstable_vertices(sg, new_cfg)
    return new_cfg, v, (len(still_unstable) == 0)


def is_stable(sg: SandpileGraph, cfg: Config) -> bool:
    return len(unstable_vertices(sg, cfg)) == 0


def verify_abelian_property(sg: SandpileGraph, cfg: Config, trials: int = 5) -> bool:
    """
    Stabilize the same configuration with several different legal firing orders
    and confirm the final configuration and firing count always agree.
    """
    baseline = stabilize(sg, cfg, order="least-index")
    for _ in range(trials):
        trial = stabilize(sg, cfg, order="random")
        if trial.final_config != baseline.final_config:
            return False
        if trial.firing_count != baseline.firing_count:
            return False
    return True


# ---------- Dhar's burning algorithm ----------

def is_recurrent(sg: SandpileGraph, cfg: Config) -> bool:
    """
    Dhar's burning algorithm.

    Requires cfg to be stable. Simulate 'burning' the graph starting from a fire
    at the sink: give every neighbor of the sink one extra chip (this models the
    sink firing into the graph), then let vertices topple ('burn') exactly once
    each, in any legal order, whenever their chip count reaches their degree.

    The configuration is recurrent iff every non-sink vertex ends up burning
    exactly once. If the cascade stalls with unburnt vertices remaining, the
    configuration is not recurrent (it contains a "forbidden sub-configuration").
    """
    if not is_stable(sg, cfg):
        raise ValueError("is_recurrent expects a stable configuration.")

    burn_cfg = dict(cfg)
    for u in sg.neighbors(sg.sink):
        burn_cfg[u] = burn_cfg.get(u, 0) + 1

    burnt = set()
    changed = True
    while changed:
        changed = False
        for v in sg.non_sink_vertices():
            if v in burnt:
                continue
            if burn_cfg[v] >= sg.degree(v):
                burn_cfg[v] -= sg.degree(v)
                for u in sg.neighbors(v):
                    if u == sg.sink or u in burnt:
                        continue
                    burn_cfg[u] += 1
                burnt.add(v)
                changed = True

    return len(burnt) == len(sg.non_sink_vertices())


def max_stable_config(sg: SandpileGraph) -> Config:
    """The (unique) maximal stable configuration: deg(v) - 1 chips at every vertex."""
    return {v: sg.degree(v) - 1 for v in sg.non_sink_vertices()}


def config_add(a: Config, b: Config) -> Config:
    return {v: a.get(v, 0) + b.get(v, 0) for v in set(a) | set(b)}
