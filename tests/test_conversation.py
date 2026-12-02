"""CRIBA conversacional: herramientas de lectura, aprobación obligatoria y escritura segura."""

import json
from pathlib import Path
import tempfile
import unittest

from google.adk.tools import FunctionTool

from grants import conversation
from grants.models import ROOT


class Estado(dict):
    """Imita tool_context.state."""


class Contexto:
    def __init__(self, borradores=None):
        self.state = Estado(borradores=borradores or {})


class ConversationTest(unittest.TestCase):
    def test_crear_proyecto_exige_confirmacion_de_adk(self):
        agente = conversation.make_coordinator()
        crear = [t for t in agente.tools if isinstance(t, FunctionTool) and t.name == "crear_proyecto"]
        self.assertEqual(len(crear), 1)
        self.assertTrue(crear[0]._require_confirmation)
        # Las demás herramientas solo leen y no piden confirmación.
        nombres = {getattr(t, "name", getattr(t, "__name__", "")) for t in agente.tools}
        self.assertEqual(nombres, {"listar_expedientes", "buscar_convocatorias", "buscar_en_grants_gov",
                                   "revisar_expediente", "ver_proyectos", "crear_proyecto"})

    def test_listar_expedientes_filtra_sin_acentos(self):
        resultado = conversation.listar_expedientes("PER SCHOLAS")
        self.assertEqual({e["expediente"] for e in resultado["expedientes"]},
                         {"perscholas-b2s-2027", "perscholas-ndwg-2026"})
        self.assertEqual(conversation.listar_expedientes("banco de alimentos monterrey")["total"], 0)

    def test_buscar_convocatorias_en_el_catalogo(self):
        numeros = {c["numero"] for c in conversation.buscar_convocatorias("youthbuild")["convocatorias"]}
        self.assertIn("FOA-ETA-26-38", numeros)

    def test_no_crea_con_un_borrador_ajeno_a_la_sesion(self):
        resultado = conversation.crear_proyecto("abc123", "Persona", Contexto())
        self.assertFalse(resultado["creado"])

    def test_no_crea_si_el_dictamen_no_es_preparar(self):
        traza = json.loads((ROOT / "benchmark" / "caso_real_perscholas" / "resultados"
                            / "perscholas-b2s-2027-team.json").read_text(encoding="utf-8"))
        from grants.projects import Draft

        draft = Draft.model_validate(traza["draft"])
        self.assertEqual(draft.report.recommendation, "aclarar")
        with tempfile.TemporaryDirectory() as tmp:
            borradores, db = conversation.DRAFTS, conversation.PROJECTS_DB
            conversation.DRAFTS, conversation.PROJECTS_DB = Path(tmp), Path(tmp) / "p.sqlite3"
            try:
                (Path(tmp) / f"{draft.sha256}.json").write_text(draft.model_dump_json(), encoding="utf-8")
                resultado = conversation.crear_proyecto(draft.sha256[:12], "Persona",
                                                        Contexto({draft.sha256[:12]: draft.sha256}))
                self.assertFalse(resultado["creado"])
                self.assertFalse((Path(tmp) / "p.sqlite3").exists())
            finally:
                conversation.DRAFTS, conversation.PROJECTS_DB = borradores, db


if __name__ == "__main__":
    unittest.main()
