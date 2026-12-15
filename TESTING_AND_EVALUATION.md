# Testing and evaluation

## Automated tests

Backend tests are in `tests/`.

- `test_core.py` checks query filter parsing, parser defaults, deterministic sentiment/relevance behavior, duplicate removal, and sentiment filtering.
- `test_api.py` exercises health, platform listing, request validation, search/status API behavior, and chat configuration/provider responses through FastAPI's test client.

Run from the root:

```powershell
py -3.13 -m pytest tests -v
```

Frontend TypeScript type-check:

```powershell
Set-Location frontend
npx tsc -b --pretty false
```

A production build additionally requires Vite/Rollup native binaries to be executable in the environment.

## Evaluation dimensions

The current automated tests are functional tests, not a labeled quality benchmark. For search accuracy, collect a representative and permissioned evaluation set with human labels.

### Precision

For a selected query and source, label returned items as relevant or irrelevant. Compute `relevant returned / all returned`. Report per-platform and overall precision.

### Recall

Recall requires a known set of all relevant items in a bounded test corpus. Compute `relevant returned / all relevant in corpus`. Do not claim recall against a platform-wide corpus when the source API does not expose complete coverage.

### Entity matching

Include common names with multiple real-world identities and add contextual reference labels. Measure correct entity matches and uncertain identity rates separately.

### Duplicate rate

Label duplicates in raw connector output before deduplication. Compare duplicate count to total raw items. Include duplicate URLs, normalized text, minor edits, and cross-platform reposts as separate cases.

### Sentiment

Use multiple human annotators or adjudicated labels. Report accuracy and per-class precision/recall/F1. Evaluate sarcasm, negation, mixed sentiment, and domain-specific language. The current lexicon-based labels should be treated as baseline only.

## Reproducibility

Record query, connector, collection time, API access tier, parser/analyzer version, and evaluation-set version. Do not use fabricated results to increase benchmark size.
