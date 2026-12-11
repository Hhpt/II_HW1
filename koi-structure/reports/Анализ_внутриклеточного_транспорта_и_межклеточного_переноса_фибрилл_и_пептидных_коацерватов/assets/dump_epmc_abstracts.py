# Дамп аннотаций для ручного разбора добра Europe PMC (epmc_scored.json).
import json
from pathlib import Path

ASSETS = Path(__file__).resolve().parent
KEEP = ["41820341", "29904030", "40873013", "37935871", "34290084",
        "27424880", "40183375", "43031886", "42973848", "41406219",
        "42293142", "40065324"]

rows = json.loads((ASSETS / "epmc_scored.json").read_text(encoding="utf-8"))
by_id = {str(r["pmid"]): r for r in rows}
out = []
for p in KEEP:
    r = by_id.get(p)
    if not r:
        out.append(f"== PMID {p}: NOT FOUND ==")
        continue
    out.append(f"== PMID {p} | {r.get('year','')} | {r.get('title','')}")
    out.append((r.get("abstract") or "(нет аннотации)")[:2500])
    out.append("")
(ASSETS / "epmc_manual_review.txt").write_text("\n".join(out), encoding="utf-8")
print("written epmc_manual_review.txt, found:",
      sum(1 for p in KEEP if p in by_id), "/", len(KEEP))
