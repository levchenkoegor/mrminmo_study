"""
Repeated-measures ANOVAs for manuscript Tables 1 and 2 (Experiment 1, device effects on head motion).

Input: df_motion_metrics_all.csv from 02_extract_motion_metrics.py (one row per trial and metric).
Each trialwise summary (mean, median, maximum, minimum) is averaged over trials within subject x device x movement.

Table 1: Device x Axis x Movement (10 movements), separately for translations (dS, dL, dP) and rotations
         (roll, pitch, yaw), on absolute trialwise values.
Table 2: Device x Movement for absolute displacement (mm), framewise displacement (mm_delt), enorm and outliers.
Huynh-Feldt correction and JASP-style omega squared (see rm_anova_utils.py).
Percent reduction with MR-MinMo = 100 * (1 - mean MinMo / mean NoMinMo), over all cells.
"""
from pathlib import Path

import pandas as pd

from rm_anova_utils import rm_anova

# Paths
root_fldr = Path('/egor2/egor/MinMo_movements/activemotion_study')
group_analysis_dir = root_fldr / 'derivatives' / 'group_analysis'

df = pd.read_csv(group_analysis_dir / 'df_motion_metrics_all.csv').rename(columns={'condition': 'device'})

STATS = {'Mean': 'avg', 'Median': 'med', 'Maximum': 'max', 'Minimum': 'min'}
COLS = ['effect', 'df1_HF', 'df2_HF', 'F', 'p_HF', 'omega_sq']


def run(data, dv, within):
    """ANOVA on subject-wise cell means; returns the effects involving device and the % reduction."""
    cells = data.groupby(['subject'] + within)[dv].mean().reset_index()
    res = rm_anova(cells, dv, 'subject', within)
    res = res[res['effect'].str.contains('device')][COLS].copy()
    means = cells.groupby('device')[dv].mean()
    res.loc[res['effect'] == 'device', 'pct_reduction_MinMo'] = 100 * (1 - means['MinMo'] / means['NoMinMo'])
    return res


# Table 1: six motion parameters, absolute trial values (*_abs columns)
table1 = []
for group, axes in (('Translation', ['dS', 'dL', 'dP']), ('Rotation', ['roll', 'pitch', 'yaw'])):
    data = df[df['metric'].isin(axes)].rename(columns={'metric': 'axis'})
    for stat_name, col in STATS.items():
        res = run(data, f'{col}_abs', ['device', 'axis', 'movement'])
        table1.append(res.assign(motion=group, statistic=stat_name))
table1 = pd.concat(table1)[['motion', 'statistic'] + COLS + ['pct_reduction_MinMo']]

# Table 2: displacement, framewise displacement, enorm and outliers (non-negative, used as they are)
table2 = []
for metric in ['mm', 'mm_delt', 'enorm', 'outliers']:
    data = df[df['metric'] == metric]
    for stat_name, col in STATS.items():
        res = run(data, col, ['device', 'movement'])
        table2.append(res[res['effect'] == 'device'].assign(metric=metric, statistic=stat_name))
table2 = pd.concat(table2)[['metric', 'statistic'] + COLS + ['pct_reduction_MinMo']]

table1.to_csv(group_analysis_dir / 'table1_anova.csv', index=False)
table2.to_csv(group_analysis_dir / 'table2_anova.csv', index=False)
pd.set_option('display.width', 200)
print(table1.round(4).to_string(index=False))
print(table2.round(4).to_string(index=False))
