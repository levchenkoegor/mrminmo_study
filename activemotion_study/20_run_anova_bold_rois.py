"""
Repeated-measures ANOVAs on ROI-wise BOLD responses to body movements (manuscript section
'BOLD neural activation related to body movements').

Input: df_b_t_values_selectedROIs.csv from 15_extract_b_t_values.py (subject x device x movement x
hemisphere x ROI; beta and t-value of the 4.8-8.8 s TENT 'overall' coefficient).

Analyses (run separately for t-values and betas):
  1) Overall: Device x Laterality (left / right / axial) x Hemisphere, averaged over all parcels.
  2) Per body representation (face, hand, foot): Device x Area (3b, 3a, 1, 4) x Laterality x Hemisphere.

Laterality is the side of the body stimulated *for that body representation*. E.g. scratching the left
cheek is 'left' for both face and hand ROIs (same-side hand), raising the left hip is 'left' for foot ROIs. Oropharyngeal movements
(cough, saying hello) are 'axial'.

Sphericity: Huynh-Feldt correction (as JASP / car::Anova). Effect size: omega squared as in JASP for
repeated measures: (SS_eff - df_eff * MS_err) / (SS_eff + SS_err + SS_subj + MS_subj), clipped at 0.
"""
from pathlib import Path

import pandas as pd

from rm_anova_utils import rm_anova

# Paths
root_fldr = Path('/egor2/egor/MinMo_movements/activemotion_study')
group_analysis_dir = root_fldr / 'derivatives' / 'group_analysis'

df = pd.read_csv(group_analysis_dir / 'df_b_t_values_selectedROIs.csv')
df['body_part'] = df['ROI'].str.split('_').str[1]
df['area'] = df['ROI'].str.split('_').str[0]
df['device'] = df['condition']

# Side of the body stimulated, per movement and body representation
laterality_map = {
    ('cough', 'face'): 'axial',
    ('sayHellotheremum', 'face'): 'axial',
    ('scratchleftcheek', 'face'): 'left',     # left cheek is touched
    ('scratchrightcheek', 'face'): 'right',
    ('scratchleftcheek', 'hand'): 'left',     # same-side hand scratches the cheek (data: right-hemisphere
    ('scratchrightcheek', 'hand'): 'right',   # hand-area response for left-cheek scratching)
    ('lefthandtorightthigh', 'hand'): 'left',
    ('righthandtoleftthigh', 'hand'): 'right',
    ('crosslegsleftontop', 'foot'): 'left',   # left leg is lifted on top
    ('crosslegsrightontop', 'foot'): 'right',
    ('raiselefthip', 'foot'): 'left',
    ('raiserighthip', 'foot'): 'right',
}
df['laterality'] = [laterality_map[(m, b)] for m, b in zip(df['movement'], df['body_part'])]


results = []
for dv in ['t_value', 'beta_coef']:
    # 1) Overall analysis, averaged over all parcels and movements within each cell
    res = rm_anova(df, dv, 'subject', ['device', 'laterality', 'hemi'])
    res.insert(0, 'analysis', 'all_parcels')
    res.insert(0, 'dv', dv)
    results.append(res)

    # 2) Separate analyses per body representation
    for body_part in ['face', 'hand', 'foot']:
        res = rm_anova(df[df['body_part'] == body_part], dv, 'subject',
                       ['device', 'area', 'laterality', 'hemi'])
        res.insert(0, 'analysis', body_part)
        res.insert(0, 'dv', dv)
        results.append(res)

results = pd.concat(results, ignore_index=True)
output_fname = 'anova_bold_rois.csv'
results.to_csv(group_analysis_dir / output_fname, index=False)

# Cell means (device x laterality x hemisphere), for reporting the direction of effects
means = (df.groupby(['subject', 'device', 'laterality', 'hemi'])[['t_value', 'beta_coef']].mean()
           .groupby(['device', 'laterality', 'hemi']).agg(['mean', 'sem']))
means.to_csv(group_analysis_dir / 'anova_bold_rois_cell_means.csv')

pd.set_option('display.width', 250)
cols = ['dv', 'analysis', 'effect', 'df1_HF', 'df2_HF', 'F', 'p_HF', 'omega_sq']
print(results.loc[results['effect'].str.contains('device') | (results['effect'] == 'laterality x hemi'), cols]
      .to_string(index=False, float_format=lambda x: f'{x:.4g}'))
print(f'\nThe file {output_fname} was saved')
