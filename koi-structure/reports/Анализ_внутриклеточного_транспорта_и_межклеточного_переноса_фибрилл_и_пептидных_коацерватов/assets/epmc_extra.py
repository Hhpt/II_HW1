# Доборный проход Europe PMC (Дебаггер: причина 0 hits — фразы в кавычках).
# Без кавычек, слова через AND. Сохраняет epmc_extra.json — записи,
# которых нет в search_results.json по pmid.
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ASSETS = Path(__file__).resolve().parent
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"

QUERIES = [
    "amyloid fibril transcytosis",
    "fibril tunneling nanotubes transfer",
    "peptide coacervate intracellular trafficking",
    "aggregate exosome release neurons",
    "transcytosis amyloid beta peptide",
    "tunneling nanotube prion transfer",
    "tunneling nanotube amyloid fibril",
    "peptide coacervate cellular uptake intracellular",
    "exosome alpha-synuclein release neurons",
    "intercellular transfer amyloid aggregates",
    "amyloid fibril exocytosis macrophage",
    "prion intercellular spread nanotube",
    "amyloid beta endothelial transcytosis brain",
    "alpha-synuclein exosome transfer",
    "lysosome exocytosis amyloid aggregates",
    "amyloid aggregate transfer neighboring cells",
    "peptide coacervate lysosome delivery intracellular fate",
]


def search(term, page_size=100):
    q = urllib.parse.quote(term)
    url = (f"{EPMC}?query={q}&format=json&pageSize={page_size}"
           "&resultType=core")
    req = urllib.request.Request(url, headers={"User-Agent": "koi-research/1.0"})
    with urllib.request.urlopen(req, timeout=45) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def main():
    known = json.loads((ASSETS / "search_results.json").read_text(encoding="utf-8"))
    seen = {str(r.get("pmid", "")) for r in known["records"]}
    extra, per_query = [], {}
    for q in QUERIES:
        try:
            d = search(q)
        except Exception as e:  # noqa: BLE001
            print("FAIL", q, e)
            continue
        res = d.get("resultList", {}).get("result", [])
        new = 0
        for r in res:
            pmid = str(r.get("pmid") or r.get("id") or "")
            if not pmid or pmid in seen:
                continue
            seen.add(pmid)
            new += 1
            extra.append({
                "pmid": pmid,
                "title": r.get("title", ""),
                "journal": r.get("journalTitle", ""),
                "year": str(r.get("pubYear", "")),
                "abstract": (r.get("abstractText", "") or ""),
                "source_queries": [q],
                "source": "europe_pmc",
            })
        per_query[q] = (d.get("hitCount"), new)
        print(f"{q}: hits={d.get('hitCount')} new={new}")
        time.sleep(0.3)
    (ASSETS / "epmc_extra.json").write_text(
        json.dumps(extra, ensure_ascii=False, indent=1), encoding="utf-8")
    print("total new unique:", len(extra))
    for r in extra[:60]:
        print(" ", r["pmid"], r["year"], r["title"][:100])


if __name__ == "__main__":
    main()
