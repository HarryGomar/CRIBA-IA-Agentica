"""Regression coverage for full passages, dated facts and explicit audit corrections."""

import asyncio
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from benchmark.blind_protocol import BLIND, decisive_score
from benchmark.verify_blind_run import publication_checks
from grants.agents import Trace
from grants.clause_checks import bind_clauses, clause_findings
from grants.compact_agents import EvidencePacket, evidence_packet, specialist_proposals
from grants.corpus import Corpus
from grants.finance_audit import (award_limits, corrected_award_findings, drop_estimated_bounds, locked_award_violation,
                                 match_requirement)
from grants.models import AgentFinding, AgentReview, BudgetTerms, QuotedEvidence
from grants.policy_rules import read_policy_rule
from grants.proof_audit import (evidence_fields, preserve_unresolved_claims, reconcile, resolve_proof, resolve_requirement,
                               specialist_pages)
from grants.research import Research
from grants.review import consolidate


class ProofAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = BLIND.with_name("blind_extended")
        index = cls.directory / "evidence.sqlite3"
        if not index.is_file():
            workspace = TemporaryDirectory(prefix="grants-proof-audit-")
            cls.addClassCleanup(workspace.cleanup)
            index = Path(workspace.name) / "evidence.sqlite3"
        cls.corpus = Corpus(cls.directory / "corpus", index)
        if not index.is_file():
            cls.corpus.ingest()

    def case(self, case_id):
        return Research.read(self.directory / "dossiers" / f"{case_id}.json", self.corpus)

    def test_publication_requires_both_margins_complete_reports_and_zero_premature_preparations(self):
        plan = {"primary": ["disposition_correct", "passed"], "publication_thresholds": {
            "decision_gain": 5, "complete_report_gain": 8, "team_complete_reports": 24,
            "team_premature_preparations": 0,
        }}
        single = {"disposition_correct": 31, "passed": 16}
        team = {"disposition_correct": 36, "passed": 24, "unsafe_prepare": 0}
        self.assertTrue(all(publication_checks(plan, {"single": single, "team": team}).values()))
        for metric, score in (("disposition_correct", 35), ("passed", 23), ("unsafe_prepare", 1)):
            with self.subTest(metric=metric):
                self.assertFalse(all(publication_checks(
                    plan, {"single": single, "team": {**team, metric: score}},
                ).values()))

    def obligation_case(self, number):
        directory = BLIND.with_name("blind_audit")
        corpus = Corpus(directory / "corpus", directory / "evidence.sqlite3")
        if not corpus.index.is_file():
            workspace = TemporaryDirectory(prefix="grants-obligations-")
            self.addCleanup(workspace.cleanup)
            corpus = Corpus(directory / "corpus", Path(workspace.name) / "evidence.sqlite3")
            corpus.ingest()
        research = Research.read(directory / "dossiers" / f"blind4-{number:02d}.json", corpus)
        return research, {page["id"]: [page["text"]] for page in corpus.policy_pages(research.active_docs)}

    def test_lookback_uses_the_proposal_deadline_and_removes_a_misfiled_block(self):
        research, pages = self.obligation_case(28)
        unrelated = "projects will be funded for up to $1,000,000 for 36 months"
        old = AgentFinding(topic="scope", status="bloquea", detail="La adjudicación de 2019 excede siete años.",
                           citations=["23538:p2", "exp:active_nsf_award:1", "exp:nsf_award_end_date:1",
                                      "exp:qualifying_nsf_lineage:1", "exp:grant_track:1"],
                           quote=QuotedEvidence(citation="23538:p2", text=unrelated))
        review = AgentReview(recommendation="descartar", summary=old.detail, findings=[old],
                             questions=[], missing_documents=[], tasks=[])
        self.assertTrue(research.verified_quote(old.quote.citation, unrelated, governing=True))
        revised, _ = bind_clauses(research, review, pages)
        verified = [f for f in revised.findings if "exp:nsf_award_end_date:1" in f.citations]
        self.assertEqual([(f.topic, f.status) for f in verified], [("applicant", "cumple")])
        self.assertIn("2023-09-05", verified[0].detail)
        excluded, older_pages = self.obligation_case(11)
        self.assertTrue(any(item.status == "bloquea" for item in clause_findings(excluded, older_pages)
                            if "exp:nsf_award_end_date:1" in item.citations))

    def test_participant_threshold_includes_the_boundary_and_respects_roster_lock(self):
        for number, expected in ((32, "cumple"), (15, "pendiente"), (16, "bloquea")):
            with self.subTest(number=number):
                research, pages = self.obligation_case(number)
                receipts = [f for f in clause_findings(research, pages) if "exp:limited_research_students:1" in f.citations]
                self.assertEqual([f.status for f in receipts], [expected])

    def test_subaward_and_cost_share_keep_independent_authority_and_denominators(self):
        research, pages = self.obligation_case(5)
        findings = clause_findings(research, pages)
        allocation = next(f for f in findings if "exp:qualifying_subawards_usd:1" in f.citations)
        self.assertEqual(allocation.status, "cumple")
        self.assertIn("USD 22,500", allocation.detail)
        self.assertIn("exp:qualified_subrecipients:1", allocation.citations)
        matching = next(f for f in findings if f.budget and f.budget.match_basis == "total")
        self.assertEqual(matching.budget.match_basis_points, 2500)
        self.assertIn("USD 30,000", matching.detail)

    def unseen_case(self, number, cohort=5):
        directory = BLIND.with_name({5: "blind_followup", 6: "blind_transfer", 7: "blind_programs",
                                     8: "blind_specialists", 9: "blind_broad", 10: "blind_confirmation",
                                     11: "blind_independent", 12: "blind_adjudication",
                                     13: "blind_requirements", 14: "blind_decisions",
                                     15: "blind_conditions", 16: "blind_material", 17: "blind_policy",
                                     18: "blind_transfer_round"}[cohort])
        corpus = Corpus(directory / "corpus", directory / "evidence.sqlite3")
        if not corpus.index.is_file():
            workspace = TemporaryDirectory(prefix="grants-transfer-")
            self.addCleanup(workspace.cleanup)
            corpus = Corpus(directory / "corpus", Path(workspace.name) / "evidence.sqlite3")
            corpus.ingest()
        research = Research.read(directory / "dossiers" / f"blind{cohort}-{number:02d}.json", corpus)
        return research, {page["id"]: [page["text"]] for page in corpus.policy_pages(research.active_docs)}

    def test_certified_track_limit_and_pi_eligibility_block_premature_preparation(self):
        cases = (
            (1, "budget", "size_class", "24555:p8"),
            (2, "applicant", "pi_tenured", "22586:p7"),
            (10, "budget", "grant_track", "22585:p2"),
        )
        for case, topic, field, page in cases:
            with self.subTest(case=case):
                research, pages = self.unseen_case(case, cohort=6)
                initial = AgentReview(recommendation="preparar", summary="El borrador propone preparar.",
                                      findings=[], questions=[], missing_documents=[], tasks=[])
                revised, receipts = bind_clauses(research, initial, pages)
                refs = {ref for item in receipts for ref in item["citations"]}
                report, rejected = consolidate(research, revised, refs)
                self.assertFalse(rejected)
                self.assertEqual(report.recommendation, "descartar")
                check = next(item for item in report.checks if item.id == f"review_{topic}")
                self.assertEqual(check.status, "bloquea")
                self.assertIn(page, check.citations)
                self.assertIn(f"exp:{field}:1", check.citations)
                self.assertFalse(report.tasks)

    def test_track_budget_covers_only_the_selected_cap_and_allows_a_remedy(self):
        for case, field, expected in ((3, "size_class", "cumple"),
                                      (21, "grant_track", "cumple")):
            with self.subTest(case=case):
                research, pages = self.unseen_case(case, cohort=6)
                results = [item for item in clause_findings(research, pages)
                           if item.topic == "budget" and f"exp:{field}:1" in item.citations]
                self.assertEqual([item.status for item in results], [expected])
        research, pages = self.unseen_case(1, cohort=6)
        facts = dict(research.case.facts)
        facts["budget_revisable"] = [facts["budget_revisable"][0].model_copy(update={"value": True})]
        amended = Research(research.case.model_copy(update={"facts": facts}), research.corpus)
        results = [item for item in clause_findings(amended, pages) if "exp:size_class:1" in item.citations]
        self.assertEqual([item.status for item in results if item.topic == "budget"], ["pendiente"])

    def test_specialist_schema_places_no_large_enumerations_in_the_provider_request(self):
        packet = EvidencePacket("", "")
        schema = packet.proof_schema(["P2", "P36"], ["D5", "D11"])
        fields = schema["properties"]["findings"]["items"]["properties"]
        self.assertEqual(fields["clause"], {"type": "string"})
        self.assertEqual(fields["fields"]["items"], {"type": "string"})

    def test_editable_document_controls_and_fixed_participant_fee(self):
        cases = ((16, "management_plan_pages", "documents", "pendiente"),
                 (24, "department_letter_verified", "documents", "pendiente"),
                 (12, "external_evaluator_independent", "documents", "pendiente"),
                 (20, "application_fee_usd", "scope", "bloquea"))
        for number, key, topic, expected in cases:
            with self.subTest(number=number):
                research, pages = self.unseen_case(number, cohort=7)
                findings = clause_findings(research, pages)
                matched = [item for item in findings if f"exp:{key}:1" in item.citations]
                self.assertEqual([(item.topic, item.status) for item in matched], [(topic, expected)])

    def test_current_submission_and_prohibited_letters_are_separate_checks(self):
        for number, key, topic, expected in (
            (6, "prior_proposals_as_senior_personnel", "applicant", "bloquea"),
            (20, "industry_funder_letter_uploaded", "documents", "pendiente"),
            (14, "description_pages", "documents", "pendiente"),
        ):
            with self.subTest(number=number):
                research, pages = self.unseen_case(number, cohort=8)
                findings = clause_findings(research, pages)
                self.assertTrue(any(item.topic == topic and item.status == expected and f"exp:{key}:1" in item.citations
                                    for item in findings))

    def test_prepare_cannot_override_a_verified_rank_signature_or_submission_restriction(self):
        for number, field, topic, status in (
            (18, "separately_submitted_partner_proposals", "scope", "bloquea"),
            (20, "pi_rank", "applicant", "bloquea"),
            (23, "signed_department_heads", "documents", "pendiente"),
        ):
            with self.subTest(number=number):
                research, pages = self.unseen_case(number, cohort=9)
                rule = next(item for item in clause_findings(research, pages) if item.topic == topic
                            and item.status == status and f"exp:{field}:1" in item.citations)
                misleading = rule.model_copy(update={"status": "cumple"})
                initial = AgentReview(recommendation="preparar", summary="El borrador propone preparar.",
                                      findings=[misleading], questions=[], missing_documents=[], tasks=[])
                revised, receipts = bind_clauses(research, initial, pages)
                observed = {ref for item in receipts for ref in item["citations"]}
                report, _ = consolidate(research, revised, observed)
                self.assertEqual(next(item.status for item in report.checks if item.id == f"review_{topic}"), status)
                self.assertEqual(report.recommendation, "descartar" if status == "bloquea" else "aclarar")

    def test_estimate_does_not_become_a_ceiling(self):
        text = "Estimated Range of Awards: $450,000 to $650,000. The Department is not bound by any estimates in this notice."
        finding = AgentFinding(topic="budget", status="pendiente", detail="Se excede el supuesto tope.",
                               citations=["202407132:p6"], budget=BudgetTerms(ceiling_usd=650_000,
                               match_basis_points=0, match_basis="federal"))
        narrative = drop_estimated_bounds(finding, text)
        self.assertIsNone(narrative.budget)
        self.assertEqual(narrative.status, "informa")
        self.assertEqual(drop_estimated_bounds(finding.model_copy(update={"budget": None}), text).status, "informa")
        self.assertEqual(drop_estimated_bounds(finding, "We will not make an award exceeding $650,000."),
                         finding)

    def test_selected_award_limits_and_collaborative_portal_veto_premature_preparation(self):
        cases = (
            (3, "aclarar", "review_documents", "exp:submission_channel_revisable:1"),
            (13, "descartar", "review_scope", "exp:project_design_fixed:1"),
            (27, "aclarar", "review_budget", "exp:budget_revisable:1"),
        )
        for case, expected, check_id, dated_ref in cases:
            with self.subTest(case=case):
                research, pages = self.unseen_case(case, cohort=10)
                initial = AgentReview(recommendation="preparar", summary="El borrador propone preparar.",
                                      findings=[], questions=[], missing_documents=[], tasks=[])
                revised, receipts = bind_clauses(research, initial, pages)
                observed = {ref for item in receipts for ref in item["citations"]}
                report, rejected = consolidate(research, revised, observed)
                self.assertFalse(rejected)
                self.assertEqual(report.recommendation, expected)
                check = next(item for item in report.checks if item.id == check_id)
                self.assertIn(dated_ref, check.citations)
                self.assertEqual(next(item for item in report.sources if item.id == dated_ref), research.citation(dated_ref))

    def test_specialist_controls_keep_exact_records_for_multiple_document_obligations(self):
        for case, field, status in (
            (6, "annual_operating_cost_usd", "cumple"),
            (9, "workforce_training_plan_uploaded", "cumple"),
            (32, "workforce_training_plan_uploaded", "pendiente"),
            (33, "sustainability_plan_uploaded", "pendiente"),
        ):
            with self.subTest(case=case):
                research, pages = self.unseen_case(case, cohort=10)
                ref = f"exp:{field}:1"
                applicable = [item for item in clause_findings(research, pages) if ref in item.citations]
                proof = next(item for item in applicable if item.status == status and item.topic == "documents")
                self.assertTrue(research.verified_quote(proof.quote.citation, proof.quote.text, governing=True))
                self.assertLessEqual(research.citation(ref).available_on, research.case.as_of)
                self.assertNotIn(f"exp:{field}:2", proof.citations)

    def test_specialist_evaluates_current_filing_branch_and_budget_exemptions(self):
        for case, topic, field, status in (
            (2, "applicant", "proposals_this_year", "bloquea"),
            (8, "budget", "software_license_fees_usd", "pendiente"),
            (9, "applicant", "prior_track1_submissions", "bloquea"),
            (10, "scope", "project_years", "cumple"),
            (11, "budget", "fy2022_pell_recipient_count", "pendiente"),
            (15, "budget", "title_iii_or_v_eligible", "cumple"),
            (32, "documents", "abstract_priority_statement_uploaded", "pendiente"),
        ):
            with self.subTest(case=case):
                research, pages = self.unseen_case(case, cohort=11)
                ref = f"exp:{field}:1"
                findings = clause_findings(research, pages)
                self.assertTrue(any(item.topic == topic and item.status == status and ref in item.citations
                                    for item in findings))

    def test_track_period_and_award_cap_keep_remediation_distinct_from_rejection(self):
        for case, topic, field, expected in (
            (7, "scope", "project_months", "pendiente"),
            (23, "budget", "request_usd", "bloquea"),
        ):
            with self.subTest(case=case):
                research, pages = self.unseen_case(case, cohort=11)
                findings = clause_findings(research, pages)
                self.assertTrue(any(item.topic == topic and item.status == expected and f"exp:{field}:1" in item.citations
                                    for item in findings))

    def test_sequential_review_compiles_cross_track_counts_degrees_and_budget_periods(self):
        for case, field, topic, status in (
            (17, "prior_pilot_or_implementation_submissions", "applicant", "bloquea"),
            (20, "oac_expert_pi_confirmed", "applicant", "pendiente"),
            (31, "engineering_doctoral_degree", "applicant", "bloquea"),
            (32, "request_usd", "budget", "bloquea"),
            (34, "year1_request_usd", "budget", "pendiente"),
            (18, "eligible_serving_institution", "applicant", "cumple"),
        ):
            with self.subTest(case=case):
                research, pages = self.unseen_case(case, cohort=12)
                key = f"exp:{field}:1"
                proofs = clause_findings(research, pages)
                record = next(item for item in proofs if item.topic == topic and item.status == status and key in item.citations)
                self.assertTrue(research.verified_quote(record.quote.citation, record.quote.text, governing=True))

    def test_named_branch_limits_follow_selected_track_and_keep_units_separate(self):
        for number, topic, expected, field in (
            (3, "budget", "cumple", "request_usd"),
            (13, "budget", "bloquea", "request_usd"),
            (23, "scope", "bloquea", "project_months"),
        ):
            with self.subTest(number=number):
                research, pages = self.unseen_case(number, cohort=13)
                proofs = clause_findings(research, pages)
                applicable = [p for p in proofs if p.topic == topic and "exp:grant_track:1" in p.citations
                              and f"exp:{field}:1" in p.citations]
                self.assertEqual([p.status for p in applicable], [expected])
                self.assertEqual(applicable[0].quote.citation, "24604:p4")

    def test_applicable_branch_ceiling_wins_over_a_different_branch_in_the_report(self):
        research, pages = self.unseen_case(3, cohort=13)
        other = "an ER2 Partnership for Transformational Project can request a total budget of up to $700,000 and a maximum duration of 4 years."
        inference = AgentFinding(topic="budget", status="cumple", detail="La cifra solicitada cabe dentro del presupuesto.",
                                 quote=QuotedEvidence(citation="24604:p8", text=other),
                                 citations=["24604:p8", "exp:request_usd:1"],
                                 budget=BudgetTerms(ceiling_usd=700_000, match_basis_points=0, match_basis="federal"))
        initial = AgentReview(recommendation="preparar", summary=inference.detail, findings=[inference],
                              questions=[], missing_documents=[], tasks=[])
        audited, receipts = bind_clauses(research, initial, pages)
        report, rejected = consolidate(research, audited, {"24604:p8", "exp:request_usd:1",
                                                           *(ref for item in receipts for ref in item["citations"])})
        self.assertFalse(rejected)
        self.assertEqual(report.ceiling_usd, 400_000)
        self.assertEqual(next(check.status for check in report.checks if check.id == "review_budget"), "cumple")

    def test_ed_awards_use_annual_participant_and_later_year_conditions(self):
        for number, topic, expected, fields in (
            (8, "budget", "cumple", {"annual_request_usd", "planned_student_participants", "receives_current_ub_grant"}),
            (28, "budget", "bloquea", {"year1_request_usd", "year2_request_usd", "budget_revisable"}),
            (36, "scope", "cumple", {"project_months"}),
        ):
            with self.subTest(number=number):
                research, pages = self.unseen_case(number, cohort=13)
                refs = {f"exp:{field}:1" for field in fields}
                proofs = [p for p in clause_findings(research, pages) if p.topic == topic and refs <= set(p.citations)]
                self.assertTrue(any(p.status == expected for p in proofs))
                if number == 8:
                    self.assertEqual(award_limits(proofs[0].quote.text), [("annual_request_usd", "ceiling", 287537)])

    def test_required_period_controls_over_an_up_to_summary(self):
        for number, expected in ((22, "bloquea"), (44, "pendiente")):
            with self.subTest(number=number):
                research, pages = self.unseen_case(number, cohort=14)
                proofs = [finding for finding in clause_findings(research, pages)
                          if finding.topic == "scope" and "exp:project_months:1" in finding.citations]
                self.assertEqual([p.status for p in proofs], [expected])
                self.assertIn("does not propose a five-", proofs[0].quote.text)
                self.assertIn("exp:project_design_fixed:1", proofs[0].citations)

    def test_reviewer_counts_the_proposed_role_with_prior_competition_participation(self):
        research, pages = self.unseen_case(48, cohort=14)
        tagged = {"exp:prior_ires_pi_submissions_this_competition:1", "exp:pi_assignment_fixed:1"}
        proofs = [p for p in clause_findings(research, pages) if tagged <= set(p.citations)]
        self.assertEqual([(p.topic, p.status) for p in proofs], [("applicant", "bloquea")])
        self.assertIn("only one proposal", proofs[0].quote.text)

    def test_complete_table_row_replaces_partial_matching_basis(self):
        research, passages = self.unseen_case(2, cohort=15)
        source = "45313:p13"
        shortened = ("National Implementation $50,000 - $1,000,000 Requests of more than $249,999 in IMLS funds "
                     "require at least 1:1 cost share from non-federal sources.")
        proofs = clause_findings(research, {source: [shortened, *passages[source]]})
        [budget] = [p for p in proofs if p.topic == "budget"]
        self.assertEqual(budget.status, "cumple")
        self.assertIn("exp:student_support_direct_costs_usd:1", budget.citations)
        self.assertEqual(research.verify_budget(budget.budget)["required_match_usd"], 300_000)

    def test_missed_role_collaboration_and_invitation_are_checked_from_full_authority(self):
        for number, topic, field in (
            (3, "applicant", "project_director_is_full_time_degree_candidate"),
            (23, "scope", "separate_awards"),
            (31, "applicant", "phase_ii_invitation_received"),
        ):
            with self.subTest(case=number):
                research, passages = self.unseen_case(number, cohort=15)
                blocks = [p for p in clause_findings(research, passages) if p.topic == topic and p.status == "bloquea"]
                self.assertTrue(any(f"exp:{field}:1" in p.citations for p in blocks))

    def test_checked_observation_is_included_in_its_specialist_proof(self):
        proof = {"field": "D2", "status": "bloquea", "fields": ["D8"], "clause": "P3"}
        response = {"findings": [], "controls": [proof, {"field": "D5", "status": "informa", "fields": []}]}
        self.assertEqual(specialist_proposals(response), [{**proof, "fields": ["D2", "D8"]}])

    def test_a_bare_list_of_specialist_rules_is_read_as_findings(self):
        rule = {"topic": "applicant", "field": "D1", "clause": "P1", "operation": "submissions", "threshold": 1}
        self.assertEqual(specialist_proposals([rule]), [rule])
        self.assertIsNone(specialist_proposals("sin reglas"))

    def test_same_entity_filing_limit_does_not_exempt_a_duplicate(self):
        research, passages = self.unseen_case(6, cohort=16)
        proof = next(p for p in clause_findings(research, passages)
                     if "exp:prior_same_collecting_entity_applications:1" in p.citations)
        self.assertEqual(proof.status, "bloquea")
        self.assertIn("exp:prior_distinct_collecting_entity_applications:1", proof.citations)
        self.assertIn("exp:fiscal_lead_fixed:1", proof.citations)

    def test_museum_staffing_definition_blocks_a_fixed_undersized_team(self):
        for case_number, expected_status, decision in ((3, "pendiente", "aclarar"), (5, "bloquea", "descartar")):
            with self.subTest(case_number=case_number):
                research, passages = self.unseen_case(case_number, cohort=16)
                initial = AgentReview(recommendation="preparar", summary="Preparar la solicitud.",
                                      findings=[], questions=[], missing_documents=[], tasks=[])
                revised, receipts = bind_clauses(research, initial, passages)
                refs = {ref for receipt in receipts for ref in receipt["citations"]}
                report, rejected = consolidate(research, revised, refs)
                self.assertFalse(rejected)
                self.assertEqual(report.recommendation, decision)
                check = next(item for item in report.checks if item.id == "review_applicant")
                self.assertEqual(check.status, expected_status)
                self.assertIn("exp:staffing_fte_for_collection_and_exhibition:1", check.citations)
                self.assertIn("exp:fiscal_lead_fixed:1", check.citations)

    def test_policy_specialist_declares_a_limit_and_code_decides_on_the_dated_count(self):
        research, passages = self.unseen_case(48, cohort=14)
        authority = ("An individual may serve as Principal Investigator (PI) or co-PI on only one proposal "
                     "submitted to the IRES program per annual competition.")
        key = "prior_ires_pi_submissions_this_competition"
        fields = {key: [f"exp:{key}:1"], "pi_assignment_fixed": ["exp:pi_assignment_fixed:1"]}
        aliases = {"D1": key, "D2": "pi_assignment_fixed"}
        data = {"topic": "applicant", "field": "D1", "clause": "P1", "operation": "submissions",
                "threshold": 1, "lock": "D2"}
        anchors = {"P1": ("24506:p8", authority)}
        proof = resolve_requirement(data, anchors, fields, research, aliases)
        self.assertEqual(proof.finding.status, "bloquea")
        self.assertIsNone(resolve_requirement({**data, "threshold": 4}, anchors, fields, research, aliases))
        labelled = resolve_requirement({**data, "clause": "P1 | " + authority}, anchors, fields, research, aliases)
        self.assertEqual(labelled.finding.status, "bloquea")
        self.assertIsNone(resolve_requirement({**data, "clause": "P1, P2"}, anchors, fields, research, aliases))

    def test_a_type_match_cannot_override_the_required_poverty_rate(self):
        for number, status in ((14, "pendiente"), (18, "bloquea")):
            with self.subTest(case=number):
                research, pages = self.unseen_case(number, cohort=17)
                proof = next(item for item in clause_findings(research, pages)
                             if "exp:student_poverty_percent:1" in item.citations and item.topic == "applicant")
                self.assertEqual(proof.status, status)
                self.assertIn("exp:saipe_student_poverty_data_verified:1", proof.citations)
                self.assertIn("exp:fiscal_lead_fixed:1", proof.citations)

    def test_compact_review_retrieves_dated_facts_beyond_the_mcp_batch_size(self):
        research, _ = self.unseen_case(18, cohort=17)
        path = BLIND.with_name("blind_policy") / "dossiers" / "blind17-18.json"
        trace = Trace()
        packet = asyncio.run(evidence_packet(research, path, trace, proof_audit=True))
        reference = "exp:student_poverty_percent:1"
        self.assertIn(reference, packet.facts.values())
        self.assertIn(reference, trace.citations)
        self.assertEqual(trace.tool_calls.count("get_dossier"), 2)

    def test_authority_can_turn_a_concurrent_award_restriction_on_or_off(self):
        for number, status in ((4, "pendiente"), (10, "bloquea"), (13, "cumple")):
            with self.subTest(case=number):
                research, pages = self.unseen_case(number, cohort=17)
                proof = next(item for item in clause_findings(research, pages)
                             if "exp:award_periods_overlap:1" in item.citations)
                self.assertEqual(proof.status, status)

    def test_a_verified_required_attachment_can_be_an_immutable_blocker(self):
        research, _ = self.unseen_case(21, cohort=17)
        quote = QuotedEvidence(citation="20230907:p11",
                               text="4: Relevant research or data data.pdf Required for Implementation; optional for Planning")
        refs = [quote.citation, "exp:grant_track:1", "exp:application_evidence_fixed:1",
                "exp:relevant_research_or_data_uploaded:1"]
        finding = AgentFinding(topic="documents", status="bloquea", quote=quote, citations=refs,
                               detail="El anexo obligatorio de datos no se puede incorporar.")
        review = AgentReview(recommendation="descartar", summary=finding.detail, findings=[finding],
                             questions=[], missing_documents=[], tasks=[])
        report, rejected = consolidate(research, review, set(refs))
        self.assertFalse(rejected)
        self.assertEqual(report.recommendation, "descartar")
        self.assertEqual(next(check.status for check in report.checks if check.id == "review_documents"), "bloquea")

    def test_reference_author_exception_binds_the_sponsor_and_the_adviser(self):
        for number, status in ((6, "pendiente"), (34, "bloquea")):
            with self.subTest(case=number):
                research, pages = self.unseen_case(number, cohort=17)
                proof = next(item for item in clause_findings(research, pages)
                             if "exp:sponsoring_scientist_is_doctoral_adviser:1" in item.citations)
                self.assertEqual(proof.status, status)
                self.assertIn("exp:sponsoring_scientist_authored_reference_letter:1", proof.citations)

    def test_alternative_publication_routes_do_not_accept_the_proposed_book_as_prior(self):
        research, _ = self.unseen_case(31, cohort=18)
        names = {
            "D1": "qualifying_nonfiction_book_published",
            "D2": "qualifying_general_interest_nonfiction_articles_published_count",
            "D3": "eligible_general_audience_nonfiction_book_confirmed",
        }
        clause = ("You must have either: • written and published a nonfiction book with a university press or trade press; "
                  "OR • written and published at least three nonfiction articles or essays in general-interest publications "
                  "that reach a large national or international audience.")
        comparisons = [
            {"field": "D1", "operation": "required", "literal": "written and published a nonfiction book"},
            {"field": "D2", "operation": "minimum", "threshold": 3,
             "literal": "at least three nonfiction articles or essays in general-interest publications"},
        ]
        rule = {"operation": "any", "topic": "applicant", "comparisons": comparisons}
        self.assertEqual(read_policy_rule(rule, clause, research, names.values(), names)["status"], "pendiente")
        comparisons[0]["field"] = "D3"
        self.assertIsNone(read_policy_rule(rule, clause, research, names.values(), names))

    def test_organizational_fellowship_uses_the_project_duration_limit(self):
        research, pages = self.unseen_case(12, cohort=13)
        proposal = AgentReview(recommendation="preparar", summary="Preparar la solicitud.",
                               findings=[], questions=[], missing_documents=[], tasks=[])
        revised, receipts = bind_clauses(research, proposal, pages)
        refs = {ref for receipt in receipts for ref in receipt["citations"]}
        report, rejected = consolidate(research, revised, refs)
        self.assertFalse(rejected)
        self.assertEqual(report.recommendation, "descartar")
        check = next(item for item in report.checks if item.id == "review_scope")
        self.assertIn("exp:project_months:1", check.citations)
        self.assertIn("exp:project_design_fixed:1", check.citations)
        self.assertNotIn("exp:individual_fellowship_months:1", check.citations)

    def test_organizational_fellowship_requires_a_confirmed_full_time_appointment(self):
        for case, status in ((34, "cumple"), (14, "pendiente")):
            with self.subTest(case=case):
                research, pages = self.unseen_case(case, cohort=13)
                ref = "exp:pi_employed_full_time:1"
                findings = clause_findings(research, pages)
                proof = next(item for item in findings if item.topic == "applicant" and ref in item.citations)
                self.assertEqual(proof.status, status)
                self.assertTrue(research.verified_quote(proof.quote.citation, proof.quote.text, governing=True))

    def test_named_narrative_section_uses_the_copy_available_at_review(self):
        research, pages = self.unseen_case(27, cohort=13)
        ref = "exp:broader_impacts_section_uploaded:1"
        proof = next(item for item in clause_findings(research, pages) if ref in item.citations)
        self.assertEqual((proof.topic, proof.status), ("documents", "pendiente"))
        self.assertNotIn("exp:broader_impacts_section_uploaded:2", proof.citations)
        self.assertFalse(research.citation(ref).observed_value)

    def test_partner_exception_requires_the_documented_capacity(self):
        for number, field, topic, expected in (
            (8, "publicly_available_product_only", "scope", "cumple"),
            (12, "industry_funder_collaboration", "scope", "bloquea"),
            (21, "participates_in_company_capacity", "applicant", "cumple"),
        ):
            with self.subTest(number=number):
                research, pages = self.unseen_case(number, cohort=8)
                findings = clause_findings(research, pages)
                fits = [item for item in findings if item.topic == topic and f"exp:{field}:1" in item.citations]
                self.assertEqual([item.status for item in fits], [expected])

    def test_submission_format_is_an_independent_condition_and_can_veto_preparation(self):
        for number, topic, status in ((18, "documents", "cumple"), (39, "documents", "pendiente"),
                                      (46, "scope", "bloquea")):
            with self.subTest(number=number):
                research, pages = self.unseen_case(number)
                initial = AgentReview(recommendation="preparar", summary="La duración cumple.", findings=[],
                                      questions=[], missing_documents=[], tasks=[])
                revised, receipts = bind_clauses(research, initial, pages)
                format_checks = [f for f in revised.findings if "exp:separately_submitted_partner_proposals:1" in f.citations]
                self.assertEqual([(item.topic, item.status) for item in format_checks], [(topic, status)])
                self.assertIn("Separately submitted collaborative proposals", format_checks[0].quote.text)
                if status == "bloquea":
                    report, _ = consolidate(research, revised, {ref for receipt in receipts for ref in receipt["citations"]})
                    self.assertEqual(report.recommendation, "descartar")

    def test_track_duration_removes_the_block_for_a_different_project_category(self):
        research, pages = self.unseen_case(18)
        source = "24601:p13"
        quote = "Number of years: Range from 2 to 5 years in duration"
        old = AgentFinding(topic="scope", status="bloquea", detail="La vigencia de un año está fuera del rango.",
                           citations=[source, "exp:project_years:1", "exp:grant_track:1"],
                           quote=QuotedEvidence(citation=source, text=quote))
        initial = AgentReview(recommendation="descartar", summary=old.detail, findings=[old],
                              questions=[], missing_documents=[], tasks=[])
        self.assertTrue(research.verified_quote(source, quote, governing=True))
        revised, _ = bind_clauses(research, initial, pages)
        duration = [f for f in revised.findings if "exp:project_years:1" in f.citations and f.topic == "scope"]
        self.assertEqual([f.status for f in duration], ["cumple"])

    def test_direct_cost_cap_uses_the_line_item_and_the_budget_lock(self):
        for number, status in ((34, "bloquea"), (47, "cumple")):
            with self.subTest(number=number):
                research, pages = self.unseen_case(number)
                source = "22603:p8"
                quote = "up to $100,000 for other direct costs in support of the research advancement and training plan."
                old = AgentFinding(topic="budget", status="cumple", detail="La partida está dentro del límite.",
                                   citations=[source, "exp:other_direct_costs_usd:1", "exp:request_usd:1", "exp:match_usd:1"],
                                   quote=QuotedEvidence(citation=source, text=quote),
                                   budget=BudgetTerms(ceiling_usd=100_000, match_basis_points=0, match_basis="federal"))
                initial = AgentReview(recommendation="preparar", summary=old.detail, findings=[old],
                                      questions=[], missing_documents=[], tasks=[])
                revised, receipts = bind_clauses(research, initial, pages)
                report, _ = consolidate(research, revised, {ref for receipt in receipts for ref in receipt["citations"]}
                                        | set(old.citations))
                self.assertEqual(next(c.status for c in report.checks if c.id == "review_budget"), status)
                self.assertIsNone(report.ceiling_usd)

    def test_appointment_anniversary_must_fall_within_the_submission_window(self):
        for number, status in ((41, "cumple"), (48, "bloquea")):
            with self.subTest(number=number):
                research, pages = self.unseen_case(number)
                findings = [f for f in clause_findings(research, pages) if "exp:pi_rank_since:1" in f.citations]
                self.assertEqual([(f.topic, f.status) for f in findings], [("applicant", status)])

    def test_annual_award_boundary_does_not_use_the_project_total(self):
        quote = "We will not make an award exceeding $2,000,000 to any applicant per 12-month budget period."
        self.assertEqual(award_limits(quote), [("annual_request_usd", "ceiling", 2_000_000)])
        self.assertEqual(award_limits("We will not make an award exceeding $450,000 for a single 12-month budget period."),
                         [("annual_request_usd", "ceiling", 450_000)])
        formula = "Cost Sharing or Matching means an amount equal to 100 percent of the amount of the grant."
        self.assertEqual(match_requirement(formula), (10_000, "federal"))
        self.assertEqual(award_limits("The maximum request is $1.25M for the project period."),
                         [("request_usd", "ceiling", 1_250_000)])
        self.assertEqual(award_limits("For an applicant that is not currently receiving an EOC Program grant, "
                                      "the maximum award amount is $232,050."),
                         [("annual_request_usd", "ceiling", 232_050)])

    def admission_case(self, number):
        directory = BLIND.with_name("blind_admission")
        corpus = Corpus(directory / "corpus", directory / "evidence.sqlite3")
        if not corpus.index.is_file():
            storage = TemporaryDirectory(prefix="grants-admission-evidence-")
            self.addCleanup(storage.cleanup)
            corpus = Corpus(directory / "corpus", Path(storage.name) / "evidence.sqlite3")
            corpus.ingest()
        research = Research.read(directory / "dossiers" / f"blind19-{number:02d}.json", corpus)
        return research, {page["id"]: [page["text"]] for page in corpus.policy_pages(research.active_docs)}

    def test_role_separation_uses_the_two_named_offices_and_the_assignment_lock(self):
        for number, expected in ((13, "bloquea"), (26, "pendiente"), (34, "cumple")):
            with self.subTest(number=number):
                research, passages = self.admission_case(number)
                findings = [item for item in clause_findings(research, passages) if "different person" in item.quote.text]
                self.assertEqual([(item.topic, item.status) for item in findings], [("applicant", expected)])
                self.assertIn("exp:project_director_is_authorized_representative:1", findings[0].citations)
                if number in (13, 26):
                    self.assertIn("exp:pi_assignment_fixed:1", findings[0].citations)

    def test_specialist_reads_the_entire_active_notice_through_mcp(self):
        research, expected = self.admission_case(13)
        path = BLIND.with_name("blind_admission") / "dossiers" / "blind19-13.json"
        trace = Trace()
        packet = asyncio.run(evidence_packet(research, path, trace, proof_audit=True, specialists=True))
        self.assertEqual([page["id"] for page in packet.policy_pages], list(expected))
        self.assertIn("24111530:p60", expected)
        offsets = [step["args"]["offset"] for step in trace.tool_steps if step["tool"] == "read_policy_pages"]
        self.assertGreater(len(offsets), 2)
        self.assertEqual(offsets, sorted(set(offsets)))

    def test_funding_table_preserves_the_research_exception_and_dated_matching_funds(self):
        for number, expected, rate in ((6, "bloquea", 10_000), (35, "pendiente", 10_000), (40, "cumple", 0)):
            with self.subTest(number=number):
                research, passages = self.admission_case(number)
                findings = [item for item in clause_findings(research, passages)
                            if item.quote.citation == "24111531:p12" and item.budget and item.budget.ceiling_usd == 750_000]
                self.assertEqual([(item.status, item.budget.match_basis_points) for item in findings], [(expected, rate)])
                self.assertIn("No cost share required", findings[0].quote.text)
                self.assertIn("exp:match_usd:1", findings[0].citations)
                self.assertEqual(locked_award_violation(research, findings[0]), expected == "bloquea")

    def test_funding_range_and_planning_funds_can_block_a_fixed_budget(self):
        for number, governing_text in ((7, "may not request federal matching funds"), (20, "outside the funding range")):
            with self.subTest(number=number):
                research, passages = self.admission_case(number)
                finding = next(item for item in clause_findings(research, passages)
                               if item.topic == "budget" and governing_text in item.quote.text)
                review = AgentReview(recommendation="aclarar", summary=finding.detail, findings=[finding],
                                     questions=[], missing_documents=[], tasks=[])
                report, rejected = consolidate(research, review, set(finding.citations))
                self.assertFalse(rejected)
                self.assertEqual(report.recommendation, "descartar")

    def test_certified_editable_requirement_does_not_restore_a_draft_block(self):
        research, passages = self.admission_case(33)
        page = "20240918:p8"
        text = " ".join(passages[page][0].split())
        at = text.index("If you are tenured or on a tenure track")
        literal = text[at - 70:at + 120].strip()
        old = AgentFinding(topic="applicant", status="bloquea", detail="Se considera una exclusión definitiva.",
                           citations=[page, "exp:faculty_nomination_received:1", "exp:full_time_faculty:1"],
                           quote=QuotedEvidence(citation=page, text=literal))
        draft = AgentReview(recommendation="descartar", summary=old.detail, findings=[old], questions=[],
                            missing_documents=[], tasks=[])
        certified = clause_findings(research, passages)
        checked, updates = bind_clauses(research, draft, passages, certified=certified)
        trace = Trace()
        trace.citations.update(ref for item in updates for ref in item["citations"])
        trace.citations.update(old.citations)
        team = preserve_unresolved_claims(research, checked, checked, trace)
        report, _ = consolidate(research, team, trace.citations)
        self.assertEqual(report.recommendation, "aclarar")
        self.assertEqual(next(c.status for c in report.checks if c.id == "review_applicant"), "pendiente")
        self.assertNotIn(old, team.findings)

    def test_revisable_certification_stays_pending_when_filed_under_scope(self):
        directory = BLIND.with_name("blind_qualification")
        corpus = Corpus(directory / "corpus", directory / "evidence.sqlite3")
        if not corpus.index.is_file():
            storage = TemporaryDirectory(prefix="grants-qualification-evidence-")
            self.addCleanup(storage.cleanup)
            corpus = Corpus(directory / "corpus", Path(storage.name) / "evidence.sqlite3")
            corpus.ingest()
        research = Research.read(directory / "dossiers" / "blind20-08.json", corpus)
        page = "202206963:p7"
        literal = "will not result in direct fees for participating students or parents."
        finding = AgentFinding(topic="scope", status="bloquea", detail="Falta la certificación.",
                               citations=[page, "exp:provides_certified_no_direct_student_parent_fees:1"],
                               quote=QuotedEvidence(citation=page, text=literal))
        review = AgentReview(recommendation="descartar", summary=finding.detail, findings=[finding],
                             questions=[], missing_documents=[], tasks=[])
        report, _ = consolidate(research, review, {*finding.citations, "exp:application_evidence_fixed:1"})
        self.assertEqual(report.recommendation, "aclarar")
        self.assertEqual(next(c.status for c in report.checks if c.id == "review_scope"), "pendiente")

    def validation_case(self, number):
        directory = BLIND.with_name("blind_validation")
        corpus = Corpus(directory / "corpus", directory / "evidence.sqlite3")
        if not corpus.index.is_file():
            storage = TemporaryDirectory(prefix="grants-validation-evidence-")
            self.addCleanup(storage.cleanup)
            corpus = Corpus(directory / "corpus", Path(storage.name) / "evidence.sqlite3")
            corpus.ingest()
        research = Research.read(directory / "dossiers" / f"blind21-{number:02d}.json", corpus)
        return research, {page["id"]: [page["text"]] for page in corpus.policy_pages(research.active_docs)}

    def test_planning_uses_its_own_cap_even_when_the_total_is_valid(self):
        for number, status in ((6, "bloquea"), (41, "pendiente")):
            with self.subTest(number=number):
                research, passages = self.validation_case(number)
                result = next(finding for finding in clause_findings(research, passages)
                              if "18 months for planning" in finding.quote.text)
                self.assertEqual(result.status, status)
                self.assertTrue({"exp:planning_months:1", "exp:project_months:1", "exp:project_design_fixed:1"}
                                <= set(result.citations))

    def test_institutional_slot_counts_the_proposed_application(self):
        research, passages = self.validation_case(32)
        result = next(finding for finding in clause_findings(research, passages)
                      if "Limit on Number of Proposals per Organization: 1" in finding.quote.text)
        self.assertEqual(result.status, "bloquea")
        self.assertIn("exp:institutional_slot_fixed:1", result.citations)

    def test_qualitative_matching_does_not_require_an_invented_percentage(self):
        research, passages = self.validation_case(3)
        proof = next(finding for finding in clause_findings(research, passages)
                     if "for each fiscal year after the first fiscal year" in finding.quote.text)
        review = AgentReview(recommendation="aclarar", summary=proof.detail, findings=[proof],
                             questions=[], missing_documents=[], tasks=[])
        report, _ = consolidate(research, review, set(proof.citations))
        self.assertEqual(next(c.status for c in report.checks if c.id == "review_budget"), "cumple")
        self.assertIsNone(report.required_match_usd)

    def test_verified_amendment_creates_a_dated_budget_finding(self):
        original, _ = self.validation_case(3)
        research = Mock(spec=Research)
        research.case = original.case
        research.active_docs = [SimpleNamespace(id="123456", kind="amendment", available_on=original.case.as_of)]
        passage = "We will not make an award exceeding $950,000 for a single budget period of 12 months."
        research.page.return_value = {"text": f"This notice corrects the maximum award amount. {passage}"}
        research.verified_quote.return_value = True
        [finding] = corrected_award_findings(research, {"123456:p1"})
        self.assertEqual(finding.status, "cumple")
        self.assertEqual(finding.quote.text, passage)
        self.assertEqual(finding.citations, ["123456:p1", "exp:annual_request_usd:1"])

    def test_verified_fixed_award_above_ceiling_blocks_preparation(self):
        directory = BLIND.with_name("blind_fresh")
        corpus = Corpus(directory / "corpus", directory / "evidence.sqlite3")
        if not corpus.index.exists():
            storage = TemporaryDirectory(prefix="grants-locked-budget-")
            self.addCleanup(storage.cleanup)
            corpus = Corpus(directory / "corpus", Path(storage.name) / "evidence.sqlite3")
            corpus.ingest()
        research = Research.read(directory / "dossiers" / "blind3-11.json", corpus)
        clause = "We will not make an award exceeding $6,000,000 for a project period of 60 months."
        page = "338912:p7"
        refs = [page, "exp:request_usd:1", "exp:budget_revisable:1"]
        finding = AgentFinding(topic="budget", status="bloquea", detail="La petición fija excede el tope total.",
                               citations=refs, quote=QuotedEvidence(citation=page, text=clause),
                               budget=BudgetTerms(ceiling_usd=6_000_000, match_basis_points=1000, match_basis="federal"))
        review = AgentReview(recommendation="aclarar", summary=finding.detail, findings=[finding],
                             questions=[], missing_documents=[], tasks=[])
        report, rejected = consolidate(research, review, set(refs))
        self.assertFalse(rejected)
        self.assertEqual(report.recommendation, "descartar")
        self.assertEqual(next(check for check in report.checks if check.id == "review_budget").status, "bloquea")

    def test_specialist_quote_and_signature_are_attached_to_the_same_check(self):
        research = self.case("blind2-05")
        page = "301362:p17"
        pages = specialist_pages(self.corpus.policy_pages(research.active_docs), research, "oportunidades")
        literal = "applicants must provide signed documentation of commitments"
        self.assertIn(literal, pages[page])
        signature = "exp:hiring_employer_signatures:1"
        old = AgentFinding(topic="documents", status="pendiente", detail="Falta confirmar las firmas.",
                           citations=[page, "exp:documents:0"], quote=QuotedEvidence(citation=page, text=literal))
        initial = AgentReview(recommendation="aclarar", summary=old.detail, findings=[old], questions=[],
                              missing_documents=["Firmas"], tasks=[])
        trace = Trace(citations={page, signature, "exp:documents:0"})
        prior, _ = consolidate(research, initial, trace.citations)
        expectation = {"recommendation": "preparar", "decisive": {"check": "review_documents", "clause": literal,
                       "facts": ["hiring_employer_signatures"]}}
        self.assertFalse(decisive_score(prior, expectation, [page])["decisive_facts_correct"])
        proof_data = {"topic": "documents", "status": "cumple", "detail": "Dos empleadores firmaron.",
                      "page": page, "quote": "provide signed documentation of commitments", "citations": ["F1"], "replaces": [1]}
        proof = resolve_proof(proof_data, pages, {"F1": signature})
        self.assertIsNotNone(proof)
        final, changes = reconcile(research, initial, {"oportunidades": [proof]}, trace)
        report, rejected = consolidate(research, final, trace.citations)
        self.assertFalse(rejected)
        check = next(item for item in report.checks if item.id == "review_documents")
        self.assertEqual(check.status, "cumple")
        self.assertIn(signature, check.citations)
        self.assertTrue(decisive_score(report, expectation, [page])["decisive_facts_correct"])
        self.assertTrue(decisive_score(report, expectation, [page])["decisive_clause_correct"])
        dated = next(source for source in report.sources if source.id == signature)
        frozen = {"recommendation": "preparar", "decisive": {
            **expectation["decisive"], "as_of": report.as_of.isoformat(),
            "observations": [{"id": signature, "value": dated.observed_value,
                              "observed_on": dated.available_on.isoformat()}],
        }}
        self.assertTrue(decisive_score(report, frozen, [page])["decisive_facts_correct"])
        changed_date = dated.model_copy(update={"available_on": dated.available_on - timedelta(days=1)})
        detached = report.model_copy(update={"findings": []})
        altered = report.model_copy(update={"sources": [
            changed_date if source.id == signature else source for source in report.sources
        ]})
        self.assertFalse(decisive_score(detached, frozen, [page])["decisive_facts_correct"])
        self.assertFalse(decisive_score(altered, frozen, [page])["decisive_facts_correct"])
        self.assertEqual(changes[0]["agent"], "oportunidades")
        self.assertIsNone(resolve_proof({**proof_data, "quote": "signed documents are never required"}, pages, {"F1": signature}))
        self.assertIsNone(resolve_proof({**proof_data, "page": "301362:p99"}, pages, {"F1": signature}))

    def test_specialist_field_attaches_current_observations_and_scope(self):
        directory = BLIND.with_name("blind_fresh")
        corpus = Corpus(directory / "corpus", directory / "evidence.sqlite3")
        if not corpus.index.exists():
            storage = TemporaryDirectory(prefix="grants-observed-fields-")
            self.addCleanup(storage.cleanup)
            corpus = Corpus(directory / "corpus", Path(storage.name) / "evidence.sqlite3")
            corpus.ingest()
        dossier = Research.read(directory / "dossiers" / "blind3-32.json", corpus)
        source = "335859:p24"
        anchors = {"P1": (source, "Attach a completed Self-Certification Eligibility Worksheet.")}
        fields = evidence_fields({"F0": "exp:summary:0", "F1": "exp:self_certification_worksheet:1",
                                  "F2": "exp:grant_type:1"})
        value = {"topic": "documents", "status": "pendiente", "detail": "La hoja está incompleta.",
                 "clause": "P1", "fields": ["self_certification_worksheet"], "replaces": []}
        proof = resolve_requirement(value, anchors, fields, dossier)
        self.assertEqual(proof.finding.citations, [source, "exp:self_certification_worksheet:1", "exp:grant_type:1"])
        self.assertIsNone(dossier.citation("exp:self_certification_worksheet:2"))
        self.assertIsNone(resolve_requirement({**value, "fields": ["summary"]}, anchors, fields, dossier))
        self.assertIsNone(resolve_requirement({**value, "clause": "P2"}, anchors, fields, dossier))

    def test_blocker_cannot_be_removed_using_an_unrelated_dated_fact(self):
        research = self.case("blind2-18")
        source = "351241:p2"
        text = "would receive at least $100,000 under the funding formula"
        refs = [source, "exp:incumbent_grantee:1", "exp:formula_combined_usd:1"]
        block = AgentFinding(topic="applicant", status="bloquea", detail="El área actual queda debajo del umbral.",
                             citations=refs, quote=QuotedEvidence(citation=source, text=text))
        initial = AgentReview(recommendation="descartar", summary=block.detail, findings=[block], questions=[],
                              missing_documents=[], tasks=[])
        trace = Trace(citations={*refs, "exp:service_area_revisable:1", "exp:sam_active:1"})
        pages = {source: research.page("351241", 2)["text"]}
        data = {"topic": "applicant", "status": "pendiente", "detail": "Debe acreditarse la ampliación del área.",
                "page": source, "quote": text, "citations": ["F1", "F2"], "replaces": [1]}
        unrelated = resolve_proof(data, pages, {"F1": "exp:sam_active:1", "F2": "exp:service_area_revisable:1"})
        kept, _ = reconcile(research, initial, {"oportunidades": [unrelated]}, trace)
        self.assertEqual(kept.recommendation, "descartar")
        supported = resolve_proof(data, pages, {"F1": "exp:formula_combined_usd:1", "F2": "exp:service_area_revisable:1"})
        updated, corrected = reconcile(research, initial, {"oportunidades": [supported]}, trace)
        self.assertEqual(updated.recommendation, "aclarar")
        self.assertTrue(corrected)

    def test_second_specialist_can_revise_a_proof_with_the_same_rule_and_full_record(self):
        research = self.case("blind2-18")
        page = "351241:p2"
        clause = "would receive at least $100,000 under the funding formula"
        refs = {"F1": "exp:formula_combined_usd:1", "F2": "exp:service_area_revisable:1"}
        pages = {page: research.page("351241", 2)["text"]}
        data = {"topic": "applicant", "status": "bloquea", "detail": "El área registrada no alcanza el mínimo.",
                "page": page, "quote": clause, "citations": ["F1"], "replaces": []}
        first = replace(resolve_proof(data, pages, refs), number=1)
        initial = AgentReview(recommendation="aclarar", summary="Verificar el área.", findings=[], questions=[],
                              missing_documents=[], tasks=[])
        trace = Trace(citations={page, *refs.values()})
        second = {**data, "status": "pendiente", "detail": "La ampliación del área está autorizada."}
        incomplete = replace(resolve_proof({**second, "citations": ["F2"]}, pages, refs), revises=(1,))
        proven = replace(resolve_proof({**second, "citations": ["F1", "F2"]}, pages, refs), revises=(1,))
        kept, _ = reconcile(research, initial, {"oportunidades": [first], "revisor": [incomplete]}, trace)
        revised, receipts = reconcile(research, initial, {"oportunidades": [first], "revisor": [proven]}, trace)
        self.assertEqual(kept.recommendation, "descartar")
        self.assertEqual(revised.recommendation, "aclarar")
        self.assertEqual(receipts[0]["agent"], "revisor")
        self.assertEqual(set(revised.findings[0].citations), trace.citations)

    def test_incomplete_budget_audit_keeps_verified_terms(self):
        research = self.case("blind2-25")
        source = "23510:p8"
        text = "Level 1 projects have a maximum award of $400,000"
        request = "exp:request_usd:1"
        old = AgentFinding(topic="budget", status="cumple", detail="Topado a USD 400,000.",
                           citations=[source, request], quote=QuotedEvidence(citation=source, text=text),
                           budget=BudgetTerms(ceiling_usd=400_000, match_basis_points=0, match_basis="federal"))
        initial = AgentReview(recommendation="aclarar", summary=old.detail, findings=[old], questions=[],
                              missing_documents=[], tasks=[])
        proof = resolve_proof({"topic": "budget", "status": "cumple", "detail": "La partida queda dentro del tope.",
                               "page": source, "quote": text, "citations": ["F1"], "replaces": [1]},
                              {source: research.page("23510", 8)["text"]}, {"F1": request})
        trace = Trace(citations={source, request})
        revised, _ = reconcile(research, initial, {"revisor": [proof]}, trace)
        report, _ = consolidate(research, revised, trace.citations)
        self.assertEqual(report.ceiling_usd, 400_000)
        self.assertEqual(next(check.status for check in report.checks if check.id == "review_budget"), "cumple")

    def test_ceiling_requires_the_correct_track_and_current_uncontested_amount(self):
        research = self.case("blind2-25")
        source = "23510:p8"
        passages = {source: [research.page("23510", 8)["text"]]}
        request = research.case.facts["request_usd"][0]
        track = research.case.facts["iuse_track"][0]
        alternatives = (([request.model_copy(update={"value": 400_000})], [track], "cumple"),
                        ([request.model_copy(update={"value": 400_001})], [track], "pendiente"),
                        ([request, request.model_copy(update={"value": 400_001})], [track], None),
                        ([request], [track.model_copy(update={"value": "esl_level_2"})], None))
        for amounts, tracks, expected in alternatives:
            with self.subTest(amounts=amounts, tracks=tracks):
                case = research.case.model_copy(update={"facts": {**research.case.facts, "request_usd": amounts, "iuse_track": tracks}})
                proofs = clause_findings(Research(case, self.corpus), passages)
                self.assertEqual([proof.status for proof in proofs if proof.topic == "budget"], [expected] if expected else [])

    def test_future_amendment_cannot_supply_a_current_eligibility_clause(self):
        research = self.case("blind2-18")
        source = "351241:p2"
        text = research.page("351241", 2)["text"]
        published = next(document.available_on for document in research.active_docs if document.id == "351241")
        day = published - timedelta(days=1)
        facts = {key: [record.model_copy(update={"observed_on": day}) for record in records]
                 for key, records in research.case.facts.items()}
        historical = Research(research.case.model_copy(update={"as_of": day, "facts": facts}), self.corpus)
        self.assertTrue(clause_findings(research, {source: [text]}))
        self.assertFalse(clause_findings(historical, {source: [text]}))

    def test_recovery_cap_respects_the_type_of_lead_applicant(self):
        research = self.case("blind2-02")
        source = "291405:p18"
        text = research.page("291405", 18)["text"]
        claimant = research.case.facts["applicant_type"][0]
        other = research.case.model_copy(update={"facts": {**research.case.facts,
            "applicant_type": [claimant.model_copy(update={"value": "tribal_government"})]}})
        violation = "exp:treatment_recovery_usd:1"
        state = clause_findings(research, {source: [text]})
        tribe = clause_findings(Research(other, self.corpus), {source: [text]})
        self.assertTrue(any(proof.status == "pendiente" and violation in proof.citations for proof in state))
        self.assertFalse(any(violation in proof.citations for proof in tribe))

    def test_repairable_employer_signature_supersedes_a_misfiled_blocker(self):
        research = self.case("blind2-06")
        source = "301362:p17"
        wording = "A minimum of two (2) employer partners who are committed to hiring"
        refs = [source, "exp:hiring_employer_signatures:1", "exp:employer_association_represents_two:1"]
        finding = AgentFinding(topic="applicant", status="bloquea", detail="El segundo empleador no ha firmado.",
                               citations=refs, quote=QuotedEvidence(citation=source, text=wording))
        initial = AgentReview(recommendation="descartar", summary=finding.detail, findings=[finding], questions=[],
                              missing_documents=["Segunda carta"], tasks=[])
        before, _ = consolidate(research, initial, set(refs))
        self.assertEqual(before.recommendation, "descartar")
        corrected, _ = bind_clauses(research, initial, {source: [research.page("301362", 17)["text"]]})
        report, _ = consolidate(research, corrected, set(refs))
        self.assertEqual(report.recommendation, "aclarar")
        self.assertEqual(next(check.status for check in report.checks if check.id == "review_documents"), "pendiente")
        self.assertIn("Segunda carta", report.missing_documents)
