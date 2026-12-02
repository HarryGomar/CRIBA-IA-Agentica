"""Mide la latencia de cada agente del workflow de tres agentes en cinco expedientes de la prueba.

Elegibilidad y Oportunidades arrancan juntos; Revisión arranca cuando terminan los dos. Para cada agente se toma
el momento en que ADK entrega su respuesta (el evento con uso de tokens) contra el inicio del workflow.

    uv run --locked python scripts/gemini_credential.py run -- uv run --locked python scripts/latencia_agentes.py
"""

import json
from pathlib import Path
from statistics import median
from time import perf_counter, sleep

from google.adk.runners import InMemoryRunner

from grants import agents as modulo_traza
from grants.cli import run_review
from grants.conversation import MODEL, _corpus
from grants.models import ROOT

EXPEDIENTES = ["blind24-27", "blind24-44", "blind24-09", "blind24-46", "blind24-06"]
SALIDA = ROOT / "benchmark" / "evals_curso" / "latencia-agentes.json"

marcas: dict[str, float] = {}
original_run = InMemoryRunner.run_async
original_observe = modulo_traza.Trace.observe


def run_medido(self, *args, **kwargs):
    marcas.clear()
    marcas["inicio"] = perf_counter()
    return original_run(self, *args, **kwargs)


def observe_medido(self, event):
    if event.usage_metadata and event.author:
        marcas[event.author] = perf_counter()
    return original_observe(self, event)


def main() -> None:
    InMemoryRunner.run_async = run_medido
    modulo_traza.Trace.observe = observe_medido
    filas = []
    carpeta = ROOT / "benchmark" / "blind_final_proof" / "dossiers"
    for clave in EXPEDIENTES:
        for intento in range(4):  # 429/503 de Gemini: esperar y reintentar
            try:
                run_review(carpeta / f"{clave}.json", _corpus("prueba"), "team", MODEL,
                           compact_packet=True, audit_team=True, proof_audit=True)
                break
            except Exception as exc:
                if intento == 3 or not any(c in str(exc) for c in ("429", "500", "503", "504")):
                    raise
                sleep(30 * (intento + 1))
        inicio = marcas["inicio"]
        el, op, rv = (marcas[k] - inicio for k in ("elegibilidad", "oportunidades", "revisor"))
        fila = {"expediente": clave, "elegibilidad_s": round(el, 1), "oportunidades_s": round(op, 1),
                "revision_s": round(rv - max(el, op), 1), "workflow_s": round(rv, 1)}
        filas.append(fila)
        print(fila, flush=True)
    resumen = {k: median(f[k] for f in filas) for k in ("elegibilidad_s", "oportunidades_s", "revision_s", "workflow_s")}
    SALIDA.write_text(json.dumps({"modelo": MODEL, "casos": filas, "mediana": resumen}, ensure_ascii=False, indent=1),
                      encoding="utf-8")
    print("mediana", resumen)


if __name__ == "__main__":
    main()
