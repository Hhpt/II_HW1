# Дамп аннотаций отобранных первичных кандидатов по трансцитозу Aβ
# (ручной список после просмотра заголовков) для решения об включении.
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ASSETS = Path(__file__).resolve().parent

PICK = ["35233527", "18289866", "20630619", "26005850", "29383689",
        "30103329", "9710442", "22293988", "16354907", "20858979",
        "20954006", "25451130", "30041013", "33303699", "7479757",
        "15294142", "33246059", "23249146"]

by_id = {}
for fname in ("candidates_scored.json", "epmc_extra.json"):
    for r in json.loads((ASSETS / fname).read_text(encoding="utf-8")):
        by_id.setdefault(str(r.get("pmid", "")), r)

out = []
for p in PICK:
    r = by_id.get(p)
    if not r:
        out.append(f"== PMID {p}: NOT FOUND ==")
        continue
    out.append(f"== PMID {p} | {r.get('year')} | {r.get('title', '')} | "
               f"{r.get('journal', '')}")
    out.append(re.sub(r"\s+", " ", r.get("abstract", "") or "(нет аннотации)")[:2400])
    out.append("")
(ASSETS / "transcytosis_picked.txt").write_text("\n".join(out),
                                                 encoding="utf-8")
print("dumped", sum(1 for p in PICK if p in by_id), "/", len(PICK))
