# Reddit CSV data quality summary

## Source files and coverage

| Measure | Reddit posts_row 8809.csv | Reddit posts_row 9409.csv |
| --- | ---: | ---: |
| Parsed data rows | 8,860 | 600 |
| Columns | 25 | 25 |
| Rows with a valid Reddit post ID | 8,809 | 600 |
| Verified r/prediabetes posts | 8,807 | 600 |
| Verified r/diabetes posts | 0 | 0 |
| Identifiable posts with missing permalinks | 2 | 0 |
| Created date range | 14 Oct 2022 to 29 Apr 2026 | 26 Mar 2020 to 14 Oct 2022 |
| Exact repeated CSV rows beyond first occurrence | 24 | 0 |
| Repeated valid post IDs | 0 | 0 |

The files have identical headers and represent distinct date batches. On 14 October 2022 the last recorded creation time in the 600-post file precedes the first in the larger file by about 2 hours 35 minutes. There are **zero shared post IDs**. Combining the batches gives 9,409 unique post IDs before quality exclusions. The two posts without permalinks share the same subreddit ID as the verified r/prediabetes posts, but their subreddit cannot be verified from their own permalinks. These exports supply the r/prediabetes portion of the study. Comment counts are present, and individual comments are absent.

Each intact row has a Reddit post ID and subreddit ID, a title, a multiline body when available, engagement values, a relative permalink and export timestamps. CSV fields are read as strings to preserve empty fields and source wording before interpretation. The table lists each field's intended type and blank or whitespace-only cells across **all parsed rows**, including continuation rows. Original timestamps have no timezone suffix. The displayed creation dates are from the export as supplied.

| Column | Intended type | Missing in 8809 file | Missing in 9409 file |
| --- | --- | ---: | ---: |
| id | Post identifier | 21 | 0 |
| subreddit_id | Community identifier | 34 | 0 |
| title | Text | 36 | 0 |
| body | Text | 537 | 55 |
| url | URL | 41 | 0 |
| author_id | Account identifier | 42 | 0 |
| nsfw | Boolean | 44 | 0 |
| score | Integer | 43 | 0 |
| upvote_ratio | Decimal | 46 | 0 |
| distinguished | Category | 8,845 | 585 |
| self | Boolean | 48 | 0 |
| video | Boolean | 48 | 0 |
| locked | Boolean | 52 | 0 |
| spoiler | Boolean | 50 | 0 |
| sticky | Boolean | 50 | 0 |
| flair_text | Text/category | 8,851 | 596 |
| language_code | Language code | 52 | 0 |
| gildings | Integer | 50 | 0 |
| thumbnail | URL or status | 7,696 | 570 |
| crosspost_parent_id | Post identifier | 8,735 | 595 |
| permalink | Relative Reddit path | 51 | 0 |
| num_comments | Integer | 51 | 0 |
| created_at | ISO timestamp | 53 | 0 |
| updated_at | ISO timestamp | 339 | 48 |
| post_date | Day/month/year | 53 | 0 |

Among intact posts, engagement values parse as numbers, comment counts are nonnegative and upvote ratios are within 0–1. The day-first post date matches the date portion of the creation timestamp on all intact rows. Use the creation field for time trends. The update field extends into October 2026 and describes updates recorded by the export.

## Raw content checks

These counts use identifiable posts, including the two truncated posts. A post can appear in several rows of this table.

| Measure | 8809 file | 9409 file |
| --- | ---: | ---: |
| Blank title | 0 | 0 |
| Blank body | 499 | 55 |
| Both text fields blank | 0 | 0 |
| Deleted marker in title or body | 0 | 0 |
| Removed marker in title or body | 0 | 0 |
| URL in title or body | 249 | 22 |
| Recognised HTML tag in title or body | 0 | 0 |
| Recognised Markdown in title or body | 464 | 33 |
| Multiline title or body | 5,212 | 339 |
| Non-ASCII bytes in title or body after fallback decoding | 4,034 | 219 |
| Recognised legacy encoding damage in title or body | 3,973 | 216 |
| One to four words after text cleaning | 78 | 5 |

