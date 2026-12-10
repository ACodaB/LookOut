"""Show the top 10 per method for one query, with scores and your labels.
Run from backend/:  python -m evaluation.inspect_query "early jobs"
"""
import sys

from evaluation.common import Corpus, load_labels, load_queries


def main():
    key = " ".join(sys.argv[1:]).strip().lower()
    q = next((x for x in load_queries() if key in (x["id"], x["query"].lower())), None)
    if not q:
        raise SystemExit("Query not found. Use an id like q10 or the exact query text.")
    c = Corpus()
    lab = load_labels().get(q["id"], {})
    syn, sem = c.syntactic(q["query"]), c.semantic(q["query"])
    print(f"Query: {q['query']!r}")
    for mode in ("keyword", "semantic", "hybrid"):
        print(f"\n== {mode} ==")
        for r, k in enumerate(c.rank(q["query"], mode)[:10], 1):
            j = c.jobs[k]
            print(f"{r:2d} label={lab.get(c.urls[k], '-')} syn={syn[k]:.2f} "
                  f"sem={sem[k]:.2f}  {j.company} | {j.title}")


if __name__ == "__main__":
    main()