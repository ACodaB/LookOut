import json
import urllib.request

with urllib.request.urlopen("http://127.0.0.1:8000/jobs", timeout=120) as r:
    jobs = json.loads(r.read().decode("utf-8"))
x = next((j for j in jobs if j.get("match_percent")), None)
if not x:
    print("No matched jobs found in the database.")
else:
    print("recommendation:", x["match_recommendation"])
    print(json.dumps(x["match_reasoning"], indent=1)[:1500])