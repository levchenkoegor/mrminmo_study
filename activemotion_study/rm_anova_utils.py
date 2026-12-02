"""Fully within-subjects repeated-measures ANOVA with Greenhouse-Geisser / Huynh-Feldt corrections and
JASP-style omega squared: (SS_eff - df_eff * MS_err) / (SS_eff + SS_err + SS_subj + MS_subj), clipped at 0."""
from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats


def orthonormal_contrasts(k):
    """k x (k-1) orthonormal contrast matrix (columns orthogonal to the constant)."""
    q, _ = np.linalg.qr(np.column_stack([np.ones(k), np.eye(k)[:, :k - 1]]))
    return q[:, 1:]


def rm_anova(data, dv, subject, within):
    """Fully within-subjects ANOVA for all main effects and interactions.

    Returns one row per effect with uncorrected, Greenhouse-Geisser and Huynh-Feldt results.
    """
    levels = [sorted(data[f].unique()) for f in within]
    cube = (data.groupby([subject] + within)[dv].mean()
                .unstack(within)
                .reindex(columns=pd.MultiIndex.from_product(levels, names=within)))
    if cube.isna().any().any():
        raise ValueError(f'Missing cells for {dv} with factors {within}')
    y = cube.to_numpy()                       # n_subjects x n_cells (cells in C order of `levels`)
    n = y.shape[0]
    n_cells = y.shape[1]

    subj_means = y.mean(axis=1)
    ss_subj = n_cells * np.sum((subj_means - subj_means.mean()) ** 2)
    ms_subj = ss_subj / (n - 1)

    rows = []
    for r in range(1, len(within) + 1):
        for effect in combinations(range(len(within)), r):
            mats = [orthonormal_contrasts(len(levels[i])) if i in effect
                    else np.ones((len(levels[i]), 1)) / np.sqrt(len(levels[i]))
                    for i in range(len(within))]
            c = mats[0]
            for m in mats[1:]:
                c = np.kron(c, m)
            z = y @ c                          # n x q transformed scores
            q = z.shape[1]
            z_mean = z.mean(axis=0)
            ss_eff = n * np.sum(z_mean ** 2)
            ss_err = np.sum((z - z_mean) ** 2)
            df1, df2 = q, q * (n - 1)
            ms_err = ss_err / df2
            f_val = (ss_eff / df1) / ms_err
            p_unc = stats.f.sf(f_val, df1, df2)

            if q > 1:
                s = np.cov(z, rowvar=False)
                eps_gg = np.trace(s) ** 2 / (q * np.trace(s @ s))
                eps_hf = min(1.0, (n * q * eps_gg - 2) / (q * (n - 1 - q * eps_gg)))
            else:
                eps_gg = eps_hf = 1.0

            omega_sq = max(0.0, (ss_eff - df1 * ms_err) / (ss_eff + ss_err + ss_subj + ms_subj))
            rows.append({
                'effect': ' x '.join(within[i] for i in effect),
                'df1': df1, 'df2': df2, 'F': f_val, 'p_uncorr': p_unc,
                'eps_GG': eps_gg, 'p_GG': stats.f.sf(f_val, df1 * eps_gg, df2 * eps_gg),
                'eps_HF': eps_hf, 'df1_HF': df1 * eps_hf, 'df2_HF': df2 * eps_hf,
                'p_HF': stats.f.sf(f_val, df1 * eps_hf, df2 * eps_hf),
                'omega_sq': omega_sq,
            })
    return pd.DataFrame(rows)
