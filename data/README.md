# Local research data

Keep the original Reddit CSV exports in private storage. The cleaners accept their existing file paths. If you need a local location inside this checkout, use the Git-ignored `data/raw/` directory.

The Reddit cleaner writes `data/processed/reddit_posts_cleaned.csv`. The Stage 2 synthetic sample also writes its CSV and JSON report under `data/processed/`. This directory is Git-ignored.

See the [root README](../README.md) for the Reddit cleaner command and the [Stage 2 README](../src/preprocessing/stage2/README) for the synthetic sample command.
