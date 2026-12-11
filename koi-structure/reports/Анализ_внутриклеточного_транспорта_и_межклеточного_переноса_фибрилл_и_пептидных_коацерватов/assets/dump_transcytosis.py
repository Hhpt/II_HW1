# Дамп аннотаций кандидатов по трансцитозу, прошедших объектный фильтр
# (Aβ/амилоид, не доставка антител/наночастиц, не PK), для ручного скрининга.
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ASSETS = Path(__file__).resolve().parent

BAD = ["antibody", "nanocarrier", "nanoparticle", "single domain",
       "pharmacokinetic", "molecular shuttle", "drug delivery",
       "therapeutic antibody", "gene delivery", "neprilysin",
       "biomarker", "cohort", "review", "correction", "abstract supplement",
       "affinity", "penetrat", "ldl", "high-density", "lipoprotein",
       "histidine-rich protein", "pomegranate", "flurbiprofen", "simvastatin",
       "spytac", "hydroxyapatite", "peph3", "imaging agent", "radionuclide"]
OBJ = ["amyloid", "aβ", "abeta", "amyloid-beta", "amyloid beta", "aβ1", "app",
       "prion", "tau"]

rows = json.loads((ASSETS / "candidates_scored.json").read_text(encoding="utf-8"))
epmc = json.loads((ASSETS / "epmc_extra.json").read_text(encoding="utf-8"))
in_table = set()
table = json.loads((ASSETS / "tableA.json").read_text(encoding="utf-8"))
in_table = {r["pmid"] for r in table}

seen = set()
cands = []
for src in (rows, epmc):
    for r in src:
        pmid = str(r.get("pmid", ""))
        if not pmid.isdigit() or pmid in seen or pmid in in_table:
            continue
        tl = (r.get("title", "") + " " + r.get("abstract", "")).lower()
        if "transcytosis" not in tl and "transcytose" not in tl:
            continue
        if not any(o in tl for o in OBJ):
            continue
        if any(b in r.get("title", "").lower() for b in BAD):
            continue
        seen.add(pmid)
        cands.append(r)

cands.sort(key=lambda x: -float(x.get("score", 0) or 0))
out = []
for r in cands:
    out.append(f"== PMID {r.get('pmid')} | {r.get('year')} | "
               f"{r.get('title', '')}")
    out.append(re.sub(r"\s+", " ", r.get("abstract", "") or "")[:2200])
    out.append("")
(ASSETS / "transcytosis_review.txt").write_text("\n".join(out),
                                                 encoding="utf-8")
print("candidates dumped:", len(cands))
for r in cands:
    print(" ", r.get("pmid"), r.get("year"), r.get("title", "")[:100])
