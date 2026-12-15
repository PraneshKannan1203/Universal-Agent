# Sentiment and topics

The current analyzer is a transparent baseline implemented in `app/services/intelligence.py`. It does not call an LLM or a trained language model.

## Sentiment classification

The analyzer checks whether content contains terms from fixed positive and negative word sets. If positive and negative counts tie, the label is `neutral`; otherwise the larger count determines the label. A heuristic confidence value is calculated from the count difference.

This approach is sensitive to negation, sarcasm, context, language, and domain-specific meaning. For example, a positive word in a negative sentence can produce a misleading result. The confidence number is not a calibrated probability.

## Topics

Topics are frequent words of four or more characters after a small stop-word filter. The result is a simple keyword list, not semantic topic modeling or named-entity extraction.

## Complaint and praise interpretation

The current report surfaces positive and negative sentiment lists. It does not have a dedicated complaint detector, emotion model, or evidence-backed causal analysis. A negative item is not necessarily a complaint, and a positive item is not necessarily praise.

## Aggregation

The report counts positive, negative, and neutral labels; counts records by platform; and creates a per-platform sentiment breakdown. Trending topics are frequency-ranked within this single search result set. They do not indicate change over time.

## Responsible interpretation

Sentiment is an estimate of language, not an objective property of a person or organization. Include source links, disclose the rule-based method, inspect samples, and avoid using aggregate sentiment as a substitute for direct evidence.
