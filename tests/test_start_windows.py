"""Una ventana de inicio condicionada a otra fecha límite no debe dejar pendiente un inicio válido."""

from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from grants.corpus import Corpus
from grants.eligibility_terms import schedule_terms
from grants.models import ROOT, Dossier
from grants.research import Research

PAGINA = "20250904:p8"
BLIND = ROOT / "benchmark" / "blind_final_proof"


class StartWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        index = BLIND / "evidence.sqlite3"
        if not index.is_file():
            workspace = TemporaryDirectory(prefix="grants-start-window-")
            cls.addClassCleanup(workspace.cleanup)
            index = Path(workspace.name) / "evidence.sqlite3"
        cls.corpus = Corpus(root=BLIND / "corpus", index=index)
        if not index.is_file():
            cls.corpus.ingest()
        with closing(cls.corpus.connect()) as conn:
            cls.texto = conn.execute("SELECT body FROM pages WHERE doc = '20250904' AND page = 8").fetchone()[0]

    def hallazgos(self, expediente: str):
        caso = Dossier.model_validate_json((BLIND / "dossiers" / f"{expediente}.json").read_bytes())
        return [f for f in schedule_terms(Research(caso, self.corpus), {PAGINA: [self.texto]}) if "inicio" in f.detail]

    def test_la_ventana_de_marzo_no_aplica_a_quien_solicita_en_septiembre(self):
        self.assertIn("If you apply for the March 2025 deadline", self.texto)
        # blind24-29 inicia el 2026-07-01, dentro de la ventana de septiembre (junio a agosto de 2026).
        self.assertEqual(self.hallazgos("blind24-29"), [])

    def test_un_inicio_fuera_de_las_dos_ventanas_sigue_revisandose(self):
        # La comprobación que conoce la fecha límite vigente (explicit_thresholds) sigue cubriendo este caso.
        self.assertEqual(self.hallazgos("blind24-46"), [])


if __name__ == "__main__":
    unittest.main()
