"""Regression tests for explicit matching amounts in governing passages."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from benchmark.blind_protocol import BLIND
from grants import finance_audit
from grants.agents import Trace
from grants.compact_agents import EvidencePacket
from grants.corpus import Corpus
from grants.evidence_controls import table_budget_limits
from grants.models import AgentFinding, AgentReview, BudgetTerms, QuotedEvidence
from grants.research import Research
from grants.review import consolidate
from grants.team_audit import audit_review


class MatchBasisTests(unittest.TestCase):
    def test_an_invalid_model_basis_recovers_only_from_an_explicit_clause(self):
        key = ("327137:p12", 1)
        wording = "A minimum one-to-one (1:1) match is required for STEM Talent Challenge awards."
        packet = EvidencePacket("", "", {"E1": key}, {"F1": "exp:request_usd:1"}, {key: wording})
        proposed = {"topic": "budget", "status": "cumple", "detail": "100% del costo total.",
                    "citations": ["F1"], "clause": "E1",
                    "budget": {"match_basis_points": 10_000, "match_basis": "total"}}
        verified = packet.resolve_finding(proposed)
        self.assertEqual(verified.budget.match_basis, "federal")
        self.assertIn("monto federal solicitado", verified.detail)
        packet.excerpts.clear()
        held = packet.resolve_finding(proposed)
        self.assertIsNone(held.budget)
        self.assertEqual(held.status, "pendiente")

    def test_one_to_one_can_be_stated_as_one_hundred_percent_of_federal_funds(self):
        terms = BudgetTerms(match_basis_points=10_000, match_basis="federal")
        self.assertEqual(terms.match_basis_points, 10_000)
        with self.assertRaises(ValueError):
            BudgetTerms(match_basis_points=10_000, match_basis="total")

    def test_total_federal_share_stays_on_the_federal_basis(self):
        passage = ("This grant program requires cost sharing or matching funds. Such funds may be in the form of "
                   "cash or in-kind contributions and must be equal to 20 percent of the total Federal share of costs.")
        self.assertEqual(finance_audit.match_requirement(passage), (2000, "federal"))

    def test_total_requested_funds_are_the_request_not_the_project_cost(self):
        passage = ("Such funds may be in the form of cash or in-kind contributions and must be 15 percent of the "
                   "total requested funds. Any resources contributed in addition to cost sharing or matching funds "
                   "will be considered leveraged resources.")
        self.assertEqual(finance_audit.match_requirement(passage), (1500, "federal"))

    def test_eda_match_uses_the_full_project_cost(self):
        passage = "Applicants must demonstrate a matching non-federal share of at least 50 percent of the total project cost."
        self.assertEqual(finance_audit.match_requirement(passage), (5000, "total"))

    def test_multiple_rates_and_line_item_shares_stay_for_review(self):
        formulas = ("The matching funds must be equal to 20 percent of the total Federal share of costs or at least "
                    "50 percent of the total project cost for another track.")
        self.assertIsNone(finance_audit.match_requirement(formulas))
        self.assertIsNone(finance_audit.match_requirement("The evaluation costs must be at least 10 percent of the total project cost."))
        self.assertIsNone(finance_audit.match_requirement("The Department encourages applicants to contribute 15 percent of the "
                                                          "total requested funds as matching funds."))

    def test_budget_estimates_do_not_hide_a_binding_fiscal_year_range(self):
        text = ("Estimated Range of Awards: $100,000–$200,000. Minimum and Maximum Award: The amount "
                "of a grant to an academic department may not be less than $75,000 and may not be "
                "more than $250,000 in a fiscal year.")
        self.assertEqual(finance_audit.award_limits(text),
                         [("annual_request_usd", "minimum", 75_000), ("annual_request_usd", "ceiling", 250_000)])

    def test_matching_fractions_preserve_the_qualified_route(self):
        text = ("Applicants must provide matching funds through cash contributions from private sector corporations "
                "or foundations equal to one-third of the total project costs; or through institutional and in-kind "
                "contributions equal to one- half of the total project costs.")
        self.assertIsNone(finance_audit.match_requirement(text))
        self.assertEqual(finance_audit.match_requirement(text, foundation_cash=True), (5000, "federal"))
        self.assertEqual(finance_audit.match_requirement(text, foundation_cash=False), (10_000, "federal"))

    def test_each_alternative_applicant_ceiling_is_annual(self):
        text = ("We will not make an award exceeding $150,000 for a single applicant for a single budget period of 12 months, "
                "or an award exceeding $180,000 for a consortium or partnership applicant for a single budget period of 12 months.")
        self.assertEqual(finance_audit.award_limits(text), [("annual_request_usd", "ceiling", 150_000),
                                                          ("annual_request_usd", "ceiling", 180_000)])

    def test_budget_table_applies_only_the_selected_rows_trigger_and_exclusion(self):
        table = ("Regional Training $50,000 - $1,000,000 Requests of more than $159,999 in ABC funds require at least "
                 "1:1 cost share from non-federal sources. To calculate the minimum required cost share, subtract "
                 "Fellow Support costs (direct costs only) from the total requested ABC funds (direct and indirect costs). "
                 "Independent Research $20,000 - $500,000 No cost share required.")
        for track, request, expected_rate, excluded in (
            ("Regional Training", 159_999, 0, None),
            ("Regional Training", 160_000, 10_000, "fellow_support_direct_costs_usd"),
            ("Independent Research", 500_000, 0, None),
        ):
            with self.subTest(track=track, request=request):
                [(_, terms)] = table_budget_limits(table, track, request)
                self.assertEqual(terms.match_basis_points, expected_rate)
                self.assertEqual(terms.match_excluded_costs_field, excluded)
        self.assertEqual(table_budget_limits(table, "Training", 160_000), [])


class VerifiedMatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = BLIND.with_name("blind_extended")
        index = cls.directory / "evidence.sqlite3"
        if not index.is_file():
            workspace = TemporaryDirectory(prefix="grants-match-basis-")
            cls.addClassCleanup(workspace.cleanup)
            index = Path(workspace.name) / "evidence.sqlite3"
        cls.corpus = Corpus(root=cls.directory / "corpus", index=index)
        if not index.is_file():
            cls.corpus.ingest()

    def test_verified_federal_match_wrongly_typed_as_total_project_cost(self):
        page = "321369:p27"
        text = ("This grant program requires cost sharing or matching funds. Such funds may be in the form of "
                "cash or in-kind contributions and must be equal to 20 percent of the total Federal share of costs.")
        refs = [page, "exp:request_usd:1", "exp:match_usd:1"]
        finding = AgentFinding(topic="budget", status="cumple", detail="Se calculó 20% del costo total.",
                               quote=QuotedEvidence(citation=page, text=text), citations=refs,
                               budget=BudgetTerms(match_basis_points=2000, match_basis="total"))
        review = AgentReview(recommendation="preparar", summary=finding.detail, findings=[finding],
                             questions=[], missing_documents=[], tasks=[])
        for case, expected_status in (("blind2-09", "cumple"), ("blind2-10", "pendiente")):
            with self.subTest(case=case):
                research = Research.read(self.directory / "dossiers" / f"{case}.json", self.corpus)
                report, invalid = consolidate(research, review, set(refs))
                self.assertFalse(invalid)
                self.assertEqual(report.required_match_usd, 400_000)
                check = next(item for item in report.checks if item.id == "review_budget")
                self.assertEqual(check.status, expected_status)
                self.assertIn("monto federal solicitado", report.findings[0].detail)

    def test_audited_cap_can_hold_a_ready_draft_without_holding_an_exception(self):
        research = Research.read(self.directory / "dossiers" / "blind2-02.json", self.corpus)
        rows = (
            ("applicant", "291405:p10", "a State workforce agency, an outlying area, or a Tribal organization", "exp:applicant_type:1"),
            ("scope", "291405:p18", "workers who are personally affected by substance use disorders", "exp:personally_affected_workers:1"),
            ("budget", "291405:p10", "$500,000 and a maximum award of $5 million", "exp:request_usd:1"),
            ("documents", "291405:p35", "You must submit an abstract up to two pages", "exp:documents:0"),
        )
        terms = BudgetTerms(match_basis_points=0, match_basis="federal")
        findings = [AgentFinding(topic=topic, status="cumple", detail="El borrador cubre esta comprobación.",
                                 quote=QuotedEvidence(citation=page, text=quote), citations=[page, record],
                                 budget=terms if topic == "budget" else None)
                    for topic, page, quote, record in rows]
        original = AgentReview(recommendation="preparar", summary="Borrador listo.", findings=findings,
                               questions=[], missing_documents=[], tasks=[])
        phrase = ("workers who are personally affected by substance use disorders (as described in Section III.C.3.a(1) "
                  "Eligible Participants) may use up to 10 percent of grant funds for these services")
        proposal = AgentFinding(topic="budget", status="pendiente", detail="El gasto merece una comprobación separada.",
                                quote=QuotedEvidence(citation="291405:p18", text=phrase), citations=["291405:p18",
                                    "exp:request_usd:1", "exp:treatment_recovery_usd:1", "exp:applicant_type:1"])
        trace = Trace(citations={identifier for item in [*findings, proposal] for identifier in item.citations})
        baseline, invalid = consolidate(research, original, trace.citations)
        self.assertFalse(invalid)
        self.assertEqual(baseline.recommendation, "preparar")
        current, corrections = audit_review(research, original, {"revisor": [proposal]}, trace)
        report, invalid = consolidate(research, current, trace.citations)
        self.assertFalse(invalid)
        self.assertEqual(report.recommendation, "aclarar")
        self.assertFalse(report.tasks)
        self.assertIn("USD 125,000", corrections[0]["detail"])
        source = research.case.facts["applicant_type"][0].model_copy(update={"value": "tribal_government"})
        case = research.case.model_copy(update={"facts": {**research.case.facts, "applicant_type": [source]}})
        untouched, corrections = audit_review(Research(case, self.corpus), original, {"revisor": [proposal]}, trace)
        self.assertEqual(untouched, original)
        self.assertFalse(corrections)

        # A source-backed cost check also runs when every model omitted the retrieved cap.
        guarded, rejected = consolidate(research, original, trace.citations,
                                         observed_excerpts={("291405:p18", 1): phrase})
        self.assertFalse(rejected)
        self.assertEqual(guarded.recommendation, "aclarar")
        self.assertTrue(any("USD 125,000" in item.detail for item in guarded.findings))
