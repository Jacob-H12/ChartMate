# ChartMate

ChartMate converts English obstetric dictation into transcripts
and structured documentation for manual review and export.

## Source code

- macOS/: macOS desktop application source code.
- Windows/: Windows desktop application source code.

Each folder contains the application code, build scripts,
dependency configuration, tests, and documentation.

## Setup and build

See README_CN.md inside each platform folder for setup
and build instructions.

Model weights, installed dependencies, bundled runtimes,
and compiled applications are not included in this repository.
Follow the platform-specific instructions to prepare them.

## Workflow

1. Record audio.
2. Transcribe speech into text.
3. Review and edit the transcript.
4. Extract structured information by observation time.
5. Review and export the resulting tables.

## Third-party components

See THIRD_PARTY.md inside each platform folder.

# ChartMate Evaluation

Scripts that produce every evaluation number, table and figure in the ChartMate report (BMC Medical Informatics and Decision Making format, Additional file 7). One command runs all of them from the raw files in `../Audio_Recordings`. The scripts do not change any input.

## Run

From `ChartMate-main`:

```bash
python3 evaluation/run_all.py --data Audio_Recordings --out evaluation/results
python3 evaluation/run_all.py --data Audio_Recordings --out evaluation/results --audio   # adds SNR and playback checks
```

Needs Python 3.10 or later, `pandoc` and the packages in `requirements.txt`. `--audio` also needs `ffmpeg`. A full run takes about 3 minutes on a laptop (most of it is the 4,000-resample bootstrap).

## What each step does

| Step | Script | Output | Report item |
| --- | --- | --- | --- |
| 1 | `prepare_data.py` | `results/_work/aud/` (extracted inputs) | Data provenance (Fig. 2) |
| 2 | `wer_script_reference.py` | `_work/scr/wer.json`, `logs/02_wer.txt` | WER table, Additional file 3 |
| 3 | `metrics.py` | `_work/ana/out/metrics.json` | Table 2, Fig. 3, alert matrices |
| 4 | `review_flag_analysis.py` | adds `review_flags` to `metrics.json` | Review-flag matrix, AUROC |
| 5 | `suites_b_c.py` | adds `suiteB`, `suiteC`, `timing` | Suites B and C, timing |
| 5b | `wer_recall_correlation.py` | adds `wer_recall_spearman` | Spearman rho of WER and recall |
| 5c | `paired_cluster_bootstrap.py` | adds `paired_cluster_v1_v3` | Passage-level V3 vs V1 comparison |
| 5d | `transcript_and_overall_accuracy.py` | adds `stage_and_overall_accuracy` | Overall accuracy, transcript accuracy table, stage figure data |
| 5e | `empty_cell_share.py` | adds `empty_cells_suiteA_clean` | Overall accuracy: share of filled cells, accuracy of an empty table |
| 6 | `validate_scorer.py` | `logs/06_validate_scorer.txt` | Scorer validation |
| 7 | `baseline_rule_vs_llm.py` | `_work/ana/baseline_rows.json` | Rule-based baseline |
| 8 | `paired_field_analysis.py` | `logs/08_paired_fields.txt` | Paired V1 vs V3, scenarios |
| 9b | `make_figure_stage_accuracy.py` | `figures/fig_stage_accuracy.pdf` | Stage-accuracy figure |
| 9 | `make_figures_3_4.py` | `figures/fig3_performance.pdf`, `fig4_errors_confusion.pdf` | Figs. 3 and 4 |
| 10 | `snr_demos_clean_vs_noisy.py`, `playback_check_v1_webm.py`, `speech_background_ratio.py`, `check_joined_files.py` | `logs/10_snr.txt` to `logs/13_joined_files.txt` | Suite B SNR, replay check (all six V1 recordings), Suite C speech-to-background ratio, joined-file check |

Shared code: `scorer.py` (automated Correct / Incorrect / Missing / Spurious scorer), `paths.py` (folder settings). `metrics.py` imports the rule-based extractor from `../macOS/backend/extraction.py` for the baseline.

## Inputs

All inputs are in `Audio_Recordings`.

| Archive or file | Used for |
| --- | --- |
| `combined_set1-3.zip` | Suite A manifest, version 1 outputs, version 1 human field audit, source audio |
| `0.3.1_combined_1-3.zip` | Suite A version 3 outputs, time segments, version 3 human field audit |
| `combined_set1-3_test_v0.3.1.zip` | Version 3 transcripts from a second Mac (WER only, not scored) |
| `combined_set4-6_ChartMate_Evaluation_v0.3.1/…zip` | Suite B version 3 outputs |
| `combined_set4-6.zip` | Suite B demo audio and the earlier Demo 01 exports |
| `combined_sets_results.zip` | Suite C version 3 outputs |
| `ChartMate_240_English_Recording_Scripts.docx` | Reference text for all passages |
| `ChartMate_Evaluation_Completed.docx` | Suite B and C per-passage counts and timing log |

## Metric definitions

Entry-level scoring follows the MUC-5 categories: **Correct** (field, value and time match), **Incorrect** (matched but wrong value, field or time), **Missing**, **Spurious**. Recall = C/(C+I+M); precision = C/(C+I+X); F1 is their harmonic mean. 95% CIs: passage-level cluster bootstrap (4,000 resamples, seed 20261209). Paired version comparison: exact McNemar on entries present in both audits. LCG alert status: thresholds of the WHO Labour Care Guide applied to reference and output values.

## Reproduction check

On 2026-12-09 a clean run of `run_all.py` gave the same values as the analysis used for the report: `metrics.json` 390 of 390 values equal (3 are undefined precision values, NaN, for the version 1 +3 dB condition), `wer.json` 234 of 234, `baseline_rows.json` 165 of 165, and identical scorer-validation and paired-analysis logs. The audio checks gave the values in the report: active-speech SNR of the Suite B noisy demos 19.4, 20.9 and 19.9 dB, waveform correlation of the six version 1 in-app recordings with their source files 0.29-0.38, speech-to-background ratio 27.7-28.7 dB (Suite C) and 23.0-24.1 dB (clean Suite A), and first/last-clip correlation of the joined Suite A and B files 0.95-1.00.

## Limits to know

- The WER reference is the written script, not a verbatim transcript of the audio. WER is an upper bound.
- `suites_b_c.py` holds the Suite A processing times as constants. They were copied from the app logs and the evaluation documents.
- The baseline log has one extra row, "Script text (no ASR)". The report does not use it, because the rule-based extractor does not normalise spoken numbers in the script text, which makes the comparison unfair.
- Version 1 and version 3 were run on different Macs and replay sessions, and the Set 1 version 1 transcript was used in version 3 unit tests. Read the McNemar results as a development comparison.
