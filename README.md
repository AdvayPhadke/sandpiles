# Sandpile Group / Chip-Firing Explorer

Interactive tool for the abelian sandpile model: chip-firing dynamics,
stabilization, the reduced Laplacian, the sandpile (critical) group via
Smith Normal Form, recurrent configurations, and the Matrix-Tree theorem.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

Opens in your browser at `http://localhost:8501`.

## What's implemented

| File | Contents |
|---|---|
| `graph_core.py` | Graph families (Pn, Cn, Kn, Km,n, random, custom), editing, validation, reduced Laplacian, spanning-tree count (Matrix-Tree theorem) |
| `sandpile.py` | Chip configurations, firing rule, manual/automatic/step-by-step stabilization, firing history, abelian-property check, **Dhar's burning algorithm** for recurrence testing |
| `group_ops.py` | Smith Normal Form of the reduced Laplacian, sandpile group order/structure, recurrent-configuration enumeration (via Dhar's test, not brute-force reachability), group operation `a*b = stab(a+b)` |
| `app.py` | Streamlit UI: Graph & Chips, Firing, Stabilization, Reduced Laplacian, Sandpile Group & SNF, Recurrent Configs, Spanning Trees, Graph Family Explorer |

Every graph you build gets a built-in correctness check: the app computes
spanning trees τ(G) via the Matrix-Tree theorem, |K(G)| via Smith Normal
Form, and (for small enough graphs) the count of recurrent configurations
directly — and shows whether all three agree. Confirmed against known
closed forms during development: K4 → (Z/4)², K5 → (Z/5)³, K_{2,3} has
order 12, matching the standard results.

## What's deliberately cut from the original spec

- **Cayley graph visualization / the full 6-step group-operation animation
  pipeline (original Phase 9)** — a simple `a * b` calculator is included
  instead (pick two recurrent configs from a dropdown, see the sum, the
  stabilization, and the result), without the elaborate staged animation.
- **"Research mode" extras (original Phase 12)** — random graph generation,
  UI theme toggle, and per-visualization math writeups are not included.
  Graph import/export, comparison views, and a dark mode are the most
  plausible additions if you want to extend this later.

## Known limits (by design, not oversights)

- **Recurrent-configuration enumeration is capped** (`ENUMERATION_CAP` in
  `group_ops.py`, default 200,000) because the stable-configuration space
  is `∏ deg(v)` in size — exponential in general. Dhar's algorithm makes
  *testing* one candidate cheap; it doesn't make the space itself smaller.
  For graphs above the cap, the app still shows |K(G)| via SNF (which is
  cheap — polynomial time) but won't list every element.
- **Disconnected graphs, isolated vertices, and self-loops are rejected**
  by `SandpileGraph.validate()` — the sandpile group isn't defined for
  disconnected graphs, and self-loops aren't supported.
- Layout is a fixed spring layout recomputed only when the vertex set
  changes, so the picture doesn't jump around between interactions.
