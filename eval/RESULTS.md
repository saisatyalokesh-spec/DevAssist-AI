# Offline Retrieval Evaluation

Generated from `eval/results/*.json`. Rows with an empty query are excluded.

| Result | Retriever | Split | Queries | Answered/Clarify/No-match | Top-1 (95% CI) | Top-3 (95% CI) | Recall@5 | MRR | Answered precision | Coverage | False escalation (95% CI) | Clarify rate | OOS not-answered | Ambiguous not-answered | p50 ms | p95 ms |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| bm25-dev.json | bm25 | dev | 142 | 100.00%/0.00%/0.00% | 67.31% [58.65%, 75.96%] | 87.50% [80.77%, 93.27%] | 93.27% | 0.775 | 67.31% | 100.00% | 0.00% [0.00%, 0.00%] | 0.00% | 0.00% | 1.93 | 3.83 |
| bm25-test.json | bm25 | test | 63 | 100.00%/0.00%/0.00% | 67.39% [54.35%, 80.43%] | 89.13% [80.43%, 97.83%] | 91.30% | 0.777 | 67.39% | 100.00% | 0.00% [0.00%, 0.00%] | 0.00% | 0.00% | 1.73 | 2.86 |
| dense-dev.json | dense | dev | 142 | 100.00%/0.00%/0.00% | 81.73% [74.04%, 88.46%] | 95.19% [91.35%, 99.04%] | 96.15% | 0.883 | 81.73% | 100.00% | 0.00% [0.00%, 0.00%] | 0.00% | 0.00% | 8.15 | 11.11 |
| dense-test.json | dense | test | 63 | 100.00%/0.00%/0.00% | 82.61% [71.74%, 91.30%] | 93.48% [84.78%, 100.00%] | 97.83% | 0.887 | 82.61% | 100.00% | 0.00% [0.00%, 0.00%] | 0.00% | 0.00% | 8.32 | 11.22 |
| hybrid-dev.json | hybrid | dev | 142 | 43.66%/0.00%/56.34% | 84.62% [76.92%, 91.35%] | 95.19% [91.35%, 99.04%] | 99.04% | 0.903 | 91.94% | 59.62% | 40.38% [31.73%, 50.00%] | 0.00% | 100.00% | 10.42 | 14.18 |
| hybrid-test.json | hybrid | test | 63 | 46.03%/0.00%/53.97% | 84.78% [73.91%, 93.48%] | 95.65% [89.13%, 100.00%] | 97.83% | 0.900 | 89.66% | 63.04% | 36.96% [23.91%, 52.17%] | 0.00% | 100.00% | 10.79 | 13.95 |
| tfidf-dev.json | tfidf | dev | 142 | N/A/N/A/N/A | 76.92% [69.23%, 84.62%] | 91.35% [85.58%, 96.15%] | 93.27% | 0.839 | 76.92% | 100.00% | 14.42% [8.65%, 21.15%] | 0.00% | 68.42% | 0.58 | 0.85 |
| tfidf-test.json | tfidf | test | 63 | N/A/N/A/N/A | 84.78% [73.91%, 93.48%] | 95.65% [89.13%, 100.00%] | 95.65% | 0.899 | 84.78% | 100.00% | 17.39% [6.52%, 28.26%] | 0.00% | 70.59% | 0.58 | 0.97 |


## Per-Type Breakdown

### bm25-dev.json

| Type | Count | Answered | Clarify | No-match | Top-1 | Top-3 | Recall@5 | MRR | In-scope unnecessary clarify | OOS/Ambiguous not answered |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| clean | 35 | 100.00% | 0.00% | 0.00% | 82.86% | 97.14% | 97.14% | 0.886 | 0.00% | 0.00% |
| multi_symptom | 17 | 100.00% | 0.00% | 0.00% | 70.59% | 82.35% | 100.00% | 0.809 | 0.00% | 0.00% |
| noisy_typo | 17 | 100.00% | 0.00% | 0.00% | 76.47% | 100.00% | 100.00% | 0.873 | 0.00% | 0.00% |
| out_of_scope | 21 | 100.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 0.00% |
| paraphrase | 35 | 100.00% | 0.00% | 0.00% | 45.71% | 74.29% | 82.86% | 0.600 | 0.00% | 0.00% |
| short_ambiguous | 17 | 100.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 0.00% |

