"""
Score keyword-only / semantic-only / hybrid search against your labels.
Run from backend/ (venv active):   python -m evaluation.run_eval
"""
import argparse
import json
import math
import random

from evaluation.common import (
    DEFAULT_W_SEM, EVAL_DIR, POOL_PATH, Corpus, load_labels, load_queries,
)

K = 10
GAIN = {0: 0, 1: 1, 2: 3}
BOOT = 2000
SEED = 7
METHODS = [("Keyword only", "keyword", None),
           ("Semantic only", "semantic", None),
           ("Hybrid (current)", "hybrid", DEFAULT_W_SEM)]


def metrics(urls, lab):
    top = urls[:K]
    raw = [lab.get(u) for u in top]
    unjudged = sum(x is None for x in raw) / K
    r = [0 if x is None else int(x) for x in raw]
    p = sum(1 for x in r if x >= 1) / K
    dcg = sum(GAIN[x] / math.log2(i + 2) for i, x in enumerate(r))
    ideal = sorted((GAIN[int(v)] for v in lab.values()), reverse=True)[:K]
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    ndcg = dcg / idcg if idcg else 0.0
    mrr = 0.0
    for i, u in enumerate(urls):
        v = lab.get(u)
        if v is not None and int(v) >= 1:
            mrr = 1.0 / (i + 1)
            break
    return {"p": p, "ndcg": ndcg, "mrr": mrr, "unj": unjudged}


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def boot_ci(vals, rng):
    n = len(vals)
    if n < 2:
        return (mean(vals), mean(vals))
    ms = sorted(mean([vals[rng.randrange(n)] for _ in range(n)]) for _ in range(BOOT))
    return ms[int(0.025 * BOOT)], ms[int(0.975 * BOOT) - 1]


def fmt(vals, rng):
    lo, hi = boot_ci(vals, rng)
    return f"{mean(vals):.3f} [{lo:.3f}, {hi:.3f}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test", "all"], default="all")
    args = ap.parse_args()
    rng = random.Random(SEED)
    queries = load_queries()
    if args.split != "all":
        queries = [q for q in queries if q.get("split") == args.split]
    labels = load_labels()
    pool = json.loads(POOL_PATH.read_text(encoding="utf-8"))
    corpus = Corpus()

    used = []
    for q in queries:
        lab = labels.get(q["id"], {})
        if not lab:
            continue
        need = len(pool.get(q["id"], []))
        if len(lab) < need:
            print(f"WARNING {q['id']} {q['query']!r}: only {len(lab)}/{need} labeled")
        used.append(q)
    if not used:
        raise SystemExit("No labels found in evaluation/labels.json")
    print(f"Scoring {len(used)} queries on a corpus of {len(corpus)} jobs\n")

    per = {name: {} for name, _, _ in METHODS}
    for q in used:
        lab = labels[q["id"]]
        for name, mode, w in METHODS:
            urls = corpus.ranked_urls(q["query"], mode, w if w is not None else DEFAULT_W_SEM)
            per[name][q["id"]] = metrics(urls, lab)

    ids = [q["id"] for q in used]
    md = [f"# Search evaluation\n\n{len(used)} queries, corpus {len(corpus)} jobs, "
          f"K={K}. Macro-average over queries, bootstrap 95% CI over queries "
          f"({BOOT} resamples). Labels: 2 strong, 1 partial, 0 none; "
          "pooled labels, small sample.\n",
          "| Method | Precision@10 | NDCG@10 | MRR | Unjudged@10 |", "|---|---|---|---|---|"]
    results = {"queries": ids, "methods": {}, "sweep": []}
    for name, _, _ in METHODS:
        rows = [per[name][i] for i in ids]
        cells = [fmt([r[k] for r in rows], rng) for k in ("p", "ndcg", "mrr")]
        unj = mean([r["unj"] for r in rows])
        md.append(f"| {name} | {cells[0]} | {cells[1]} | {cells[2]} | {unj:.2f} |")
        results["methods"][name] = {k: mean([r[k] for r in rows]) for k in ("p", "ndcg", "mrr", "unj")}

    # paired difference on NDCG: hybrid - keyword
    d = [per["Hybrid (current)"][i]["ndcg"] - per["Keyword only"][i]["ndcg"] for i in ids]
    md.append(f"\nHybrid minus keyword, NDCG@10: {fmt(d, rng)}\n")

    md += ["## Per query (NDCG@10)\n", "| Query | Type | Keyword | Semantic | Hybrid |", "|---|---|---|---|---|"]
    for q in used:
        i = q["id"]
        md.append(f"| {q['query']} | {q['type']} | " + " | ".join(
            f"{per[n][i]['ndcg']:.2f}" for n, _, _ in METHODS) + " |")

    md += ["\n## Weight sweep (hybrid)\n", "| w_sem | Precision@10 | NDCG@10 | Unjudged@10 |", "|---|---|---|---|"]
    for step in range(11):
        w = step / 10
        rows = [metrics(corpus.ranked_urls(q["query"], "hybrid", w), labels[q["id"]]) for q in used]
        row = {k: mean([r[k] for r in rows]) for k in ("p", "ndcg", "unj")}
        results["sweep"].append({"w_sem": w, **row})
        md.append(f"| {w:.1f} | {row['p']:.3f} | {row['ndcg']:.3f} | {row['unj']:.2f} |")
    md.append("\nUnjudged results count as not relevant. A high unjudged value at a "
              "weight far from the default means the pool did not cover that ranking, "
              "so treat that row with caution.")

    text = "\n".join(md)
    (EVAL_DIR / f"results_{args.split}.md").write_text(text, encoding="utf-8")
    (EVAL_DIR / f"results_{args.split}.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()