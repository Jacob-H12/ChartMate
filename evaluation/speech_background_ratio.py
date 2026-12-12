"""Speech-to-background level of the Suite C files and the clean Suite A files (Methods, Suite C).

Level ratio = mean energy of active-speech frames / 10th percentile of frame energy.
Frames: 30 ms at 16 kHz. Active speech: frame energy within 35 dB of the file maximum.
Frames of digital silence (energy below -90 dBFS, the 1-s gaps of the joined Suite A files)
are excluded before the percentile is taken. Run from the extracted audio folder (see run_all.py --audio).
"""
import glob, subprocess, sys
import numpy as np


def load(f):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.float32)


def ratio_db(x, fl=480):
    F = len(x) // fl
    e = (x[:F * fl].reshape(F, fl) ** 2).mean(1)
    e = e[e > 10 ** (-90 / 10)]
    act = e > e.max() * 10 ** (-35 / 10)
    return 10 * np.log10(e[act].mean() / np.percentile(e, 10))


files = sys.argv[1:] or (sorted(glob.glob('combined_set/Set_*.m4a')) +
                         sorted(glob.glob('combined_set1-3/clean/Set_*/*Combined.m4a')))
for f in files:
    print('%-60s %.1f dB' % (f, ratio_db(load(f))))
