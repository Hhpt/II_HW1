# Сбор пула кандидатов на абстрактный скрининг и разбивка на чанки.
# Пул: score>=6 ИЛИ упоминание коацервата/фазового разделения пептидов.
# Чанки chunk_1.json ... chunk_N.json — по ~45 записей, с аннотациями.
import json
from pathlib import Path

ASSETS = Path(__file__).resolve().parent


def has_coacervate(r):
    tl = ((r.get("title") or "") + " " + (r.get("abstract") or "")).lower()
    return ("coacervate" in tl or "phase-separating peptide" in tl
            or "phase-separating peptides" in tl)


def main():
    rows = json.loads((ASSETS / "candidates_scored.json").read_text(encoding="utf-8"))
    pool = [r for r in rows if r["score"] >= 6 or has_coacervate(r)]
    # дедупликация по pmid
    seen, uniq = set(), []
    for r in pool:
        p = str(r.get("pmid", ""))
        if p in seen:
            continue
        seen.add(p)
        uniq.append({
            "pmid": p, "title": r.get("title", ""), "journal": r.get("journal", ""),
            "year": r.get("year", ""), "score": r.get("score", 0),
            "abstract": r.get("abstract", ""),
            "source_queries": r.get("source_queries", []),
        })
    # коацерваты — в первый чанк (их мало, важны)
    uniq.sort(key=lambda r: (0 if has_coacervate(r) else 1, -r["score"]))
    per = 45
    n_chunks = (len(uniq) + per - 1) // per
    for i in range(n_chunks):
        part = uniq[i * per:(i + 1) * per]
        (ASSETS / f"chunk_{i + 1}.json").write_text(
            json.dumps(part, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"chunk_{i + 1}.json: {len(part)} records")
    print("pool:", len(uniq), "chunks:", n_chunks)
    print("coacervate in pool:", sum(1 for r in uniq if has_coacervate(r)))


if __name__ == "__main__":
    main()
