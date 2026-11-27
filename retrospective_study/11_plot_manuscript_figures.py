"""Study 2 manuscript figures, same layout as activemotion_study/23_plot_device_effects.py:
fig_participants (one dot per participant) and fig_histograms (all 3-s volumes pooled).
Needs the outputs of 03_normalize_runs.py and 06_extract_statistics.py."""
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from run_selection import bad_subjects_movie2, run_table, keep_valid

out_dir = Path('group_analysis/plots_manuscript')
out_dir.mkdir(parents=True, exist_ok=True)
df = pd.read_csv('group_analysis/df_motion_param_stats.csv', dtype={'subject': str})

plt.rcParams.update({'font.size': 8, 'axes.titlesize': 8, 'axes.spines.top': False, 'axes.spines.right': False,
                     'pdf.fonttype': 42, 'svg.fonttype': 'none'})

DATASETS = {'Movie II': ('MR-MinMo', '#eb6834', Path('derivatives_btf_3s')),
            'Movie I': ('Standard padding', '#2a78d6', Path('derivatives_nndb_3s'))}
# metric in df_motion_param_stats.csv -> (title, unit)
METRICS = {'dP': ('Anterior-Posterior translation', 'mm'), 'dS': ('Inferior-Superior translation', 'mm'),
           'dL': ('Left-Right translation', 'mm'), 'pitch': ('Pitch rotation', 'degrees'),
           'roll': ('Roll rotation', 'degrees'), 'yaw': ('Yaw rotation', 'degrees'),
           'mm_norm': ('Run-wise displacement', 'mm'), 'mm_delt': ('Framewise displacement', 'mm'),
           'enorm': ('Euclidean norm', 'mm'), 'outlier_frac': ('Outliers', 'fraction of voxels')}
DFILE_COLUMNS = ['roll', 'pitch', 'yaw', 'dS', 'dL', 'dP']


def ten_panels():
    """3 translation, 3 rotation and 4 summary panels (rows of 3, 3, 4), lettered a-j."""
    fig = plt.figure(figsize=(7.2, 8.6))
    slots = []
    for n, bottom in ((3, 0.71), (3, 0.40), (4, 0.09)):  # explicit rows: automatic layouts fail with 3 and 4 columns mixed
        row = fig.add_gridspec(1, n, left=0.09, right=0.99, bottom=bottom, top=bottom + 0.21, wspace=0.45 if n == 3 else 0.6)
        slots += [row[0, c] for c in range(n)]
    axes = [fig.add_subplot(slot) for slot in slots]
    for ax, letter, (title, _) in zip(axes, 'abcdefghij', METRICS.values()):
        ax.set_title(title, fontsize=7 if letter in 'ghij' else 8)  # narrow panels in the last row
        ax.text(-0.14, 1.06, letter, transform=ax.transAxes, fontsize=11, fontweight='bold', ha='right')
        ax.grid(True, axis='y', color='#e6e6e6', lw=0.6)
        ax.set_axisbelow(True)
    return fig, axes


def save(fig, name):
    for ext in ('png', 'pdf', 'svg'):
        fig.savefig(out_dir / f'{name}.{ext}', dpi=300, bbox_inches='tight')
    plt.close(fig)


# ==== Participant means ====
rng = np.random.default_rng(0)  # fixed jitter so reruns give the same figure
fig, axes = ten_panels()
for ax, (metric, (_, unit)) in zip(axes, METRICS.items()):
    for x, (ds, (_, color, _)) in enumerate(DATASETS.items()):
        v = df.loc[(df.metric == metric) & (df.dataset == ds), 'mean'].values
        ax.scatter(x + rng.uniform(-0.2, 0.2, len(v)), v, s=12, color=color, edgecolor='white', linewidth=0.4, zorder=3)
        ax.hlines(np.median(v), x - 0.32, x + 0.32, color='#0b0b0b', lw=1.5, zorder=4)
        ax.plot(x, v.mean(), marker='D', ms=4, color='white', mec='#0b0b0b', mew=0.9, zorder=5)
    ax.set_xlim(-0.6, 1.6)
    ax.set_ylim(bottom=0)
    ax.set_xticks([0, 1], ['MR-\nMinMo', 'Standard\npadding'])
    ax.set_ylabel(f'Participant mean\n({unit})' if ax not in axes[7:] else unit)
for ax in axes[6:]:  # narrow panels
    ax.tick_params(axis='both', labelsize=6.5)
save(fig, 'fig_participants')
print('participants:', df.groupby('dataset').subject.nunique().to_dict())

# ==== Volume-wise histograms ====
volumes = defaultdict(lambda: defaultdict(list))  # dataset -> metric -> one array per participant
for ds, (_, _, base) in DATASETS.items():
    for subject in sorted(base.iterdir()):
        subj_id = subject.name.replace('sub-', '').zfill(2)
        results = subject / f'{subject.name}.results'
        if ds == 'Movie II' and subj_id in bad_subjects_movie2 or not results.exists():
            continue
        runs = run_table(ds, subj_id, results)
        if not any(valid for _, _, valid in runs):
            continue
        params = np.abs(keep_valid(np.loadtxt(results / 'dfile_rall_norm_downsampled.1D'), runs))
        for i, metric in enumerate(DFILE_COLUMNS):
            volumes[ds][metric].append(params[:, i])
        afni_id = subject.name.replace('sub-', '', 1)
        for metric, path in (('enorm', f'motion_{afni_id}_enorm_downsampled.1D'),
                             ('outlier_frac', 'outcount_rall_downsampled.1D')):
            volumes[ds][metric].append(keep_valid(np.loadtxt(results / path), runs))
        for metric, suffix in (('mm_norm', 'norm_downsampled'), ('mm_delt', 'delt_downsampled')):
            volumes[ds][metric].append(np.abs(np.concatenate(
                [np.loadtxt(results / f'mm.r{run_i:02d}_{suffix}', skiprows=2) for run_i, _, valid in runs if valid])))
    # same participants and volumes as the statistics
    stats = df[(df.dataset == ds) & (df.metric == 'mm_delt')]
    assert len(volumes[ds]['mm_delt']) == len(stats), f'{ds}: participants differ from 06'
    assert len({sum(map(len, v)) for v in volumes[ds].values()}) == 1, f'{ds}: metrics have different numbers of volumes'
    print(f'{ds}: {len(stats)} participants, {sum(map(len, volumes[ds]["mm_delt"]))} volumes')

fig, axes = ten_panels()
for ax, (metric, (_, unit)) in zip(axes, METRICS.items()):
    data = {ds: np.concatenate(volumes[ds][metric]) for ds in DATASETS}
    edges = np.linspace(0, np.percentile(np.concatenate(list(data.values())), 99), 41)  # top 1% of volumes not shown
    for ds, (label, color, _) in DATASETS.items():
        weights = np.full(len(data[ds]), 100 / len(data[ds]))  # % of all volumes: groups differ in size
        ax.hist(data[ds], bins=edges, weights=weights, histtype='stepfilled', color=color, alpha=0.35, label=label, zorder=2)
        ax.hist(data[ds], bins=edges, weights=weights, histtype='step', color=color, lw=1.2, zorder=3)
    ax.set_xlabel(unit)
    ax.set_xlim(0, edges[-1])
for ax in (axes[0], axes[3], axes[6]):
    ax.set_ylabel('% of volumes')
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc='lower center', ncol=2, frameon=False, fontsize=9)
save(fig, 'fig_histograms')
print(f'Figures saved to {out_dir}')
