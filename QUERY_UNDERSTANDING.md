# Query understanding

The parser lives in `app/services/query.py`. It converts a free-text query into a structured dictionary used by the search coordinator.

## Current interpretation fields

- `entity`: best-effort entity phrase parsed from the query.
- `entity_type`: a heuristic label (`company`, `person`, `product`, or `topic`).
- `search_intent`: currently `negative_opinion` or `public_opinion`.
- `platforms`: source names inferred from words in the query, or the default platform list.
- `sentiment_filter`: `positive`, `negative`, `neutral`, or `all`.
- `date_range`: a parsed date expression such as `today` or `last_30_days`, or `all`.
- `language`: defaults to `all`.
- `geographic_filters`: currently empty.
- `keywords` and `related_search_terms`: entity text and token-based terms.
- `ambiguous`: a heuristic flag for some two-word person-like names.

## Examples

Input:

```text
Find negative discussions about OpenAI on Reddit during the last 30 days
```

Expected core values:

```json
{
  "entity": "OpenAI",
  "entity_type": "company",
  "platforms": ["reddit"],
  "sentiment_filter": "negative",
  "date_range": "last_30_days",
  "language": "all"
}
```

Input:

```text
What are people saying about Python developers?
```

The parser attempts to treat “Python developers” as the entity phrase and defaults to all configured platform names. It does not resolve a phrase against an entity database.

## Explicit request filters

`SearchRequest` accepts `platforms`, `date_range`, `language`, and `sentiment`. Explicit non-empty request values override parser-inferred values. An empty platform list leaves parser defaults in place.

## Important limitations

Parsing is regex/keyword based; `OPENAI_API_KEY` is not used by this parser. Entity type detection includes heuristic terms, so it may misclassify unfamiliar names or topics. Ambiguity is recorded as a flag but the API does not currently pause to ask the user a disambiguation question. Date, language, and geographic values are parsed/stored but are not consistently enforced by all connectors.
