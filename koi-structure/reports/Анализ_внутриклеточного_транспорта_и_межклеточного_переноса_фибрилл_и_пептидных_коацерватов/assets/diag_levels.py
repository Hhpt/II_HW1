# Диагностика перед сверкой:
# 1) строки таблицы A с подтверждением Г и/или В, но уровнем не «прямое»
#    (кандидаты на переоценку уровня);
# 2) кандидаты PubMed с «transcytosis» в заголовке/аннотации, не прошедшие
#    порог скоринга (вероятный пробел строки «трансцитоз»).
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ASSETS = Path(__file__).resolve().parent

rows = json.loads((ASSETS / "tableA.json").read_text(encoding="utf-8"))

print("=== Г+В, но уровень не «прямое» ===")
for r in rows:
    c = set(r["confirmation"])
    if {"Г", "В"} <= c and r["evidence_level"] != "прямое":
        print(f"PMID {r['pmid']} {r['year']} lvl={r['evidence_level']} "
              f"conf={'+'.join(r['confirmation'])} | {r['title'][:90]}")

print("\n=== есть Г (без В), уровень не «прямое» ===")
for r in rows:
    c = set(r["confirmation"])
    if "Г" in c and "В" not in c and r["evidence_level"] != "прямое":
        print(f"PMID {r['pmid']} {r['year']} conf={'+'.join(r['confirmation'])} "
              f"| {r['title'][:90]}")

print("\n=== текущие «прямое» ===")
for r in rows:
    if r["evidence_level"] == "прямое":
        print(f"PMID {r['pmid']} {r['year']} conf={'+'.join(r['confirmation'])} "
              f"type={r['object_type']} | {r['title'][:90]}")

print("\n=== трансцитоз: все кандидаты PubMed с transcytosis ===")
cand = json.loads((ASSETS / "candidates_scored.json").read_text(encoding="utf-8"))
in_table = {r["pmid"] for r in rows}
tr = []
for r in cand:
    tl = (r.get("title", "") + " " + r.get("abstract", "")).lower()
    if "transcytosis" in tl or "transcytose" in tl:
        tr.append(r)
print("всего с transcytosis в аннотации/титуле:", len(tr))
below = [r for r in tr if r["score"] < 6 and str(r["pmid"]) not in in_table]
print("из них score<6 и не в таблице:", len(below))
for r in sorted(below, key=lambda x: -x["score"])[:40]:
    print(f"  score={r['score']} PMID {r['pmid']} {r['year']} "
          f"| {r['title'][:110]}")
above = [r for r in tr if str(r["pmid"]) in in_table]
print("из таблицы A с transcytosis:", len(above),
      [r["pmid"] for r in above])
