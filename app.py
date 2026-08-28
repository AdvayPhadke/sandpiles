"""
Interactive Sandpile Group / Chip-Firing Explorer
Run with:  streamlit run app.py
"""

import random as _random

import matplotlib.pyplot as plt
import networkx as nx
import streamlit as st

from graph_core import SandpileGraph
import sandpile as sp_
import group_ops as go_

st.set_page_config(page_title="Sandpile Group Explorer", layout="wide")

# ----------------------------------------------------------------------
# session state
# ----------------------------------------------------------------------

def init_state():
    if "sg" not in st.session_state:
        st.session_state.sg = SandpileGraph.cycle(5)
        st.session_state.layout = None
        st.session_state.config = sp_.zero_config(st.session_state.sg)
        st.session_state.history = []          # firing sequence for the current config
        st.session_state.last_fired = None

init_state()


def reset_layout():
    st.session_state.layout = None


def new_graph(sg):
    st.session_state.sg = sg
    st.session_state.config = sp_.zero_config(sg)
    st.session_state.history = []
    st.session_state.last_fired = None
    reset_layout()


def get_layout(sg):
    if st.session_state.layout is None or set(st.session_state.layout) != set(sg.vertices()):
        st.session_state.layout = nx.spring_layout(sg.G, seed=42)
    return st.session_state.layout


# ----------------------------------------------------------------------
# drawing
# ----------------------------------------------------------------------

def draw_graph(sg: SandpileGraph, config=None, highlight_fired=None, title=None):
    pos = get_layout(sg)
    fig, ax = plt.subplots(figsize=(5, 4))
    node_colors = []
    labels = {}
    for v in sg.vertices():
        if v == sg.sink:
            node_colors.append("#2c3e50")
        elif highlight_fired is not None and v == highlight_fired:
            node_colors.append("#e67e22")
        elif config is not None and sp_.is_unstable(sg, config, v):
            node_colors.append("#e74c3c")
        else:
            node_colors.append("#3498db")
        if v == sg.sink:
            labels[v] = "sink"
        elif config is not None:
            labels[v] = str(config.get(v, 0))
        else:
            labels[v] = str(v)

    nx.draw_networkx_edges(sg.G, pos, ax=ax, edge_color="#95a5a6")
    nx.draw_networkx_nodes(sg.G, pos, ax=ax, node_color=node_colors, node_size=650)
    nx.draw_networkx_labels(sg.G, pos, labels=labels, ax=ax, font_color="white", font_size=10)
    ax.set_axis_off()
    if title:
        ax.set_title(title)
    fig.tight_layout()
    return fig


# ----------------------------------------------------------------------
# sidebar: graph builder (Phase 1)
# ----------------------------------------------------------------------

st.sidebar.header("1 · Build a graph")
family = st.sidebar.selectbox(
    "Graph family", ["Path Pn", "Cycle Cn", "Complete Kn", "Complete bipartite Km,n",
                      "Random connected", "Custom (start empty)"]
)

if family == "Path Pn":
    n = st.sidebar.slider("n", 2, 12, 5)
    if st.sidebar.button("Build"):
        new_graph(SandpileGraph.path(n))
elif family == "Cycle Cn":
    n = st.sidebar.slider("n", 3, 12, 5)
    if st.sidebar.button("Build"):
        new_graph(SandpileGraph.cycle(n))
elif family == "Complete Kn":
    n = st.sidebar.slider("n", 3, 8, 4)
    if st.sidebar.button("Build"):
        new_graph(SandpileGraph.complete(n))
elif family == "Complete bipartite Km,n":
    m = st.sidebar.slider("m", 1, 6, 2)
    n = st.sidebar.slider("n", 1, 6, 3)
    if st.sidebar.button("Build"):
        new_graph(SandpileGraph.complete_bipartite(m, n))
elif family == "Random connected":
    n = st.sidebar.slider("n", 3, 10, 6)
    p = st.sidebar.slider("extra edge probability", 0.0, 1.0, 0.3)
    if st.sidebar.button("Build"):
        new_graph(SandpileGraph.random_connected(n, p, seed=_random.randint(0, 10**6)))
