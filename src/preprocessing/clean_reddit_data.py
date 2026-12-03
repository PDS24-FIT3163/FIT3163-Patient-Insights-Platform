"""Prepare the local Reddit post CSV exports and print an aggregate audit as JSON."""

import argparse
import csv
import html
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

if __package__:
    from .stage2.stage2_preprocessing import AT_MENTION, EMAIL, MARKDOWN_LINK, REDDIT_USER, URL
else:
    from stage2.stage2_preprocessing import AT_MENTION, EMAIL, MARKDOWN_LINK, REDDIT_USER, URL


COLUMNS = (
    "id subreddit_id title body url author_id nsfw score upvote_ratio distinguished "
    "self video locked spoiler sticky flair_text language_code gildings thumbnail "
    "crosspost_parent_id permalink num_comments created_at updated_at post_date"
).split()
OUTPUT_COLUMNS = (
    "post_id subreddit created_at updated_at title body score upvote_ratio num_comments cleaned_text"
).split()
SCOPE = {"diabetes", "prediabetes"}
POST_ID = r"t3_[a-z0-9]+"
PERMALINK = (
    r"^(?:(?:https?://)?(?:[a-z]+\.)?reddit\.com/)?/?r/"
    r"(?P<subreddit>[a-z0-9_]+)/comments/(?P<link_id>[a-z0-9]+)(?:/[^?#]*)?(?:[?#].*)?$"
)
MARKERS = {
    "deleted": {"[deleted]", "[deleted by user]"},
    "removed": {"[removed]", "[removed by reddit]"},
}
HTML_TAG = re.compile(
    r"</?(?:a|b|blockquote|br|code|del|div|em|h[1-6]|hr|i|img|li|ol|p|pre|"
    r"s|span|strong|table|tbody|td|th|thead|tr|ul)(?:\s[^<>]*?)?\s*/?>",
    re.IGNORECASE,
)
MARKDOWN_LINE = re.compile(r"(?m)^[ \t]*(?:>[ \t]*|#{1,6}[ \t]+)")
MARKDOWN_SPAN = re.compile(r"(\*\*|__|~~|\x60)(?=\S)([^\n]+?)(?<=\S)\1")
MARKDOWN_ESCAPE = re.compile(r"\\([\\[\]()#*_|>\-])")
LEGACY_DAMAGE = re.compile(r"\x83\?[\?\x9b\x9d]|[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
CONTACT_PHONE = re.compile(r"(?i)(\b(?:phone|tel|mobile)\s*[:=]\s*)\+?\d[\d ().-]{6,}\d")
OUTPUT = Path(__file__).resolve().parents[2] / "data" / "processed" / "reddit_posts_cleaned.csv"


def read_export(path, encoding):
    # Latin-1 maps each byte one to one when UTF-8 fails. It is a reversible
    # fallback for the original fields, not a claim about the export's charset.
    if encoding == "auto":
        try:
            path.read_bytes().decode("utf-8-sig")
        except UnicodeDecodeError:
            encoding = "latin-1"
        else:
            encoding = "utf-8-sig"
    with path.open(encoding=encoding, newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        if header != COLUMNS:
            raise ValueError(f"{path.name} has an unexpected header.")
        rows = []
        for row in reader:
            if len(row) != len(header):
                raise ValueError(f"{path.name} has an unexpected field count near line {reader.line_num}.")
            rows.append(row)
    return pd.DataFrame(rows, columns=header, dtype="string"), encoding


def clean_text(text, legacy):
    if legacy:
        text = LEGACY_DAMAGE.sub("\ufffd", text)
    text = HTML_TAG.sub(" ", html.unescape(text))
    text = MARKDOWN_LINK.sub(r"\1", text)
    text = URL.sub("", text)
    text = EMAIL.sub("[EMAIL]", text)
    text = REDDIT_USER.sub("[USER]", text)
    text = AT_MENTION.sub("[USER]", text)
    text = CONTACT_PHONE.sub(r"\1[PHONE]", text)
    text = MARKDOWN_LINE.sub("", text)
    text = MARKDOWN_SPAN.sub(r"\2", text)
    text = MARKDOWN_ESCAPE.sub(r"\1", text)
    return " ".join(text.split())


def content_flags(frame):
    title = frame["title"].str.strip().str.casefold()
    body = frame["body"].str.strip().str.casefold()
    return {
        "blank_title": title.eq(""),
        "blank_body": body.eq(""),
        "both_blank": title.eq("") & body.eq(""),
        **{name: title.isin(markers) | body.isin(markers) for name, markers in MARKERS.items()},
    }


def date_stats(frame):
    dates = {}
    for column, date_format in (
        ("created_at", "ISO8601"), ("updated_at", "ISO8601"), ("post_date", "%d/%m/%Y")
    ):
        values = frame[column].str.strip()
        parsed = pd.to_datetime(values.where(values.ne("")), format=date_format, errors="coerce")
        dates[column] = {
            "earliest": parsed.min().isoformat() if parsed.notna().any() else None,
            "latest": parsed.max().isoformat() if parsed.notna().any() else None,
            "missing": int(values.eq("").sum()),
            "invalid": int((values.ne("") & parsed.isna()).sum()),
        }
    return dates


def profile_file(path, encoding, short_words):
    raw, encoding = read_export(path, encoding)
    has_id = raw["id"].str.fullmatch(POST_ID)
    posts = raw.loc[has_id].copy()
    link = posts["permalink"].str.extract(PERMALINK, flags=re.IGNORECASE)
    verified = link["link_id"].str.lower().eq(posts["id"].str[3:]).fillna(False)
    posts["subreddit"] = link["subreddit"].str.lower().where(verified)
    text = posts["title"] + "\n" + posts["body"]
    flags = content_flags(posts)
    # Clean fields independently so line-level markup cannot alter the title/body boundary.
    legacy = encoding in {"latin-1", "iso8859-1"}
    for column in ("title", "body"):
        values = posts[column].where(~posts[column].str.strip().str.casefold().isin(
            MARKERS["deleted"] | MARKERS["removed"]
        ), "")
        posts[f"_{column}"] = values.map(lambda value: clean_text(value, legacy))
    posts["cleaned_text"] = (posts.pop("_title") + " " + posts.pop("_body")).str.strip()
    words = posts["cleaned_text"].str.split().str.len()

    report = {
        "file": path.name,
        "encoding": encoding,
        "raw_rows": len(raw),
        "raw_columns": len(raw.columns),
        "raw_missing_by_column": {c: int(raw[c].str.strip().eq("").sum()) for c in raw},
        "exact_duplicate_raw_rows": int(raw.duplicated().sum()),
        "unidentified_rows": int((~has_id).sum()),
        "fully_empty_unidentified_rows": int(raw.loc[~has_id].eq("").all(axis=1).sum()),
        "identifiable_posts": len(posts),
        "duplicate_id_rows": int(posts["id"].duplicated().sum()),
        "subreddit_post_counts": posts["subreddit"].fillna("unverified").value_counts().to_dict(),
        "subreddit_id_counts": posts["subreddit_id"].value_counts().to_dict(),
        "timestamps": date_stats(posts),
        "post_content": {name: int(mask.sum()) for name, mask in flags.items()},
        "formatting_and_quality": {
            "url": int(text.str.contains(URL).sum()),
            "html_tag": int(text.str.contains(HTML_TAG).sum()),
            "reddit_markdown": int(text.map(lambda value: any(pattern.search(value) for pattern in (
                MARKDOWN_LINE, MARKDOWN_SPAN, MARKDOWN_LINK, MARKDOWN_ESCAPE
            ))).sum()),
            "multiline_field": int((posts["title"].str.contains(r"[\r\n]") |
                                    posts["body"].str.contains(r"[\r\n]")).sum()),
            "non_ascii": int(text.str.contains(r"[^\x00-\x7f]").sum()),
            "legacy_damage_pattern": int(text.str.contains(LEGACY_DAMAGE).sum()) if legacy else 0,
            "very_short": int(words.between(1, short_words - 1).sum()),
        },
    }
    return raw, posts, report


def filter_posts(posts):
    flags = content_flags(posts)
    exclusions = {}
    # Assign one reason per row in this order. In particular, repeated fragments
    # never count as duplicate posts.
    truncated = posts["body"].str.len().eq(32759) & posts.loc[:, "url":"post_date"].eq("").all(axis=1)
    reasons = {
        "truncated_export_post": truncated,
        "unverified_subreddit_or_permalink": posts["subreddit"].isna(),
        "out_of_scope_subreddit": ~posts["subreddit"].isin(SCOPE),
        "deleted": flags["deleted"],
        "removed": flags["removed"],
        "both_text_fields_blank": flags["both_blank"],
        "no_usable_text_after_cleaning": posts["cleaned_text"].str.replace(
            r"\[(?:EMAIL|USER|PHONE)\]|[\s\ufffd]+", "", regex=True
        ).eq(""),
    }
    keep = pd.Series(True, index=posts.index)
    for name, mask in reasons.items():
        exclusions[name] = int((keep & mask).sum())
        keep &= ~mask
    eligible = posts.loc[keep]
    unique = eligible.drop_duplicates(subset="id", keep="first").copy()
    exclusions["duplicate_post_id"] = len(eligible) - len(unique)
    return unique, exclusions


def basic_eda(frame, short_words):
    stamps = pd.to_datetime(frame["created_at"], format="ISO8601", errors="coerce")
    months = stamps.dt.strftime("%Y-%m").value_counts().sort_index()
    words = frame["cleaned_text"].str.split().str.len()
    lengths = pd.cut(words, [0, 4, 19, 49, 99, 249, float("inf")],
                     labels=["1–4", "5–19", "20–49", "50–99", "100–249", "250+"])
    flags = content_flags(frame)
    return {
        "rows": len(frame),
        "subreddit_counts": {name: int(frame["subreddit"].eq(name).sum()) for name in sorted(SCOPE)},
        "created_at_range": date_stats(frame.assign(post_date=""))["created_at"],
        "posts_by_month": {month: int(count) for month, count in months.items()},
        "posts_by_year": stamps.dt.year.dropna().astype(int).value_counts().sort_index().to_dict(),
        "missing_by_output_column": {
            c: int(frame[c].fillna("").astype("string").str.strip().eq("").sum()) for c in frame
        },
        "both_title_and_body": int((~flags["blank_title"] & ~flags["blank_body"]).sum()),
        "title_only": int((~flags["blank_title"] & flags["blank_body"]).sum()),
        "body_only": int((flags["blank_title"] & ~flags["blank_body"]).sum()),
        "words_per_post": lengths.value_counts(sort=False).to_dict(),
        "median_words": float(words.median()) if len(words) else None,
        "very_short_word_cutoff_exclusive": short_words,
        "very_short_posts_retained": int(words.between(1, short_words - 1).sum()),
        "repeated_cleaned_text_rows_retained": int(frame["cleaned_text"].duplicated().sum()),
    }


def write_output(frame, inputs):
    if OUTPUT.resolve() in {path.resolve() for path in inputs}:
        raise ValueError("Output would overwrite an input file.")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=OUTPUT.parent, delete=False) as temp:
        pending = Path(temp.name)
    try:
        frame.to_csv(pending, index=False, encoding="utf-8")
        pending.replace(OUTPUT)
    finally:
        pending.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs=2, type=Path, help="The two original exports in tie-break order.")
    parser.add_argument("--encoding", default="auto", help="Input codec, or auto (UTF-8, then Latin-1).")
    parser.add_argument("--short-words", type=int, default=5, help="Flag fewer words for EDA only.")
    args = parser.parse_args()
    if args.short_words < 1:
        parser.error("--short-words must be at least 1.")
    if args.inputs[0].resolve() == args.inputs[1].resolve():
        parser.error("Supply two distinct input files.")

    try:
        results = [profile_file(path, args.encoding, args.short_words) for path in args.inputs]
        left, right = results
        posts = pd.concat([left[1], right[1]], ignore_index=True)
        shared_ids = set(left[1]["id"]) & set(right[1]["id"])
        retained, exclusions = filter_posts(posts)
        retained = retained.rename(columns={"id": "post_id"})[OUTPUT_COLUMNS]
        for column in ("score", "num_comments", "upvote_ratio"):
            retained[column] = pd.to_numeric(retained[column], errors="coerce")
        report = {
            "input_files": [result[2] for result in results],
            "comparison": {
                "same_schema": True,
                "raw_rows_before_filtering": len(left[0]) + len(right[0]),
                "exact_duplicate_raw_rows": int(pd.concat([left[0], right[0]]).duplicated().sum()),
                "post_rows_before_deduplication": len(posts),
                "shared_unique_post_ids": len(shared_ids),
                "duplicate_post_id_rows_detected": int(posts["id"].duplicated().sum()),
                "unique_post_ids_before_content_and_scope_exclusions": posts["id"].nunique(),
            },
            "excluded": {
                "unidentified_rows": left[2]["unidentified_rows"] + right[2]["unidentified_rows"],
                **exclusions,
            },
            "final": basic_eda(retained, args.short_words),
        }
        write_output(retained, args.inputs)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(1, f"Preprocessing failed: {exc}\n")
    print(json.dumps(report, indent=2, default=int, ensure_ascii=False))


if __name__ == "__main__":
    main()
