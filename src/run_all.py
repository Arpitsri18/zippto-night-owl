"""Rebuild everything: python src/run_all.py [raw_dir]   (or set ZIPPTO_RAW). Raw dir = folder with the unzipped release files."""
import subprocess, sys, os, pathlib
here=pathlib.Path(__file__).resolve().parent
if len(sys.argv)>1: os.environ['ZIPPTO_RAW']=sys.argv[1]
sys.path.insert(0,str(here)); from config import require_raw; require_raw()
for s in ['run_clean.py','run_econ.py','run_questions.py','experiment.py','bonus_charts.py','scenarios.py','build_dashboard.py']:
    print('>>',s); subprocess.check_call([sys.executable,str(here/s)])
