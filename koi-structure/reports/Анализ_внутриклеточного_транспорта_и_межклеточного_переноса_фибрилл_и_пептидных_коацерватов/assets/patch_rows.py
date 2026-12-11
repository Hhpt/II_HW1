# Патч ошибок извлечения в screened_1.json (те же аннотации уже
# верифицированы в отчёте c-995a9974): подтверждение и ингибиторы для
# PMID 39572548, 41738074, 42126794. Плюс журналы для двух записей EPMC
# (запрос к PubMed esummary). Уровень доказательства не меняется
# (ингибиторный анализ без контроля живости = «косвенное»).
import json
import sys
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ASSETS = Path(__file__).resolve().parent

PATCH = {
    "39572548": {
        "confirmation": ["И", "В"],
        "inhibitors_targets": ("EIPA, wortmannin, chlorpromazine (без эффекта), "
                               "methyl-β-циклодекстрин, 4 °C; контроль "
                               "специфичности — трансферрин; контроля живости "
                               "под ингибиторами нет"),
    },
    "41738074": {
        "confirmation": ["И", "В"],
        "inhibitors_targets": ("chloroquine, dynasore, amiloride, "
                               "2-deoxy-D-glucose, cytochalasin B; мишень "
                               "деградации: HER2, EGFR"),
    },
    "42126794": {
        "confirmation": ["И", "В"],
        "inhibitors_targets": ("chlorpromazine, methyl-β-циклодекстрин "
                               "(липидные рафты/клатрин)"),
    },
}

EPMC_JOURNAL = {"41820341": None, "34290084": None}


def fetch_journal(pmid):
    url = (f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
           f"?db=pubmed&id={pmid}&retmode=json")
    req = urllib.request.Request(url, headers={"User-Agent": "koi-research/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read().decode("utf-8", "replace"))
    return d["result"][pmid].get("source", "")


def main():
    # 1. патч screened_1.json
    p = ASSETS / "screened_1.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    n = 0
    for r in d.get("included", []):
        if str(r.get("pmid")) in PATCH:
            r.update(PATCH[str(r["pmid"])])
            r["evidence_level"] = "косвенное"  # подстраховка: без изменений
            n += 1
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"screened_1.json patched: {n}")

    # 2. журналы для записей EPMC
    p = ASSETS / "epmc_includes.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    for r in d.get("included", []):
        pmid = str(r.get("pmid"))
        if pmid in EPMC_JOURNAL:
            try:
                j = fetch_journal(pmid)
                if j:
                    r["journal"] = j
                    print(f"journal[{pmid}] = {j}")
            except Exception as e:  # noqa: BLE001
                print(f"journal fetch fail {pmid}: {e}")
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
