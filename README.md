# Zippto Night Owl: are late-night orders making or losing money?

Work in progress: data cleaning pipeline (M1) is in `sql/01_clean.sql` and `src/run_clean.py`.
Raw data is not committed. Download the release zip, unzip it into `raw/`, then run:

    pip install -r requirements-pipeline.txt
    python src/run_clean.py raw
