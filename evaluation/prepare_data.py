"""Extract the evaluation inputs from ChartMate-main/Audio_Recordings into the work folder.

Only the members that the analysis reads are extracted (transcripts, exported tables,
session and time-segment JSON, manifests, audit CSVs). With --audio, the audio files
used by the SNR and playback checks are extracted too. Audio_Recordings is not changed.
Two Word files are converted to plain text with pandoc (-t plain --wrap=none).
"""
import argparse, os, shutil, subprocess, sys, zipfile

TEXT = ('.txt', '.csv', '.json', '.docx', '.pdf')
AUDIO = ('.m4a', '.wav', '.webm')
ARCHIVES = [
    # (archive in Audio_Recordings, what it holds)
    ('combined_set1-3.zip', 'Suite A sources, manifests, version 1 outputs and human field audit'),
    ('combined_set1-3_test_v0.3.1.zip', 'Suite A version 3 re-run on the M2 Mac (transcripts only, not scored)'),
    ('0.3.1_combined_1-3.zip', 'Suite A version 3 outputs (M5 Mac) and human field audit'),
    ('combined_set4-6_ChartMate_Evaluation_v0.3.1/combined_set4-6_ChartMate_Evaluation_v0.3.1.zip', 'Suite B version 3 outputs (Windows 11)'),
    ('combined_set4-6.zip', 'Suite B demo recordings and the earlier Demo 01 exports'),
    ('combined_sets_results.zip', 'Suite C version 3 outputs (M3 Mac)'),
    ('combined_set.zip', 'Suite C source recordings and passage list'),
]
DOCX_TO_TXT = ['ChartMate_240_English_Recording_Scripts.docx', 'ChartMate_Evaluation_Completed.docx']


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--data', required=True, help='path to ChartMate-main/Audio_Recordings')
    ap.add_argument('--work', required=True, help='work folder to create')
    ap.add_argument('--audio', action='store_true', help='also extract audio for the SNR and playback checks')
    a = ap.parse_args()
    aud = os.path.join(a.work, 'aud')
    os.makedirs(aud, exist_ok=True)
    keep = TEXT + (AUDIO if a.audio else ())
    for arc, what in ARCHIVES:
        p = os.path.join(a.data, arc)
        if not os.path.exists(p):
            sys.exit(f'missing input archive: {p}')
        with zipfile.ZipFile(p) as z:
            members = [m for m in z.namelist() if m.lower().endswith(keep) and '__MACOSX' not in m and '/~$' not in m]
            z.extractall(aud, members)
        print(f'{arc}: {len(members)} files ({what})')
    if shutil.which('pandoc') is None:
        sys.exit('pandoc is required to convert the two Word files to text')
    for d in DOCX_TO_TXT:
        out = os.path.join(aud, d[:-5] + '.txt')
        subprocess.run(['pandoc', '-t', 'plain', '--wrap=none', os.path.join(a.data, d), '-o', out], check=True)
        print('converted', d)


if __name__ == '__main__':
    main()
