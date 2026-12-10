"""
Build the labeling pool for the search evaluation.

Run from backend/ (so .env is found), with the backend running and the index build finished:
    python -m evaluation.make_pool
"""
import argparse
import json
import random
import shutil
import urllib.request

from evaluation.common import (
    CORPUS_PATH, DATA_DIR, META_COPY, POOL_PATH, QUERY_VEC_PATH, VEC_COPY,
    Corpus, js, load_queries,
)

TOP_N = 15        # per method, per query
N_RANDOM = 5      # random jobs per query (catch things all methods miss)
SNIPPET = 1500    # characters of description shown while labeling
SEED = 42
LABEL_HTML = DATA_DIR / "label.html"


def http_json(url: str, timeout: int):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def hint_for(q: dict) -> str:
    if q.get("hint"):
        return q["hint"]
    if q["type"] == "intent":
        return ("2 = entry-level / new grad / early career role.  "
                "1 = internship or '0-2 years'.  0 = anything else.")
    return (f"2 = the job is clearly about '{q['query']}' (title or core duties).  "
            f"1 = partly or adjacent / mentioned as a side part.  0 = not relevant.  "
            "Judge relevance to the query only, not whether you would apply.")


def embed_queries(queries: list[dict]) -> None:
    have = json.loads(QUERY_VEC_PATH.read_text(encoding="utf-8")) if QUERY_VEC_PATH.exists() else {}
    todo = [q["query"] for q in queries if q["query"] not in have]
    if not todo:
        print("Query vectors: all present.")
        return
    from app.llm import embed_text  # same function the app uses
    for text in todo:
        have[text] = [float(x) for x in embed_text(text)]
        QUERY_VEC_PATH.write_text(json.dumps(have), encoding="utf-8")
        print(f"  embedded query: {text!r}")


def build_pool(corpus: Corpus, queries: list[dict]) -> dict:
    rng = random.Random(SEED)
    pool = {}
    for q in queries:
        chosen = []
        for mode in ("keyword", "semantic", "hybrid"):
            for u in corpus.ranked_urls(q["query"], mode)[:TOP_N]:
                if u not in chosen:
                    chosen.append(u)
        rest = [u for u in corpus.urls if u not in set(chosen)]
        chosen += rng.sample(rest, N_RANDOM)
        rng.shuffle(chosen)  # blind: order carries no information
        pool[q["id"]] = chosen
        print(f"  {q['id']} {q['query']!r}: {len(chosen)} jobs to label")
    return pool


def write_label_html(corpus: Corpus, queries: list[dict], pool: dict) -> None:
    data = {"queries": []}
    for q in queries:
        items = []
        for u in pool[q["id"]]:
            j = corpus.jobs[corpus.url_index[u]]
            items.append({
                "url": u, "title": j.title or "", "company": j.company or "",
                "location": j.location or "",
                "text": js._clean(j.description)[:SNIPPET],
            })
        data["queries"].append(
            {"id": q["id"], "query": q["query"], "type": q["type"], "hint": hint_for(q), "items": items}
        )
    blob = json.dumps(data).replace("</", "<\\/")
    LABEL_HTML.write_text(HTML.replace("__DATA__", blob), encoding="utf-8")


