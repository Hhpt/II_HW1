# Сверка таблицы A и матрицы (подзадача §3.1 п.4). Независимо пересчитывает
# из tableA.json: полноту ячеек по сопоставимым строкам, доли «прямое» по
# столбцам (на одних и тех же процессах), бейзлайн и корректность полей.
# Печатает PASS/FAIL по каждой проверке; ненулевой код выхода при FAIL.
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
RANK = {l: i for i, l in enumerate(LEVELS)}
TYPES = ["фибрилла", "коацерват"]

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""))
    if not ok:
        fails.append(name)


def main():
    rows = json.loads((ASSETS / "tableA.json").read_text(encoding="utf-8"))
    saved = json.loads((ASSETS / "matrix.json").read_text(encoding="utf-8"))
    matrix, sh = saved["matrix"], saved["shares"]

    # 1. поля в допустимых значениях
    bad_lvl = [r["pmid"] for r in rows if r["evidence_level"] not in LEVELS]
    check("уровни только прямое/косвенное/предположение", not bad_lvl, str(bad_lvl))
    bad_proc = [r["pmid"] for r in rows
                if any(p not in PROCESSES for p in r["processes"])]
    check("процессы из списка §2", not bad_proc, str(bad_proc))
    bad_type = [r["pmid"] for r in rows if r["object_type"] not in TYPES]
    check("типы только фибрилла/коацерват", not bad_type, str(bad_type))
    empty = [r["pmid"] for r in rows if not r["processes"]]
    check("у каждой работы есть хотя бы один процесс", not empty, str(empty))
    dup = len(rows) - len({r["pmid"] for r in rows})
    check("нет дубликатов pmid", dup == 0, str(dup))

    # 2. матрица пересчитывается из строк
    recompute = {}
    for p in PROCESSES:
        recompute[p] = {}
        for t in TYPES:
            cell = [r for r in rows if p in r["processes"]
                    and r["object_type"] == t]
            recompute[p][t] = {
                "level": (min(cell, key=lambda r: RANK[r["evidence_level"]])
                          ["evidence_level"] if cell else None),
                "n": len(cell),
            }
    mism = []
    for p in PROCESSES:
        for t in TYPES:
            a, b = matrix[p][t], recompute[p][t]
            if a["level"] != b["level"] or a["n"] != b["n"]:
                mism.append(f"{p}|{t}: saved={a['level']}/{a['n']} "
                            f"re={b['level']}/{b['n']}")
    check("матрица совпадает с пересчётом из строк", not mism, "; ".join(mism))

    # 3. сопоставимые строки и полнота ячеек
    comparable = [p for p in PROCESSES if all(recompute[p][t]["n"] > 0
                                              for t in TYPES)]
    check("все ячейки по сопоставимым строкам заполнены",
          all(recompute[p][t]["level"] for p in comparable for t in TYPES),
          f"сопоставимых строк: {len(comparable)}")
    check("список сопоставимых строк в matrix.json совпадает",
          sh["comparable_rows"] == comparable,
          f"saved={sh['comparable_rows']} re={comparable}")

    # 4. доли считаются по одним и тем же процессам
    for t in TYPES:
        direct = sum(1 for p in comparable
                     if recompute[p][t]["level"] == "прямое")
        expect = round(direct / len(comparable), 3) if comparable else None
        check(f"доля «прямое» ({t}) по сопоставимым строкам",
              sh[t]["share_rows"] == expect,
              f"saved={sh[t]['share_rows']} expect={expect} "
              f"({direct}/{len(comparable)})")
    # оба столбца — по одному и тому же набору процессов
    check("столбцы считаются по одним и тем же процессам",
          sh["n_comparable"] == len(comparable),
          f"n_comparable={sh['n_comparable']}")

    # 5. бейзлайн §2 — все работы одной группой
    n_all = len(rows)
    n_dir = sum(1 for r in rows if r["evidence_level"] == "прямое")
    check("бейзлайн = все работы одной группой",
          sh["baseline"]["works_total"] == n_all
          and sh["baseline"]["works_direct"] == n_dir
          and sh["baseline"]["share"] == round(n_dir / n_all, 3),
          f"{n_dir}/{n_all} = {round(n_dir / n_all, 3)}")

    # 6. объём ожиданий 30–80
    check("объём таблицы A в ожидаемых 30–80", 30 <= n_all <= 80, str(n_all))

    print()
    print("ИТОГ:", "ALL PASS" if not fails else f"FAILS: {fails}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