else:
    if st.sidebar.button("Start empty graph"):
        new_graph(SandpileGraph.empty())

sg = st.session_state.sg

st.sidebar.markdown("---")
st.sidebar.subheader("Edit graph")
with st.sidebar.expander("Add / remove vertices & edges"):
    c1, c2 = st.columns(2) if False else (st.sidebar, st.sidebar)
    if st.sidebar.button("Add vertex"):
        sg.add_vertex()
        st.session_state.config = sp_.zero_config(sg)
        reset_layout()
    verts = sg.vertices()
    if verts:
        v_to_remove = st.sidebar.selectbox("Remove vertex", verts, key="rm_v")
        if st.sidebar.button("Remove selected vertex"):
            try:
                sg.remove_vertex(v_to_remove)
                st.session_state.config = sp_.zero_config(sg)
                reset_layout()
            except ValueError as e:
                st.sidebar.error(str(e))
    if len(verts) >= 2:
        eu = st.sidebar.selectbox("Edge: from", verts, key="edge_u")
        ev = st.sidebar.selectbox("Edge: to", [x for x in verts if x != eu], key="edge_v")
        cadd, cdel = st.sidebar.columns(2)
        if cadd.button("Add edge"):
            try:
                sg.add_edge(eu, ev)
            except ValueError as e:
                st.sidebar.error(str(e))
        if cdel.button("Remove edge"):
            if sg.G.has_edge(eu, ev):
                sg.remove_edge(eu, ev)
            else:
                st.sidebar.error("No such edge.")

if sg.vertices():
    new_sink = st.sidebar.selectbox("Sink vertex", sg.vertices(),
                                     index=sg.vertices().index(sg.sink) if sg.sink in sg.vertices() else 0)
    if new_sink != sg.sink:
        sg.set_sink(new_sink)
        st.session_state.config = sp_.zero_config(sg)

valid = True
try:
    sg.validate()
except ValueError as e:
    valid = False
    st.sidebar.error(str(e))

# ----------------------------------------------------------------------
# main tabs
# ----------------------------------------------------------------------

st.title("Sandpile Group / Chip-Firing Explorer")

if not valid:
    st.warning("Fix the graph in the sidebar (needs >= 2 vertices, connected, every "
               "vertex degree >= 1, and a sink set) before continuing.")
    st.stop()

tabs = st.tabs([
    "Graph & Chips", "Firing", "Stabilization", "Reduced Laplacian",
    "Sandpile Group & SNF", "Recurrent Configs", "Spanning Trees",
    "Graph Family Explorer",
])

# ---- Tab: Graph & Chips (Phases 1-2) ----
with tabs[0]:
    col1, col2 = st.columns([2, 1])
    with col1:
        st.pyplot(draw_graph(sg, st.session_state.config, title="Current configuration"))
    with col2:
        st.write(f"**Vertices:** {len(sg.vertices())}  **Edges:** {len(sg.edges())}  "
                 f"**Sink:** {sg.sink}")
        st.write("Degrees:", {v: sg.degree(v) for v in sg.vertices()})
        st.markdown("---")
        st.subheader("Edit chips")
        target = st.selectbox("Vertex", sg.non_sink_vertices(), key="chip_v")
        cA, cB = st.columns(2)
        if cA.button("+1 chip"):
            st.session_state.config[target] = st.session_state.config.get(target, 0) + 1
        if cB.button("-1 chip"):
            st.session_state.config[target] = max(0, st.session_state.config.get(target, 0) - 1)
        st.markdown("---")
        cC, cD, cE = st.columns(3)
        if cC.button("Random config"):
            st.session_state.config = sp_.random_config(sg, max_extra=2)
            st.session_state.history = []
        if cD.button("Reset (all 0)"):
            st.session_state.config = sp_.zero_config(sg)
            st.session_state.history = []
        if cE.button("Max stable"):
            st.session_state.config = sp_.max_stable_config(sg)
            st.session_state.history = []

