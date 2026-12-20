// Pre-written fallback for the demo (used when live AI feedback is unavailable).
// Keys are "<interview_type>:<question index>" and must match the seeded sessions in
// backend/scripts/demo_interviews.py (technical: 2 = keyword vs embeddings, 3 = SQL, 4 = evaluation).
export const DEMO_SAMPLES = {
  'technical:2': {
    answer:
      'Keyword search matches the words in the query, so it is precise for rare terms like names or acronyms ' +
      'but misses synonyms. Embedding search compares meaning, so "freshers" can match "entry level", but it ' +
      'can be fuzzy on exact terms and common words. I would combine them: keywords for rare terms, ' +
      'embeddings for common or vague ones, and I would check the blend against labeled queries.',
    score: 8,
    feedback:
      'Accurate and balanced. You name the strength and weakness of each approach and give a clear reason to ' +
      'combine them. To reach a 9 or 10, mention how you merge the two scores (weighted sum or rank fusion) ' +
      'and how you would tune the weights.',
    strengths: ['Correct trade-offs', 'Concrete examples', 'Mentions evaluation'],
    weak_areas: ['no score-combination detail'],
    answer_structure: [
      'Define both approaches in one line each',
      'Where each one fails',
      'How to combine them (weights or rank fusion)',
      'How to check the result',
    ],
  },
  'technical:3': {
    answer:
      'I would use a window function: rank customers by revenue within each region, then keep ranks 1 to 3. ' +
      'First aggregate revenue per customer and region, then apply ROW_NUMBER() OVER (PARTITION BY region ' +
      'ORDER BY revenue DESC), and filter where the rank is 3 or less. On a large table I would aggregate ' +
      'before ranking, index the join and filter columns, and check the plan with EXPLAIN. If it is run often, ' +
      'I would precompute the totals.',
    score: 8,
    feedback:
      'Good: the window function is the right tool, and aggregating before ranking is the key performance ' +
      'point. Mention how ties should be handled (RANK vs ROW_NUMBER) and what you would index.',
    strengths: ['Right technique', 'Aggregates before ranking', 'Mentions EXPLAIN and precomputing'],
    weak_areas: ['ties not discussed'],
    answer_structure: [
      'Aggregate revenue per customer and region',
      'Rank within each region with a window function',
      'Filter to the top 3',
      'Performance: indexes, EXPLAIN, precomputed totals',
    ],
  },
  'technical:4': {
    answer:
      'I would build a small set of real queries, label the results by relevance, and measure a ranking metric ' +
      'such as NDCG@10 and precision@10 for the old and new versions. I would split the queries into ' +
      'development and held-out sets so I do not tune on what I report, and add confidence intervals because ' +
      'the sample is small. In production I would also track click or apply rates in an A/B test.',
    score: 9,
    feedback:
      'Strong, and it shows real experience: labeled queries, a ranking metric, a held-out split and ' +
      'uncertainty. A top answer would also mention label bias (unjudged results counted as not relevant) ' +
      'and checking per-query regressions, not only the average.',
    strengths: ['Metric plus held-out split', 'Acknowledges small samples', 'Links offline and online evaluation'],
    weak_areas: ['label bias not mentioned'],
    answer_structure: [
      'Labeled queries and a metric',
      'Dev and held-out split',
      'Confidence intervals and per-query checks',
      'Online A/B test',
    ],
  },
}
