"""Verifica que una interrupción conserve el trabajo válido de la comparación."""

from argparse import Namespace
from collections import Counter
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from benchmark import run as benchmark
from benchmark.analyze_blind import analyze
from benchmark.blind_protocol import BLIND, locked_files
from grants.corpus import Corpus
from grants.gemini_connection import ModelServiceError
from scripts.generate_dossiers import generate


class BenchmarkTests(unittest.TestCase):
    def test_extended_blind_cohort_is_balanced_sealed_and_disjoint(self):
        extended = BLIND.with_name("blind_extended")
        seal = json.loads((extended / "lock.json").read_bytes())
        gold = json.loads((extended / "gold.json").read_bytes())["cases"]
        self.assertEqual(seal["case_count"], 36)
        self.assertEqual(Counter(item["recommendation"] for item in gold.values()),
                         {"preparar": 12, "aclarar": 12, "descartar": 12})
        self.assertEqual(seal["files"], locked_files(extended))
        self.assertEqual(set(gold), set(seal["accepted_clause_pages"]))
        self.assertTrue(all(case["decisive"]["citation"] in seal["accepted_clause_pages"][identifier]
                            for identifier, case in gold.items()))
        corpus = Corpus(root=extended / "corpus", index=extended / "evidence.sqlite3")
        self.assertEqual(corpus.fingerprint, seal["corpus_sha256"])
        self.assertEqual(len(seal["families"]), 9)
        for prior in (Corpus(), Corpus(root=BLIND / "corpus", index=BLIND / "evidence.sqlite3")):
            self.assertFalse(corpus.opportunities.keys() & prior.opportunities.keys())
            self.assertFalse(set(seal["families"]) & {item.family for item in prior.opportunities.values()})

    def test_a_subset_rerun_is_not_a_complete_blind_comparison(self):
        run = BLIND.parent / "evidence" / "blind-five-repairs-gemini.json"
        result = analyze(run, BLIND / "lock.json")
        self.assertEqual(result["cohort"], 15)
        self.assertEqual(len(result["matched"]), 5)
        self.assertFalse(result["completed_full_comparison"])
        self.assertEqual(result["same_cases"]["team"]["passed"], 5)

    def test_checkpoint_survives_a_temporary_windows_sharing_violation(self):
        with TemporaryDirectory(prefix="grants-checkpoint-") as directory:
            output = Path(directory) / "comparison.json"
            output.write_text("{}", encoding="utf-8")
            denied = PermissionError("Sharing violation")
            denied.winerror = 5
            replace = Path.replace
            attempts = []

            def replace_after_unlocking(staged, destination):
                attempts.append(destination)
                if len(attempts) == 1:
                    raise denied
                return replace(staged, destination)

            with patch.object(Path, "replace", replace_after_unlocking):
                benchmark.write_checkpoint(output, {"completed": 30})
            self.assertEqual(json.loads(output.read_bytes()), {"completed": 30})
            self.assertEqual(list(output.parent.iterdir()), [output])

    def test_quota_pause_and_resume_reuse_completed_cases(self):
        with TemporaryDirectory(prefix="grants-comparison-") as directory:
            root = Path(directory)
            args = Namespace(
                dossiers=root / "dossiers", split="all", suite="expanded", mode="compare",
                model="gemini-test", case=["wdqi-nonprofit"], out=root / "comparison.json", resume=False,
                input_usd_per_million=None, output_usd_per_million=None,
                requests_per_minute=None, parallel_cases=1,
            )
            generate(args.dossiers)
            calls = []

            def recorded_case(path, expected, mode, model, corpus, request_pacer):
                calls.append(mode)
                if mode == "team" and not args.resume:
                    raise ModelServiceError(429)
                return {
                    "id": path.stem, "family": "wdqi", "report": {"recommendation": "descartar"},
                    "expected_disposition": "descartar", "passed": True,
                    "disposition_correct": True, "version_correct": True,
                    "deadline_annotated": False, "deadline_correct": True,
                    "budget_annotated": False, "budget_correct": True, "invalid_citation_ids": [],
                    "retrieval_hit": True, "seconds": 0.01, "input_tokens": 5, "output_tokens": 1,
                }

            with (
                patch.object(benchmark, "validate_labels"),
                patch.object(benchmark, "evaluate_one", side_effect=recorded_case),
                patch("grants.gemini_connection.check_model", return_value={"connection": "test"}),
                redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(benchmark.run(args), 2)
                saved = json.loads(args.out.read_bytes())
                self.assertEqual(saved["mode_results"]["team"]["cases"][0]["service_status"], 429)
                self.assertIn("429", saved["blocker"])
                self.assertEqual(calls, ["fixed", "single", "team"])
                args.resume = True
                self.assertEqual(benchmark.run(args), 0)
                self.assertEqual(calls, ["fixed", "single", "team", "team"])
                saved = json.loads(args.out.read_bytes())
                self.assertIsNone(saved["blocker"])
                self.assertTrue(all(item["summary"]["completed"] == 1 for item in saved["mode_results"].values()))
                args.model = "different-model"
                with self.assertRaisesRegex(ValueError, "Cambió la configuración"):
                    benchmark.run(args)