# ---- Tab: Firing (Phase 3) ----
with tabs[1]:
    st.subheader("Manual chip-firing")
    cfg = st.session_state.config
    unstable = sp_.unstable_vertices(sg, cfg)
    col1, col2 = st.columns([2, 1])
    with col1:
        st.pyplot(draw_graph(sg, cfg, highlight_fired=st.session_state.last_fired,
                              title="Red = unstable (c(v) >= deg(v))"))
    with col2:
        st.write(f"Unstable vertices: {unstable if unstable else 'none — configuration is stable'}")
        if unstable:
            v = st.selectbox("Fire which vertex?", unstable, key="fire_v")
            if st.button("Fire it"):
                st.session_state.config = sp_.fire(sg, cfg, v)
                st.session_state.history.append(v)
                st.session_state.last_fired = v
                st.rerun()
        st.markdown("---")
        st.write("**Firing sequence so far:**")
        st.code(" \u2192 ".join(str(v) for v in st.session_state.history) or "(none yet)")

# ---- Tab: Stabilization (Phase 4) ----
with tabs[2]:
    st.subheader("Stabilization")
    cfg = st.session_state.config
    col1, col2 = st.columns([2, 1])
    with col2:
        if st.button("Stabilize automatically"):
            result = sp_.stabilize(sg, cfg)
            st.session_state.config = result.final_config
            st.session_state.history += result.firing_sequence
            st.session_state._last_result = result
        if st.button("Single firing step"):
            new_cfg, fired, stable = sp_.stabilize_step(sg, cfg)
            st.session_state.config = new_cfg
            if fired is not None:
                st.session_state.history.append(fired)
                st.session_state.last_fired = fired
            st.rerun()
        result = st.session_state.get("_last_result")
        if result is not None:
            st.metric("Total firings to stabilize", result.firing_count)
            fv = result.firing_vector(sg)
            st.write("Firing vector (times each vertex fired):", fv)
        st.markdown("---")
        st.subheader("Abelian property check")
        st.caption("Stabilizes the *current* configuration with several different legal "
                   "firing orders and checks they all agree.")
        if st.button("Verify order-independence"):
            ok = sp_.verify_abelian_property(sg, cfg, trials=8)
            if ok:
                st.success("Confirmed: every firing order tested reached the same stable "
                           "configuration with the same total firing count.")
            else:
                st.error("Mismatch found — this shouldn't happen for a valid config; "
                         "check for a bug.")
    with col1:
        st.pyplot(draw_graph(sg, st.session_state.config, title="Current configuration"))

# ---- Tab: Reduced Laplacian (Phase 5) ----
with tabs[3]:
    st.subheader("Reduced Laplacian")
    L_tilde, order = sg.reduced_laplacian()
    st.write(f"Rows/columns ordered by non-sink vertices: {order}")
    import sympy as _sp
    st.latex(r"\tilde L = " + _sp.latex(L_tilde))
    st.markdown(
        "Each **column** (equivalently row, since $\\tilde L$ is symmetric here) is the "
        "**firing vector** of the corresponding vertex: firing vertex $v$ changes the "
        "configuration by subtracting column $v$ of $\\tilde L$. Two configurations are "
        "**chip-firing equivalent** iff their difference lies in the image of $\\tilde L$ — "
        "that's exactly the relation the sandpile group quotients by."
    )

