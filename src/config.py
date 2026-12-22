import os, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = pathlib.Path(os.environ.get('ZIPPTO_RAW', ROOT / 'raw'))   # folder with the 7 raw files from the release zip
DB = ROOT / 'build' / 'zippto.duckdb'
DB.parent.mkdir(exist_ok=True)
os.chdir(ROOT)   # all scripts use repo-relative paths (outputs/, report/, dashboard/)
