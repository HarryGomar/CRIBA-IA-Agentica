"""Gráficas del reporte, leídas de los resultados guardados.

Uso, desde la carpeta Grants:
    uv run --locked --with matplotlib python docs/reporte/graficas.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
FIG = AQUI / "figuras"
EVALS = RAIZ / "benchmark" / "evals_curso"
PRECIO = {"entrada": 0.25, "salida": 1.50}

TINTA, TEXTO, GRIS, CLARO, LINEA = "#1f232b", "#3b4250", "#6b7280", "#c9d3df", "#e3e7ee"
AZUL, VERDE, NARANJA = "#076bb1", "#0d8160", "#bf5128"

plt.rcParams.update({
    "font.family": "Segoe UI", "font.size": 10, "text.color": TEXTO, "axes.labelcolor": TEXTO,
    "xtick.color": GRIS, "ytick.color": TEXTO, "axes.edgecolor": LINEA, "savefig.dpi": 220,
})


def leer(ruta):
    return json.loads((RAIZ / ruta).read_text(encoding="utf-8"))


def limpio(ax, abajo=False):
    for lado in ("top", "right", "left"):
        ax.spines[lado].set_visible(False)
    ax.spines["bottom"].set_visible(abajo)
    ax.tick_params(length=0)


def aciertos():
    v = leer("benchmark/evidence/blind-final-proof-gemini31-verification.json")
    nombres = ["Reglas fijas", "Un agente", "Tres agentes"]
    claves = ["fixed", "single", "team"]
    colores = [CLARO, "#8fb3d3", AZUL]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.3), gridspec_kw={"width_ratios": [1.6, 1], "wspace": 0.45})
    for ax, datos, maximo, titulo in (
            (a, [v["decisions"][k] for k in claves], 60, "Decisiones correctas, de 60 casos"),
            (b, [v["premature_preparations"][k] for k in claves], 10, "Recomendó preparar algo inelegible")):
        y = range(len(nombres))[::-1]
        ax.barh(list(y), [maximo] * 3, color="#f1f3f7", height=0.62)
        ax.barh(list(y), datos, color=colores if ax is a else [CLARO, NARANJA, CLARO], height=0.62)
        for yi, d in zip(y, datos):
            ax.text(d + maximo * 0.02, yi, str(d), va="center", fontsize=11, fontweight="bold", color=TINTA)
        ax.set_yticks(list(y), nombres if ax is a else ["", "", ""])
        ax.set_xlim(0, maximo * 1.12)
        ax.set_xticks([])
        ax.set_title(titulo, loc="left", fontsize=10, fontweight="bold", color=TINTA, pad=8)
        limpio(ax)
    fig.savefig(FIG / "aciertos.png", bbox_inches="tight")
    plt.close(fig)


def evals():
    casos = leer("benchmark/evals_curso/casos.json")["casos"]
    corridas = [("Corrida 1 · un agente", "corrida-1"), ("Corrida 2 · tres agentes", "corrida-2")]
    fig, ax = plt.subplots(figsize=(7.2, 0.62 * len(corridas) + 0.9))
    for fila, (titulo, n) in enumerate(corridas):
        r = {x["id"]: x for x in leer(f"benchmark/evals_curso/{n}.json")["casos"]}
        y = len(corridas) - 1 - fila
        for i, c in enumerate(casos):
            ok = r[c["id"]]["acierto"]
            ax.scatter(i, y, s=190, color=VERDE if ok else NARANJA, zorder=3)
            ax.text(i, y, "✓" if ok else "✕", ha="center", va="center", color="white", fontsize=8.5, fontweight="bold", fontfamily="DejaVu Sans",
                    zorder=4)
        total = sum(x["acierto"] for x in r.values())
        ax.text(len(casos) - 0.2, y, f"{total}/15", va="center", fontsize=11, fontweight="bold", color=TINTA)
        ax.text(-0.9, y, titulo, va="center", ha="right", fontsize=9.5, color=TINTA)
    for i, c in enumerate(casos):
        ax.text(i, len(corridas) - 0.35, c["id"], ha="center", fontsize=7.5, color=GRIS)
        if c["dificil"]:
            ax.scatter(i, -0.62, s=10, color=GRIS)
    ax.text(-0.9, -0.62, "difícil", va="center", ha="right", fontsize=7.5, color=GRIS)
    ax.set_xlim(-0.6, len(casos) + 0.6)
    ax.set_ylim(-0.9, len(corridas) - 0.1)
    ax.axis("off")
    fig.savefig(FIG / "evals.png", bbox_inches="tight")
    plt.close(fig)


def costos():
    nombre = "corrida-2"
    r = [x for x in leer(f"benchmark/evals_curso/{nombre}.json")["casos"] if len(x["tokens_por_agente"]) > 1]
    n = len(r)
    nombres = {"criba": "CRIBA", "elegibilidad": "Elegibilidad", "oportunidades": "Oportunidades", "revisor": "Revisión"}
    partes = []
    for a in nombres:
        ent = sum(x["tokens_por_agente"].get(a, {}).get("input", 0) for x in r) / n
        sal = sum(x["tokens_por_agente"].get(a, {}).get("output", 0) for x in r) / n
        partes.append((nombres[a], (ent * PRECIO["entrada"] + sal * PRECIO["salida"]) / 1e6))
    total = sum(c for _, c in partes)
    optimista = total * 0.5

    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.6), gridspec_kw={"width_ratios": [1, 1.1], "wspace": 0.8})
    tonos = ["#c9d3df", "#8fb3d3", "#4f8fc4", AZUL]
    y = range(len(partes))[::-1]
    a.barh(list(y), [c * 100 for _, c in partes], color=tonos, height=0.6)
    for yi, (nom, c) in zip(y, partes):
        a.text(c * 100 + 0.02, yi, f"{c * 100:.2f}¢", va="center", fontsize=9.5, color=TINTA)
    a.set_yticks(list(y), [p[0] for p in partes])
    a.set_xticks([])
    a.set_xlim(0, max(c for _, c in partes) * 100 * 1.35)
    a.set_title(f"Por agente: {total * 100:.1f}¢ por consulta", loc="left", fontsize=10, fontweight="bold", color=TINTA)
    limpio(a)

    costos_caso = sorted(x["costo_usd"] * 100 for x in r)
    escenarios = [("Optimista", optimista * 100, VERDE), ("Esperado", total * 100, AZUL),
                  ("Conservador", costos_caso[-1], NARANJA)]
    filas = len(escenarios)
    b.scatter(costos_caso, [filas] * len(costos_caso), s=40, color="#8fb3d3", edgecolor="white", linewidth=0.8,
              zorder=3)
    b.text(max(costos_caso) + 0.08, filas, f"{min(costos_caso):.2f}–{max(costos_caso):.2f}¢", va="center",
           fontsize=9, color=TINTA)
    for k, (nombre, valor, color) in enumerate(escenarios):
        y = filas - 1 - k
        b.barh(y, valor, color=color, height=0.55)
        b.text(valor + 0.08, y, f"{valor:.2f}¢", va="center", fontsize=9.5, color=TINTA, fontweight="bold")
    b.set_yticks(list(range(filas, -1, -1)), [f"Las {n} medidas", *[e[0] for e in escenarios]])
    b.set_xlim(0, max(costos_caso) * 1.3)
    b.set_xticks([])
    b.set_title("Costo por consulta: medido y escenarios", loc="left", fontsize=10, fontweight="bold", color=TINTA)
    limpio(b)
    fig.savefig(FIG / "costos.png", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    aciertos()
    evals()
    costos()
    print("gráficas en", FIG.relative_to(RAIZ))
