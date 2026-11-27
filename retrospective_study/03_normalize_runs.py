import os
import shutil
import numpy as np
import pandas as pd
from pathlib import Path
from run_selection import valid_run_indices

# Inputs: AFNI outputs of 01_run_preprocessing.sh, which already runs on EPIs downsampled to
# 3 s (every 3rd NNdb / 2nd BTF volume), so every metric here is on equally sampled data:
# mm.r*, mm.r*_delt (3dvolreg), dfile_rall.1D, motion_*_enorm.1D (1d_tool.py), outcount_rall.1D.
# This script only references mm and the six parameters to each run's first volume (removes
# between-run offsets) and writes the files 04-11 read. The '_downsampled' names are kept
# from the earlier pipeline, where downsampling happened here.
#
# valid_run_indices (NNDb runs >= 600 TRs) restricts enorm_max/mean and outlier_frac_max/mean
# to valid runs. The per-TR .1D files are still written unfiltered (all runs), matching how
# dfile/mm files are handled -- filtering happens at the summary-stat step only.

# Dataset label (kept in delta_max_per_subject.csv) -> folder written by 01
base_dirs = {'derivatives_btf': 'derivatives_btf_3s', 'derivatives_nndb': 'derivatives_nndb_3s'}
delta_summary = []

# Metric names for columns
motion_metrics = ['roll', 'pitch', 'yaw', 'dS', 'dL', 'dP']

for base_dir, folder in base_dirs.items():
    print(f"\nProcessing dataset: {folder}")
    base_path = Path(folder)

    for subject in sorted(os.listdir(base_path)):
        # afni_proc.py's -subj_id value, embedded in filenames like motion_${subj_id}_enorm.1D.
        afni_subj_id = subject.replace('sub-', '', 1)
        subj_id_padded = afni_subj_id.zfill(2)  # for valid_run_indices lookup (NNDb only)

        tr_counts = []    # TRs per run (3 s)
        run_numbers = []  # run index (int) parallel to tr_counts, for NNDb valid-run filtering

        print(f"Subject: {subject} from {folder}")
        results_path = base_path / f"{subject}" / f"{subject}.results"
        if not results_path.exists():
            print(f"No results ({results_path}) folder for {subject}")
            continue

        # Per-subject summary row, filled in incrementally across blocks below and
        # appended once at the end so a missing enorm/outcount file doesn't drop
        # the row entirely -- it just leaves those columns as NaN.
        subject_summary = {'dataset': base_dir, 'subject': subject}

        def is_valid(run_num):
            return base_dir != 'derivatives_nndb' or run_num in valid_run_indices[subj_id_padded]

        mm_files = sorted(
            f for f in results_path.glob('mm.r0*')
            if '_delt' not in f.name and '_norm' not in f.name and '_downsampled' not in f.name
        )
        for mm_file in mm_files:
            try:
                with open(mm_file, 'r') as f:
                    header = [next(f) for _ in range(2)]
                data = np.loadtxt(mm_file, ndmin=1)  # AFNI headers are '#' comments

                norm_path = mm_file.with_name(mm_file.name + '_norm_downsampled')
                with open(norm_path, 'w') as f:
                    f.writelines(header)
                    np.savetxt(f, data - data[0], fmt='%.3f')
                print(f"Normalized: {mm_file.name} → {norm_path.name}")

                # Framewise max displacement: AFNI's own 3-s values, no normalisation
                # (already frame-to-frame differences)
                delt_file = mm_file.with_name(mm_file.name + '_delt')
                n_delt = len(np.loadtxt(delt_file, ndmin=1))
                if n_delt != len(data):
                    raise ValueError(f"{delt_file.name} has {n_delt} rows, {mm_file.name} has {len(data)}")
                shutil.copyfile(delt_file, delt_file.with_name(delt_file.name + '_downsampled'))

                tr_counts.append(len(data))
                run_numbers.append(int(mm_file.name.split('.')[1][1:3]))

            except Exception as e:
                print(f"Error processing {mm_file.name}: {e}")

        # Normalize dfile_rall.1D per run
        dfile_path = results_path / 'dfile_rall.1D'
        if not dfile_path.exists():
            print(f"Missing: dfile_rall.1D")
            continue

        try:
            data = np.loadtxt(dfile_path, ndmin=2)

            if data.shape[1] != 6:
                raise ValueError("Expected 6 columns in dfile_rall.1D")

            if sum(tr_counts) != data.shape[0]:
                raise ValueError(f"Mismatch: sum(TRs from mm.r0*) = {sum(tr_counts)}, "
                                 f"but dfile_rall.1D has {data.shape[0]} rows.")

            chunks = []
            delta_chunks = []
            start = 0
            for n_trs in tr_counts:
                run_norm = data[start:start + n_trs] - data[start]
                # AFNI convention: backward difference per run, first TR's derivative set to 0
                delta_chunks.append(np.diff(run_norm, axis=0, prepend=run_norm[[0]]))
                chunks.append(run_norm)
                start += n_trs

            norm_data = np.vstack(chunks)
            delta_data = np.vstack(delta_chunks)

            norm_path = dfile_path.with_name('dfile_rall_norm_downsampled.1D')
            np.savetxt(norm_path, norm_data, fmt='%.4f')
            print(f"Normalized: dfile_rall.1D → {norm_path.name}")

            delta_path = dfile_path.with_name('dfile_rall_delta_downsampled.1D')
            np.savetxt(delta_path, delta_data, fmt='%.4f')
            print(f"Delta saved: {delta_path.name}")

            # Collect max per column for CSV
            delta_max = np.abs(delta_data).max(axis=0)
            subject_summary.update({
                f'{metric}_max': round(delta_max[i], 4) for i, metric in enumerate(motion_metrics)
            })

        except Exception as e:
            print(f"Error processing dfile_rall.1D: {e}")

        # Enorm and outlier fraction: AFNI's files, used as is (no normalisation)
        for src, dst, key in ((f'motion_{afni_subj_id}_enorm.1D', f'motion_{afni_subj_id}_enorm_downsampled.1D', 'enorm'),
                              ('outcount_rall.1D', 'outcount_rall_downsampled.1D', 'outlier_frac')):
            src_path = results_path / src
            if not src_path.exists():
                print(f"Missing: {src} for {subject}")
                continue
            try:
                values = np.loadtxt(src_path, ndmin=1)
                if sum(tr_counts) != len(values):
                    raise ValueError(f"Mismatch: sum(TRs)={sum(tr_counts)}, {src} has {len(values)} rows")
                shutil.copyfile(src_path, results_path / dst)
                print(f"Copied: {src} → {dst}")

                valid, start = [], 0
                for n_trs, run_num in zip(tr_counts, run_numbers):
                    if is_valid(run_num):
                        valid.append(values[start:start + n_trs])
                    start += n_trs
                if valid:
                    valid = np.concatenate(valid)
                    subject_summary[f'{key}_max'] = round(float(valid.max()), 4)
                    subject_summary[f'{key}_mean'] = round(float(valid.mean()), 4)
                else:
                    print(f"No valid NNDb runs for {key} summary stats: {subject}")
            except Exception as e:
                print(f"Error processing {src}: {e}")

        delta_summary.append(subject_summary)

# Save summary CSV
df_summary = pd.DataFrame(delta_summary)
df_summary.to_csv('group_analysis/delta_max_per_subject.csv', index=False)
print("\nSummary CSV saved: delta_max_per_subject.csv")
