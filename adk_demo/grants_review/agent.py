"""Abre la revisión de un expediente sintético en la interfaz de ADK."""

import json
import os

from grants.agents import ReviewGemini, make_workflow
from grants.corpus import Corpus
from grants.gemini_connection import RequestPacer
from grants.models import ROOT
from grants.research import Research


case = os.environ.get("GRANTS_LAB_CASE", "aba2-unsigned-explanation")
mode = os.environ.get("GRANTS_LAB_MODE", "team")
cases = json.loads((ROOT / "benchmark" / "coverage.json").read_bytes())["cases"]
if case not in cases or mode not in {"single", "team", "triage"}:
    raise ValueError("Selecciona un expediente del benchmark y un modo ADK válido.")
path = ROOT / "data" / "synthetic" / "generated" / f"{case}.json"
research = Research.read(path, Corpus())
if not research.case.synthetic:
    raise ValueError("El laboratorio requiere un expediente sintético.")
model = ReviewGemini(
    model=os.environ.get("GRANTS_LAB_MODEL", "gemini-3.1-flash-lite"),
    request_pacer=RequestPacer(int(os.environ.get("GRANTS_LAB_RPM", "12"))),
)
root_agent = make_workflow(research, path, model, mode, on_model_error=None)
