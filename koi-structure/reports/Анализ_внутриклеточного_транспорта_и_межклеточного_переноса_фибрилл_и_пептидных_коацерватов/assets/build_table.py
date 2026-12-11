# Сборка таблицы A и матрицы «процесс × тип агрегата × уровень доказательства»
# из screened_1..4.json + epmc_includes.json. Нормализует поля, дедуплицирует
# по pmid, считает матрицу, доли по сопоставимым строкам и бейзлайн §2.
# Пишет: tableA.json, tableA.md, matrix.json; печатает сводку (utf-8).
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ASSETS = Path(__file__).resolve().parent

PROCESSES = [
    "внутриклеточная локализация и перемещение",
    "эндосомально-лизосомальная маршрутизация",
    "трансцитоз",
    "межклеточный перенос через TNT",
    "межклеточный перенос другими путями",
    "другие описанные процессы",
]
LEVELS = ["прямое", "косвенное", "предположение"]
LEVEL_RANK = {l: i for i, l in enumerate(LEVELS)}  # меньше = лучше
TYPES = ["фибрилла", "коацерват"]

PROC_ALIASES = {
    "внутриклеточная локализация и перемещение": "внутриклеточная локализация и перемещение",
    "локализация": "внутриклеточная локализация и перемещение",
    "эндосомально-лизосомальная маршрутизация": "эндосомально-лизосомальная маршрутизация",
    "эндосомально-лизосомальный путь": "эндосомально-лизосомальная маршрутизация",
    "лизосомальная маршрутизация": "эндосомально-лизосомальная маршрутизация",
    "трансцитоз": "трансцитоз",
    "межклеточный перенос через tnt": "межклеточный перенос через TNT",
    "межклеточный перенос через TNT": "межклеточный перенос через TNT",
    "tnt": "межклеточный перенос через TNT",
    "межклеточный перенос другими путями": "межклеточный перенос другими путями",
    "межклеточный перенос (экзосомы/везикулы, контакты)": "межклеточный перенос другими путями",
    "экзосомы": "межклеточный перенос другими путями",
    "другие описанные процессы": "другие описанные процессы",
}


def norm_conf(v):
    if isinstance(v, list):
        out = []
        for x in v:
            x = str(x).strip().upper().replace("К", "К")
            for letter in ("Г", "И", "В"):
                if letter in x:
                    out.append(letter)
        return sorted(set(out), key=lambda z: "ГИВ".index(z))
    s = str(v or "").upper()
    return sorted({c for c in ("Г", "И", "В") if c in s},
                  key=lambda z: "ГИВ".index(z))


def norm_processes(v):
    out = []
    for x in (v if isinstance(v, list) else [v]):
        key = str(x).strip()
        canon = PROC_ALIASES.get(key) or PROC_ALIASES.get(key.lower())
        if canon and canon not in out:
            out.append(canon)
    return out


def norm_level(v):
    s = str(v or "").strip().lower()
    for l in LEVELS:
        if l in s:
            return l
    if "direct" in s:
        return "прямое"
    if "indirect" in s:
        return "косвенное"
    if "hypoth" in s:
        return "предположение"
    return "косвенное"  # по правилу «при сомнении — косвенное»


def norm_type(v):
    s = str(v or "").lower()
    if "коацерват" in s or "coacervate" in s:
        return "коацерват"
    return "фибрилла"


def load_rows():
    rows = []
    for i in range(1, 5):
        p = ASSETS / f"screened_{i}.json"
        if not p.exists():
            print("WARN missing", p.name)
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        for r in d.get("included", []):
            r["_chunk"] = i
            r["_source"] = "pubmed"
            rows.append(r)
        print(f"screened_{i}.json: included={len(d.get('included', []))} "
              f"excluded={len(d.get('excluded', []))}")
    p = ASSETS / "epmc_includes.json"
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        for r in d.get("included", []):
            r["_chunk"] = "epmc"
            r["_source"] = r.get("source", "europe_pmc")
            rows.append(r)
        print(f"epmc_includes.json: included={len(d.get('included', []))}")
    p = ASSETS / "transcytosis_includes.json"
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        for r in d.get("included", []):
            r["_chunk"] = "transcytosis"
            r["_source"] = r.get("source", "pubmed")
            rows.append(r)
        print(f"transcytosis_includes.json: included={len(d.get('included', []))}")
    return rows


def normalize(r):
    return {
        "pmid": str(r.get("pmid", "")).strip(),
        "title": str(r.get("title", "")).strip(),
        "journal": str(r.get("journal", "")).strip(),
        "year": str(r.get("year", "")).strip(),
        "object_type": norm_type(r.get("object_type")),
        "object_detail": str(r.get("object_detail", "")).strip(),
        "cell_model": str(r.get("cell_model", "")).strip(),
        "processes": norm_processes(r.get("processes")),
        "confirmation": norm_conf(r.get("confirmation")),
        "inhibitors_targets": str(r.get("inhibitors_targets", "")).strip(),
        "evidence_level": norm_level(r.get("evidence_level")),
        "route_overlap": bool(r.get("route_overlap", False)),
        "lab_independence": str(r.get("lab_independence", "")).strip(),
        "quote": str(r.get("quote", "")).strip(),
        "source": r.get("_source", "pubmed"),
        "chunk": r.get("_chunk"),
    }


