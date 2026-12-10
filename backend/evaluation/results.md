# Search evaluation

11 queries, corpus 2933 jobs, K=10. Macro-average over queries, bootstrap 95% CI over queries (2000 resamples). Labels: 2 strong, 1 partial, 0 none; pooled labels, small sample.

| Method | Precision@10 | NDCG@10 | MRR | Unjudged@10 |
|---|---|---|---|---|
| Keyword only | 0.845 [0.627, 1.000] | 0.775 [0.569, 0.930] | 0.909 [0.727, 1.000] | 0.00 |
| Semantic only | 0.891 [0.764, 0.991] | 0.820 [0.670, 0.938] | 0.939 [0.818, 1.000] | 0.01 |
| Hybrid (current) | 0.918 [0.773, 1.000] | 0.840 [0.700, 0.952] | 1.000 [1.000, 1.000] | 0.01 |

Hybrid minus keyword, NDCG@10: 0.065 [-0.079, 0.263]

## Per query (NDCG@10)

| Query | Type | Keyword | Semantic | Hybrid |
|---|---|---|---|---|
| ai engineer | role | 0.81 | 0.90 | 0.94 |
| software engineer | role | 1.00 | 1.00 | 1.00 |
| forward deployed engineer | role | 1.00 | 1.00 | 1.00 |
| backend engineer | role | 1.00 | 0.95 | 1.00 |
| RAG | topic | 1.00 | 0.18 | 0.66 |
| LLM | topic | 0.76 | 0.87 | 0.91 |
| AI agent | topic | 0.90 | 0.82 | 0.85 |
| agentic AI | topic | 1.00 | 1.00 | 1.00 |
| ai agent developer | topic | 0.74 | 0.57 | 0.68 |
| early jobs | intent | 0.32 | 0.81 | 0.29 |
| freshers | intent | 0.00 | 0.91 | 0.91 |

## Weight sweep (hybrid)

| w_sem | Precision@10 | NDCG@10 | Unjudged@10 |
|---|---|---|---|
| 0.0 | 0.873 | 0.793 | 0.06 |
| 0.1 | 0.927 | 0.870 | 0.01 |
| 0.2 | 0.927 | 0.853 | 0.01 |
| 0.3 | 0.927 | 0.854 | 0.01 |
| 0.4 | 0.918 | 0.840 | 0.01 |
| 0.5 | 0.918 | 0.831 | 0.01 |
| 0.6 | 0.909 | 0.820 | 0.01 |
| 0.7 | 0.909 | 0.818 | 0.01 |
| 0.8 | 0.909 | 0.829 | 0.01 |
| 0.9 | 0.909 | 0.834 | 0.01 |
| 1.0 | 0.891 | 0.820 | 0.01 |

Unjudged results count as not relevant. A high unjudged value at a weight far from the default means the pool did not cover that ranking, so treat that row with caution.