Two angle-bracket expressions in the larger batch resemble custom tags but contain prose. The cleaner preserves those expressions and comparisons such as < 100. The source exports fail strict UTF-8 decoding and contain recurring control bytes and literal question marks within words. The original text fields in the output use reversible Latin-1 decoding. The combined field replaces recognisable corrupt sequences with the Unicode replacement character and leaves other ambiguous printable characters as supplied. Lost punctuation or emoji cannot be reconstructed reliably from these exports.

## Cleaning and row audit

| Stage | Rows excluded | Rows left |
| --- | ---: | ---: |
| Both files read using CSV quoting rules | — | 9,460 |
| Remove rows without a valid Reddit post ID | 51 | 9,409 |
| Remove distinct posts with truncated bodies and missing trailing fields | 2 | 9,407 |
| Remove unverified or out-of-scope posts | 0 | 9,407 |
| Remove blank, deleted, removed or otherwise unusable text | 0 | 9,407 |
| Remove repeated post IDs | 0 | 9,407 |

The 51 continuation rows in the larger export cluster immediately after two posts whose bodies stop at the same length, 32,759 characters, and have empty trailing metadata. The 24 exact repeated CSV rows are all within these continuation rows, which include 21 fully empty rows. Their exclusion is counted once under rows without a valid post ID. The two partial posts are separate from those 51 rows. The pipeline validates each usable post's subreddit and Reddit ID against its permalink. For a repeated valid ID, it keeps the first eligible row in the supplied file order. Posts with distinct IDs can have similar or identical text. Twenty retained rows repeat an earlier cleaned string and are flagged in the aggregate audit for review before a data split.

The analytical CSV retains post ID, verified subreddit name, creation and update timestamps, original title and body, score, upvote ratio and comment count. The combined cleaned text keeps title and body wording, including case, negation, numbers, spelling and readable emoji. It drops URLs, retains Markdown link labels, flattens spacing, strips recognised formatting and masks structured emails, handles and explicitly labelled phone numbers. URLs, permalinks, account identifiers and thumbnails are omitted as columns. The original text fields can still contain identifying details, and a Reddit post ID can link back to a public post. Treat the entire CSV as restricted research data.

One to four words is a review band for unusually short text. Questions and clinical phrases can be meaningful at this length. The cutoff is configurable and has no effect on inclusion. A usable title is sufficient when the body is blank.

## Basic EDA

**9,407 posts** from r/prediabetes. Creation timestamps span **26 March 2020 to 29 April 2026**. There are 8,853 posts with a title and body and 554 title-only posts. The only missing output fields are body (554) and update timestamp (334).

| Creation year | Posts |
| --- | ---: |
| 2020 | 56 |
| 2021 | 188 |
| 2022 | 655 |
| 2023 | 1,410 |
| 2024 | 2,975 |
| 2025 | 3,347 |
| 2026 | 776 |

The first and last years provide partial coverage. Collection completeness and selection rules are unknown, so annual volume describes the exports.

| Words in cleaned text | Posts |
| --- | ---: |
| 1–4 | 83 |
| 5–19 | 568 |
| 20–49 | 1,495 |
| 50–99 | 2,493 |
| 100–249 | 3,603 |
| 250+ | 1,165 |

Median length is 101 whitespace-delimited words. The command also prints month-level counts and per-file profiles as JSON.

## Before the next analysis stage

Request a UTF-8 re-export from the data provider to recover corrupted punctuation, emoji and the two truncated posts if possible. Verify source coverage and obtain the approved r/diabetes export if the study requires both communities. Review a small stratified sample for residual identifiers, meaningful short posts and repeated text before freezing a corpus and planning annotation or evaluation splits.
