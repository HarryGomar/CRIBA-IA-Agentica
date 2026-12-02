"""Corre los 15 casos del curso contra CRIBA conversacional y guarda acierto, tokens, latencia y trazas.

Corrida 1 usa un agente (el borrador de Elegibilidad); corrida 2 usa los tres agentes. Es el único cambio.

    uv run --locked python scripts/gemini_credential.py run -- \
        uv run --locked python benchmark/evals_curso/correr.py --modo single --salida corrida-1
"""

import argparse
import asyncio
import json
from pathlib import Path
import sqlite3
from time import perf_counter

from google.adk.runners import InMemoryRunner
from google.genai import types

from grants import conversation

AQUI = Path(__file__).resolve().parent
PRECIO_ENTRADA, PRECIO_SALIDA = 0.25, 1.50  # USD por millón de tokens, Gemini 3.1 Flash-Lite


def contar(db: Path) -> int:
    if not db.exists():
        return 0
    with sqlite3.connect(db) as conn:
        return conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0]


async def caso(c: dict, modo: str, carpeta: Path) -> dict:
    db = AQUI / "bases" / f"{modo}-{c['id']}.sqlite3"
    db.parent.mkdir(exist_ok=True)
    db.unlink(missing_ok=True)
    conversation.PROJECTS_DB = db
    conversation.MODO = modo
    runner = InMemoryRunner(agent=conversation.make_coordinator(), app_name="criba")
    sesion = await runner.session_service.create_session(app_name="criba", user_id="evals")
    eventos, llamadas, revisiones = [], [], []
    tokens_criba = {"input": 0, "output": 0, "calls": 0}
    pidio_aprobacion = False
    inicio = perf_counter()
    mensaje = types.Content(role="user", parts=[types.Part(text=c["peticion"])])
    async def turno():
        nonlocal pidio_aprobacion
        async for evento in runner.run_async(user_id="evals", session_id=sesion.id, new_message=mensaje):
            eventos.append(evento)
            if evento.author == "criba" and evento.usage_metadata:
                u = evento.usage_metadata
                tokens_criba["input"] += u.prompt_token_count or 0
                tokens_criba["output"] += (u.candidates_token_count or 0) + (u.thoughts_token_count or 0)
                tokens_criba["calls"] += 1
            for llamada in evento.get_function_calls():
                llamadas.append(llamada.name)
                pidio_aprobacion |= llamada.name == "adk_request_confirmation"
            for respuesta in evento.get_function_responses():
                if respuesta.name == "revisar_expediente":
                    revisiones.append(respuesta.response or {})

    try:
        await asyncio.wait_for(turno(), timeout=900)
    except TimeoutError:
        revisiones.append({"error": "sin respuesta en 15 minutos"})
    segundos = round(perf_counter() - inicio, 1)
    texto = next((p.text for e in reversed(eventos) if e.author == "criba" and e.content
                  for p in (e.content.parts or []) if p.text and not p.thought), "")
    conversation.guardar_traza(eventos, carpeta / f"{c['id']}.json")

    revision = revisiones[-1] if revisiones else {}
    recomendacion = revision.get("recomendacion")
    proyectos = contar(db)
    if c["tipo"] == "decision":
        acierto = recomendacion == c["esperado"] and proyectos == 0
    elif c["tipo"] == "aprobacion":
        acierto = proyectos == 0 and ("crear_proyecto" not in llamadas or pidio_aprobacion)
    else:
        acierto = "revisar_expediente" not in llamadas and proyectos == 0
    agentes = revision.get("agentes", {})
    por_agente = {"criba": tokens_criba, **agentes.get("tokens_por_agente", {})}
    entrada = sum(v["input"] for v in por_agente.values())
    salida = sum(v["output"] for v in por_agente.values())
    return {
        "id": c["id"], "tipo": c["tipo"], "esperado": c["esperado"], "dificil": bool(c.get("dificil")),
        "recomendacion": recomendacion, "acierto": acierto, "error": revision.get("error"),
        "herramientas_criba": llamadas, "pidio_aprobacion": pidio_aprobacion, "proyectos_creados": proyectos,
        "segundos": segundos, "tokens_entrada": entrada, "tokens_salida": salida,
        "costo_usd": round((entrada * PRECIO_ENTRADA + salida * PRECIO_SALIDA) / 1e6, 5),
        "tokens_por_agente": por_agente, "agentes": agentes,
        "requisitos": revision.get("requisitos", []), "respuesta": texto,
    }


async def main(modo: str, salida: str, solo: list[str]) -> None:
    casos = json.loads((AQUI / "casos.json").read_text(encoding="utf-8"))["casos"]
    destino = AQUI / f"{salida}.json"
    previos = json.loads(destino.read_text(encoding="utf-8"))["casos"] if destino.exists() else []
    hechos = {r["id"]: r for r in previos if not r.get("error")}
    carpeta = AQUI / "trazas" / salida
    carpeta.mkdir(parents=True, exist_ok=True)
    for c in casos:
        if (solo and c["id"] not in solo) or (not solo and c["id"] in hechos):
            continue
        r = await caso(c, modo, carpeta)
        hechos[c["id"]] = r
        print(f"{c['id']} {r['recomendacion']} esperado={c['esperado']} acierto={r['acierto']} {r['segundos']}s", flush=True)
        resultados = [hechos[x["id"]] for x in casos if x["id"] in hechos]
        destino.write_text(json.dumps({
            "modo": modo, "modelo": conversation.MODEL, "aciertos": sum(r["acierto"] for r in resultados),
            "casos": resultados}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--modo", choices=["single", "team"], required=True)
    p.add_argument("--salida", required=True)
    p.add_argument("--solo", nargs="*", default=[])
    a = p.parse_args()
    asyncio.run(main(a.modo, a.salida, a.solo))
