import os, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = pathlib.Path(os.environ.get('ZIPPTO_RAW', ROOT / 'raw'))   # folder with the 7 raw files from the release zip
DB = ROOT / 'build' / 'zippto.duckdb'
DB.parent.mkdir(exist_ok=True)
os.chdir(ROOT)   # all scripts use repo-relative paths (outputs/, report/, dashboard/)

# Fail early with an actionable message if the release data is missing.
REQUIRED_RAW = ("orders.csv", "customers.csv", "stores.csv", "riders.csv", "experiment_assignment.csv")
def check_raw_files():
    missing = [name for name in REQUIRED_RAW if not (RAW / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Zippto raw data missing in {RAW}: {', '.join(missing)}. Unzip the dataset release into raw/ or set ZIPPTO_RAW.")

def require_raw(raw=None):
    """Same check as check_raw_files() for an explicit folder; exits with a clear message instead of a traceback."""
    raw = pathlib.Path(raw) if raw else RAW
    missing = [f for f in REQUIRED_RAW if not (raw / f).is_file()]
    if missing:
        raise SystemExit(f"Raw data not found in '{raw}' (missing: {', '.join(missing)}).\n"
                         "Unzip the dataset release into a 'raw' folder next to src/, or set ZIPPTO_RAW to its folder.")
