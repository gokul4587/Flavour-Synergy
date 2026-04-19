import numpy as np
import pandas as pd
import itertools


def compute_synergy_matrix(df, coefficient=15):
    """
    Compute the pairwise umami synergy matrix for a set of ingredients.

    The synergy model is based on the biochemical interaction between
    free glutamates (G) and ribonucleotides (I — inosinate/guanylate)
    found in food ingredients. When both are present, nucleotides bind
    to the umami receptor (T1R1/T1R3) and allosterically amplify the
    glutamate response, producing a taste intensity far greater than
    either compound alone.

    Formula (per pair i, j):
        S[i][j] = (G[i] + G[j]) + coefficient * (G[i]*I[j] + G[j]*I[i])

    Where:
        G = Glutamate_G column — free glutamic acid concentration (mg/100g)
        I = Nucleotide_I column — 5'-ribonucleotide concentration (mg/100g)
        coefficient = amplification constant (default 15), representing
            the fold-increase in perceived umami intensity when
            nucleotides co-activate the receptor alongside glutamate.

    NumPy broadcasting is used instead of Python for-loops to compute
    all n×n pairwise scores in a single vectorised pass, which is
    critical for interactive dashboards where latency matters.

    Reference:
        Yamaguchi, S. & Ninomiya, K. (2000). Umami and food palatability.
        The Journal of Nutrition, 130(4), 921S–926S.

    Parameters
    ----------
    df : pd.DataFrame
        Filtered DataFrame of selected ingredients. Must contain columns
        'Ingredient', 'Glutamate_G', and 'Nucleotide_I'.
    coefficient : int or float, optional
        Synergy amplification constant (default 15).

    Returns
    -------
    pd.DataFrame
        n×n symmetric matrix with ingredient names as both row and
        column labels. Each cell holds the synergy score for that pair.
    """
    G = df['Glutamate_G'].values.astype(float)
    I = df['Nucleotide_I'].values.astype(float)
    names = df['Ingredient'].values

    G_sum = np.add.outer(G, G)
    cross_term = np.multiply.outer(G, I) + np.multiply.outer(I, G)
    S = G_sum + coefficient * cross_term

    return pd.DataFrame(S, index=names, columns=names)


def get_power_pairing(matrix):
    """
    Identify the single best ingredient pair from the synergy matrix.

    Self-pairings (diagonal) are excluded by zeroing the diagonal on a
    copy before searching for the maximum value.

    Parameters
    ----------
    matrix : pd.DataFrame
        Synergy matrix returned by compute_synergy_matrix.

    Returns
    -------
    dict
        Keys: 'ingredient_a', 'ingredient_b', 'score'.
    """
    matrix_copy = matrix.values.copy()
    np.fill_diagonal(matrix_copy, 0)

    idx = np.unravel_index(matrix_copy.argmax(), matrix_copy.shape)

    ingredient_a = matrix.index[idx[0]]
    ingredient_b = matrix.columns[idx[1]]
    score = matrix.iloc[idx[0], idx[1]]

    return {
        "ingredient_a": ingredient_a,
        "ingredient_b": ingredient_b,
        "score": float(score),
    }


def compute_synergy_boost(matrix):
    """
    Compute how much the best pairing exceeds the self-synergy baseline.

    The baseline is the mean of the diagonal (each ingredient paired
    with itself). The boost percentage indicates how much extra umami
    intensity a cross-pairing delivers compared to simply doubling a
    single ingredient.

    Parameters
    ----------
    matrix : pd.DataFrame
        Synergy matrix returned by compute_synergy_matrix.

    Returns
    -------
    dict
        Keys: 'boost_pct', 'baseline', 'max_score'.
        All values are rounded floats.
    """
    diagonal = np.diag(matrix.values)
    baseline = diagonal.mean()

    if baseline == 0:
        return {"boost_pct": 0.0, "baseline": 0.0, "max_score": 0.0}

    matrix_copy = matrix.values.copy()
    np.fill_diagonal(matrix_copy, 0)
    max_score = float(matrix_copy.max())

    boost = ((max_score - baseline) / baseline) * 100

    return {
        "boost_pct": round(float(boost), 1),
        "baseline": round(float(baseline), 1),
        "max_score": round(float(max_score), 1),
    }


