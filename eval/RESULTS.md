# Offline Retrieval Evaluation

Generated from `eval/results/*.json`. Rows with an empty query are excluded.

| Result | Retriever | Split | Queries | Top-1 | Top-3 | Recall@5 | MRR | OOS abstain | False escalation | Ambiguity | p50 ms | p95 ms |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| tfidf-dev.json | tfidf | dev | 142 | 76.92% | 91.35% | 93.27% | 0.839 | 68.42% | 14.42% | 38.03% | 0.58 | 0.85 |
| tfidf-test.json | tfidf | test | 63 | 84.78% | 95.65% | 95.65% | 0.899 | 70.59% | 17.39% | 36.51% | 0.58 | 0.97 |

## Per-Type Breakdown

### tfidf-dev.json

| Type | Count | Top-1 | Top-3 | Recall@5 | MRR | False escalation | Abstain rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| clean | 35 | 94.29% | 97.14% | 97.14% | 0.957 | 2.86% | 0.00% |
| multi_symptom | 17 | 88.24% | 100.00% | 100.00% | 0.941 | 0.00% | 0.00% |
| noisy_typo | 17 | 82.35% | 100.00% | 100.00% | 0.902 | 5.88% | 0.00% |
| out_of_scope | 21 | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 80.95% |
| paraphrase | 35 | 51.43% | 77.14% | 82.86% | 0.641 | 37.14% | 0.00% |
| short_ambiguous | 17 | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 52.94% |

### tfidf-test.json

| Type | Count | Top-1 | Top-3 | Recall@5 | MRR | False escalation | Abstain rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| clean | 15 | 86.67% | 100.00% | 100.00% | 0.933 | 13.33% | 0.00% |
| multi_symptom | 8 | 87.50% | 100.00% | 100.00% | 0.917 | 0.00% | 0.00% |
| noisy_typo | 8 | 100.00% | 100.00% | 100.00% | 1.000 | 12.50% | 0.00% |
| out_of_scope | 9 | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 66.67% |
| paraphrase | 15 | 73.33% | 86.67% | 86.67% | 0.800 | 33.33% | 0.00% |
| short_ambiguous | 8 | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 75.00% |

## Abstention PR Curve

![PR curve](PR_CURVE.png)
