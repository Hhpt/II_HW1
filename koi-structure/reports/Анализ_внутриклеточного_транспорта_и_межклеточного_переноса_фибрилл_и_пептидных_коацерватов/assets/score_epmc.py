# Скоринг доборных записей Europe PMC (epmc_extra.json) теми же весами,
# что и PubMed-кандидатов; отбор score>=6 и с кавычками-фразами в титуле.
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
OBJ_KW = ("amyloid", "fibril", "tau", "synuclein", "prion", "prp", "iapp",
          "amylin", "sod1", "huntingtin", "coacervate", "aggregate", "peptide")


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def main():
    rows = json.loads((ASSETS / "epmc_extra.json").read_text(encoding="utf-8"))
    keep = []
    for r in rows:
        if not str(r.get("pmid", "")).isdigit():
            continue  # не-MED записи в таблицу A не берём
        title, abstract = clean(r.get("title", "")), clean(r.get("abstract", ""))
        tl, al = title.lower(), abstract.lower()
        if any(k in tl for k in ("review", "meta-analysis", "in silico",
                                 "molecular dynamics", "perspective",
                                 "editorial", "protocol")):
            continue
        if not any(k in tl or k in al for k in OBJ_KW):
            continue
        score = (3 * sum(1 for k in STRONG_TITLE if k in tl)
                 + sum(1 for k in STRONG_ABS if k in al)
                 + 0.3 * sum(1 for k in WEAK_ABS if k in al))
        if score >= 6:
            keep.append({**r, "score": round(score, 1)})
    keep.sort(key=lambda x: -x["score"])
    (ASSETS / "epmc_scored.json").write_text(
        json.dumps(keep, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = ["idx\tscore\tpmid\tyear\tjournal\ttitle"]
    for i, r in enumerate(keep, 1):
        lines.append("\t".join([str(i), str(r["score"]), str(r["pmid"]),
                                str(r.get("year", "")),
                                clean(r.get("journal", ""))[:34],
                                clean(r.get("title", ""))[:150]]))
    (ASSETS / "epmc_scored.tsv").write_text("\n".join(lines), encoding="utf-8")
    print("epmc kept score>=6:", len(keep))
    print("of which coacervate:", sum(
        1 for r in keep if "coacervate" in (r["title"] + r.get("abstract", "")).lower()))


if __name__ == "__main__":
    main()
