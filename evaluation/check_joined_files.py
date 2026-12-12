"""Check that the Suite A and Suite B evaluation files are the library clips joined in the listed order
(Additional file 1, section 1.3). For each file, the first and last listed passage clip is located in the
joined audio by normalised cross-correlation (8 kHz mono). Run with --data pointing to Audio_Recordings."""
import argparse, io, os, re, subprocess, tempfile, zipfile
import numpy as np

ARCH = ['S01-S03_Recordings_m4a.zip', 'S04-S05_Recordings.zip', 'S06-S08_Recordings.zip', 'S09-S10_Recordings.zip', 'S11-12.zip']
FILES = {  # file inside archive -> (archive, first passage, last passage)
    'combined_set1-3/clean/Set_1_Clean/ChartMate_Set_1_Clean_Combined.m4a': ('combined_set1-3.zip', 'S01_03', 'S12_13'),
    'combined_set1-3/clean/Set_2_Clean/ChartMate_Set_2_Clean_Combined.m4a': ('combined_set1-3.zip', 'S01_10', 'S12_04'),
    'combined_set1-3/clean/Set_3_Clean/ChartMate_Set_3_Clean_Combined.m4a': ('combined_set1-3.zip', 'S01_20', 'S12_11'),
    'ChartMate_Demos/Demo_01_clean/ChartMate_Demo_01_clean.wav': ('combined_set4-6.zip', 'S09_01', 'S12_06'),
    'ChartMate_Demos/ChartMate_Demo_02_clean.wav': ('combined_set4-6.zip', 'S04_01', 'S12_09'),
    'ChartMate_Demos/ChartMate_Demo_03_clean.wav': ('combined_set4-6.zip', 'S09_03', 'S12_17'),
}


def decode(data, sr=8000):
    with tempfile.NamedTemporaryFile(suffix='.bin', delete=False) as t:
        t.write(data)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', t.name, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True)
    os.unlink(t.name)
    return np.frombuffer(r.stdout, dtype=np.float32).astype(np.float64)


def best_corr(clip, full):
    n = len(clip); L = len(full) + n
    N = 1 << int(np.ceil(np.log2(L)))
    c = clip - clip.mean()
    num = np.fft.irfft(np.fft.rfft(full, N) * np.conj(np.fft.rfft(c, N)), N)[:len(full) - n + 1]
    cs = np.concatenate([[0], np.cumsum(full)]); cs2 = np.concatenate([[0], np.cumsum(full ** 2)])
    s = cs[n:] - cs[:-n]; s2 = cs2[n:] - cs2[:-n]
    den = np.sqrt(np.maximum(s2 - s * s / n, 1e-12)) * np.linalg.norm(c)
    r = num / den
    k = int(np.argmax(r)); return r[k], k / 8000


ap = argparse.ArgumentParser(); ap.add_argument('--data', required=True); a = ap.parse_args()
index = {}
for z in ARCH:
    for m in zipfile.ZipFile(os.path.join(a.data, z)).namelist():
        mm = re.search(r'S(\d{2})\D+(\d{1,2})\.m4a$', m.split('/')[-1])
        if mm and '__MACOSX' not in m:
            index['S%s_%02d' % (mm[1], int(mm[2]))] = (z, m)
print('library clips indexed:', len(index))
for f, (arc, first, last) in FILES.items():
    full = decode(zipfile.ZipFile(os.path.join(a.data, arc)).read(f))
    out = []
    for pid in (first, last):
        z, m = index[pid]
        r, t = best_corr(decode(zipfile.ZipFile(os.path.join(a.data, z)).read(m)), full)
        out.append('%s r=%.3f at %.1f s' % (pid, r, t))
    print(f.split('/')[-1], '|', '; '.join(out), '| file %.1f s' % (len(full) / 8000))
