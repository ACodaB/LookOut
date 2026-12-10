# Search evaluation

8 queries, corpus 2933 jobs, K=10. Macro-average over queries, bootstrap 95% CI over queries (2000 resamples). Labels: 2 strong, 1 partial, 0 none; pooled labels, small sample.

| Method | Precision@10 | NDCG@10 | MRR | Unjudged@10 |
|---|---|---|---|---|
| Keyword only | 0.688 [0.388, 0.912] | 0.611 [0.336, 0.867] | 0.766 [0.444, 1.000] | 0.00 |
| Semantic only | 0.800 [0.613, 0.950] | 0.910 [0.819, 0.986] | 1.000 [1.000, 1.000] | 0.00 |
| Hybrid (current) | 0.762 [0.537, 0.950] | 0.786 [0.646, 0.912] | 0.906 [0.719, 1.000] | 0.00 |

Hybrid minus keyword, NDCG@10: 0.175 [0.037, 0.360]

## Per query (NDCG@10)

| Query | Type | Keyword | Semantic | Hybrid |
|---|---|---|---|---|
| remote | arrangement | 0.13 | 1.00 | 0.45 |
| hybrid | arrangement | 0.00 | 0.89 | 0.73 |
| entry level | intent | 0.57 | 0.73 | 0.57 |
| new grad | intent | 1.00 | 1.00 | 1.00 |
| internship | intent | 0.40 | 1.00 | 0.69 |
| intern | intent | 1.00 | 1.00 | 1.00 |
| data scientist | role | 1.00 | 0.96 | 1.00 |
| agentic | topic | 0.80 | 0.70 | 0.85 |

## Weight sweep (hybrid)

| w_sem | Precision@10 | NDCG@10 | Unjudged@10 |
|---|---|---|---|
| 0.0 | 0.688 | 0.611 | 0.00 |
| 0.1 | 0.725 | 0.667 | 0.00 |
| 0.2 | 0.738 | 0.691 | 0.00 |
| 0.3 | 0.750 | 0.722 | 0.00 |
| 0.4 | 0.762 | 0.786 | 0.00 |
| 0.5 | 0.762 | 0.809 | 0.00 |
| 0.6 | 0.800 | 0.868 | 0.00 |
| 0.7 | 0.800 | 0.898 | 0.01 |
| 0.8 | 0.800 | 0.906 | 0.01 |
| 0.9 | 0.825 | 0.924 | 0.01 |
| 1.0 | 0.825 | 0.916 | 0.03 |

Unjudged results count as not relevant. A high unjudged value at a weight far from the default means the pool did not cover that ranking, so treat that row with caution.