# ---- Tab: Sandpile Group & SNF (Phases 6-7) ----
with tabs[4]:
    st.subheader("Sandpile group  K(G) = Z^(n-1) / im(L~)")
    S, factors, order = go_.smith_normal_form(sg)
    import sympy as _sp
    st.latex(r"\text{SNF}(\tilde L) = " + _sp.latex(S))
    if factors:
        group_str = r" \times ".join(f"\\mathbb{{Z}}/{d}\\mathbb{{Z}}" for d in factors)
        st.latex(r"K(G) \cong " + group_str)
    else:
        st.latex(r"K(G) \cong \{0\} \text{ (trivial group)}")
    st.write(f"**|K(G)|** = {go_.group_order(sg)}")

    st.markdown("---")
    st.subheader("Group operation:  a * b = stab(a + b)")
    feasible, size = go_.enumeration_feasible(sg)
    if feasible:
        recs = go_.enumerate_recurrent_configs(sg)
        verts = sg.non_sink_vertices()
        options = {str(go_.config_key(r, verts)): r for r in recs}
        ca, cb = st.columns(2)
        a_key = ca.selectbox("a", list(options.keys()), key="grp_a")
        b_key = cb.selectbox("b", list(options.keys()), key="grp_b")
        if st.button("Compute a * b"):
            a, b = options[a_key], options[b_key]
            prod = go_.group_multiply(sg, a, b)
            st.write("a + b (before stabilizing):", sp_.config_add(a, b))
            st.write("a * b = stab(a + b):", prod)
            st.pyplot(draw_graph(sg, prod, title="Result a * b"))
    else:
        st.info(f"Stable-configuration space has {size:,} elements — too large to "
                "enumerate for an interactive group-operation picker on this graph.")

# ---- Tab: Recurrent Configurations (Phase 8) ----
with tabs[5]:
    st.subheader("Recurrent configurations")
    st.caption("Tested with Dhar's burning algorithm, not by brute-force reachability search.")
    feasible, size = go_.enumeration_feasible(sg)
    if not feasible:
        st.warning(f"Stable-configuration space has {size:,} elements — above the "
                   f"enumeration cap of {go_.ENUMERATION_CAP:,}. Pick a smaller graph.")
    else:
        recs = go_.enumerate_recurrent_configs(sg)
        st.write(f"Found **{len(recs)}** recurrent configurations "
                 f"(should equal |K(G)| = {go_.group_order(sg)}, and \u03c4(G) = "
                 f"{sg.spanning_tree_count()}).")
        verts = sg.non_sink_vertices()
        labels = [str(go_.config_key(r, verts)) for r in recs]
        chosen = st.selectbox("Click through configurations", labels)
        chosen_cfg = recs[labels.index(chosen)]
        st.pyplot(draw_graph(sg, chosen_cfg, title=f"Recurrent config {chosen}"))

# ---- Tab: Spanning Trees / Matrix-Tree theorem (Phase 10) ----
with tabs[6]:
    st.subheader("Matrix-Tree theorem")
    tau = sg.spanning_tree_count()
    order = go_.group_order(sg)
    st.latex(r"\tau(G) = \det(\tilde L) = " + str(tau))
    st.latex(r"|K(G)| = " + str(order))
    if tau == order:
        st.success(f"\u03c4(G) = |K(G)| = {tau} \u2014 verified for the current graph.")
    else:
        st.error(f"Mismatch: \u03c4(G)={tau} vs |K(G)|={order}. This would indicate a bug.")

# ---- Tab: Graph Family Explorer (Phase 11) ----
with tabs[7]:
    st.subheader("Explore a graph family")
    fam = st.selectbox("Family", ["Path Pn", "Cycle Cn", "Complete Kn", "Complete bipartite Km,n"],
                        key="fam_explorer")
    max_n = st.slider("Explore n = 2 .. N", 3, 10, 7)
    rows = []
    for n in range(2, max_n + 1):
        try:
            if fam == "Path Pn":
                g = SandpileGraph.path(n)
            elif fam == "Cycle Cn":
                if n < 3:
                    continue
                g = SandpileGraph.cycle(n)
            elif fam == "Complete Kn":
                if n < 3:
                    continue
                g = SandpileGraph.complete(n)
            else:
                g = SandpileGraph.complete_bipartite(2, n)
            g.validate()
            _, facs, _ = go_.smith_normal_form(g)
            group_desc = " x ".join(f"Z/{d}" for d in facs) or "trivial"
            rows.append({
                "n": n,
                "spanning trees \u03c4(G)": g.spanning_tree_count(),
                "|K(G)|": go_.group_order(g),
                "K(G)": group_desc,
            })
        except Exception:
            continue
    st.table(rows)
