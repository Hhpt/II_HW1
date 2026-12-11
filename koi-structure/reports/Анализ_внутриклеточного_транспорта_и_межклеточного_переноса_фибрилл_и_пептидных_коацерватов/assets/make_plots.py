# Графики по плану из §3.1 отчёта c-dc3a4b3b. Вход: tableA.json, matrix.json.
# Выход (в этот же каталог assets/):
#   evidence_by_process.png     — №1: уровень доказательства по процессам и типам
#   direct_share_comparable.png — №2: доля «прямое» по сопоставимым строкам
#   confirmation_methods.png    — №3: способы подтверждения (диагностика отбора)
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ASSETS = Path(__file__).resolve().parent

PROCESSES_SHORT = {
    "внутриклеточная локализация и перемещение": "локализация\nи перемещение",
    "эндосомально-лизосомальная маршрутизация": "эндосомально-\nлизосомальная",
    "трансцитоз": "трансцитоз",
    "межклеточный перенос через TNT": "перенос\nчерез TNT",
    "межклеточный перенос другими путями": "перенос\nдругими путями",
    "другие описанные процессы": "другие\nпроцессы",
}
LEVEL_COLORS = {"прямое": "#2e8b57", "косвенное": "#e6a817",
                "предположение": "#c9c9c9"}
TYPES = ["фибрилла", "коацерват"]
TYPE_LABELS = {"фибрилла": "фибрилы", "коацерват": "пептидные коацерваты"}


def plot_evidence(rows, matrix, processes):
    fig, axes = plt.subplots(1, 2, figsize=(14, 6), sharey=True)
    for ax, t in zip(axes, TYPES):
        levels = ["прямое", "косвенное", "предположение"]
        bottoms = [0] * len(processes)
        for lvl in levels:
            vals = []
            for p in processes:
                cell = matrix[p][t]
                if cell["level"] is None:
                    vals.append(0)
                    continue
                # число работ уровня lvl в строке
                n = sum(1 for r in rows
                        if r["object_type"] == t and p in r["processes"]
                        and r["evidence_level"] == lvl)
                vals.append(n)
            ax.bar(range(len(processes)), vals, bottom=bottoms,
                   color=LEVEL_COLORS[lvl], label=lvl, edgecolor="white")
            bottoms = [b + v for b, v in zip(bottoms, vals)]
        ax.set_xticks(range(len(processes)))
        ax.set_xticklabels([PROCESSES_SHORT[p] for p in processes],
                           fontsize=8)
        ax.set_title(TYPE_LABELS[t], fontsize=11)
        ax.set_ylabel("число работ" if t == TYPES[0] else "")
        ax.grid(axis="y", alpha=0.3)
    axes[0].legend(fontsize=9, loc="upper right")
    fig.suptitle("Уровень доказательства по процессам дальнейшей судьбы объектов "
                 "(источник: таблица A, n=%d)" % len(rows), fontsize=12)
    fig.tight_layout()
    fig.savefig(ASSETS / "evidence_by_process.png", dpi=140)
    plt.close(fig)


def plot_share(sh):
    fig, ax = plt.subplots(figsize=(7, 5.5))
    types = TYPES
    vals = [sh[t]["share_rows"] for t in types]
    bars = ax.bar([TYPE_LABELS[t] for t in types], vals,
                  color=["#2e8b57", "#c0504d"], edgecolor="black", width=0.5)
    for b, t in zip(bars, types):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.02,
                f"{sh[t]['share_rows']:.2f}\n({sh[t]['direct_rows']}/{sh['n_comparable']} строк)",
                ha="center", va="bottom", fontsize=10)
    ax.set_ylim(0, 1.25)
    ax.set_ylabel("доля ячеек «прямое» по сопоставимым строкам, 0–1")
    ax.set_title("Доля прямых доказательств по сопоставимым строкам\n"
                 "(матрица процесс × тип агрегата, n=%d строк)"
                 % sh["n_comparable"], fontsize=11)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(ASSETS / "direct_share_comparable.png", dpi=140)
    plt.close(fig)


def plot_confirmation(rows):
    fig, ax = plt.subplots(figsize=(8, 5.5))
    letters = ["Г", "И", "В"]
    labels = {"Г": "генетическое\nвыключение", "И": "ингибиторный\nанализ",
              "В": "визуализация"}
    width = 0.38
    xs = range(len(letters))
    for i, t in enumerate(TYPES):
        vals = [sum(1 for r in rows if r["object_type"] == t
                    and L in r["confirmation"]) for L in letters]
        pos = [x + (i - 0.5) * width for x in xs]
        ax.bar(pos, vals, width=width, label=TYPE_LABELS[t],
               color=["#4f81bd", "#c0504d"][i], edgecolor="black")
    ax.set_xticks(list(xs))
    ax.set_xticklabels([labels[L] for L in letters])
    ax.set_ylabel("число работ (работа может давать несколько столбцов)")
    ax.set_title("Способы подтверждения процесса в отборе (диагностика отбора)",
                 fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(ASSETS / "confirmation_methods.png", dpi=140)
    plt.close(fig)


def main():
    rows = json.loads((ASSETS / "tableA.json").read_text(encoding="utf-8"))
    m = json.loads((ASSETS / "matrix.json").read_text(encoding="utf-8"))
    matrix, sh = m["matrix"], m["shares"]
    processes = [p for p in PROCESSES_SHORT
                 if any(matrix[p][t]["n"] for t in TYPES)]
    plot_evidence(rows, matrix, processes)
    plot_share(sh)
    plot_confirmation(rows)
    print("plots written:", len(processes), "process rows;",
          len(rows), "table A rows")


if __name__ == "__main__":
    main()
