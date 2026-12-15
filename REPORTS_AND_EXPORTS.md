# Reports and exports

Reports are aggregated by `aggregate()` in `app/services/intelligence.py`, persisted in the `reports` table, and exposed through the report API routes.

## Report fields

- `total_mentions`: number of retained, deduplicated records.
- `sentiment_breakdown`: counts for positive, negative, and neutral.
- `platform_distribution`: item count by platform.
- `platform_comparison`: sentiment counts grouped by platform.
- `trending_topics`: most frequent extracted words in this search.
- `positive_feedback` and `negative_feedback`: up to 10 classified records per group.
- `most_relevant`: up to 20 records sorted by lexical relevance.
- `summary`: a generated string describing counts and frequent topics.

The summary is template-based and derived from records. It is not a free-form LLM analysis. It should not be cited as independent evidence.

## JSON

`GET /api/reports/{search_id}/json` returns `search_id` plus the aggregate report. The regular results endpoint additionally returns normalized item records and platform statuses.

## CSV

`GET /api/reports/{search_id}/csv` returns row-oriented evidence. It includes the source URL, timestamps, optional engagement values, derived sentiment, relevance score, and verification label. Null engagement values mean unknown/not supplied; they do not mean zero.

## PDF

`GET /api/reports/{search_id}/pdf` creates a compact summary PDF containing total mentions, a short summary line, and up to 12 relevant item excerpts. It is not a full archival export of all collected data.

## Traceability

Use each item's original `url` to inspect evidence. Keep exported report metadata with any downstream analysis. Report aggregate counts can change if connector access, parser behavior, or source availability changes.
