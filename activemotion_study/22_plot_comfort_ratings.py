"""Subjective ratings of MR-MinMo (manuscript Fig Xa/b), collected at the end of the MinMo condition.
a) overall experience, 1 (very poor) - 5 (very good)
b) comfort at the start and end of the scan, 1 (very uncomfortable) - 5 (very comfortable)
One histogram per question, shared count axis."""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import wilcoxon

root_fldr = Path('/egor2/egor/MinMo_movements/activemotion_study')
out_dir = root_fldr / 'derivatives' / 'group_analysis' / 'plots_comfort'
out_dir.mkdir(parents=True, exist_ok=True)

ratings = pd.read_excel(root_fldr / 'MinMoActiveComfortRatingsFinal.xlsx')
n = len(ratings)
items = {'MinMoExperience': 'Overall experience',
         'ComfortStart': 'Comfort at start',
         'ComfortEnd': 'Comfort at end'}
counts = pd.DataFrame({c: ratings[c].value_counts().reindex(range(1, 6), fill_value=0) for c in items})
assert (counts.sum() == n).all(), 'ratings outside 1-5 or missing'

# ==== Numbers quoted in the text ====
for c, label in items.items():
    print(f'{label:20s} counts 1-5: {counts[c].tolist()}  rated 4-5: {counts[c][[4, 5]].sum()}/{n} '
          f'({counts[c][[4, 5]].sum() / n:.0%})  median {ratings[c].median():g}')
change = ratings['ComfortEnd'] - ratings['ComfortStart']
w = wilcoxon(ratings['ComfortStart'], ratings['ComfortEnd'])
print(f'Comfort end vs start: lower {(change < 0).sum()}, same {(change == 0).sum()}, higher {(change > 0).sum()}; '
      f'Wilcoxon W = {w.statistic:g}, p = {w.pvalue:.2g}')

# ==== Figure ====
bar_color, text_color = '#2a78d6', '#52514e'
anchors = {'MinMoExperience': ('very\npoor', 'very\ngood'),
           'ComfortStart': ('very\nuncomf.', 'very\ncomf.'), 'ComfortEnd': ('very\nuncomf.', 'very\ncomf.')}

fig, axes = plt.subplots(1, 3, figsize=(8, 2.8), sharey=True)
for ax, (c, title), letter in zip(axes, items.items(), ['a', 'b', '']):
    bars = ax.bar(counts.index, counts[c], width=0.8, color=bar_color)
    ax.bar_label(bars, labels=[str(v) if v else '' for v in counts[c]], padding=2, fontsize=9, color=text_color)
    lo, hi = anchors[c]
    ax.set_xticks(range(1, 6), [f'1\n{lo}', '2', '3', '4', f'5\n{hi}'], fontsize=9)
    ax.set_title(title, fontsize=11)
    ax.text(-0.08, 1.05, letter, transform=ax.transAxes, fontsize=13, fontweight='bold', va='bottom')
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
axes[0].set_ylabel(f'Participants (n = {n})', fontsize=10)
axes[0].set_ylim(0, counts.values.max() + 2)
axes[0].set_yticks(range(0, counts.values.max() + 1, 4))
fig.tight_layout(w_pad=1.5)
for ext in ('png', 'pdf', 'svg'):
    fig.savefig(out_dir / f'comfort_ratings.{ext}', dpi=300, bbox_inches='tight')
print(f'\nSaved {out_dir}/comfort_ratings.png/.pdf/.svg')
