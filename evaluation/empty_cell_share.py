"""Share of filled LCG cells in the clean Suite A reference tables (Results, Overall accuracy).
Cells = observation columns (distinct passage and observation time) x 32 fields."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import *  # noqa: E402,F401,F403
import csv, collections, json
rows = [r for r in csv.DictReader(open(os.path.join(AUD, '0.3.1_combined_1-3/ChartMate_Draft_Field_Audit_Qwen3-8B.csv')))
        if r['status'] != 'Extra' and r['run'].endswith('clean')]
cols = collections.Counter((r['run'], r['script_id'], r['time']) for r in rows)
cells = len(cols) * 32; per = sorted(cols.values())
out = dict(entries=len(rows), columns=len(cols), cells=cells, filled_pct=100 * len(rows) / cells,
           median_per_column=per[len(per) // 2], min_per_column=per[0], max_per_column=per[-1],
           accuracy_of_empty_table_pct=100 * (cells - len(rows)) / cells)
print(out)
m = json.load(open(os.path.join(ANA, 'out', 'metrics.json'))); m['empty_cells_suiteA_clean'] = out
json.dump(m, open(os.path.join(ANA, 'out', 'metrics.json'), 'w'), indent=1, default=float)
