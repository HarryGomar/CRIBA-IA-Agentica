"""Cover category, matching basis, multiple requirements and editability regressions."""

import unittest
from unittest.mock import Mock

from benchmark.blind_protocol import BLIND
from grants.clause_checks import bind_clauses, clause_findings
from grants.corpus import Corpus
from grants.finance_audit import award_limits, verify_match_shortfall
from grants.explicit_thresholds import threshold_findings
from grants.models import AgentFinding, AgentReview, Observation, QuotedEvidence
from grants.policy_rules import read_policy_rule
from grants.research import Research
from grants.review import consolidate, unopposed_blocks
from grants.submission_limits import submission_findings


class VerifiedObligationsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = BLIND.with_name("blind_authority")
        cls.corpus = Corpus(cls.root / "corpus", cls.root / "evidence.sqlite3")

    def case(self, number):
        return Research.read(self.root / "dossiers" / f"blind22-{number:02}.json", self.corpus)

    def review_of(self, findings, recommendation="preparar"):
        return AgentReview(recommendation=recommendation, summary="Revisión de condiciones.",
                           findings=findings, questions=[], missing_documents=[], tasks=[])

    def source_checks(self, research, page):
        doc, number = page.split(":p")
        text = research.page(doc, int(number))["text"]
        return clause_findings(research, {page: [text]}, authority_audit=True)

    def test_absolute_priority_number_does_not_measure_the_number_of_priorities(self):
        rule = {"topic": "scope", "operation": "maximum", "threshold": 1, "field": "D1"}
        clause = "An applicant may address no more than one absolute priority in its application."
        research = self.case(18)
        reference = "exp:absolute_priority:1"
        self.assertIsNone(read_policy_rule(rule, clause, research, {"absolute_priority": [reference]},
                                           {"D1": "absolute_priority"}))
        observed = {"202414054:p3", reference}
        adverse = AgentFinding(topic="scope", status="pendiente", detail="Dos prioridades.",
                               citations=list(observed), quote=QuotedEvidence(citation="202414054:p3", text=clause))
        report, rejected = consolidate(research, self.review_of([adverse]), observed)
        self.assertFalse(rejected)
        self.assertFalse(any(f.detail.startswith("Dos prioridades.") for f in report.findings))

    def test_match_verification_uses_the_selected_branch_waiver_and_financial_lock(self):
        for case, expected in ((12, "pendiente"), (18, "cumple"), (27, "bloquea")):
            with self.subTest(case=case):
                research = self.case(case)
                page = "202414054:p10"
                finding = next(item for item in self.source_checks(research, page)
                               if item.quote.text.startswith("An applicant proposing a project"))
                self.assertEqual(finding.status, expected)
                self.assertEqual(research.verify_budget(finding.budget)["required_match_usd"], 480_000)
                self.assertLessEqual({"exp:absolute_priority:1", "exp:request_usd:1", "exp:match_usd:1",
                                      "exp:match_waiver:1"}, set(finding.citations))
                self.assertEqual(bool(unopposed_blocks(research, [finding])), expected == "bloquea")

    def test_matching_a_share_of_total_is_not_a_share_of_the_federal_award(self):
        research = self.case(23)
        finding = next(finding for finding in self.source_checks(research, "202404358:p3")
                       if finding.quote.text.casefold().startswith("all applicants must include"))
        self.assertEqual(finding.status, "bloquea")
        self.assertEqual(finding.budget.match_basis, "total")
        self.assertEqual(research.verify_budget(finding.budget)["required_match_usd"], 800_000)

    def test_the_shortfall_explanation_retains_the_dated_route_and_budget_lock(self):
        research = self.case(12)
        proof = next(item for item in self.source_checks(research, "202414054:p10")
                     if item.quote.text.startswith("An applicant proposing a project"))
        report, rejected = consolidate(research, self.review_of([proof]), set(proof.citations))
        self.assertFalse(rejected)
        explained, audit = verify_match_shortfall(research, report)
        self.assertEqual(audit["shortfall_usd"], 30_000)
        self.assertLessEqual(set(proof.citations), set(explained.findings[0].citations))

    def test_a_required_second_role_can_stop_an_otherwise_valid_project(self):
        research = self.case(4)
        finding = next(finding for finding in self.source_checks(research, "20240626:p16")
                       if "humanities scholar or public interpretive specialist" in finding.quote.text)
        self.assertEqual(finding.status, "bloquea")
        self.assertIn("exp:community_expert_on_project_team:1", finding.citations)
        self.assertIn("exp:humanities_scholar_or_public_interpretive_specialist_confirmed:1", finding.citations)
        self.assertIn("exp:project_design_fixed:1", finding.citations)

    def test_a_repairable_applicant_exclusion_does_not_create_a_permanent_rejection(self):
        research = self.case(26)
        source = "202404358:p5"
        document = research.page("202404358", 5)["text"]
        start = document.index("Eligible Applicants:")
        literal = document[start:document.index("including consortia of LEAs.", start) + len("including consortia of LEAs.")]
        finding = AgentFinding(topic="applicant", status="bloquea", detail="La entidad titular no reúne la condición.",
                               citations=[source, "exp:applicant_is_sea_or_lea_or_lea_consortium:1"],
                               quote=QuotedEvidence(citation=source, text=literal))
        report, invalid = consolidate(research, self.review_of([finding], "descartar"),
                                      {source, *finding.citations, "exp:fiscal_lead_fixed:1"})
        self.assertFalse(invalid)
        self.assertEqual(report.recommendation, "aclarar")
        self.assertIn("exp:fiscal_lead_fixed:1", next(item for item in report.checks if item.id == "review_applicant").citations)

    def test_annual_ceiling_in_parentheses_is_independent_of_the_total(self):
        paragraph = "Each applicant may request up to $500,000, (with a maximum of $200,000 per year)"
        self.assertEqual(set(award_limits(paragraph)), {
            ("request_usd", "ceiling", 500_000), ("annual_request_usd", "ceiling", 200_000),
        })

    def test_a_prior_submission_uses_up_the_personnel_slot_for_the_current_proposal(self):
        root = BLIND.with_name("blind_adjudicated")
        corpus = Corpus(root / "corpus", root / "evidence.sqlite3")
        research = Research.read(root / "dossiers" / "blind23-45.json", corpus)
        pages = {page["id"]: page["text"] for page in corpus.policy_pages(research.active_docs)}
        false_compliance = AgentFinding(
            topic="applicant", status="cumple", detail="La candidatura anterior cabe en el límite.",
            citations=["23530:p4", "exp:prior_dmref_senior_personnel_submissions:1"],
            quote=QuotedEvidence(citation="23530:p4",
                                 text="Limit on Number of Proposals per PI or co-PI: 1"),
        )
        rules = submission_findings(research, pages)
        self.assertEqual(len(rules), 1)
        self.assertEqual(rules[0].status, "bloquea")
        self.assertIn("la actual suma 2", rules[0].detail)
        self.assertIn("exp:pi_assignment_fixed:1", rules[0].citations)
        review, receipts = bind_clauses(research, self.review_of([false_compliance]),
                                        {page: [text] for page, text in pages.items()}, certified=rules)
        observed = {ref for item in receipts for ref in item["citations"]}
        report, rejected = consolidate(research, review, observed)
        self.assertFalse(rejected)
        self.assertEqual(report.recommendation, "descartar")
        self.assertFalse(report.tasks)

    def test_missing_required_site_letter_is_checked_against_its_dated_record(self):
        base = self.case(18)
        research = Mock(spec=Research)
        research.case = base.case.model_copy(update={"facts": {
            **base.case.facts,
            "training_site_letter_uploaded": [Observation(value=False, source="Control de anexos", observed_on=base.case.as_of)],
        }})
        research.opportunity = base.opportunity
        research.verified_quote.return_value = True
        quote = "Applicants must include a letter from at least one site that indicates agreement to serve as a training site."
        checks = threshold_findings(research, {"99:p3": quote})
        self.assertEqual([(item.status, item.citations) for item in checks],
                         [("pendiente", ["99:p3", "exp:training_site_letter_uploaded:1"])])