### bm25-test.json

| Type | Count | Answered | Clarify | No-match | Top-1 | Top-3 | Recall@5 | MRR | In-scope unnecessary clarify | OOS/Ambiguous not answered |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| clean | 15 | 100.00% | 0.00% | 0.00% | 66.67% | 100.00% | 100.00% | 0.822 | 0.00% | 0.00% |
| multi_symptom | 8 | 100.00% | 0.00% | 0.00% | 75.00% | 100.00% | 100.00% | 0.854 | 0.00% | 0.00% |
| noisy_typo | 8 | 100.00% | 0.00% | 0.00% | 87.50% | 87.50% | 100.00% | 0.906 | 0.00% | 0.00% |
| out_of_scope | 9 | 100.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 0.00% |
| paraphrase | 15 | 100.00% | 0.00% | 0.00% | 53.33% | 73.33% | 73.33% | 0.622 | 0.00% | 0.00% |
| short_ambiguous | 8 | 100.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 0.00% |

### dense-dev.json

| Type | Count | Answered | Clarify | No-match | Top-1 | Top-3 | Recall@5 | MRR | In-scope unnecessary clarify | OOS/Ambiguous not answered |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| clean | 35 | 100.00% | 0.00% | 0.00% | 80.00% | 94.29% | 94.29% | 0.867 | 0.00% | 0.00% |
| multi_symptom | 17 | 100.00% | 0.00% | 0.00% | 82.35% | 94.12% | 100.00% | 0.894 | 0.00% | 0.00% |
| noisy_typo | 17 | 100.00% | 0.00% | 0.00% | 94.12% | 100.00% | 100.00% | 0.971 | 0.00% | 0.00% |
| out_of_scope | 21 | 100.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 0.00% |
| paraphrase | 35 | 100.00% | 0.00% | 0.00% | 77.14% | 94.29% | 94.29% | 0.852 | 0.00% | 0.00% |
| short_ambiguous | 17 | 100.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 0.00% |

### dense-test.json

| Type | Count | Answered | Clarify | No-match | Top-1 | Top-3 | Recall@5 | MRR | In-scope unnecessary clarify | OOS/Ambiguous not answered |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| clean | 15 | 100.00% | 0.00% | 0.00% | 86.67% | 93.33% | 100.00% | 0.917 | 0.00% | 0.00% |
| multi_symptom | 8 | 100.00% | 0.00% | 0.00% | 100.00% | 100.00% | 100.00% | 1.000 | 0.00% | 0.00% |
| noisy_typo | 8 | 100.00% | 0.00% | 0.00% | 87.50% | 100.00% | 100.00% | 0.938 | 0.00% | 0.00% |
| out_of_scope | 9 | 100.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 0.00% |
| paraphrase | 15 | 100.00% | 0.00% | 0.00% | 66.67% | 86.67% | 93.33% | 0.769 | 0.00% | 0.00% |
| short_ambiguous | 8 | 100.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 0.00% |

### hybrid-dev.json

| Type | Count | Answered | Clarify | No-match | Top-1 | Top-3 | Recall@5 | MRR | In-scope unnecessary clarify | OOS/Ambiguous not answered |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| clean | 35 | 62.86% | 0.00% | 37.14% | 88.57% | 100.00% | 100.00% | 0.938 | 0.00% | 37.14% |
| multi_symptom | 17 | 94.12% | 0.00% | 5.88% | 94.12% | 94.12% | 100.00% | 0.956 | 0.00% | 5.88% |
| noisy_typo | 17 | 47.06% | 0.00% | 52.94% | 88.24% | 100.00% | 100.00% | 0.941 | 0.00% | 52.94% |
| out_of_scope | 21 | 0.00% | 0.00% | 100.00% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 100.00% |
| paraphrase | 35 | 45.71% | 0.00% | 54.29% | 74.29% | 88.57% | 97.14% | 0.825 | 0.00% | 54.29% |
| short_ambiguous | 17 | 0.00% | 0.00% | 100.00% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 100.00% |

