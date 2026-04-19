import streamlit as st
import pandas as pd
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt
import itertools

st.set_page_config(layout="wide", page_icon="🧪", page_title="Fusion Flavor Lab")

# ═══════════════════════════════════════════════════════════
#  NEON LAB CSS
# ═══════════════════════════════════════════════════════════
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Inter:wght@300;400;600;700&display=swap');
.stApp { background-color: #0e1117; }
h1,h2,h3,h4 { color: #00f0ff !important; font-family: 'JetBrains Mono', monospace !important; }
.neon-card { background:#131820; border:1px solid #1e2a3a; border-radius:12px; padding:1.5rem; margin-bottom:1rem; }
.neon-glow { background:#131820; border:1px solid #00f0ff; border-radius:12px; padding:1.5rem; margin-bottom:1rem; box-shadow:0 0 15px rgba(0,240,255,0.1); }
.mv { font-size:2.2rem; font-weight:700; color:#00f0ff; font-family:'JetBrains Mono',monospace; }
.ml { font-size:0.7rem; color:#6b7280; text-transform:uppercase; letter-spacing:2px; }
.mu { font-size:0.8rem; color:#444; }
.stButton > button { background:linear-gradient(135deg,#00f0ff,#00c4cc) !important; color:#0e1117 !important; font-weight:700 !important; border:none !important; border-radius:8px !important; padding:0.7rem 2rem !important; width:100% !important; font-size:1rem !important; letter-spacing:1px !important; transition:all 0.3s !important; }
.stButton > button:hover { background:linear-gradient(135deg,#ff2e63,#ff6b6b) !important; box-shadow:0 0 20px rgba(255,46,99,0.4) !important; }
.pipe-wrap { display:flex; align-items:center; justify-content:center; gap:0; margin:1rem 0 2rem 0; flex-wrap:wrap; }
.pipe-node { text-align:center; padding:6px 14px; border-radius:8px; font-family:'JetBrains Mono',monospace; font-size:0.72rem; min-width:120px; }
.pipe-done { background:rgba(0,240,255,0.08); border:1px solid #00f0ff; color:#00f0ff; }
.pipe-act { background:rgba(0,240,255,0.15); border:2px solid #00f0ff; color:#00f0ff; box-shadow:0 0 18px rgba(0,240,255,0.3); font-weight:700; }
.pipe-lock { background:#131820; border:1px solid #1e2a3a; color:#6b7280; opacity:0.45; }
.pipe-line { width:30px; height:2px; background:#1e2a3a; }
.pipe-line-done { background:#00f0ff; box-shadow:0 0 6px #00f0ff; }
</style>""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
#  DATA & HELPERS
# ═══════════════════════════════════════════════════════════
@st.cache_data
def load_data():
    return pd.read_csv("ingredients.csv")

df_full = load_data()

CATEGORY_WEIGHTS = {"Base": 1.0, "Protein": 0.75, "Veggie": 0.5, "Spice": 0.05}
OIL_FAT = {"Ghee","Butter","Butter (Italian)","Butter (Global)","Makhan (White Butter)",
           "Mustard Oil","Coconut Oil","Olive Oil","Groundnut Oil","Sesame Oil (South)",
           "Sesame Oil (Chinese)","Peanut Oil","Chilli Oil","Olive Oil (Global)",
           "Sunflower Oil","Vegetable Oil","Cream","Cream (Italian)","Cream (Global)"}

def serving_wt(name, cat):
    if name in OIL_FAT: return 0.15
    if any(k in name.lower() for k in ("sauce","vinegar","paste","msg","stock")): return 0.20
    return CATEGORY_WEIGHTS.get(cat, 0.5)

def scale_nutrition(val_per_100g, weight, N):
    if N == 0: return 0
    # Dynamic Weight Multiplier logic
    return val_per_100g * weight * (1 / np.sqrt(N))

# ═══════════════════════════════════════════════════════════
#  SIDEBAR: GLOBAL FILTER
# ═══════════════════════════════════════════════════════════
st.sidebar.markdown("### 🎛️ Global Controls")
diet_filter = st.sidebar.radio("Dietary Filter", ["Non-Vegetarian", "Vegetarian", "Vegan"])

if diet_filter == "Vegan":
    df = df_full[df_full["Diet"] == "Vegan"].copy()
elif diet_filter == "Vegetarian":
    df = df_full[df_full["Diet"].isin(["Vegan", "Vegetarian"])].copy()
else:
    df = df_full.copy()

# ═══════════════════════════════════════════════════════════
#  SESSION STATE
# ═══════════════════════════════════════════════════════════
for k in ["stage", "sel_base", "sel_pro", "sel_vsp", "sel_amp"]:
    if k not in st.session_state:
        st.session_state[k] = [] if k != "stage" else 1

# ═══════════════════════════════════════════════════════════
#  HEADER + PIPELINE
# ═══════════════════════════════════════════════════════════
st.markdown("""<div style='text-align:center;padding:1rem 0 0.3rem 0'>
<h1 style='font-size:2.6rem;margin:0;letter-spacing:2px'>🧪 FUSION FLAVOR LAB</h1>
<p style='color:#6b7280;font-family:JetBrains Mono,monospace;font-size:0.85rem;margin:0'>
Sequential Fusion Engineering Dashboard</p></div>""", unsafe_allow_html=True)

labels = ["FOUNDATION","ACTIVE LOAD","MODULATION","AMPLIFIERS","ANALYSIS"]
icons  = ["🧱","🥩","🌿","⚗️","📊"]
html = "<div class='pipe-wrap'>"
for i,(lb,ic) in enumerate(zip(labels,icons)):
    sn = i+1
    if sn < st.session_state.stage:   cls,pf = "pipe-done","✅"
    elif sn == st.session_state.stage: cls,pf = "pipe-act",ic
    else:                              cls,pf = "pipe-lock","🔒"
    html += f"<div class='pipe-node {cls}'>{pf} {lb}</div>"
    if i < 4:
        lc = "pipe-line-done" if sn < st.session_state.stage else "pipe-line"
        html += f"<div class='pipe-line {lc}'></div>"
html += "</div>"
st.markdown(html, unsafe_allow_html=True)
st.divider()

# Helper for rendering cuisine tabs
def render_cuisine_tabs(stage_df, prefix):
    regions = stage_df["Region"].dropna().unique().tolist()
    # Ensure a consistent order or just use what's found
    tabs = st.tabs(regions)
    selected = []
    for tab, region in zip(tabs, regions):
        with tab:
            region_df = stage_df[stage_df["Region"] == region].sort_values("Ingredient")
            cols = st.columns(3)
            for i, (idx, row) in enumerate(region_df.iterrows()):
                with cols[i % 3]:
                    # Using checkbox and returning selected
                    # The value of the checkbox needs to be preserved if already in session,
                    # but for simplicity we read the current state of checkboxes.
                    is_checked = st.checkbox(
                        f"{row['Ingredient']} (G:{row['Glutamate_G']} I:{row['Nucleotide_I']})", 
                        key=f"{prefix}_{idx}"
                    )
                    if is_checked:
                        selected.append(row["Ingredient"])
    return selected

# ═══════════════════════════════════════════════════════════
#  STAGE 1 — FOUNDATION (Base)
# ═══════════════════════════════════════════════════════════
if st.session_state.stage == 1:
    st.markdown("### 🧱 Stage 1 — The Foundation (Base)")
    st.caption("Select your core structural ingredients (e.g., Dough, Rice, Oils).")
    
    # Filter for bases, maybe exclude obvious sauces if we want them in stage 4, but let's just use all Bases
    # Or to be precise, exclude anything with "Sauce" "Paste" "Vinegar" for Foundation.
    mask = (df["Category"] == "Base") & (~df["Ingredient"].str.contains("Sauce|Paste|Vinegar|MSG|Stock", case=False, na=False))
    stage_df = df[mask]
    
    sel = render_cuisine_tabs(stage_df, "s1")
    
    st.divider()
    if st.button("Next → Active Load"):
        st.session_state.sel_base = sel
        st.session_state.stage = 2
        st.rerun()

# ═══════════════════════════════════════════════════════════
#  STAGE 2 — ACTIVE LOAD (Proteins)
# ═══════════════════════════════════════════════════════════
elif st.session_state.stage == 2:
    st.markdown("### 🥩 Stage 2 — The Active Load (Proteins)")
    st.caption("Select your primary protein sources.")
    
    stage_df = df[df["Category"] == "Protein"]
    
    sel = render_cuisine_tabs(stage_df, "s2")
    
    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        if st.button("← Back to Foundation"):
            st.session_state.stage = 1; st.rerun()
    with c2:
        if st.button("Next → Modulation"):
            st.session_state.sel_pro = sel; st.session_state.stage = 3; st.rerun()

# ═══════════════════════════════════════════════════════════
#  STAGE 3 — MODULATION (Veggies & Spices)
# ═══════════════════════════════════════════════════════════
elif st.session_state.stage == 3:
    st.markdown("### 🌿 Stage 3 — The Modulation (Veggies & Spices)")
    st.caption("Select aromatics, vegetables, and dry spices.")
    
    stage_df = df[df["Category"].isin(["Veggie", "Spice"])]
    
    sel = render_cuisine_tabs(stage_df, "s3")
    
    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        if st.button("← Back to Active Load"):
            st.session_state.stage = 2; st.rerun()
    with c2:
        if st.button("Next → Amplifiers"):
            st.session_state.sel_vsp = sel; st.session_state.stage = 4; st.rerun()

# ═══════════════════════════════════════════════════════════
#  STAGE 4 — AMPLIFIERS (Sauces)
# ═══════════════════════════════════════════════════════════
elif st.session_state.stage == 4:
    st.markdown("### ⚗️ Stage 4 — The Amplifiers (Sauces & Extras)")
    st.caption("Select liquid umami bombs, pastes, and high-impact modulators.")
    
    # Bases that are excluded from stage 1
    mask = (df["Category"] == "Base") & (df["Ingredient"].str.contains("Sauce|Paste|Vinegar|MSG|Stock", case=False, na=False))
    stage_df = df[mask]
    
    sel = render_cuisine_tabs(stage_df, "s4")
    
    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        if st.button("← Back to Modulation"):
            st.session_state.stage = 3; st.rerun()
    with c2:
        if st.button("🔬 Run Analysis →"):
            st.session_state.sel_amp = sel; st.session_state.stage = 5; st.rerun()

# ═══════════════════════════════════════════════════════════
#  STAGE 5 — ANALYSIS HUB
# ═══════════════════════════════════════════════════════════
elif st.session_state.stage == 5:
    st.markdown("### 📊 Stage 5 — The Analysis Hub")

    # Gather all selected ingredients
    all_names = list(dict.fromkeys(
        st.session_state.sel_base + st.session_state.sel_pro +
        st.session_state.sel_vsp + st.session_state.sel_amp
    ))
    sel_df = df[df["Ingredient"].isin(all_names)].copy()
    N_selected = len(sel_df)

    if N_selected < 2:
        st.warning("Need at least 2 ingredients for synergy analysis. Go back and add more.")
        if st.button("← Back to Amplifiers"):
            st.session_state.stage = 4; st.rerun()
    else:
        # ── Selected Ingredients Summary ──
        st.markdown("<p style='color:#6b7280;font-family:monospace;font-size:0.8rem'>SELECTED INGREDIENTS</p>", unsafe_allow_html=True)
        chips_html = " ".join(f"<span class='neon-card' style='padding:4px 12px; font-size:0.8rem; margin:3px; display:inline-block'>{n}</span>" for n in all_names)
        st.markdown(f"<div>{chips_html}</div><br>", unsafe_allow_html=True)

        # ── Synergy Matrix (NumPy Broadcasting) ──
        G = sel_df["Glutamate_G"].values.astype(float)
        I = sel_df["Nucleotide_I"].values.astype(float)
        names = sel_df["Ingredient"].values
        COEFF = 15
        S = np.add.outer(G, G) + COEFF * (np.multiply.outer(G, I) + np.multiply.outer(I, G))
        matrix = pd.DataFrame(S, index=names, columns=names)

        # ── Metrics ──
        # Baseline = simple sum of individual signal strengths (no interaction)
        individual_baseline = float(G.sum() + I.sum())
        # Total Synergy = sum of all unique pair scores (upper triangle)
        triu = np.triu(S, k=1)
        total_synergy = triu.sum()
        boost_pct = ((total_synergy - individual_baseline) / individual_baseline * 100) if individual_baseline > 0 else 0

        S_copy = S.copy(); np.fill_diagonal(S_copy, 0)
        best_idx = np.unravel_index(S_copy.argmax(), S_copy.shape)
        best_a, best_b = names[best_idx[0]], names[best_idx[1]]
        best_score = S[best_idx[0], best_idx[1]]

        # Compute Dynamic Scaled Nutrition
        total_kcal = sum(scale_nutrition(r["Calories_100g"], serving_wt(r["Ingredient"], r["Category"]), N_selected) for _, r in sel_df.iterrows())
        total_pro = sum(scale_nutrition(r["Protein_g"], serving_wt(r["Ingredient"], r["Category"]), N_selected) for _, r in sel_df.iterrows())
        total_fat = sum(scale_nutrition(r["Fat_g"], serving_wt(r["Ingredient"], r["Category"]), N_selected) for _, r in sel_df.iterrows())
        total_carb = sum(scale_nutrition(r["Carbs_g"], serving_wt(r["Ingredient"], r["Category"]), N_selected) for _, r in sel_df.iterrows())
        total_fib = sum(scale_nutrition(r["Fiber_g"], serving_wt(r["Ingredient"], r["Category"]), N_selected) for _, r in sel_df.iterrows())
        total_sod = sum(scale_nutrition(r["Sodium_mg"], serving_wt(r["Ingredient"], r["Category"]), N_selected) for _, r in sel_df.iterrows())

        # ── Metric Cards ──
        st.markdown("<p style='color:#6b7280;font-family:monospace;font-size:0.8rem;margin-top:1rem'>DISH METRICS (DYNAMIC INTELLIGENT SCALING)</p>", unsafe_allow_html=True)
        m1,m2,m3,m4,m5,m6 = st.columns(6)
        for col, lbl, val, unit in [(m1,"CALORIES",round(total_kcal,1),"kcal"),(m2,"PROTEIN",round(total_pro,1),"g"),
                                     (m3,"CARBS",round(total_carb,1),"g"),(m4,"FAT",round(total_fat,1),"g"),
                                     (m5,"FIBER",round(total_fib,1),"g"),(m6,"SODIUM",round(total_sod,1),"mg")]:
            vc = "#00f0ff"
            if lbl == "SODIUM" and val > 2000: vc = "#ff2e63"
            elif lbl == "SODIUM" and val > 1000: vc = "#ffb703"
            col.markdown(f"<div class='neon-card' style='text-align:center'>"
                         f"<div class='ml'>{lbl}</div><div class='mv' style='color:{vc}'>{val}</div>"
                         f"<div class='mu'>{unit}</div></div>", unsafe_allow_html=True)

        st.divider()

        # ── Three-column results ──
        rc1, rc2, rc3 = st.columns([1.2, 0.8, 1])

        with rc1:
            st.markdown("<p style='color:#00f0ff;font-family:monospace;font-size:0.85rem'>FLAVOR SYNERGY MATRIX</p>", unsafe_allow_html=True)
            fig, ax = plt.subplots(figsize=(7, 5))
            fig.patch.set_facecolor("#0e1117")
            ax.set_facecolor("#0e1117")
            # Using rocket palette as requested
            sns.heatmap(matrix, annot=True, fmt=".0f", cmap="rocket", linewidths=0.5, ax=ax,
                        annot_kws={"size": 7, "color": "white"})
            ax.tick_params(colors="white", labelsize=7)
            ax.set_xticklabels(ax.get_xticklabels(), rotation=45, ha="right", color="white", fontsize=7)
            ax.set_yticklabels(ax.get_yticklabels(), rotation=0, color="white", fontsize=7)
            cbar = ax.collections[0].colorbar
            cbar.ax.tick_params(colors="white", labelsize=7)
            cbar.set_label("Flavor Heat (Synergy)", color="white", fontsize=8)
            plt.tight_layout()
            st.pyplot(fig)
            plt.close()
            st.caption("📐 **Diagonal** = Self-Interaction (ingredient paired with itself) · **Off-diagonal** = Fusion Interaction (cross-ingredient synergy)")

        with rc2:
            st.markdown("<p style='color:#00f0ff;font-family:monospace;font-size:0.85rem'>POWER PAIRING</p>", unsafe_allow_html=True)
            st.markdown(f"""<div class='neon-glow' style='text-align:center'>
                <h3 style='margin:0;font-size:1.1rem'>{best_a}</h3>
                <p style='color:#ffb703;font-size:1.8rem;margin:0'>×</p>
                <h3 style='margin:0;font-size:1.1rem'>{best_b}</h3>
                <p style='color:#6b7280;font-size:0.75rem;margin-top:12px'>SYNERGY SCORE</p>
                <p style='color:#ffb703;font-size:2rem;font-weight:700;margin:0;font-family:JetBrains Mono,monospace'>{best_score:,.0f}</p>
            </div>""", unsafe_allow_html=True)
            st.metric("Synergy Boost", f"{boost_pct:+.1f}%", help="((ΣPair_Scores − Σ(G+I)) / Σ(G+I)) × 100 — measures amplification over raw signal sum")
            st.markdown(f"<div class='neon-card'><p class='ml'>TOTAL UNIQUE PAIRS</p>"
                        f"<p class='mv' style='font-size:1.6rem'>{len(names)*(len(names)-1)//2}</p></div>", unsafe_allow_html=True)

        with rc3:
            st.markdown("<p style='color:#00f0ff;font-family:monospace;font-size:0.85rem'>ALL PAIRINGS RANKED</p>", unsafe_allow_html=True)
            pairs = []
            for a, b in itertools.combinations(range(len(names)), 2):
                pairs.append({"Pairing": f"{names[a]} × {names[b]}", "Score": round(float(S[a,b]),0)})
            pairs_df = pd.DataFrame(pairs).sort_values("Score", ascending=False).reset_index(drop=True)
            st.dataframe(pairs_df, height=220, use_container_width=True, hide_index=True)

            st.divider()
            st.markdown("<p style='color:#00f0ff;font-family:monospace;font-size:0.85rem'>PER-INGREDIENT BREAKDOWN</p>", unsafe_allow_html=True)
            breakdown = sel_df[["Ingredient","Calories_100g","Protein_g","Carbs_g","Fat_g","Sodium_mg","Glutamate_G","Nucleotide_I"]].copy()
            breakdown["Dynamic_Kcal"] = breakdown.apply(lambda r: scale_nutrition(r["Calories_100g"], serving_wt(r["Ingredient"], df_full.loc[df_full["Ingredient"]==r["Ingredient"],"Category"].iloc[0]), N_selected), axis=1).round(1)
            st.dataframe(breakdown[["Ingredient","Dynamic_Kcal","Protein_g","Fat_g","Glutamate_G","Nucleotide_I"]], height=220, use_container_width=True, hide_index=True)

        st.divider()
        c1, c2 = st.columns(2)
        with c1:
            if st.button("← Edit Amplifiers"):
                st.session_state.stage = 4; st.rerun()
        with c2:
            if st.button("🔄 Reset All"):
                for k in ["stage","sel_base","sel_pro","sel_vsp","sel_amp"]:
                    del st.session_state[k]
                st.rerun()

# ═══════════════════════════════════════════════════════════
#  FOOTER — SCIENCE DOCUMENTATION
# ═══════════════════════════════════════════════════════════
with st.expander("🔬 About the Science"):
    st.latex(r"S_{ij} = (G_i + G_j) + \gamma \cdot (G_i \cdot I_j + G_j \cdot I_i)")
    st.markdown("""
    | Symbol | Meaning |
    |--------|---------|
    | **G** (Primary Signal) | Free glutamic acid concentration (mg/100g) — the base umami taste ligand that binds the T1R1+T1R3 heterodimer receptor |
    | **I** (Modulator) | 5′-ribonucleotide concentration (IMP/GMP, mg/100g) — allosteric modulators that stabilize the Venus flytrap domain closure |
    | **γ** (Coefficient) | Amplification constant (default 15) — models the 7–15× synergistic potentiation at dietary concentrations |

    **Reference:** Yamaguchi, S. & Ninomiya, K. (2000). *Umami and food palatability.*
    The Journal of Nutrition, 130(4), 921S–926S.

    **Dynamic Weight Multiplier:** Total Calories = `(Calories_100g * Base_Weight * (1 / sqrt(N)))`. This intelligent scaling mechanism prevents a complex '10-ingredient dish' from computing mathematically correct but physically impossible serving sizes (e.g., 3000+ kcal) by recognizing that portion sizes for individual components shrink as dish complexity grows.

    *Limitations: Pairwise model only; ignores Maillard reactions, temperature, pH, and cooking-method effects.*
    """)