def get_all_pairs_ranked(matrix):
    """
    Return every unique ingredient pair ranked by synergy score.

    Uses itertools.combinations to avoid duplicate/mirror pairs and
    self-pairings.

    Parameters
    ----------
    matrix : pd.DataFrame
        Synergy matrix returned by compute_synergy_matrix.

    Returns
    -------
    pd.DataFrame
        Columns: 'Pairing' (str, "A × B"), 'Score' (float, rounded).
        Sorted descending by Score, index reset.
    """
    ingredient_names = matrix.index.tolist()
    rows = []

    for a, b in itertools.combinations(ingredient_names, 2):
        score = matrix.loc[a, b]
        rows.append({"Pairing": f"{a} × {b}", "Score": round(float(score), 0)})

    pairs_df = pd.DataFrame(rows)
    pairs_df = pairs_df.sort_values("Score", ascending=False).reset_index(drop=True)

    return pairs_df


def compute_nutrition_totals(df):
    """
    Sum the macro- and micro-nutrient columns for all selected ingredients.

    Parameters
    ----------
    df : pd.DataFrame
        Filtered DataFrame of selected ingredients. Must contain columns
        Calories_100g, Protein_g, Carbs_g, Fat_g, Fiber_g, Sodium_mg.

    Returns
    -------
    dict
        Keys: 'calories', 'protein', 'carbs', 'fat', 'fiber', 'sodium'.
        All values rounded to 1 decimal place.
    """
    cols = ['Calories_100g', 'Protein_g', 'Carbs_g', 'Fat_g', 'Fiber_g', 'Sodium_mg']
    totals = df[cols].sum()

    return {
        "calories": round(float(totals['Calories_100g']), 1),
        "protein": round(float(totals['Protein_g']), 1),
        "carbs": round(float(totals['Carbs_g']), 1),
        "fat": round(float(totals['Fat_g']), 1),
        "fiber": round(float(totals['Fiber_g']), 1),
        "sodium": round(float(totals['Sodium_mg']), 1),
    }


def get_removal_warning(removed_ingredient, removed_row, remaining_df, coefficient=15):
    """
    Check whether removing an ingredient discards a high-synergy pairing.

    For each ingredient still in the dish, the pairwise synergy with the
    removed ingredient is computed directly. If the strongest lost
    pairing exceeds a score of 5000, a warning is issued so the user
    understands they are dropping a significant flavour interaction.

    Parameters
    ----------
    removed_ingredient : str
        Name of the ingredient being removed.
    removed_row : pd.Series
        Row data for the removed ingredient. Must contain keys
        'Glutamate_G' and 'Nucleotide_I'.
    remaining_df : pd.DataFrame
        DataFrame of the remaining base ingredients (after removal).
        Must contain columns 'Ingredient', 'Glutamate_G', 'Nucleotide_I'.
    coefficient : int or float, optional
        Synergy amplification constant (default 15).

    Returns
    -------
    dict
        If high-synergy pairing lost:
            {'warn': True, 'max_score': float, 'best_partner': str}
        Otherwise:
            {'warn': False}
    """
    if remaining_df.empty:
        return {"warn": False}

    G_removed = float(removed_row['Glutamate_G'])
    I_removed = float(removed_row['Nucleotide_I'])

    G_others = remaining_df['Glutamate_G'].values.astype(float)
    I_others = remaining_df['Nucleotide_I'].values.astype(float)
    names_others = remaining_df['Ingredient'].values

    scores = (G_removed + G_others) + coefficient * (
        G_removed * I_others + G_others * I_removed
    )

    max_idx = int(np.argmax(scores))
    max_score = float(scores[max_idx])

    if max_score > 5000:
        return {
            "warn": True,
            "max_score": round(max_score, 0),
            "best_partner": str(names_others[max_idx]),
        }

    return {"warn": False}


def get_coefficient_note():
    """
    Return a human-readable explanation of the synergy coefficient
    for display in the sidebar caption.

    Returns
    -------
    str
        Scientific note about the coefficient parameter.
    """
    return (
        "Coefficient γ (default 15) is a tunable model parameter. "
        "Based on Yamaguchi & Ninomiya (2000) — nucleotides amplify "
        "glutamate umami response by 7–15x at typical dietary "
        "concentrations. Adjust the slider to model different receptor "
        "sensitivities."
    )
