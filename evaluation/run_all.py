"""Run the full ChartMate evaluation and write all results.

Example (from ChartMate-main):
  python3 evaluation/run_all.py --data Audio_Recordings --out evaluation/results

Steps, in order:
  1 prepare_data.py           extract inputs from Audio_Recordings
  2 wer_script_reference.py   word error rate against the script text (scr/wer.json)
  3 metrics.py                Suite A metrics, bootstrap CIs, McNemar, LCG alert matrices
  4 review_flag_analysis.py   review-flag confusion matrix and AUROC of the warning count
  5 suites_b_c.py             Suites B and C from the completed evaluation log, timing
 5b wer_recall_correlation.py Spearman correlation of WER and recall (version 3)
 5c paired_cluster_bootstrap.py passage-level V3 vs V1 recall difference (bootstrap CI, sign-flip test)
 5d transcript_and_overall_accuracy.py word accuracy, S/D/I rates, value accuracy, overall accuracy
  6 validate_scorer.py        automated scorer against the human audit
  7 baseline_rule_vs_llm.py   rule-based extractor baseline on the same transcript segments
  8 paired_field_analysis.py  field-level paired comparison of the two human audits
  9 make_figures_3_4.py       Figures 3 and 4 (needs matplotlib)
 10 SNR, playback and speech-to-background checks   only with --audio (needs ffmpeg and numpy)
"""
import argparse, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(script, env, args=(), cwd=None, log=None):
    print(f'\n=== {script}', flush=True)
    r = subprocess.run([sys.executable, os.path.join(HERE, script), *args], env=env, cwd=cwd or HERE,
                       capture_output=True, text=True)
    out = r.stdout + (('\n[stderr]\n' + r.stderr) if r.stderr.strip() else '')
    if log:
        with open(log, 'w') as f:
            f.write(out)
    print(out[-1500:])
    if r.returncode:
        sys.exit(f'{script} failed (exit {r.returncode})')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--data', required=True, help='ChartMate-main/Audio_Recordings')
    ap.add_argument('--backend', default=os.path.join(os.path.dirname(HERE), 'macOS', 'backend'), help='ChartMate backend folder')
    ap.add_argument('--out', default=os.path.join(HERE, 'results'), help='results folder')
    ap.add_argument('--audio', action='store_true', help='also run the SNR and playback checks (needs ffmpeg)')
    ap.add_argument('--skip-figures', action='store_true')
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    work = os.path.join(out, '_work')
    logs = os.path.join(out, 'logs')
    os.makedirs(logs, exist_ok=True)
    env = dict(os.environ, CHARTMATE_EVAL_WORK=work, CHARTMATE_BACKEND=os.path.abspath(a.backend),
               CHARTMATE_FIGDIR=os.path.join(out, 'figures'), PYTHONHASHSEED='0')
    run('prepare_data.py', env, ['--data', os.path.abspath(a.data), '--work', work] + (['--audio'] if a.audio else []), log=f'{logs}/01_prepare.txt')
    run('wer_script_reference.py', env, log=f'{logs}/02_wer.txt')
    run('metrics.py', env, log=f'{logs}/03_metrics.txt')
    run('review_flag_analysis.py', env, log=f'{logs}/04_flags.txt')
    run('suites_b_c.py', env, log=f'{logs}/05_suites_b_c.txt')
    run('wer_recall_correlation.py', env, log=f'{logs}/05b_wer_recall.txt')
    run('paired_cluster_bootstrap.py', env, log=f'{logs}/05c_paired_cluster.txt')
    run('transcript_and_overall_accuracy.py', env, log=f'{logs}/05d_stage_overall.txt')
    run('empty_cell_share.py', env, log=f'{logs}/05e_empty_cells.txt')
    run('validate_scorer.py', env, log=f'{logs}/06_validate_scorer.txt')
    run('baseline_rule_vs_llm.py', env, log=f'{logs}/07_baseline.txt')
    run('paired_field_analysis.py', env, [os.path.abspath(a.data)], log=f'{logs}/08_paired_fields.txt')
    if not a.skip_figures:
        run('make_figures_3_4.py', env, log=f'{logs}/09_figures.txt')
        run('make_figure_stage_accuracy.py', env, log=f'{logs}/09b_stage_figure.txt')
    if a.audio:
        run('snr_demos_clean_vs_noisy.py', env, cwd=os.path.join(work, 'aud', 'ChartMate_Demos'), log=f'{logs}/10_snr.txt')
        run('playback_check_v1_webm.py', env, cwd=os.path.join(work, 'aud', 'combined_set1-3'), log=f'{logs}/11_playback.txt')
        run('speech_background_ratio.py', env, cwd=os.path.join(work, 'aud'), log=f'{logs}/12_speech_background.txt')
        run('check_joined_files.py', env, ['--data', os.path.abspath(a.data)], log=f'{logs}/13_joined_files.txt')
    print(f'\nDone. Main results: {work}/ana/out/metrics.json, {work}/scr/wer.json; logs in {logs}')


if __name__ == '__main__':
    main()
