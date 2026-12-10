from evaluation.run_eval import metrics


def test_perfect_ranking():
    m = metrics(["a", "b", "c"], {"a": 2, "b": 1, "c": 0})
    assert m["ndcg"] == 1.0
    assert m["mrr"] == 1.0


def test_worse_ranking_scores_lower():
    lab = {"a": 2, "b": 1, "c": 0}
    good = metrics(["a", "b", "c"], lab)
    bad = metrics(["c", "b", "a"], lab)
    assert bad["ndcg"] < good["ndcg"]
    assert bad["mrr"] == 0.5


def test_unlabeled_counts_as_unjudged_and_not_relevant():
    m = metrics(["x", "a"], {"a": 2})
    assert m["unj"] == 0.1
    assert m["mrr"] == 0.5