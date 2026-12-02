"""
Repeated-measures ANOVA on motion artefact outside the brain (manuscript section 'Motion artifact outside brain').

Input: df_f_values_outsidebrain.csv from 17_extract_f_values.py (subject x device x movement; mean F-statistic of
the 0-4 s TENT fit within the extra-cerebral mask).

Design: Device (MinMo / NoMinMo) x Movement, run twice:
  - 'movement10': all 10 movement conditions (left- and right-sided versions separate)
  - 'movement6': 6 movement types (left- and right-sided versions averaged)
Huynh-Feldt correction and JASP-style omega squared (see rm_anova_utils.py).
"""
from pathlib import Path

import numpy as np
import pandas as pd

from rm_anova_utils import rm_anova

# Paths
root_fldr = Path('/egor2/egor/MinMo_movements/activemotion_study')
group_analysis_dir = root_fldr / 'derivatives' / 'group_analysis'

df = pd.read_csv(group_analysis_dir / 'df_f_values_outsidebrain.csv')
df = df[df['movement'] != 'ALL'].rename(columns={'condition': 'device'})
df['f_value'] = df['f_value'].replace([np.inf, -np.inf], np.nan)

movement_type = {
    'cough': 'cough', 'sayHellotheremum': 'hello',
    'scratchleftcheek': 'scratchcheek', 'scratchrightcheek': 'scratchcheek',
    'lefthandtorightthigh': 'handtothigh', 'righthandtoleftthigh': 'handtothigh',
    'crosslegsleftontop': 'crosslegs', 'crosslegsrightontop': 'crosslegs',
    'raiselefthip': 'raisehip', 'raiserighthip': 'raisehip',
}
df['movement_type'] = df['movement'].map(movement_type)

results = []
for design, factor in [('movement10', 'movement'), ('movement6', 'movement_type')]:
    res = rm_anova(df, 'f_value', 'subject', ['device', factor])
    res.insert(0, 'design', design)
    results.append(res)
results = pd.concat(results, ignore_index=True)
output_fname = 'anova_f_values_outsidebrain.csv'
results.to_csv(group_analysis_dir / output_fname, index=False)

# Device means (subject-wise average over movements), mean and SE across subjects
subj_means = df.groupby(['subject', 'device'])['f_value'].mean().unstack()
print('Device means (SE):')
for dev in subj_means.columns:
    print(f'  {dev}: {subj_means[dev].mean():.3f} ({subj_means[dev].sem():.3f})')

# Movement-type means per device, to describe the interaction
print('\nMovement-type means:')
print(df.groupby(['movement_type', 'device'])['f_value'].mean().unstack().round(3))

pd.set_option('display.width', 250)
cols = ['design', 'effect', 'df1_HF', 'df2_HF', 'F', 'p_HF', 'omega_sq']
print('\n' + results[cols].to_string(index=False, float_format=lambda x: f'{x:.4g}'))
print(f'\nThe file {output_fname} was saved')
