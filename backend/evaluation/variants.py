"""Compare current hybrid vs adaptive-weight vs RRF on dev and test.
Run from backend/:  python -m evaluation.variants
"""
import numpy as np

from evaluation.common import Corpus, js, load_labels, load_queries
from evaluation.run_eval import metrics, mean


def order(c, q, variant):
    syn, sem = c.syntactic(q), c.semantic(q)
    keep = (syn >= js.SYN_MIN) | (sem >= js.SEM_MIN)
    if variant == "current":
        score = 0.6 * syn + 0.4 * sem
    elif variant == "adaptive":
        df = float((syn >= js.SYN_MIN).mean())          # how common the query words are
        w = 0.1 + 0.8 * float(np.clip((df - 0.02) / 0.08, 0, 1))
        score = (1 - w) * syn + w * sem
    elif variant == "rrf":
        rs = np.argsort(np.argsort(-syn))
        rm = np.argsort(np.argsort(-sem))
        score = 1 / (60 + rs) + 1 / (60 + rm)
    else:
        raise ValueError(variant)
    idx = np.flatnonzero(keep)
    return sorted(idx, key=lambda k: (-float(score[k]), c.urls[k]))


def main():
    c, labels = Corpus(), load_labels()
    qs = [q for q in load_queries() if labels.get(q["id"])]
    variants = ["current", "adaptive", "rrf"]
    res = {v: {} for v in variants}
    for q in qs:
        for v in variants:
            urls = [c.urls[k] for k in order(c, q["query"], v)]
            res[v][q["id"]] = metrics(urls, labels[q["id"]])
    print(f"{'query':28s} {'split':5s} " + " ".join(f"{v:>9s}" for v in variants))
    for q in qs:
        print(f"{q['query']:28s} {q['split']:5s} " +
              " ".join(f"{res[v][q['id']]['ndcg']:9.2f}" for v in variants))
    print()
    for split in ("dev", "test", "all"):
        ids = [q["id"] for q in qs if split == "all" or q["split"] == split]
        print(f"MEAN NDCG@10 {split:5s} " +
              " ".join(f"{v}={mean([res[v][i]['ndcg'] for i in ids]):.3f}" for v in variants))
    print("MEAN unjudged@10 (all) " +
          " ".join(f"{v}={mean([r['unj'] for r in res[v].values()]):.2f}" for v in variants))


if __name__ == "__main__":
    main()