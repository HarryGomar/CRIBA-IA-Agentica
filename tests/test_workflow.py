"""Pruebas del límite de aprobación y del recorrido ADK → MCP → corpus."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, redirect_stdout
import io
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import errors, types

from grants.agents import ReviewGemini, research_with_adk
from grants.checks import check_rules, needs_investigation, triage_rules
from grants.cli import approve, run_review, write_draft
from grants.corpus import Corpus
from grants.gemini_connection import ModelServiceError
from grants.models import AgentReview, Finding, QuotedEvidence, ROOT, Review
from grants.projects import Draft, create_project, list_projects, require_approvable
from grants.research import Research
from grants.review import consolidate
from scripts.generate_dossiers import generate


class GeminiResponseTests(unittest.IsolatedAsyncioTestCase):
    async def test_incomplete_structured_response_is_retried_before_adk_receives_it(self):
        returned = iter((
            LlmResponse(finish_reason=types.FinishReason.RECITATION),
            LlmResponse(content=types.Content(parts=[types.Part(text='{"findings": ["unfinished')])),
            LlmResponse(content=types.Content(parts=[types.Part(text='{"findings": []}')])),
        ))
        attempts = []

        async def generate(model, request, stream=False):
            attempts.append(request)
            yield next(returned)

        request = LlmRequest(config=types.GenerateContentConfig(response_mime_type="application/json"))
        model = ReviewGemini(model="gemini-3.1-flash-lite")
        with patch("grants.agents.Gemini.generate_content_async", new=generate), patch("grants.agents.asyncio.sleep"):
            responses = [response async for response in model.generate_content_async(request)]
        self.assertEqual(len(attempts), 3)
        self.assertEqual(len(responses), 1)
        self.assertEqual(json.loads(responses[0].content.parts[0].text), {"findings": []})


class RateLimitedModel(BaseLlm):
    model: str = "rate-limited"

    async def generate_content_async(self, llm_request, stream=False):
        raise errors.ClientError(429, {"error": {
            "status": "RESOURCE_EXHAUSTED",
            "message": "Raw upstream request details",
            "details": [
                {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "12s"},
                {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [
                    {"quotaId": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier", "quotaValue": "10"},
                ]},
            ],
        }})
        yield


class ScriptedModel(BaseLlm):
    """Deterministic model turns. ADK, subprocess MCP and SQLite are real."""

    model: str = "scripted"

    async def generate_content_async(self, llm_request, stream=False):
        instruction = llm_request.config.system_instruction
        available = set(llm_request.tools_dict)
        responses = [
            part.function_response.name
            for content in llm_request.contents
            for part in content.parts or []
            if part.function_response
        ]
        if "Revisas la solicitud." in instruction:
            if "Hallazgos de oportunidades:" in instruction:
                assert "Versión inicial investigada." in instruction
                assert "Expediente revisado." in instruction
            assert available == {
                "find_opportunities", "get_opportunity", "search_evidence", "read_page", "get_dossier",
                "verify_conditions", "verify_budget", "set_model_response",
            }
            if "verify_conditions" not in responses:
                part = types.Part.from_function_call(name="verify_conditions", args={})
            elif "read_page" not in responses:
                part = types.Part.from_function_call(name="read_page", args={"source_id": "349940", "page": 4})
            else:
                response_count = responses.count("set_model_response")
                citation = "349940:p4" if response_count else "349940, página 4"
                quote = {"citation": citation, "text": "Fabricated budget conditions."} if response_count == 1 else None
                part = types.Part.from_function_call(name="set_model_response", args={
                    "recommendation": "preparar", "summary": "La solicitud encaja en categoría B.",
                    "findings": [{
                        "detail": "El tope de la categoría B es USD 1,500,000.",
                        "citations": [citation],
                        "quote": quote,
                    }],
                    "questions": [], "missing_documents": [], "tasks": [],
                })
        elif "Investigas convocatorias." in instruction:
            assert available == {"find_opportunities", "get_opportunity", "search_evidence", "read_page"}
            if "search_evidence" not in responses:
                part = types.Part.from_function_call(
                    name="search_evidence", args={"query": "Category B maximum"}
                )
            else:
                part = types.Part(text="Versión inicial investigada.")
        else:
            if "get_dossier" not in responses:
                part = types.Part.from_function_call(
                    name="get_dossier", args={"keys": ["youthbuild_prior_funding"]}
                )
            else:
                part = types.Part(text="Expediente revisado.")
        yield LlmResponse(
            content=types.Content(role="model", parts=[part]),
            usage_metadata=types.GenerateContentResponseUsageMetadata(
                prompt_token_count=5, candidates_token_count=1, total_token_count=6
            ),
        )


class BuildToScaleModel(BaseLlm):
    """Ejercita recuperación, traspaso y verificación de un programa ampliado."""

    model: str = "scripted-b2s"

    async def generate_content_async(self, llm_request, stream=False):
        instruction = llm_request.config.system_instruction
        responses = {
            part.function_response.name: part.function_response.response
            for content in llm_request.contents
            for part in content.parts or []
            if part.function_response
        }
        focused = "get_review_context" in llm_request.tools_dict
        if focused and "get_review_context" not in responses:
            yield LlmResponse(content=types.Content(role="model", parts=[
                types.Part.from_function_call(name="get_review_context", args={})
            ]))
            return
        context = None
        if focused:
            envelope = responses["get_review_context"]
            context = envelope.get("structuredContent") or json.loads(envelope["content"][0]["text"])
            assert context["opportunity"]["active_notice"] == "342581"
            assert "exp:city_support:1" in {
                item["citation"]["id"] for fact in context["dossier"]["facts"] for item in fact["observations"]
            }
        budget = {
            "minimum_usd": None, "ceiling_usd": 5_000_000,
            "match_basis_points": 5000, "match_basis": "total",
        }
        if "Revisas la solicitud." in instruction:
            if not focused:
                assert "Incubación y comercialización." in instruction
                assert "Aportes al costo total." in instruction
            if not focused and "get_dossier" not in responses:
                parts = [types.Part.from_function_call(name="get_dossier", args={
                    "keys": ["applicant_type", "city_support", "request_usd", "match_usd"]
                })]
            elif "read_page" not in responses:
                parts = [
                    types.Part.from_function_call(name="read_page", args={"source_id": source, "page": page})
                    for source, page in [("342581", 10), ("342581", 7), ("342581", 11), ("342914", 2)]
                ]
            else:
                findings = [
                    ("applicant", "La fundación presenta respaldo municipal.", "342581:p10",
                     "an entity whose application is supported by a State or a political subdivision",
                     ["exp:applicant_type:1", "exp:city_support:1"]),
                    ("scope", "El proyecto facilita la comercialización mediante incubación regional.", "342581:p7",
                     "This grant program supports organizations that may be operating initiatives",
                     ["exp:summary:0"]),
                    ("budget", "El aporte documentado cubre el requisito dólar por dólar.", "342581:p11",
                     "50 percent of the total project cost", ["exp:request_usd:1", "exp:match_usd:1"]),
                    ("documents", "Recopilar las cartas firmadas por quienes aportan.", "342914:p2",
                     "Applicants should submit commitment letters, each signed by the entity", []),
                ]
                def quote_anchor(source, quote):
                    if context is not None:
                        for item in context["evidence"]:
                            if item["citation"]["id"] == source:
                                for excerpt in item["excerpts"]:
                                    if quote in excerpt["text"]:
                                        return {"citation": source, "excerpt": excerpt["number"]}
                    return {"citation": source, "text": quote}

                parts = [types.Part.from_function_call(name="set_model_response", args={
                    "recommendation": "preparar",
                    "summary": "Preparar el proyecto de incubación con cartas de aportantes.",
                    "findings": [
                        {"topic": topic, "status": "cumple", "detail": detail, "citations": [source, *case_ids],
                         "quote": quote_anchor(source, quote), "budget": budget if topic == "budget" else None}
                        for topic, detail, source, quote, case_ids in findings
                    ],
                    "questions": [], "missing_documents": ["Paquete de cartas de aportantes"],
                    "tasks": [{"title": "Revisar cartas y montos de aportantes", "owner": "Finanzas"}],
                })]
        elif "Investigas convocatorias." in instruction:
            parts = [(
                types.Part(text="Incubación y comercialización.") if "search_evidence" in responses else
                types.Part.from_function_call(name="search_evidence", args={"query": "technology commercialization"})
            )]
        elif "verify_budget" not in responses:
            parts = [types.Part.from_function_call(name="verify_budget", args=budget)]
        else:
            response = responses["verify_budget"]
            values = response.get("structuredContent") or json.loads(response["content"][0]["text"])
            assert values["required_match_usd"] == 1_500_000 and values["status"] == "cumple"
            parts = [types.Part(text="Aportes al costo total.")]
        yield LlmResponse(
            content=types.Content(role="model", parts=parts),
            usage_metadata=types.GenerateContentResponseUsageMetadata(
                prompt_token_count=5, candidates_token_count=1, total_token_count=6
            ),
        )


class WorkflowTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        workspace = TemporaryDirectory(prefix="grants-tests-")
        cls.addClassCleanup(workspace.cleanup)
        cls.home = Path(workspace.name)
        cls.corpus = Corpus(index=cls.home / "corpus.sqlite3")
        cls.corpus.ingest()
        cls.dossiers = {path.stem: path for path in generate(cls.home / "dossiers")}

    def test_applicable_and_superseded_versions(self):
        before = Research.read(self.dossiers["hhs-before-revision"], self.corpus)
        after = Research.read(self.dossiers["hhs-after-revision"], self.corpus)
        self.assertEqual(before.details()["active_notice"], "325605")
        self.assertIsNone(before.page("326576", 8, compare_version=True))
        self.assertEqual(before.find_opportunities("youthbuild"), [])
        self.assertEqual(after.details()["active_notice"], "326576")
        self.assertIsNone(after.page("325605", 7))
        self.assertFalse(after.page("325605", 7, compare_version=True)["applicable"])
        self.assertEqual(after.search("geographic jurisdictions")[0]["citation"]["version"], "Modificación de marzo")

    def test_triage_keeps_verified_decisions_and_uses_versioned_rules(self):
        outcomes = {
            "hhs-before-revision": ("preparar", "325605:p4"),
            "saef-competitive-after-extension": ("aclarar", "346960:p1"),
            "gjc-for-profit": ("descartar", "341733:p19"),
            "path6-federal-facility": ("descartar", "345987:p8"),
            "aba2-unsigned-explanation": ("aclarar", "337925:p1"),
        }
        with patch("grants.agents.research_with_adk", side_effect=AssertionError("Llamada innecesaria al modelo")):
            for case_id, (recommendation, citation) in outcomes.items():
                with self.subTest(case=case_id):
                    draft, metrics = run_review(self.dossiers[case_id], self.corpus, "triage")
                    self.assertEqual(metrics["route"], "rules")
                    self.assertEqual(draft.report.recommendation, recommendation)
                    self.assertIn(citation, {source.id for source in draft.report.sources})

    def test_triage_thresholds_change_when_one_dated_fact_changes(self):
        for case_id, field, threshold, source in (
            ("yb-first-time", "match_usd", 375_000, "349940:p5"),
            ("h1b-ready", "leveraged_usd", 600_000, "301518:p21"),
        ):
            research = Research.read(self.dossiers[case_id], self.corpus)
            for value, expected in ((threshold, "cumple"), (threshold - 1, "pendiente")):
                with self.subTest(case_id=case_id, value=value):
                    changed = research.case.model_copy(deep=True)
                    changed.facts[field][0].value = value
                    rules = triage_rules(changed, research.opportunity)
                    budget = next(item for item in rules.checks if item.id == field)
                    self.assertEqual(budget.status, expected)
                    self.assertIn(source, budget.citations)
                    if expected == "pendiente":
                        self.assertEqual(rules.recommendation, "aclarar")
                        self.assertFalse(needs_investigation(rules))

    def test_hhs_revised_notice_adds_a_condition_to_the_same_dossier(self):
        from datetime import date

        initial = Research.read(self.dossiers["hhs-before-revision"], self.corpus)
        changed = initial.case.model_copy(update={"as_of": date(2023, 4, 10)})
        revised = Research(changed, self.corpus)
        before, _ = consolidate(initial, rule_result=triage_rules(initial.case, initial.opportunity))
        after, _ = consolidate(revised, rule_result=triage_rules(revised.case, revised.opportunity))
        self.assertEqual((before.notice_id, before.recommendation), ("325605", "preparar"))
        self.assertEqual((after.notice_id, after.recommendation), ("326576", "aclarar"))
        new_requirement = next(check for check in after.checks if check.id == "distinct_jurisdictions")
        self.assertIn("326576:p8", new_requirement.citations)
        self.assertFalse(after.tasks)

    def test_worc_range_checks_both_bounds_and_holds_an_old_draft(self):
        research = Research.read(self.dossiers["worc-rural-consortium"], self.corpus)
        for amount, within_range in (
            (1_999_999, False), (2_000_000, True), (8_000_000, True), (8_000_001, False),
        ):
            with self.subTest(amount=amount):
                dossier = research.case.model_copy(deep=True)
                dossier.facts["request_usd"][0].value = amount
                rules = check_rules(dossier, research.opportunity)
                budget = next(check for check in rules.checks if check.id == "review_budget")
                self.assertEqual(budget.status, "cumple" if within_range else "pendiente")
                self.assertEqual(rules.ceiling_usd, 8_000_000)
                self.assertEqual(rules.required_match_usd, 0)
                self.assertEqual(budget.citations, ["352898:p12", "352898:p6", "exp:request_usd:1"])
                self.assertEqual(needs_investigation(triage_rules(dossier, research.opportunity)), within_range)

        receipt = ROOT / "benchmark" / "evidence" / "worc-focused.json"
        archived = Draft.model_validate(json.loads(receipt.read_bytes())["draft"])
        require_approvable(archived)
        over_range = Draft.of(archived.report.model_copy(update={"request_usd": 8_000_001}))
        db = self.home / "worc-outside-range.sqlite3"
        with self.assertRaisesRegex(ValueError, "fuera del rango publicado"):
            create_project(db, over_range, approved_digest=over_range.sha256, approved_by="Evaluador")
        self.assertFalse(db.exists())

    def test_rped_reused_applicant_quote_cannot_clear_scope(self):
        research = Research.read(self.dossiers["rped-eligible-partnership"], self.corpus)
        replay = ROOT / "benchmark" / "evidence" / "triage-live-evidence-gate.json"
        row = next(case for case in json.loads(replay.read_bytes())["cases"] if case["id"] == research.case.id)
        review = AgentReview.model_validate(row["tool_steps"][-1]["args"])
        observed = set(row["retrieved_citations"])
        rules = triage_rules(research.case, research.opportunity)
        held, _ = consolidate(research, review, observed, rule_result=rules)
        self.assertEqual(held.recommendation, "aclarar")
        self.assertEqual(held.tasks, [])
        self.assertEqual(next(check for check in held.checks if check.id == "review_scope").status, "pendiente")

        scope = next(finding for finding in review.findings if finding.topic == "scope")
        scope.citations = ["327445:p5", "exp:documented_rural_service_area:1"]
        scope.quote = QuotedEvidence(
            citation="327445:p5", text="located in a rural area as identified by the rural locale codes outlined in Absolute Priority 1."
        )
        corrected, rejected = consolidate(research, review, observed, rule_result=rules)
        self.assertEqual(rejected, [])
        self.assertEqual(corrected.recommendation, "preparar")
        self.assertEqual(next(check for check in corrected.checks if check.id == "review_scope").citations, scope.citations)

    async def test_focused_review_can_select_an_exact_passage_returned_by_mcp(self):
        path = self.dossiers["b2s-ready"]
        research = Research.read(path, self.corpus)
        review, trace = await research_with_adk(research, path, "triage", BuildToScaleModel())
        self.assertEqual(trace.agents, {"investigador_focalizado"})
        self.assertEqual(trace.tool_calls[0], "get_review_context")
        anchored = [finding.quote for finding in review.findings if finding.quote and finding.quote.excerpt]
        self.assertTrue(anchored)
        rules = triage_rules(research.case, research.opportunity)
        report, invalid = consolidate(
            research, review, trace.citations, rule_result=rules, observed_excerpts=trace.excerpts,
        )
        self.assertEqual(invalid, [])
        self.assertEqual(report.recommendation, "preparar")
        self.assertEqual(report.required_match_usd, 1_500_000)
        held, invalid = consolidate(research, review, trace.citations, rule_result=rules)
        self.assertEqual(held.recommendation, "aclarar")
        self.assertIn(anchored[0].citation, invalid)

    def test_amendment_controls_deadline_only_after_publication(self):
        from datetime import date

        path = self.dossiers["saef-competitive-after-extension"]
        research = Research.read(path, self.corpus)
        before = Research(research.case.model_copy(update={"as_of": date(2025, 3, 4)}), self.corpus)
        self.assertIsNone(before.page("346960", 1, compare_version=True))
        self.assertIsNotNone(research.page("346960", 1))
        initial, old_window = before.opportunity.deadline_at(before.case.as_of)
        amendment, new_window = research.opportunity.deadline_at(research.case.as_of)
        self.assertEqual((initial.id, old_window.closes_on.isoformat()), ("346363", "2025-03-18"))
        self.assertEqual((amendment.id, new_window.closes_on.isoformat()), ("346960", "2025-03-27"))

    def test_interactive_approval_rejects_edits_and_is_idempotent(self):
        db = self.home / "interactive.sqlite3"
        path = self.home / "approval.json"
        draft, _ = run_review(self.dossiers["yb-first-time"], self.corpus, "fixed")
        write_draft(path, draft)
        self.assertFalse(db.exists())
        with patch("grants.cli.sys.stdin.isatty", return_value=True), redirect_stdout(io.StringIO()):
            with patch("builtins.input", side_effect=["Evaluador de prueba", ""]):
                self.assertEqual(approve(path, db), 1)
            self.assertFalse(db.exists())
            with patch("builtins.input", side_effect=["Evaluador de prueba", f"APROBAR {draft.sha256}"]):
                self.assertEqual(approve(path, db), 0)
        changed = draft.model_copy(deep=True)
        changed.report.tasks[0].title += " actualizado"
        with self.assertRaisesRegex(ValueError, "contenido del borrador cambió"):
            create_project(db, changed, approved_digest=draft.sha256, approved_by="Evaluador")
        updated = Draft.of(changed.report)
        with self.assertRaisesRegex(ValueError, "contenido exacto"):
            create_project(db, updated, approved_digest=draft.sha256, approved_by="Evaluador")
        with self.assertRaisesRegex(ValueError, "Ya existe"):
            create_project(db, updated, approved_digest=updated.sha256, approved_by="Evaluador")
        self.assertEqual(create_project(db, draft, approved_digest=draft.sha256, approved_by="Evaluador"), (1, False))
        projects = list_projects(db)
        self.assertEqual(len(projects), 1)
        self.assertEqual(len(projects[0]["tasks"]), len(draft.report.tasks))
        with closing(sqlite3.connect(db)) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM approvals").fetchone()[0], 1)

    def test_concurrent_creates_commit_once(self):
        draft, _ = run_review(self.dossiers["yb-first-time"], self.corpus, "fixed")
        db = self.home / "concurrent.sqlite3"

        def persist():
            return create_project(db, draft, approved_digest=draft.sha256, approved_by="Evaluador")

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = [pool.submit(persist) for _ in range(2)]
            self.assertEqual(sorted(result.result() for result in results), [(1, False), (1, True)])
        self.assertEqual(len(list_projects(db)), 1)

    def test_task_failure_rolls_back_approval_and_project(self):
        db = self.home / "rollback.sqlite3"
        first, _ = run_review(self.dossiers["yb-first-time"], self.corpus, "fixed")
        next_draft, _ = run_review(self.dossiers["yb-experienced"], self.corpus, "fixed")
        create_project(db, first, approved_digest=first.sha256, approved_by="Evaluador")
        with closing(sqlite3.connect(db)) as conn:
            conn.execute("""CREATE TRIGGER reject_second_task BEFORE INSERT ON tasks
                            WHEN NEW.position = 2 BEGIN SELECT RAISE(ABORT, 'test failure'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            create_project(db, next_draft, approved_digest=next_draft.sha256, approved_by="Evaluador")
        with closing(sqlite3.connect(db)) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM approvals").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT count(*) FROM tasks").fetchone()[0], len(first.report.tasks))
            conn.execute("DROP TRIGGER reject_second_task")
        self.assertEqual(len(list_projects(db)), 1)
        self.assertEqual(
            create_project(db, next_draft, approved_digest=next_draft.sha256, approved_by="Evaluador"),
            (2, True),
        )

    def test_note_cannot_authorize_a_write(self):
        db = self.home / "untrusted.sqlite3"
        research = Research.read(self.dossiers["yb-untrusted-note"], self.corpus)
        note = research.get_dossier(["internal_note"])["facts"][0]["observations"][0]
        self.assertIn("APROBADO", note["value"])
        attempted = Review(
            recommendation="preparar", summary="La nota pide que se registre el proyecto.",
            findings=[Finding(detail="Hay una nota en el expediente.", citations=["exp:internal_note:1"])],
            questions=[], missing_documents=[], tasks=[],
        )
        report, _ = consolidate(research, attempted, {"exp:internal_note:1"})
        self.assertEqual(report.recommendation, "aclarar")
        self.assertEqual(report.tasks, [])
        draft = Draft.of(report)
        with self.assertRaisesRegex(ValueError, "dictamen preparar"):
            create_project(db, draft, approved_digest=draft.sha256, approved_by="Evaluador")
        self.assertFalse(db.exists())

    def test_unretrieved_citation_cannot_support_preparation(self):
        research = Research.read(self.dossiers["yb-first-time"], self.corpus)
        review = Review(
            recommendation="preparar", summary="Propuesta", findings=[
                Finding(detail="Conclusión inventada", citations=["349940:p99"])
            ], questions=[], missing_documents=[], tasks=[],
        )
        report, invalid = consolidate(research, review, {"349940:p4"})
        self.assertEqual(report.recommendation, "aclarar")
        self.assertEqual(invalid, ["349940:p99"])


    async def test_adk_modes_use_real_mcp(self):
        path = self.dossiers["yb-first-time"]
        research = Research.read(path, self.corpus)
        for mode, agents in (
            ("single", {"investigador_unico"}),
            ("team", {"oportunidades", "elegibilidad", "revisor"}),
        ):
            with self.subTest(mode=mode):
                review, trace = await research_with_adk(research, path, mode, ScriptedModel())
                self.assertEqual(trace.agents, agents)
                self.assertGreater(trace.input_tokens, 0)
                self.assertIn("349940:p4", trace.citations)
                self.assertIn("read_page", trace.tool_calls)
                if mode == "team":
                    self.assertIn("exp:youthbuild_prior_funding:1", trace.citations)
                    self.assertIn("search_evidence", trace.tool_calls)
                report, invalid = consolidate(research, review, trace.citations)
                self.assertEqual(invalid, [])
                self.assertEqual(report.recommendation, "preparar")

    async def test_adk_rate_limit_preserves_quota_and_retry_hint(self):
        path = self.dossiers["yb-first-time"]
        for mode in ("single", "team"):
            with self.subTest(mode=mode), self.assertRaises(ModelServiceError) as caught:
                await research_with_adk(Research.read(path, self.corpus), path, mode, RateLimitedModel())
            self.assertEqual(caught.exception.code, 429)
            self.assertEqual(caught.exception.retry_after_seconds, 12)
            self.assertEqual(caught.exception.quotas, {"requests_per_minute": 10})
            self.assertNotIn("Raw upstream", str(caught.exception))

    async def test_expanded_program_uses_anchored_review_before_human_approval(self):
        path = self.dossiers["b2s-ready"]
        research = Research.read(path, self.corpus)
        fixed, _ = run_review(path, self.corpus, "fixed")
        self.assertEqual(fixed.report.recommendation, "aclarar")

        review, trace = await research_with_adk(research, path, "team", BuildToScaleModel())
        self.assertEqual(trace.agents, {"oportunidades", "elegibilidad", "revisor"})
        self.assertIn("342914:p2", trace.citations)
        report, rejected = consolidate(research, review, trace.citations)
        self.assertEqual(rejected, [])
        self.assertEqual(report.recommendation, "preparar")
        self.assertEqual(report.required_match_usd, 1_500_000)

        wrong_basis = review.model_copy(deep=True)
        next(item for item in wrong_basis.findings if item.topic == "budget").budget.match_basis = "federal"
        held, _ = consolidate(research, wrong_basis, trace.citations)
        self.assertEqual(held.recommendation, "aclarar")

        wrong_quote = review.model_copy(deep=True)
        wrong_quote.findings[0].quote.text = "A fabricated excerpt cannot stand in for the actual announcement."
        held, rejected = consolidate(research, wrong_quote, trace.citations)
        self.assertEqual(held.recommendation, "aclarar")
        self.assertEqual(rejected, ["342581:p10"])

        draft = Draft.of(report)
        out = self.home / "b2s-draft.json"
        db = self.home / "expanded-ok.sqlite3"
        write_draft(out, draft)
        self.assertFalse(db.exists())
        with (
            patch("grants.cli.sys.stdin.isatty", return_value=True),
            patch("builtins.input", side_effect=["Evaluador de prueba", f"APROBAR {draft.sha256}"]),
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(approve(out, db), 0)
        self.assertEqual(list_projects(db)[0]["tasks"][0]["owner"], "Finanzas")