def build_matrix(rows):
    matrix = {}
    for proc in PROCESSES:
        matrix[proc] = {}
        for t in TYPES:
            cell_rows = [r for r in rows
                         if proc in r["processes"] and r["object_type"] == t]
            if not cell_rows:
                matrix[proc][t] = {"level": None, "n": 0, "n_direct": 0,
                                   "pmids": []}
                continue
            best = min(cell_rows, key=lambda r: LEVEL_RANK[r["evidence_level"]])
            matrix[proc][t] = {
                "level": best["evidence_level"],
                "n": len(cell_rows),
                "n_direct": sum(1 for r in cell_rows
                                if r["evidence_level"] == "прямое"),
                "pmids": [r["pmid"] for r in cell_rows],
            }
    return matrix


def shares(matrix, rows):
    comparable = [p for p in PROCESSES
                  if matrix[p]["фибрилла"]["n"] > 0
                  and matrix[p]["коацерват"]["n"] > 0]
    out = {"comparable_rows": comparable, "n_comparable": len(comparable)}
    for t in TYPES:
        direct = sum(1 for p in comparable if matrix[p][t]["level"] == "прямое")
        out[t] = {
            "direct_rows": direct,
            "share_rows": round(direct / len(comparable), 3) if comparable else None,
            "works_total": sum(1 for r in rows if r["object_type"] == t),
            "works_direct": sum(1 for r in rows if r["object_type"] == t
                                and r["evidence_level"] == "прямое"),
        }
        out[t]["share_works"] = round(
            out[t]["works_direct"] / out[t]["works_total"], 3) \
            if out[t]["works_total"] else None
    n_all = len(rows)
    n_dir = sum(1 for r in rows if r["evidence_level"] == "прямое")
    out["baseline"] = {
        "works_total": n_all, "works_direct": n_dir,
        "share": round(n_dir / n_all, 3) if n_all else None,
        "levels": {l: sum(1 for r in rows if r["evidence_level"] == l)
                   for l in LEVELS},
    }
    return out


def to_md_table(rows):
    lines = ["| № | Работа | Объект | Клеточная модель | Процесс(ы) | Подтв. | "
             "Ингибиторы / мишени | Уровень | Пересечение |",
             "|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        work = f"PMID {r['pmid']}; {r['title']} {r['journal']}. {r['year']}"
        procs = "; ".join(r["processes"])
        conf = "+".join(r["confirmation"]) or "—"
        lvl = f"**{r['evidence_level']}**"
        ov = "да" if r["route_overlap"] else "нет"
        lines.append("| " + " | ".join([
            str(i), work, f"{r['object_type']}: {r['object_detail']}",
            r["cell_model"], procs, conf, r["inhibitors_targets"], lvl, ov,
        ]) + " |")
    return "\n".join(lines)


def main():
    rows = [normalize(r) for r in load_rows()]
    seen, uniq = set(), []
    for r in rows:
        if not r["pmid"] or r["pmid"] in seen:
            continue
        seen.add(r["pmid"])
        uniq.append(r)
    # порядок: сначала коацерваты (их мало), потом по году
    uniq.sort(key=lambda r: (0 if r["object_type"] == "коацерват" else 1,
                             r["year"]), reverse=False)
    rows = uniq

    matrix = build_matrix(rows)
    sh = shares(matrix, rows)

    (ASSETS / "tableA.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    (ASSETS / "tableA.md").write_text(to_md_table(rows), encoding="utf-8")
    (ASSETS / "matrix.json").write_text(
        json.dumps({"matrix": matrix, "shares": sh}, ensure_ascii=False,
                   indent=1), encoding="utf-8")

    print("=== table A rows:", len(rows))
    for t in TYPES:
        n = sum(1 for r in rows if r["object_type"] == t)
        print(f"  {t}: {n}")
    print("levels:", sh["baseline"]["levels"])
    print("comparable rows:", sh["n_comparable"], sh["comparable_rows"])
    for t in TYPES:
        print(f"  {t}: direct_rows {sh[t]['direct_rows']}/{sh['n_comparable']}"
              f" = {sh[t]['share_rows']}; works {sh[t]['works_direct']}/"
              f"{sh[t]['works_total']} = {sh[t]['share_works']}")
    print("baseline:", sh["baseline"])
    print("=== matrix")
    for p in PROCESSES:
        a, b = matrix[p]["фибрилла"], matrix[p]["коацерват"]
        print(f"  {p}: фибрилы={a['level']} n={a['n']} | "
              f"коацерваты={b['level']} n={b['n']}")


if __name__ == "__main__":
    main()
