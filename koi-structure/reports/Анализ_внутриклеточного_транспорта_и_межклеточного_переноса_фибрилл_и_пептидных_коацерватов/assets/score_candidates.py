# Скоринг кандидатов: сильные сигналы процесса (в заголовке — вес 3,
# в аннотации — вес 1); отсечение по порогу для передачи на абстрактный
# скрининг. Сохраняет candidates_scored.json/tsv.
import json
import re
from pathlib import Path

ASSETS = Path(__file__).resolve().parent

STRONG_TITLE = [
    "transcytosis", "tunneling nanotube", "tunnel-like nanotube",
    "exosome", "extracellular vesicle", "microvesicle", "ectosome",
    "intercellular transfer", "cell-to-cell transfer", "cell-to-cell spread",
    "intercellular spread", "coacervate", "exocytosis", "lysosomal",
    "lysosome", "trafficking", "intracellular fate", "intracellular transport",
    "intracellular localization", "intracellular localisation",
    "transfer to", "spread to", "secretion", "release",
]
STRONG_ABS = [
    "transcytosis", "tunneling nanotube", "tunnel-like nanotube",
    "extracellular vesicle", "exosome", "exosomal", "microvesicle",
    "intercellular transfer", "cell-to-cell transfer", "cell-to-cell spread",
    "intercellular spread", "donor", "recipient", "neighboring cell",
    "neighbouring cell", "coacervate", "lysosom", "endosom-lysosom",
    "exocytosis", "intracellular trafficking", "intracellular fate",
    "intracellular transport", "intracellular localization",
    "transfer to", "spread to", "propagat", "release", "secreted",
]
WEAK_ABS = ["endosom", "trafficking", "lysosom", "clearance", "degradation",
            "autophag", "secretion", "spread", "propagation", "exocytosis",
            "intracellular", "localization", "localisation", "fate"]


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def main():
    data = json.loads((ASSETS / "search_results.json").read_text(encoding="utf-8"))
    rows = []
    for r in data["records"]:
        title = clean(r.get("title", ""))
        abstract = clean(r.get("abstract", ""))
        tl, al = title.lower(), abstract.lower()
        if any(k in tl for k in ("review", "meta-analysis", "in silico",
                                 "molecular dynamics", "perspective",
                                 "editorial", "protocol")):
            continue
        score = 0
        score += 3 * sum(1 for k in STRONG_TITLE if k in tl)
        score += 1 * sum(1 for k in STRONG_ABS if k in al)
        score += 0.3 * sum(1 for k in WEAK_ABS if k in al)
        obj = any(k in tl or k in al for k in
                  ("amyloid", "fibril", "tau", "synuclein", "prion", "prp",
                   "iapp", "amylin", "sod1", "huntingtin", "coacervate",
                   "aggregate", "peptide"))
        if not obj:
            continue
        rows.append({**r, "score": round(score, 1)})
    rows.sort(key=lambda x: (-x["score"], x.get("year") or ""), reverse=False)
    rows.sort(key=lambda x: -x["score"])

    for thr in (8, 10, 12, 15, 20):
        print(f"score>={thr}: {sum(1 for r in rows if r['score'] >= thr)}")

    (ASSETS / "candidates_scored.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = ["idx\tscore\tpmid\tyear\tjournal\ttitle"]
    for i, r in enumerate(rows, 1):
        lines.append("\t".join([str(i), str(r["score"]), str(r.get("pmid", "")),
                                str(r.get("year", "")),
                                clean(r.get("journal", ""))[:34],
                                clean(r.get("title", ""))[:150]]))
    (ASSETS / "candidates_scored.tsv").write_text("\n".join(lines), encoding="utf-8")
    print("total scored:", len(rows))


if __name__ == "__main__":
    main()
