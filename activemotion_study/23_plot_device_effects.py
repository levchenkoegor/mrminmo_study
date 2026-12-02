"""Figures for the active motion Results (Tables 1-2), saved as png/pdf/svg in plots_manuscript/.
fig_raincloud:             participant means per device, paired; trialwise maximum (outliers: trialwise mean)
fig_movements:             trialwise maximum per movement and device, A-P and L-R translation
fig_histograms:            trialwise maxima across all trials (outliers: trialwise mean)
figS_raincloud_mean:       as fig_raincloud, trialwise mean for all metrics
figS_movements_all_axes:   as fig_movements, all six axes
Reads df_motion_metrics_all.csv (02_extract_motion_metrics.py). Values are averaged over trials within each
subject x device x movement cell, then over the 10 movements, as in the ANOVAs behind Tables 1-2."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import gaussian_kde

root_fldr = Path('/egor2/egor/MinMo_movements/activemotion_study')
deriv_fldr = root_fldr / 'derivatives' / 'group_analysis'
out_dir = deriv_fldr / 'plots_manuscript'
out_dir.mkdir(exist_ok=True)
df = pd.read_csv(deriv_fldr / 'df_motion_metrics_all.csv')

plt.rcParams.update({'font.size': 8, 'axes.titlesize': 8, 'axes.spines.top': False, 'axes.spines.right': False,
                     'pdf.fonttype': 42, 'svg.fonttype': 'none'})

# Same labels and colours as the Study 2 plots
DEVICES = {'MinMo': ('MR-MinMo', '#eb6834'), 'NoMinMo': ('Standard padding', '#2a78d6')}
TRANSLATION = {'dP': 'Anterior-Posterior translation', 'dS': 'Inferior-Superior translation',
               'dL': 'Left-Right translation'}
ROTATION = {'pitch': 'Pitch rotation', 'roll': 'Roll rotation', 'yaw': 'Yaw rotation'}
OTHER = {'mm': 'Absolute displacement', 'mm_delt': 'Framewise displacement',
         'enorm': 'Euclidean norm', 'outliers': 'Outliers'}
METRICS = {**TRANSLATION, **ROTATION, **OTHER}
UNITS = {**dict.fromkeys(TRANSLATION, 'mm'), **dict.fromkeys(ROTATION, 'degrees'),
         **dict.fromkeys(OTHER, 'mm'), 'outliers': 'fraction of voxels'}
STAT_NAMES = {'avg': 'mean', 'max': 'maximum'}
MOVEMENTS = {'cough': 'Cough', 'sayHellotheremum': 'Say "hello there mum"',
             'scratchleftcheek': 'Scratch left cheek', 'scratchrightcheek': 'Scratch right cheek',
             'raiselefthip': 'Raise left hip', 'raiserighthip': 'Raise right hip',
             'crosslegsleftontop': 'Cross legs, left on top', 'crosslegsrightontop': 'Cross legs, right on top',
             'lefthandtorightthigh': 'Left hand to right thigh', 'righthandtoleftthigh': 'Right hand to left thigh'}


def column(metric, stat):
    return stat if metric in OTHER else f'{stat}_abs'  # |x| statistics for the six motion parameters


def cell_means(metric, stat):
    """Subject x (device, movement) table of trial-averaged values."""
    cells = df[df['metric'] == metric].pivot_table(index='subject', columns=['condition', 'movement'],
                                                   values=column(metric, stat))
    assert cells.shape == (25, 20) and cells.notna().all().all(), f'{metric}: incomplete design {cells.shape}'
    return cells


def ten_panels():
    """3 translation, 3 rotation and 4 summary panels (rows of 3, 3, 4), lettered a-j."""
    fig = plt.figure(figsize=(7.2, 8.6))
    slots = []
    for n, bottom in ((3, 0.71), (3, 0.40), (4, 0.09)):  # explicit rows: automatic layouts fail with 3 and 4 columns mixed
        row = fig.add_gridspec(1, n, left=0.09, right=0.99, bottom=bottom, top=bottom + 0.21, wspace=0.45 if n == 3 else 0.6)
        slots += [row[0, c] for c in range(n)]
    axes = [fig.add_subplot(slot) for slot in slots]
    for ax, letter, (metric, title) in zip(axes, 'abcdefghij', METRICS.items()):
        ax.set_title(title)
        ax.text(-0.14, 1.06, letter, transform=ax.transAxes, fontsize=11, fontweight='bold', ha='right')
    return fig, axes


def add_legend(fig, axes):
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='lower center', ncol=2, frameon=False, fontsize=9)


def save(fig, name):
    for ext in ('png', 'pdf', 'svg'):
        fig.savefig(out_dir / f'{name}.{ext}', dpi=300, bbox_inches='tight')
    plt.close(fig)


# ==== Rainclouds: participant means per device ====
def raincloud(ax, values):
    ax.plot([0, 1], values.T.values, color='#c9c8c4', lw=0.6, zorder=1)
    for x, side, (device, (_, color)) in zip((0, 1), (-1, 1), DEVICES.items()):
        v = values[device].values
        kde = gaussian_kde(v)
        pad = 2 * kde.factor * v.std(ddof=1)
        y = np.linspace(max(0, v.min() - pad), v.max() + pad, 200)  # all metrics are non-negative
        density = kde(y)
        base = x + side * 0.3
        ax.fill_betweenx(y, base, base + side * 0.38 * density / density.max(), color=color, alpha=0.45, lw=0)
        ax.boxplot(v, positions=[x + side * 0.18], widths=0.12, showfliers=False, manage_ticks=False,
                   medianprops={'color': '#0b0b0b', 'lw': 1.2}, boxprops={'lw': 0.8}, whiskerprops={'lw': 0.8},
                   capprops={'lw': 0.8})
        ax.plot(x + side * 0.18, v.mean(), marker='D', ms=3.5, color=color, mec='#0b0b0b', mew=0.6, zorder=5)
        ax.scatter(np.full(len(v), x), v, s=10, color=color, edgecolor='white', linewidth=0.3, zorder=3)
    ax.set_xlim(-0.75, 1.75)
    ax.set_ylim(bottom=0)
    ax.set_xticks([0, 1], ['MR-\nMinMo', 'Standard\npadding'])
    ax.grid(True, axis='y', color='#e6e6e6', lw=0.6)
    ax.set_axisbelow(True)


for name, stats in {'fig_raincloud': {m: 'avg' if m == 'outliers' else 'max' for m in METRICS},
                    'figS_raincloud_mean': dict.fromkeys(METRICS, 'avg')}.items():
    fig, axes = ten_panels()
    print(f'\n{name}')
    for ax, (metric, stat) in zip(axes, stats.items()):
        values = cell_means(metric, stat).T.groupby(level='condition').mean().T[list(DEVICES)]
        raincloud(ax, values)
        ax.set_ylabel(f'Trialwise {STAT_NAMES[stat]}\n({UNITS[metric]})')
        reduction = 100 * (1 - values['MinMo'].mean() / values['NoMinMo'].mean())
        print(f'  {METRICS[metric]} ({STAT_NAMES[stat]}): {reduction:.1f}% less with MR-MinMo, '
              f'lower in {(values["MinMo"] < values["NoMinMo"]).sum()}/25 participants')
    for ax in axes[6:]:  # narrow panels
        ax.tick_params(axis='x', labelsize=6.5)
    save(fig, name)

# ==== Trialwise maximum per movement and device ====
summary = {}
for metric in {**TRANSLATION, **ROTATION}:
    cells = cell_means(metric, 'max')
    # Within-subject SE (Cousineau-Morey): remove participant means, correct for the number of cells
    within = cells.sub(cells.mean(axis=1), axis=0) + cells.values.mean()
    summary[metric] = cells.mean(), within.sem() * np.sqrt(20 / 19)


def movement_panel(ax, metric, x_max):
    mean, se = summary[metric]
    for offset, (device, (label, color)) in zip((-0.14, 0.14), DEVICES.items()):
        ax.errorbar(mean[device][list(MOVEMENTS)], np.arange(10) + offset, xerr=se[device][list(MOVEMENTS)],
                    fmt='o', ms=3.5, color=color, elinewidth=1.2, capsize=2, label=label)
    ax.set_yticks(range(10), MOVEMENTS.values())
    ax.set_ylim(9.6, -0.6)
    ax.set_xlim(0, x_max)
    ax.set_xlabel(f'Trialwise maximum ({UNITS[metric]})')
    ax.set_title(METRICS[metric])
    ax.grid(True, axis='x', color='#e6e6e6', lw=0.6)
    ax.set_axisbelow(True)


def x_limit(group):  # common scale within translation / rotation
    return max((m + se).max() for m, se in (summary[metric] for metric in group)) * 1.05


for name, rows, size in [('fig_movements', [['dP', 'dL']], (7.2, 3.3)),
                         ('figS_movements_all_axes', [list(TRANSLATION), list(ROTATION)], (9, 6.4))]:
    fig, axes = plt.subplots(len(rows), len(rows[0]), figsize=size, sharey=True, squeeze=False)
    for ax, letter, metric in zip(axes.flat, 'abcdef', sum(rows, [])):
        movement_panel(ax, metric, x_limit(TRANSLATION if metric in TRANSLATION else ROTATION))
        ax.text(-0.02, 1.04, letter, transform=ax.transAxes, fontsize=11, fontweight='bold', ha='right')
    fig.tight_layout(rect=(0, 0.08 if len(rows) == 1 else 0.04, 1, 1))
    add_legend(fig, axes.flat)
    save(fig, name)

# ==== Trialwise histograms (all trials pooled) ====
fig, axes = ten_panels()
for ax, metric in zip(axes, METRICS):
    stat = 'avg' if metric == 'outliers' else 'max'
    data = df[df['metric'] == metric]
    edges = np.linspace(0, np.percentile(data[column(metric, stat)], 99), 41)  # top 1% of trials not shown
    for device, (label, color) in DEVICES.items():
        v = data.loc[data['condition'] == device, column(metric, stat)]
        assert len(v) == 2700, f'{metric} {device}: {len(v)} trials'
        ax.hist(v, bins=edges, histtype='stepfilled', color=color, alpha=0.35, label=label, zorder=2)
        ax.hist(v, bins=edges, histtype='step', color=color, lw=1.2, zorder=3)
    ax.set_xlabel(f'Trialwise {STAT_NAMES[stat]}\n({UNITS[metric]})')
    ax.set_xlim(0, edges[-1])
    ax.grid(True, axis='y', color='#e6e6e6', lw=0.6)
    ax.set_axisbelow(True)
for ax in (axes[0], axes[3], axes[6]):
    ax.set_ylabel('Number of trials')
add_legend(fig, axes)
save(fig, 'fig_histograms')
print(f'\nFigures saved to {out_dir}')
