# Поиск первичных работ по карточке c-dc3a4b3b (PubMed + Europe PMC).
# Сохраняет search_results.json (pmid/title/journal/year/abstract/source_queries)
# в каталог assets рядом со скриптом. Без API-ключа NCBI: паузы ~0.4 c.
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ASSETS = Path(__file__).resolve().parent
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"

QUERIES = [
    # запросы из §3.1 отчёта
    "amyloid fibril transcytosis",
    "fibril tunneling nanotubes transfer",
    "peptide coacervate intracellular trafficking",
    "aggregate exosome release neurons",
    # уточняющие запросы
    "transcytosis amyloid beta peptide",
    "tunneling nanotube prion transfer",
    "tunneling nanotube amyloid fibril",
    "peptide coacervate cellular uptake intracellular",
    "coacervate endocytosis intracellular fate",
    "exosome alpha-synuclein release neurons",
    "exosomal release tau amyloid",
    "intercellular transfer amyloid aggregates",
    "amyloid fibril exocytosis macrophage",
    "prion intercellular spread nanotube",
    "amyloid beta endothelial transcytosis brain",
    "alpha-synuclein exosome transfer",
    "lysosome exocytosis amyloid aggregates",
    "amyloid aggregate transfer neighboring cells",
    "heparan sulfate proteoglycan amyloid propagation internalization",
    "peptide coacervate lysosome delivery intracellular fate",
]


def http_get(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "koi-research/1.0"})
            with urllib.request.urlopen(req, timeout=45) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2.0 * (i + 1))
    print("FAIL", url[:120], last)
    return None


def pubmed_search(term, retmax=200):
    q = urllib.parse.quote(term)
    url = f"{EUTILS}/esearch.fcgi?db=pubmed&term={q}&retmax={retmax}&retmode=json&sort=relevance"
    raw = http_get(url)
    if not raw:
        return []
    try:
        return json.loads(raw)["esearchresult"]["idlist"]
    except Exception as e:  # noqa: BLE001
        print("parse esearch fail", term, e)
        return []


def pubmed_summaries(pmids):
    out = {}
    for i in range(0, len(pmids), 200):
        chunk = pmids[i:i + 200]
        url = f"{EUTILS}/esummary.fcgi?db=pubmed&id={','.join(chunk)}&retmode=json"
        raw = http_get(url)
        if not raw:
            continue
        try:
            res = json.loads(raw)["result"]
        except Exception as e:  # noqa: BLE001
            print("parse esummary fail", e)
            continue
        for p in chunk:
            r = res.get(p)
            if not r:
                continue
            date = r.get("pubdate", "")
            year = ""
            for tok in date.replace("/", " ").split():
                if tok.isdigit() and len(tok) == 4:
                    year = tok
                    break
            out[p] = {
                "pmid": p,
                "title": r.get("title", ""),
                "journal": r.get("source", ""),
                "year": year or date[:4],
                "pubdate": date,
            }
        time.sleep(0.4)
    return out


def pubmed_abstracts(pmids):
    out = {}
    for i in range(0, len(pmids), 150):
        chunk = pmids[i:i + 150]
        url = f"{EUTILS}/efetch.fcgi?db=pubmed&id={','.join(chunk)}&retmode=xml"
        raw = http_get(url)
        if not raw:
            continue
        out.update(parse_pubmed_xml(raw))
        time.sleep(0.4)
    return out


def parse_pubmed_xml(xml):
    import re
    out = {}
    articles = re.findall(r"<PubmedArticle>(.*?)</PubmedArticle>", xml, re.S)
    for art in articles:
        m_id = re.search(r"<PMID[^>]*>(\d+)</PMID>", art)
        if not m_id:
            continue
        pmid = m_id.group(1)
        abs_parts = re.findall(r"<AbstractText[^>]*>(.*?)</AbstractText>", art, re.S)
        text = " ".join(re.sub(r"<[^>]+>", "", p) for p in abs_parts)
        text = (text.replace("&lt;", "<").replace("&gt;", ">")
                    .replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'"))
        text = re.sub(r"\s+", " ", text).strip()
        out[pmid] = text
    return out


def epmc_search(term, limit=100):
    q = urllib.parse.quote(f'"{term}"')
    url = (f"{EPMC}?query={q}&format=json&pageSize={limit}"
           "&resultType=core&sort=CITED%20desc")
    raw = http_get(url)
    if not raw:
        return []
    try:
        res = json.loads(raw).get("resultList", {}).get("result", [])
    except Exception as e:  # noqa: BLE001
        print("parse epmc fail", term, e)
        return []
    out = []
    for r in res:
        out.append({
            "pmid": r.get("pmid") or r.get("id", ""),
            "title": r.get("title", ""),
            "journal": r.get("journalTitle", ""),
            "year": str(r.get("pubYear", "")),
            "abstract": (r.get("abstractText", "") or "").replace("<p>", " ")
                        .replace("</p>", " ").replace("<h4>", " ").replace("</h4>", " "),
        })
    return out


def main():
    pmid_queries = {}
    for q in QUERIES:
        ids = pubmed_search(q)
        pmid_queries[q] = ids
        print(f"[pubmed] {q}: {len(ids)}")
        time.sleep(0.4)

    all_pmids = sorted({p for ids in pmid_queries.values() for p in ids},
                       key=lambda x: int(x))
    print("unique pmids:", len(all_pmids))

    summaries = pubmed_summaries(all_pmids)
    abstracts = pubmed_abstracts(all_pmids)

    records = []
    for p in all_pmids:
        s = summaries.get(p, {"pmid": p, "title": "", "journal": "", "year": "", "pubdate": ""})
        s["abstract"] = abstracts.get(p, "")
        s["source_queries"] = [q for q, ids in pmid_queries.items() if p in ids]
        s["source"] = "pubmed"
        records.append(s)

    # Europe PMC: отдельный поток, помечаем источником
    epmc_seen = {r["pmid"] for r in records}
    epmc_records = []
    for q in QUERIES:
        for r in epmc_search(q):
            if r["pmid"] and r["pmid"] not in epmc_seen:
                epmc_seen.add(r["pmid"])
                r["source_queries"] = [q]
                r["source"] = "europe_pmc"
                epmc_records.append(r)
        print(f"[epmc] {q}: cumulative unique new {len(epmc_records)}")
        time.sleep(0.3)

    out = {"queries": QUERIES, "records": records + epmc_records}
    path = ASSETS / "search_results.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("saved", path, "records:", len(out["records"]),
          "with_abstract:", sum(1 for r in out["records"] if r.get("abstract")))


if __name__ == "__main__":
    main()