HTML = r"""<!doctype html>
<html><head><meta charset="utf-8"><title>Label jobs</title>
<style>
 body{font-family:system-ui,sans-serif;max-width:820px;margin:16px auto;padding:0 12px;color:#222}
 #top{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
 #query{font-size:22px;font-weight:700}
 #hint{background:#f3f6ff;border:1px solid #cdd8f6;padding:8px 10px;border-radius:6px;margin:10px 0;font-size:14px}
 #card{border:1px solid #ddd;border-radius:8px;padding:14px}
 #title{font-size:20px;font-weight:700}
 #meta{color:#666;margin:2px 0 10px}
 #text{white-space:pre-wrap;max-height:340px;overflow:auto;background:#fafafa;padding:10px;border-radius:6px;font-size:14px}
 .btns{display:flex;gap:10px;margin-top:14px}
 .btn{flex:1;padding:14px;font-size:16px;border:2px solid #bbb;background:#fff;border-radius:8px;cursor:pointer}
 .btn.on{background:#1f6feb;color:#fff;border-color:#1f6feb}
 .small{color:#666;font-size:13px}
</style></head><body>
<div id="top">
  <select id="qsel"></select>
  <span id="prog" class="small"></span>
  <button id="dl">Download labels.json</button>
</div>
<p>Query: <span id="query"></span></p>
<div id="hint"></div>
<div id="card">
  <div id="title"></div><div id="meta"></div>
  <div id="text"></div>
  <p><a id="link" target="_blank" rel="noopener">Open the job posting</a>
     &nbsp;<span id="pos" class="small"></span>&nbsp;<span id="state" class="small"></span></p>
  <div class="btns">
    <button class="btn" data-v="0">0 &middot; not relevant</button>
    <button class="btn" data-v="1">1 &middot; partly</button>
    <button class="btn" data-v="2">2 &middot; strongly</button>
  </div>
  <p class="small">Keys: 0 / 1 / 2 to label (moves on automatically), &larr; &rarr; to move, Backspace to clear. Progress is saved in this browser automatically.</p>
</div>
<script>
const DATA = __DATA__;
const KEY = 'careerOS_eval_labels_v1';
let labels = {};
try { labels = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { labels = {}; }
let qi = 0, ii = 0;
const $ = id => document.getElementById(id);
const cur = () => DATA.queries[qi];
const lab = (q, u) => (labels[q.id] || {})[u];
function save() { try { localStorage.setItem(KEY, JSON.stringify(labels)); } catch (e) {} }
function firstUnlabeled(q) {
  for (let k = 0; k < q.items.length; k++) if (lab(q, q.items[k].url) === undefined) return k;
  return 0;
}
function render() {
  const q = cur(), it = q.items[ii];
  $('query').textContent = q.query;
  $('hint').textContent = q.hint;
  $('title').textContent = it.title;
  $('meta').textContent = it.company + ' \u00b7 ' + it.location;
  $('text').textContent = it.text;
  $('text').scrollTop = 0;
  $('link').href = it.url;
  $('pos').textContent = (ii + 1) + ' / ' + q.items.length;
  const l = lab(q, it.url);
  $('state').textContent = l === undefined ? 'not labeled' : 'label: ' + l;
  document.querySelectorAll('.btn').forEach(b => b.classList.toggle('on', String(l) === b.dataset.v));
  let done = 0, all = 0;
  const sel = $('qsel');
  DATA.queries.forEach((x, n) => {
    let d = 0;
    x.items.forEach(i => { all++; if (lab(x, i.url) !== undefined) { done++; d++; } });
    if (sel.options.length <= n) sel.add(new Option('', n));
    sel.options[n].text = x.id + ' ' + x.query + ' (' + d + '/' + x.items.length + ')';
  });
  sel.value = qi;
  $('prog').textContent = done + ' / ' + all + ' labeled';
}
function setLabel(v) {
  const q = cur(), it = q.items[ii];
  if (!labels[q.id]) labels[q.id] = {};
  labels[q.id][it.url] = v;
  save();
  if (ii < q.items.length - 1) ii++;
  render();
}
function clearLabel() {
  const q = cur(), it = q.items[ii];
  if (labels[q.id]) delete labels[q.id][it.url];
  save(); render();
}
document.querySelectorAll('.btn').forEach(b => b.onclick = () => setLabel(Number(b.dataset.v)));
$('qsel').onchange = e => { qi = Number(e.target.value); ii = firstUnlabeled(cur()); e.target.blur(); render(); };
$('dl').onclick = () => {
  const out = {};
  for (const qid in labels) if (Object.keys(labels[qid]).length) out[qid] = labels[qid];
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)], {type: 'application/json'}));
  a.download = 'labels.json'; a.click();
};
document.addEventListener('keydown', e => {
  if (e.target.tagName === 'SELECT') return;
  if (e.key === '0' || e.key === '1' || e.key === '2') setLabel(Number(e.key));
  else if (e.key === 'ArrowRight' && ii < cur().items.length - 1) { ii++; render(); }
  else if (e.key === 'ArrowLeft' && ii > 0) { ii--; render(); }
  else if (e.key === 'Backspace') { e.preventDefault(); clearLabel(); }
});
ii = firstUnlabeled(cur());
render();
</script></body></html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default="http://127.0.0.1:8000")
    args = ap.parse_args()

    st = http_json(f"{args.api}/jobs/search/status", 30)
    print("Index status:", st)
    if st.get("running"):
        raise SystemExit("Indexing is still running. Wait for it to stop, then run again.")

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    print("Fetching jobs ...")
    jobs = http_json(f"{args.api}/jobs", 600)
    keep = ("id", "url", "title", "company", "location", "description", "posted_at")
    CORPUS_PATH.write_text(
        json.dumps([{k: j.get(k) for k in keep} for j in jobs]), encoding="utf-8"
    )
    print(f"  {len(jobs)} jobs saved to {CORPUS_PATH.name}")

    shutil.copy(js.VEC_PATH, VEC_COPY)
    shutil.copy(js.META_PATH, META_COPY)
    print("Copied the search index.")

    queries = load_queries()
    print("Embedding queries ...")
    embed_queries(queries)

    corpus = Corpus()
    print(f"Evaluation corpus: {len(corpus)} jobs (indexed and up to date) of {len(jobs)} total.")

    print("Building pool ...")
    pool = build_pool(corpus, queries)
    POOL_PATH.write_text(json.dumps(pool), encoding="utf-8")
    write_label_html(corpus, queries, pool)
    print(f"\nTotal to label: {sum(len(v) for v in pool.values())}")
    print(f"Open this file in Chrome:\n  {LABEL_HTML}")


if __name__ == "__main__":
    main()