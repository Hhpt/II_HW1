# Диагностика Europe PMC (роль Дебаггера): один тестовый запрос,
# статус HTTP и число результатов.
import json
import urllib.parse
import urllib.request

q = urllib.parse.quote('"amyloid fibril transcytosis"')
url = ("https://www.ebi.ac.uk/europepmc/webservices/rest/search"
       f"?query={q}&format=json&pageSize=5&resultType=core")
try:
    req = urllib.request.Request(url, headers={"User-Agent": "koi-research/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read().decode("utf-8", "replace"))
        print("OK status hitCount=", d.get("hitCount"))
        for x in d.get("resultList", {}).get("result", [])[:5]:
            print(" ", x.get("pmid"), (x.get("title") or "")[:90])
except Exception as e:  # noqa: BLE001
    print("EPMC FAIL:", type(e).__name__, e)
