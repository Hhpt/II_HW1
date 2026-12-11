# Предварительный скрининг search_results.json по критериям §3.1:
# включаем записи, где в названии/аннотации есть процесс дальнейшей судьбы
# объекта (трансцитоз, TNT, экзосомы/везикулы, межклеточный перенос,
# лизосомальная маршрутизация, экзоцитоз, внутриклеточная судьба/локализация)
# и объект похож на фибриллы/коацерваты; исключаем обзоры и работы только
# про вход в клетку без прослеживания судьбы.
import json
import re
from pathlib import Path

ASSETS = Path(__file__).resolve().parent

PROCESS_KW = [
    "transcytosis", "transcytose", "tunneling nanotube", "tunnel-like nanotube",
    "extracellular vesicle", "exosome", "exosomal", "microvesicle", "ectosome",
    "intercellular transfer", "intercellular spread", "cell-to-cell transfer",
    "cell-to-cell spread", "neighboring cells", "neighbouring cells",
    "donor cell", "recipient cell", "donor neurons", "recipient neurons",
    "lysosom", "endosom", "endosom-lysosom", "trafficking", "intracellular transport",
    "intracellular fate", "intracellular localization", "intracellular localisation",
    "exocytosis", "exocytose", "secretion", "released", "release",
    "autophag", "phagosome", "clearance", "degradation",
    "spread", "propagation", "spread to", "transfer to",
    "coacervate", "phase separat", "condensate",
    "cellular fate", "after uptake", "post-internalization", "internalization",
]

OBJECT_KW = [
    "amyloid", "fibril", "aβ", "abeta", "amyloid beta", "tau", "α-synuclein",
    "alpha-synuclein", "asyn", "prion", "prp", "iapp", "amylin", "sod1",
    "huntingtin", "polyglutamine", "peptide", "coacervate", "aggregate",
    "protein aggregate", "seeding", "seed", "pff", "preformed fibril",
]

EXCLUDE_TITLE = [
    "review", "meta-analysis", "systematic review", "in silico",
    "molecular dynamics", "simulation", "perspective", "commentary",
    "editorial", "conference abstract", "protocol", "biosensor",
]

ENTRY_ONLY_KW = [
    "uptake mechanism", "internalization mechanism", "entry into cells",
    "cellular uptake of", "endocytosis of", "receptor-mediated uptake",
]


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def main():
    data = json.loads((ASSETS / "search_results.json").read_text(encoding="utf-8"))
    recs = data["records"]
    keep, stats = [], {"total": len(recs), "no_abs": 0, "excl_review": 0,
                       "excl_no_process": 0, "excl_no_object": 0}
    for r in recs:
        title = clean(r.get("title", ""))
        abstract = clean(r.get("abstract", ""))
        tl = (title + " " + abstract).lower()
        t_only = title.lower()
        if not abstract:
            stats["no_abs"] += 1
        if any(k in t_only for k in EXCLUDE_TITLE):
            stats["excl_review"] += 1
            continue
        has_process = any(k in tl for k in PROCESS_KW)
        has_object = any(k in tl for k in OBJECT_KW)
        if not has_process:
            stats["excl_no_process"] += 1
            continue
        if not has_object:
            stats["excl_no_object"] += 1
            continue
        hits_p = sorted({k for k in PROCESS_KW if k in tl})
        hits_o = sorted({k for k in OBJECT_KW if k in tl})
        r2 = dict(r)
        r2["kw_process"] = hits_p
        r2["kw_object"] = hits_o
        keep.append(r2)

    keep.sort(key=lambda x: (x.get("year") or ""), reverse=True)
    (ASSETS / "candidates.json").write_text(
        json.dumps(keep, ensure_ascii=False, indent=1), encoding="utf-8")

    # компактный TSV для чтения: pmid, год, источник, заголовок
    lines = ["idx\tpmid\tyear\tjournal\ttitle\tprocess_kw"]
    for i, r in enumerate(keep, 1):
        lines.append("\t".join([
            str(i), str(r.get("pmid", "")), str(r.get("year", "")),
            clean(r.get("journal", ""))[:40], clean(r.get("title", ""))[:160],
            ",".join(r["kw_process"][:5]),
        ]))
    (ASSETS / "candidates.tsv").write_text("\n".join(lines), encoding="utf-8")
    print("stats:", stats)
    print("candidates kept:", len(keep))
    with_abs = sum(1 for r in keep if r.get("abstract"))
    print("with abstract:", with_abs)


if __name__ == "__main__":
    main()