### hybrid-test.json

| Type | Count | Answered | Clarify | No-match | Top-1 | Top-3 | Recall@5 | MRR | In-scope unnecessary clarify | OOS/Ambiguous not answered |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| clean | 15 | 60.00% | 0.00% | 40.00% | 86.67% | 100.00% | 100.00% | 0.933 | 0.00% | 40.00% |
| multi_symptom | 8 | 100.00% | 0.00% | 0.00% | 100.00% | 100.00% | 100.00% | 1.000 | 0.00% | 0.00% |
| noisy_typo | 8 | 12.50% | 0.00% | 87.50% | 100.00% | 100.00% | 100.00% | 1.000 | 0.00% | 87.50% |
| out_of_scope | 9 | 0.00% | 0.00% | 100.00% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 100.00% |
| paraphrase | 15 | 73.33% | 0.00% | 26.67% | 66.67% | 86.67% | 93.33% | 0.761 | 0.00% | 26.67% |
| short_ambiguous | 8 | 0.00% | 0.00% | 100.00% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 100.00% |

### tfidf-dev.json

| Type | Count | Answered | Clarify | No-match | Top-1 | Top-3 | Recall@5 | MRR | In-scope unnecessary clarify | OOS/Ambiguous not answered |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| clean | 35 | 100.00% | 0.00% | 0.00% | 94.29% | 97.14% | 97.14% | 0.957 | 0.00% | 0.00% |
| multi_symptom | 17 | 100.00% | 0.00% | 0.00% | 88.24% | 100.00% | 100.00% | 0.941 | 0.00% | 0.00% |
| noisy_typo | 17 | 100.00% | 0.00% | 0.00% | 82.35% | 100.00% | 100.00% | 0.902 | 0.00% | 0.00% |
| out_of_scope | 21 | 19.05% | 0.00% | 80.95% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 80.95% |
| paraphrase | 35 | 100.00% | 0.00% | 0.00% | 51.43% | 77.14% | 82.86% | 0.641 | 0.00% | 0.00% |
| short_ambiguous | 17 | 47.06% | 0.00% | 52.94% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 52.94% |

### tfidf-test.json

| Type | Count | Answered | Clarify | No-match | Top-1 | Top-3 | Recall@5 | MRR | In-scope unnecessary clarify | OOS/Ambiguous not answered |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| clean | 15 | 100.00% | 0.00% | 0.00% | 86.67% | 100.00% | 100.00% | 0.933 | 0.00% | 0.00% |
| multi_symptom | 8 | 100.00% | 0.00% | 0.00% | 87.50% | 100.00% | 100.00% | 0.917 | 0.00% | 0.00% |
| noisy_typo | 8 | 100.00% | 0.00% | 0.00% | 100.00% | 100.00% | 100.00% | 1.000 | 0.00% | 0.00% |
| out_of_scope | 9 | 33.33% | 0.00% | 66.67% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 66.67% |
| paraphrase | 15 | 100.00% | 0.00% | 0.00% | 73.33% | 86.67% | 86.67% | 0.800 | 0.00% | 0.00% |
| short_ambiguous | 8 | 25.00% | 0.00% | 75.00% | 0.00% | 0.00% | 0.00% | 0.000 | 0.00% | 75.00% |

## Abstention PR Curve

![PR curve](PR_CURVE.png)


## Final DEV/TEST Comparison

