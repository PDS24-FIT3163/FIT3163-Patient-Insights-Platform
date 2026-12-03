# FIT3163-Patient-Insights-Platform
AI-powered platform analysing diabetes-related online discussions to provide patient insights and support personalised counselling for healthcare professionals.

## Local Reddit CSV preprocessing

Use Python 3.10 or newer with the pandas dependency in `requirements.txt`. Run from the repository root and pass the two original file paths. Keep the input files in their current private storage.

```sh
python -m pip install -r requirements.txt
python "NLP pipeline/stage2/clean_reddit_data.py" \
  "/path/to/Reddit posts_row 8809.csv" \
  "/path/to/Reddit posts_row 9409.csv"
```

The script writes the local, Git-ignored `data/processed/reddit_posts_cleaned.csv` and prints an aggregate JSON audit. Use `--short-words` to change the word count below which posts are flagged for review. See [the data quality summary](reports/data_quality_summary.md) for the findings and filtering rules. Keep the research CSVs local.
