# Relevance, deduplication, and verification

These operations are implemented in `app/services/intelligence.py` and are heuristic quality checks, not independent verification.

## Relevance score

The current score tokenizes the entity and content into lowercase alphanumeric terms and measures the fraction of entity terms found in the content. The score is in the range 0–1. It is lexical overlap, not semantic similarity.

For multi-word entities, a partial token match can produce a fractional score. Punctuation and word-form differences may reduce a score even when a human considers an item relevant. Results are not discarded solely because of a low overlap score; inspect them before relying on them.

## Verification status

Collected records are labeled `unverified`. The application preserves connector-provided source URLs and calculates a relevance score, but it does not independently authenticate sources, validate author identity, fact-check claims, or disambiguate people with common names. A source URL is evidence provenance, not proof that its content is true.

The dashboard identifies collected items as not independently verified. Do not interpret that label as a low relevance score or identity classification.

## Deduplication

The deduplicator drops an item when its non-empty URL has appeared before or when its whitespace-normalized, case-insensitive content hash has appeared before. It does not perform fuzzy, semantic, cross-language, or quote-aware duplicate detection.

## Ranking

Report items are sorted by descending lexical relevance score. Ties retain their incoming order. No engagement-based ranking is applied.

## Interpreting results safely

- Preserve the source URL for every claim that relies on collected content.
- Treat collected content as unverified, and inspect sources before quoting or making decisions.
- Keep evidence distinct from generated summaries and sentiment estimates.
- Do not infer identity or intent solely from name overlap.

## Future evaluation

Use a labeled sample with independent human judgments to evaluate entity match precision, duplicate rate, and identity handling before changing relevance thresholds. Keep the labels and scoring procedure versioned so comparisons remain reproducible.
