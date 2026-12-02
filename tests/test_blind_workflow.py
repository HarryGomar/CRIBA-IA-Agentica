"""Regression coverage for the blind MCP overlay and the paired ADK handoff."""

import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from benchmark.blind_protocol import BLIND, verify
from grants.agents import Trace
from grants.compact_agents import research_compact
from grants.corpus import Corpus
from grants.finance_audit import verify_match_shortfall
from grants.models import AgentFinding, AgentReview, BudgetTerms, QuotedEvidence, Task
from grants.research import Research
from grants.review import consolidate
from grants.team_audit import audit_review


class HandoffModel(BaseLlm):
    model: str = "gemini-4-test-double"

    async def generate_content_async(self, llm_request, stream=False):
        rule = "Consortia (Track 3) projects must be led by a two-year IHE"
        instruction = llm_request.config.system_instruction
        if "Estás a cargo de la convocatoria." in instruction:
            assert "fiscal_lead_two_year_ihe = " not in instruction
            clause = next(line.split()[0] for line in instruction.splitlines() if rule in line)
            reply = f"Track 3 exige un líder de dos años. Pasaje {clause}."
        elif "Estás a cargo del expediente." in instruction:
            assert rule not in instruction
            observation = re.search(r"(F\d+) fiscal_lead_two_year_ihe = False", instruction)[1]
            reply = f"Liderazgo fiscal incompatible. Constancia {observation}."
        else:
            clause = next(line.split()[0] for line in instruction.splitlines() if rule in line)
            observation = re.search(r"(F\d+) fiscal_lead_two_year_ihe = False", instruction)[1]
            if "CONSULTAS DE APOYO" in instruction:
                assert f"Pasaje {clause}." in instruction
                assert f"Constancia {observation}." in instruction
            assert llm_request.config.response_mime_type == "application/json"
            permitted = llm_request.config.response_schema["properties"]["findings"]["items"]["properties"]
            assert clause in permitted["clause"]["enum"]
            assert observation in permitted["citations"]["items"]["enum"]
            assert "F999" not in permitted["citations"]["items"]["enum"]
            reply = json.dumps({
                "recommendation": "descartar",
                "summary": "La universidad que presenta la solicitud no es de dos años.",
                "findings": [{
                    "detail": "Track 3 exige que la institución líder sea de dos años.",
                    "topic": "applicant", "status": "bloquea", "clause": clause,
                    "citations": [observation],
                }],
                "questions": [], "missing_documents": [], "tasks": [],
            })
        yield LlmResponse(
            content=types.Content(role="model", parts=[types.Part(text=reply)]),
            usage_metadata=types.GenerateContentResponseUsageMetadata(
                prompt_token_count=100, candidates_token_count=20, total_token_count=120,
            ),
        )


class AuditModel(BaseLlm):
    model: str = "gemini-4-audit-test-double"

    async def generate_content_async(self, llm_request, stream=False):
        instruction = llm_request.config.system_instruction
        if "AUDITORÍA" in instruction:
            assert "Falta comprobar la adjudicación." not in instruction
            assert '"recommendation": "aclarar"' in instruction
            clause = next(line.split()[0] for line in instruction.splitlines()
                          if "are NOT eligible to apply for a FY 2025 WANTO grant" in line)
            observation = re.search(r"(F\d+) wanto_award_fy2024 = True", instruction)[1]
            output = {"findings": [
                {"detail": "La adjudicación FY2024 excluye a este mismo solicitante de FY2025.",
                 "topic": "applicant", "status": "bloquea", "clause": clause, "citations": [observation]},
                {"detail": "Este tope no supera la validación.", "topic": "budget", "status": "cumple",
                 "budget": {"ceiling_usd": 0, "match_basis_points": 0, "match_basis": "federal"},
                 "clause": clause, "citations": [observation]},
            ]}
        else:
            output = {"recommendation": "aclarar", "summary": "Falta comprobar la adjudicación.",
                      "findings": [], "tasks": [], "questions": [], "missing_documents": []}
        yield LlmResponse(
            content=types.Content(role="model", parts=[types.Part(text=json.dumps(output))]),
            usage_metadata=types.GenerateContentResponseUsageMetadata(
                prompt_token_count=100, candidates_token_count=20, total_token_count=120,
            ),
        )


class BlindWorkflowTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        workspace = TemporaryDirectory(prefix="grants-blind-test-")
        cls.addClassCleanup(workspace.cleanup)
        cls.corpus = Corpus(root=BLIND / "corpus", index=Path(workspace.name) / "evidence.sqlite3")
        cls.corpus.ingest()
        cls.seal = verify(BLIND, cls.corpus)

    async def test_paired_review_uses_the_sealed_corpus_and_two_role_handoffs(self):
        self.assertEqual(self.seal["source_corpus"]["opportunities"], 6)
        path = BLIND / "dossiers" / "reserve-13.json"
        research = Research.read(path, self.corpus)
        seen = {}
        for mode in ("single", "team"):
            review, trace = await research_compact(research, path, mode, HandoffModel())
            report, invalid = consolidate(
                research, review, trace.citations, observed_excerpts=trace.excerpts,
            )
            self.assertFalse(invalid)
            self.assertEqual(report.recommendation, "descartar")
            self.assertFalse(report.tasks)
            self.assertIn("exp:fiscal_lead_two_year_ihe:1", report.findings[0].citations)
            self.assertIn("24584:p14", report.findings[0].citations)
            seen[mode] = trace
        self.assertEqual(seen["single"].excerpts, seen["team"].excerpts)
        self.assertEqual(seen["single"].agents, {"investigador_unico"})
        self.assertEqual(seen["team"].agents, {"oportunidades", "elegibilidad", "revisor"})
        self.assertEqual(set(seen["team"].handoffs), {"opportunity_notes", "eligibility_notes"})
        self.assertIn("search_evidence", seen["team"].tool_calls)

    def test_a_general_applicant_condition_can_coexist_with_a_verified_exclusion(self):
        research = Research.read(BLIND / "dossiers" / "reserve-02.json", self.corpus)
        page = "348608:p6"
        block = AgentFinding(
            topic="applicant", status="bloquea", detail="La adjudicación FY2024 impide presentar la solicitud.",
            quote=QuotedEvidence(citation=page, text="are NOT eligible to apply for a FY 2025 WANTO grant"),
            citations=[page, "exp:wanto_award_fy2024:1"],
        )
        allowed = AgentFinding(
            topic="applicant", status="cumple", detail="El solicitante es una organización sin fines de lucro.",
            quote=QuotedEvidence(citation=page, text="Nonprofits having a 501(c)(3) status with the IRS"),
            citations=[page, "exp:applicant_type:1"],
        )
        review = AgentReview(recommendation="descartar", summary=block.detail, findings=[block, allowed],
                             questions=[], missing_documents=[], tasks=[])
        refs = set(block.citations + allowed.citations)
        report, invalid = consolidate(research, review, refs)
        self.assertFalse(invalid)
        self.assertEqual(report.recommendation, "descartar")
        check = next(item for item in report.checks if item.id == "review_applicant")
        self.assertEqual((check.status, check.citations), ("bloquea", block.citations))

        conflict = review.model_copy(update={"findings": [block, block.model_copy(update={"status": "cumple"})]})
        held, _ = consolidate(research, conflict, refs)
        self.assertEqual(held.recommendation, "aclarar")

    def test_a_pending_budget_reports_the_shortfall_on_the_verified_basis(self):
        research = Research.read(BLIND / "dossiers" / "reserve-07.json", self.corpus)
        page = "336502:p15"
        incomplete = AgentFinding(
            topic="budget", status="pendiente", detail="Falta completar el monto de contrapartida.",
            quote=QuotedEvidence(citation=page, text="equal to ten percent of the total cost of activities"),
            citations=[page, "exp:request_usd:1", "exp:match_usd:1"],
            budget=BudgetTerms(match_basis_points=1000, match_basis="total"),
        )
        review = AgentReview(recommendation="aclarar", summary=incomplete.detail, findings=[incomplete],
                             questions=[], missing_documents=[], tasks=[])
        report, invalid = consolidate(research, review, set(incomplete.citations))
        self.assertFalse(invalid)
        self.assertEqual((report.match_usd, report.required_match_usd), (450_000, 500_000))
        self.assertEqual(report.recommendation, "aclarar")
        self.assertEqual(next(check for check in report.checks if check.id == "review_budget").status, "pendiente")

    def test_finance_audit_recomputes_an_untyped_match_and_preserves_document_requirements(self):
        research = Research.read(BLIND / "dossiers" / "reserve-07.json", self.corpus)
        page = "336502:p15"
        budget = AgentFinding(
            topic="budget", status="cumple", detail="USD 450,000 cubre el 10%.",
            quote=QuotedEvidence(citation=page,
                                 text="require cost sharing or funds matching (20 CFR 641.809). "
                                 "Cost sharing funds may be in the form of cash or in-kind contributions, "
                                 "or a combination of the two, and must be, at minimum, equal to ten percent "
                                 "of the total cost of activities"),
            citations=[page, "exp:request_usd:1", "exp:match_usd:1"],
        )
        initial = AgentReview(recommendation="aclarar", summary=budget.detail, findings=[budget],
                              questions=[], missing_documents=["Recibo"], tasks=[])
        report, invalid = consolidate(research, initial, set(budget.citations))
        self.assertFalse(invalid)
        self.assertIsNone(report.required_match_usd)
        revised, correction = verify_match_shortfall(research, report)
        self.assertEqual(revised.required_match_usd, 500_000)
        self.assertEqual(correction["shortfall_usd"], 50_000)
        self.assertIn("exp:match_waiver:1", revised.findings[0].citations)
        self.assertEqual(revised.missing_documents, ["Recibo"])
        self.assertEqual(revised.recommendation, "aclarar")
        with_waiver = research.case.model_copy(update={"facts": {**research.case.facts, "match_waiver": []}})
        unchanged, correction = verify_match_shortfall(Research(with_waiver, self.corpus), report)
        self.assertEqual(unchanged, report)
        self.assertIsNone(correction)

    async def test_two_auditors_can_correct_a_shared_draft_with_the_same_signed_evidence(self):
        path = BLIND / "dossiers" / "reserve-02.json"
        research = Research.read(path, self.corpus)
        revised, trace = await research_compact(research, path, "team", AuditModel(), audit_team=True)
        self.assertEqual(trace.baseline.recommendation, "aclarar")
        self.assertEqual(trace.baseline_usage[1:], (100, 20))
        self.assertEqual(trace.agents, {"elegibilidad", "oportunidades", "revisor"})
        self.assertEqual(revised.recommendation, "descartar")
        self.assertEqual(trace.corrections[0]["citations"], ["348608:p6", "exp:wanto_award_fy2024:1"])
        self.assertEqual(trace.rejected_audits, {"oportunidades": 1, "revisor": 1})
        one_review, accepted = audit_review(
            research, trace.baseline, {"oportunidades": revised.findings}, trace,
        )
        self.assertEqual(one_review, trace.baseline)
        self.assertFalse(accepted)

    def test_team_distinguishes_a_separate_application_from_a_scope_exclusion(self):
        research = Research.read(BLIND / "dossiers" / "reserve-05.json", self.corpus)
        fact = "exp:field_14_states:1"
        scope = AgentFinding(
            topic="scope", status="bloquea", detail="Un solo formulario abarca dos estados.",
            quote=QuotedEvidence(citation="336391:p10",
                                 text="Applicants are required to submit a distinct application for each proposed state"),
            citations=["336391:p10", fact],
        )
        original = AgentReview(recommendation="descartar", summary=scope.detail, findings=[scope],
                               questions=[], missing_documents=[], tasks=[])
        source = "Applicants must submit a distinct application for each proposed state"
        first, second = [
            scope.model_copy(update={"quote": QuotedEvidence(citation=page, text=source), "citations": [page, fact]})
            for page in ("338727:p2", "336391:p9")
        ]
        trace = Trace(citations=set(scope.citations + first.citations + second.citations))
        draft, _ = consolidate(research, original, trace.citations)
        self.assertEqual(draft.recommendation, "descartar")
        unchanged, _ = audit_review(research, original, {"oportunidades": [first]}, trace)
        self.assertEqual(unchanged.recommendation, "descartar")
        revised, applied = audit_review(
            research, original, {"oportunidades": [first], "revisor": [second]}, trace,
        )
        verified, invalid = consolidate(research, revised, trace.citations)
        self.assertFalse(invalid)
        self.assertEqual(verified.recommendation, "aclarar")
        self.assertEqual(next(check for check in verified.checks if check.id == "review_scope").status, "pendiente")
        self.assertEqual(applied[-1]["agent"], "validacion")

    def test_two_audits_can_remove_a_block_based_on_an_explicitly_lifted_restriction(self):
        research = Research.read(BLIND / "dossiers" / "reserve-12.json", self.corpus)
        clause = "is no longer restricted to institutions who haven't received an ATE award in the past seven years."
        citation = "24584:p2"
        facts = ["exp:prior_ate_award_within_seven_years:1"]
        block = AgentFinding(topic="applicant", status="bloquea", detail="El premio anterior excluye al solicitante.",
                             quote=QuotedEvidence(citation=citation, text=clause), citations=[citation, *facts])
        initial = AgentReview(recommendation="descartar", summary=block.detail, findings=[block],
                              questions=[], missing_documents=[], tasks=[])
        support = block.model_copy(update={"status": "cumple", "detail": "El premio previo no excluye al solicitante."})
        trace = Trace(citations=set(block.citations))
        baseline, invalid = consolidate(research, initial, trace.citations)
        self.assertFalse(invalid)
        self.assertEqual(baseline.recommendation, "descartar")
        one, corrections = audit_review(research, initial, {"oportunidades": [support]}, trace)
        self.assertEqual(one, initial)
        self.assertFalse(corrections)
        reviewed, corrections = audit_review(
            research, initial, {"oportunidades": [support], "revisor": [support]}, trace,
        )
        self.assertEqual(reviewed.recommendation, "aclarar")
        self.assertEqual(corrections[0]["citations"], [citation, *facts])

    def test_current_document_waiver_replaces_the_obsolete_requirement(self):
        research = Research.read(BLIND / "dossiers" / "reserve-04.json", self.corpus)
        gap = "exp:past_performance_chart_attached:1"
        category = "exp:prior_nfjp_cst_2020_2023:1"
        original = AgentFinding(
            topic="documents", status="pendiente", detail="Adjuntar el cuadro de desempeño pasado.",
            quote=QuotedEvidence(citation="336391:p35",
                                 text='must be uploaded as an attachment to the application package and labeled “Past Performance.”'),
            citations=["336391:p35", gap],
        )
        exception = AgentFinding(
            topic="documents", status="cumple", detail="ETA usa el historial de Categoría A.",
            quote=QuotedEvidence(citation="338727:p3",
                                 text="Category A applicants do not need to submit past performance data"),
            citations=["338727:p3", category],
        )
        initial = AgentReview(
            recommendation="aclarar", summary=original.detail, findings=[original],
            questions=[original.detail, "¿Puede adjuntar el cuadro de desempeño pasado?"],
            missing_documents=["Cuadro de desempeño"],
            tasks=[Task(title="Adjuntar el archivo Past Performance", owner="Desarrollo"),
                   Task(title="Verificar la inclusión del cuadro de desempeño en el paquete final", owner="Cumplimiento"),
                   Task(title="Actualizar el SF-424", owner="Cumplimiento")],
        )
        trace = Trace(citations=set(original.citations + exception.citations))
        result, _ = audit_review(research, initial, {"oportunidades": [exception]}, trace)
        report, rejected = consolidate(research, result, trace.citations)
        self.assertFalse(rejected)
        self.assertEqual(next(check for check in report.checks if check.id == "review_documents").status, "cumple")
        self.assertIn(gap, result.findings[0].citations)
        self.assertEqual(result.missing_documents, [])
        self.assertEqual(result.questions, [])
        self.assertEqual([task.title for task in result.tasks], ["Actualizar el SF-424"])

        eligibility = exception.model_copy(update={"topic": "applicant"})
        result, _ = audit_review(research, initial, {"oportunidades": [eligibility]}, trace)
        report, _ = consolidate(research, result, trace.citations)
        self.assertEqual(next(check for check in report.checks if check.id == "review_documents").status, "cumple")

        new_applicant = research.case.model_copy(update={"facts": {**research.case.facts,
            "prior_nfjp_cst_2020_2023": [research.case.facts["prior_nfjp_cst_2020_2023"][0].model_copy(update={"value": False})]}})
        wrong_category = Research(new_applicant, self.corpus)
        result, _ = audit_review(wrong_category, initial, {"oportunidades": [exception]}, trace)
        report, _ = consolidate(wrong_category, result, trace.citations)
        self.assertEqual(next(check for check in report.checks if check.id == "review_documents").status, "pendiente")

    def test_a_budget_check_recomputes_the_cited_restricted_share(self):
        examples = (
            ("reserve-01", "348608:p6", "no more than 15 percent of the grant award for supportive services",
             "supportive_services_usd", "cumple"),
            ("reserve-03", "348608:p6", "no more than 15 percent of the grant award for supportive services",
             "supportive_services_usd", "pendiente"),
            ("reserve-14", "25514:p9", "at least 60% of all funds must be provided solely as pure scholarships",
             "scholarship_only_usd", "cumple"),
            ("reserve-15", "25514:p9", "at least 60% of all funds must be provided solely as pure scholarships",
             "scholarship_only_usd", "pendiente"),
        )
        for case, page, wording, allocation, status in examples:
            with self.subTest(case=case):
                research = Research.read(BLIND / "dossiers" / f"{case}.json", self.corpus)
                finding = AgentFinding(
                    topic="budget", status="cumple", detail="El modelo afirma que el reparto cumple.",
                    quote=QuotedEvidence(citation=page, text=wording),
                    citations=[page, "exp:request_usd:1", f"exp:{allocation}:1"],
                    budget=BudgetTerms(match_basis_points=0, match_basis="federal"),
                )
                review = AgentReview(recommendation="aclarar", summary=finding.detail, findings=[finding],
                                     questions=[], missing_documents=[], tasks=[])
                report, invalid = consolidate(research, review, set(finding.citations))
                budget = next(check for check in report.checks if check.id == "review_budget")
                self.assertFalse(invalid)
                self.assertEqual(budget.status, status)
                self.assertIn("USD", budget.detail)
                if case == "reserve-15":
                    self.assertIn("exp:tutoring_admin_usd:1", budget.citations)
                    self.assertIn("USD 45,000", budget.detail)
                    self.assertIn("59.02%", budget.detail)
                if status == "cumple":
                    initial = review.model_copy(update={"findings": [finding.model_copy(update={"status": "pendiente"})]})
                    trace = Trace(citations=set(finding.citations))
                    revised, corrections = audit_review(research, initial, {"revisor": [finding]}, trace)
                    report, rejected = consolidate(research, revised, trace.citations)
                    self.assertFalse(rejected)
                    self.assertEqual(next(check for check in report.checks if check.id == "review_budget").status, "cumple")
                    self.assertTrue(corrections)

    def test_consortium_lead_constraint_overrides_a_misread_clause(self):
        research = Research.read(BLIND / "dossiers" / "reserve-13.json", self.corpus)
        page = "24584:p14"
        lead = "exp:fiscal_lead_two_year_ihe:1"
        rule = AgentFinding(
            topic="scope", status="cumple", detail="Dos subbeneficiarios cumplen el requisito de liderazgo.",
            quote=QuotedEvidence(citation=page, text="Consortia (Track 3) projects must be led by a two-year IHE"),
            citations=[page, "exp:track:1", "exp:two_year_subawardees:1"],
        )
        review = AgentReview(recommendation="preparar", summary=rule.detail, findings=[rule],
                             questions=[], missing_documents=[], tasks=[])
        observed = set([*rule.citations, lead])
        report, invalid = consolidate(research, review, observed)
        self.assertFalse(invalid)
        self.assertEqual(report.recommendation, "descartar")
        check = next(item for item in report.checks if item.id == "review_applicant")
        self.assertEqual(check.status, "bloquea")
        self.assertIn(lead, check.citations)
        self.assertIn("exp:two_year_subawardees:1", check.citations)
        self.assertFalse(report.tasks)

        current = research.case.facts["fiscal_lead_two_year_ihe"][0].model_copy(update={"value": True})
        alternative = research.case.model_copy(update={"facts": {**research.case.facts,
                                                                  "fiscal_lead_two_year_ihe": [current]}})
        eligible, _ = consolidate(Research(alternative, self.corpus), review, observed)
        self.assertNotEqual(eligible.recommendation, "descartar")

    def test_recovered_excerpt_finishes_its_own_sentence(self):
        research = Research.read(BLIND / "dossiers" / "reserve-02.json", self.corpus)
        page = "348608:p6"
        ending = "are NOT eligible to apply for a FY 2025 WANTO"
        truncated = "Recipients of WANTO Act grant program funds awarded under the FY 2024 FOA " + ending
        finding = AgentFinding(
            topic="applicant", status="bloquea", detail="La adjudicación previa excluye al solicitante.",
            quote=QuotedEvidence(citation=page, excerpt=1), citations=[page, "exp:wanto_award_fy2024:1"],
        )
        review = AgentReview(recommendation="descartar", summary=finding.detail, findings=[finding],
                             questions=[], missing_documents=[], tasks=[])
        report, rejected = consolidate(research, review, set(finding.citations), observed_excerpts={(page, 1): truncated})
        self.assertFalse(rejected)
        self.assertIn(f"{ending} grant.", report.findings[0].detail)
        self.assertNotIn("eligible to apply again in FY 2026", report.findings[0].detail)

    def test_target_population_exclusion_is_reported_as_project_scope(self):
        research = Research.read(BLIND / "dossiers" / "reserve-06.json", self.corpus)
        page = "336391:p11"
        finding = AgentFinding(topic="applicant", status="bloquea", detail="La cohorte propuesta queda fuera.",
            quote=QuotedEvidence(citation=page, text="eligible migrant and seasonal farmworkers and their dependents"),
            citations=[page, "exp:supports_eligible_farmworkers_or_dependents:1"])
        review = AgentReview(recommendation="descartar", summary=finding.detail, findings=[finding],
                             questions=[], missing_documents=[], tasks=[])
        observed = {*finding.citations, "exp:fixed_participant_population:1"}
        report, rejected = consolidate(research, review, observed)
        self.assertFalse(rejected)
        checks = {item.id: item for item in report.checks}
        self.assertEqual(checks["review_scope"].status, "bloquea")
        self.assertIn(page, checks["review_scope"].citations)
        self.assertNotEqual(checks["review_applicant"].status, "bloquea")

    def test_ivtp_exclusion_checks_both_enrollment_windows(self):
        research = Research.read(BLIND / "dossiers" / "reserve-11.json", self.corpus)
        page = "350066:p6"
        finding = AgentFinding(topic="scope", status="bloquea", detail="El grupo sale en más de 18 meses.",
            quote=QuotedEvidence(citation=page, text="within 18 months (at the time of enrollment in HVRP)"),
            citations=[page, "exp:months_until_release_soonest:1"])
        review = AgentReview(recommendation="descartar", summary=finding.detail, findings=[finding],
                             questions=[], missing_documents=[], tasks=[])
        recent = "exp:recently_released_participants:1"
        observed = {*finding.citations, "exp:category:1", recent, "exp:fixed_participant_population:1"}
        report, rejected = consolidate(research, review, observed)
        self.assertFalse(rejected)
        scope = next(item for item in report.checks if item.id == "review_scope")
        self.assertEqual(scope.status, "bloquea")
        self.assertIn(recent, scope.citations)
        self.assertIn("exp:category:1", scope.citations)
        self.assertIn("23 meses", scope.detail)
        original = research.case.facts["recently_released_participants"][0]
        alternate = research.case.model_copy(update={"facts": {**research.case.facts,
            "recently_released_participants": [original.model_copy(update={"value": 1})]}})
        report, _ = consolidate(Research(alternate, self.corpus), review, observed)
        scope = next(item for item in report.checks if item.id == "review_scope")
        self.assertNotEqual(scope.status, "bloquea")
        self.assertNotEqual(report.recommendation, "descartar")