| Split | Configuration | Target | Reachable | Tau | Top-1 | MRR | Coverage | Answered precision | OOS not-answered | Ambiguous not-answered | No-match rate |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| dev | tfidf | 90% | not reachable | - | - | 0.839 | 3.85% | - | 100.00% | 100.00% | 97.18% |
| dev | hybrid-small | 90% | True | 70.34 | 84.62% | 0.903 | 59.62% | 91.94% (0/0) [Wilson CI: 0.0%-0.0%] | 100.00% | 100.00% | 56.34% |
| dev | hybrid-large | 90% | True | 80.81 | 85.58% | 0.906 | 55.77% | 93.10% (0/0) [Wilson CI: 0.0%-0.0%] | 100.00% | 100.00% | 59.15% |
| test | tfidf | 90% | not reachable | - | - | 0.899 | 6.52% | - | 100.00% | 100.00% | 95.24% |
| test | hybrid-small | 90% | True | 70.34 | 84.78% | 0.900 | 63.04% | 89.66% (0/0) [Wilson CI: 0.0%-0.0%] | 100.00% | 100.00% | 53.97% |
| test | hybrid-large | 90% | True | 80.81 | 84.78% | 0.917 | 54.35% | 92.00% (0/0) [Wilson CI: 0.0%-0.0%] | 100.00% | 100.00% | 60.32% |

## Findings

- Hybrid-small and TF-IDF tie on TEST Top-1 at 84.78%; hybrid coverage is 63.04% with answered precision 89.66%.
- Hybrid-small gains mainly from rejecting uncertain queries: OOS not-answered 100.00%, ambiguous not-answered 100.00%.
- bge-small-en-v1.5 is the shipped model: it stays within the fast 450 MB profile budget.
- bge-large-en-v1.5 is not shipped because it substantially exceeds the fast profile budget.

## Full App RSS

| Requests | RSS before | RSS after first / 20 | Under 450 MB |
|---:|---:|---:|---:|
| 20 | 6.0 MB | 264.8 MB / 271.7 MB | yes |

## 20-Row DEV OOF Threshold Diagnostic

See [THRESHOLD_DIAGNOSTIC.md](THRESHOLD_DIAGNOSTIC.md) for the tau/coverage/precision table.


## Embedding Model Experiment (DEV)

| Model | Top-1 | MRR | Paraphrase Top-1 | p50 ms |
|---|---:|---:|---:|---:|
| BAAI/bge-large-en-v1.5 | 88.46% | 0.928 | 88.57% | 52.78 |
| BAAI/bge-small-en-v1.5 | 81.73% | 0.881 | 77.14% | 7.75 |
| BAAI/bge-base-en-v1.5 | 80.77% | 0.864 | 62.86% | 19.02 |

DEV-selected embedding model: `BAAI/bge-large-en-v1.5`.

## Deployment Profiles

| Profile | Embedding model | Resident MB | Cold start s | Under 450 MB |
|---|---|---:|---:|---:|
| fast | BAAI/bge-small-en-v1.5 | 236.2 | 0.156 | yes |
| quality | BAAI/bge-large-en-v1.5 | 1378.3 | 2.044 | no |

The fast profile does satisfy the 450 MB resident-memory target (236.2 MB measured).

## Aggregation Grid (DEV)

| Mode | Top-1 | MRR |
|---|---:|---:|
| max_next2 | 84.62% | 0.894 |
| max | 80.77% | 0.869 |
| mean_top2 | 76.92% | 0.849 |
| softmax | 67.31% | 0.787 |

## Reranker (DEV)

| Reranker | Model | Top-1 | MRR | p50 ms | p95 ms |
|---|---|---:|---:|---:|---:|
| off | - | 84.62% | 0.894 | 11.31 | 19.60 |
| on | Xenova/ms-marco-MiniLM-L-6-v2 | 71.15% | 0.774 | 319.83 | 410.79 |

Reranker removed from final scope: DEV Top-1 and MRR worsened; standalone/pipeline ranking changed, but quality degraded.


## Known limitation: terse queries

A 12-query frozen-hybrid check using 6 DEV short-ambiguous queries and 6 DEV noisy-typo queries answered 4/12 queries (33.33%).
All 6 short-ambiguous queries returned `no_match`; 4 of 6 noisy-typo queries answered.

## Coverage vs Answered Precision

![Coverage vs Answered Precision](RISK_COVERAGE.png)
