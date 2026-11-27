#!/bin/bash

###
# The script does preprocessing using afni_proc.py function for both Movies dataset (NNdb and BackToTheFuture)
# EPIs are downsampled to a common 3-s TR first (every 3rd volume for NNdb, every 2nd for BTF), after cutting dummy TRs
###

export output_folder=/egor2/egor/MinMo_movements/retrospective_study
max_jobs=20  # Set maximum number of parallel jobs


for dataset in "NNdb" "BTF"; do

  if [ "$dataset" == "NNdb" ]; then
    export raw_data_folder=/data/ds002837
    export data_deriv="$output_folder"/derivatives_nndb_3s
    subjects=$(ls -d "$raw_data_folder"/sub-* | grep -oP 'sub-\K\d+' | grep -vx 47 | sort -n)  # sub-47: afni_proc.py fails (run of 13 TRs)
    #subjects="1 2" # just for a test
    n_trs_remove=8
    step=3
  elif [ "$dataset" == "BTF" ]; then
    export raw_data_folder=/egor2/egor/MovieProject2/bids_data
    export data_deriv="$output_folder"/derivatives_btf_3s
    subjects=$(ls -d "$raw_data_folder"/sub-* | grep -oP 'sub-\K\d+' | sort -n)
    #subjects="01 02" # just for a test
    n_trs_remove="8 16 16"
    step=2
  fi


  for subj_id in $subjects; do
    (
      # Start timing
      start_time=$(date +%s)

      echo "Processing: dataset - ${dataset}, subject - ${subj_id}"
      subject_folder="$data_deriv"/sub-"$subj_id"
      mkdir -p "$subject_folder"
      script_path="$subject_folder"/proc.sub-"$subj_id"
      output_path="$subject_folder"/output.proc.sub-"$subj_id"
      results_path="$subject_folder"/sub-"$subj_id".results

      # Adjust paths to files, nndb didn't have a predefined pause so the number of runs can be basically anything
      if [ "$dataset" == "NNdb" ]; then
        dsets=("${raw_data_folder}"/sub-"${subj_id}"/func/*_bold.nii.gz)
        echo "${dsets[@]}"
      elif [ "$dataset" == "BTF" ]; then
        dsets=("${raw_data_folder}"/sub-"${subj_id}"/ses-001/func/*_bold.nii.gz)
        echo "${dsets[@]}"

        if [ "$subj_id" == "24" ]; then
            dsets=(
                "$raw_data_folder/sub-24/ses-001/func/sub-24_ses-001_task-backtothefuture_acq-beforepause_run-001_bold.nii.gz"
                "$raw_data_folder/sub-24/ses-001/func/sub-24_ses-001_task-backtothefuture_acq-afterpause_run-001_bold.nii.gz"
                "$raw_data_folder/sub-24/ses-001/func/sub-24_ses-001_task-backtothefuture_run-002_bold.nii.gz"
                "$raw_data_folder/sub-24/ses-001/func/sub-24_ses-001_task-backtothefuture_run-003_bold.nii.gz"
            )
            n_trs_remove="8 16 16 16"
        elif [ "$subj_id" == "36" ]; then
            dsets=(
                "$raw_data_folder/sub-36/ses-001/func/sub-36_ses-001_task-backtothefuture_acq-beforepause_run-001_bold.nii.gz"
                "$raw_data_folder/sub-36/ses-001/func/sub-36_ses-001_task-backtothefuture_acq-afterpause_run-001_bold.nii.gz"
                "$raw_data_folder/sub-36/ses-001/func/sub-36_ses-001_task-backtothefuture_run-002_bold.nii.gz"
                "$raw_data_folder/sub-36/ses-001/func/sub-36_ses-001_task-backtothefuture_run-003_bold.nii.gz"
            )
            n_trs_remove="8 16 16 16"
        fi
      fi

      # Cut dummy TRs and downsample to 3 s
      mkdir "$subject_folder"/epi_3s || exit 1
      read -ra n_trs <<< "$n_trs_remove"
      dsets_3s=()
      for i in "${!dsets[@]}"; do
        epi="$subject_folder"/epi_3s/$(basename "${dsets[$i]}")
        3dTcat -tr 3 -prefix "$epi" "${dsets[$i]}[${n_trs[$i]:-${n_trs[0]}}..\$($step)]" || exit 1
        dsets_3s+=("$epi")
      done

      afni_proc.py \
          -subj_id "$subj_id" \
          -script "$script_path" \
          -out_dir "$results_path" \
          -dsets "${dsets_3s[@]}" \
          -blocks tcat volreg \
          -outlier_polort 2 \
          -find_var_line_blocks NONE \
          -volreg_align_to first \
          -volreg_opts_vr -twopass -twodup -maxdisp1D mm'.r$run' \
          -remove_preproc_files \
          -html_review_style pythonic

      tcsh -xef "$script_path" 2>&1 | tee "$output_path"
      rm -r "$subject_folder"/epi_3s

      # End timing
      end_time=$(date +%s)

      # Calculate elapsed time
      elapsed_time=$((end_time - start_time))
      echo "Processing time for subject ${subj_id}: ${elapsed_time} seconds. Dataset - ${dataset}"
    ) & # Run in the background

    # Limit the number of parallel jobs
    echo "Waiting... $(jobs -p | wc -l) jobs running"
    while [ "$(jobs -p | wc -l)" -ge "$max_jobs" ]; do
      sleep 5
    done

  done
done

wait
echo "All jobs completed."

find ${output_folder}/derivatives_btf_3s -type f \( -name "*.nii" -o -name "*.BRIK" \) -exec sh -c 'echo "Processing: {}"; gzip -f "{}"' \;
find ${output_folder}/derivatives_nndb_3s -type f \( -name "*.nii" -o -name "*.BRIK" \) -exec sh -c 'echo "Processing: {}"; gzip -f "{}"' \;

# Useful links:
# https://github.com/lab-lab/nndb/tree/master/fMRI_preprocessing