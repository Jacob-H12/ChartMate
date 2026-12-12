"""Path settings for the ChartMate evaluation scripts.

Set by run_all.py through environment variables; defaults suit a run from this folder.
  CHARTMATE_EVAL_WORK  work folder (extracted inputs in aud/, results in ana/ and scr/)
  CHARTMATE_BACKEND    ChartMate backend folder (rule-based extractor and time rules)
  CHARTMATE_FIGDIR     folder for Figure 3 and Figure 4 PDFs
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.abspath(os.environ.get('CHARTMATE_EVAL_WORK', os.path.join(HERE, 'results', '_work')))
AUD = os.path.join(WORK, 'aud')
ANA = os.path.join(WORK, 'ana')
SCR = os.path.join(WORK, 'scr')
BACKEND = os.path.abspath(os.environ.get('CHARTMATE_BACKEND', os.path.join(os.path.dirname(HERE), 'macOS', 'backend')))
FIGDIR = os.path.abspath(os.environ.get('CHARTMATE_FIGDIR', os.path.join(HERE, 'results', 'figures')))
for _d in (ANA, SCR, FIGDIR, os.path.join(ANA, 'out')):
    os.makedirs(_d, exist_ok=True)
