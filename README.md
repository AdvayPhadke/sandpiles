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

