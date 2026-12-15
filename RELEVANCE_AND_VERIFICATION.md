# Relevance, deduplication, and verification

These operations are implemented in `app/services/intelligence.py` and should be interpreted as heuristic quality checks.

## Relevance score

The current score tokenizes the entity and content into lowercase alphanumeric terms and measures the fraction of entity terms found in the content. The score is in the range 0–1. It is lexical overlap, not semantic similarity.

For multi-word entities, a partial token match can produce a fractional score. Punctuation and word-form differences may reduce a score even when a human considers an item relevant.

## Verification label

Items with a relevance score of at least `0.25` are labeled `verified`; lower-scoring items are labeled `uncertain`. This label means only that the simple overlap threshold was met. It is not independent source authentication, author identity validation, or fact checking.

Two-word names can refer to unrelated people. The current system has no person-resolution data source and must not be presented as having disambiguated identity.

## Deduplication

The deduplicator drops an item when its non-empty URL has appeared before or when its whitespace-normalized, case-insensitive content hash has appeared before. It does not perform fuzzy, semantic, cross-language, or quote-aware duplicate detection.

## Ranking

Report items are sorted by descending relevance score. Ties retain their incoming order. No engagement-based ranking is currently applied.

## Interpreting results safely

- Preserve the source URL for every claim that relies on collected content.
- Treat `verified` as a machine heuristic, not a guarantee of truth.
- Inspect uncertain items before using them in a report.
- Keep evidence distinct from generated summaries and sentiment estimates.
- Do not infer identity or intent solely from name overlap.

## Future evaluation

Use a labeled sample with independent human judgments to evaluate entity match precision, duplicate rate, and identity handling before changing the verification threshold. Keep the labels and scoring procedure versioned so comparisons remain reproducible.
