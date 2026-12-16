"""Resolve bounded, source-backed corrections to an existing grant review."""
# ##############################################################################
# ##### VERIFICADOR · correcciones del modo de auditoría sin proof_audit      #####
# ##############################################################################
# audit_review aplica correcciones acotadas de LUIS y SOLER. La demo usa reconcile.

import re

from .agents import Trace
from .dossier import fact
from .finance_audit import verify_allocations
from .models import AgentFinding, AgentReview, Finding
from .research import PROJECT_DOCUMENTS, PROJECT_EVIDENCE, Research, normalize
from .review import assess_findings, consolidate


APPLICATION_PER_AREA = re.compile(
    r"\b(?:must|shall|(?:is|are) required to) (?:submit|file) (?:a )?(?:distinct|separate) applications? "
    r"(?:for|in) each\b"
)
PACKAGE_DETAIL = re.compile(
    r"(?:solicitud|aplicaci[oó]n|formulario|sf-424|application|form).*"
    r"(?:distint|separad|estados?|territorio|separate|states?|service area)"
)
ELIGIBILITY_RELIEF = re.compile(r"\b(?:is|are) (?:no longer|not) restricted to\b")
DOCUMENT_OBLIGATION = re.compile(
    r"\b(?:submit|attach|include|provide|letter[s]? of commitment|grantor contact|past performance data)\b"
)
DOCUMENT_WAIVERS = (
    ("category a applicants do not need to submit past performance data",
     "prior_nfjp_cst_2020_2023", "past_performance_chart_attached",
     "La enmienda exime a Categoría A de adjuntar el cuadro. ETA usa los datos de desempeño de PY2022.",
     ("past performance", "desempeño pasado", "cuadro de desempeño", "cuadro de datos de desempeño")),
    ("territories and possessions are not required to provide a pdf printout",
     "territory_or_possession", "statsamerica_pdf",
     "La enmienda exime al solicitante territorial del PDF de StatsAmerica. El radio de 50 millas sigue vigente.",
     ("statsamerica",)),
)


def facts_in(finding: AgentFinding) -> set[str]:
    return {ref for ref in finding.citations if ref.startswith("exp:") and ref != PROJECT_EVIDENCE}


def evidence_text(finding: AgentFinding, trace: Trace) -> str:
    quote = finding.quote
    return normalize(quote.text or trace.excerpts.get((quote.citation, quote.excerpt), "")) if quote else ""


def same_condition(first: AgentFinding, second: AgentFinding, trace: Trace) -> bool:
    if first.topic != second.topic or not first.quote or not second.quote:
        return False
    if first.quote.citation != second.quote.citation:
        return False
    left, right = evidence_text(first, trace), evidence_text(second, trace)
    return bool(left and right and (left in right or right in left))


def is_application_package(finding: AgentFinding, trace: Trace) -> bool:
    if finding.topic != "scope" or finding.status not in {"bloquea", "pendiente"}:
        return False
    return bool(APPLICATION_PER_AREA.search(evidence_text(finding, trace))
                and PACKAGE_DETAIL.search(normalize(finding.detail)))


def separate_application_correction(
    current: AgentReview, verified: dict[str, list[AgentFinding]], trace: Trace,
) -> tuple[AgentReview, dict] | None:
    confirmations = [
        (author, item) for author, findings in verified.items() for item in findings
        if is_application_package(item, trace) and facts_in(item)
    ]
    agreed = next(((first, second) for author, first in confirmations for other, second in confirmations
                   if other != author and facts_in(first) & facts_in(second)), None)
    if agreed is None or not any(is_application_package(item, trace) for item in current.findings):
        return None
    detail = "Separar las solicitudes y revisar el formulario de cada territorio antes del cierre."
    updated = [
        item.model_copy(update={"status": "pendiente"}) if is_application_package(item, trace) else item
        for item in current.findings
    ]
    citations = list(dict.fromkeys(citation for item in agreed for citation in item.citations))
    return current.model_copy(update={"recommendation": "aclarar", "summary": detail, "findings": updated}), {
        "agent": "validacion", "topic": "scope", "status": "pendiente", "detail": detail, "citations": citations,
    }


def reopen_after_removed_restriction(
    current: AgentReview, corrections: dict[str, list[AgentFinding]], trace: Trace,
) -> tuple[AgentReview, list[dict]]:
    findings = list(current.findings)
    applied = []
    for index, blocker in enumerate(current.findings):
        facts = facts_in(blocker)
        if blocker.topic != "applicant" or blocker.status != "bloquea" or not facts:
            continue
        confirmations = [next((item for item in entries if item.status == "cumple"
                               and same_condition(item, blocker, trace) and facts <= facts_in(item)
                               and ELIGIBILITY_RELIEF.search(evidence_text(item, trace))), None)
                         for entries in corrections.values()]
        if len(confirmations) != 2 or not all(confirmations):
            continue
        first, second = confirmations
        findings[index] = first
        applied.append({"agent": "validacion", "topic": "applicant", "status": "cumple",
                        "detail": first.detail,
                        "citations": list(dict.fromkeys([*first.citations, *second.citations]))})
    return current.model_copy(update={"findings": findings}), applied


def resolve_document_check(
    research: Research, initial: AgentReview, verified: dict[str, list[AgentFinding]],
    confirmed: set[str], trace: Trace,
) -> tuple[AgentReview, dict] | None:
    held = [item for item in initial.findings if item.topic == "documents"
            and item.status in {"bloquea", "pendiente"}]
    if initial.missing_documents and not held:
        return None
    for specialist, entries in verified.items():
        for proof in entries:
            refs = facts_in(proof)
            quote = evidence_text(proof, trace)
            if (proof.status != "cumple" or not refs or not refs <= confirmed
                    or not DOCUMENT_OBLIGATION.search(quote)):
                continue
            waiver = next((rule for rule in DOCUMENT_WAIVERS if rule[0] in quote), None)
            retired = ()
            if waiver:
                _, eligibility, document, detail, retired = waiver
                condition, observation = (fact(research.case, key) for key in (eligibility, document))
                applicable = condition["value"] is True and observation["status"] == "confirmado"
                premises = {item["citation"]["id"] for item in condition["observations"]}
                documents = {item["citation"]["id"] for item in observation["observations"]}
                if not applicable or not premises <= refs or not documents <= confirmed:
                    continue
                if not research.verified_quote(proof.quote.citation, quote, governing=True):
                    continue
                authority = research.citation(proof.quote.citation).available_on
                if any(not (facts_in(item) & documents) for item in held):
                    continue
                held_sources = [research.citation(item.quote.citation) if item.quote else None for item in held]
                if any(not source or source.available_on > authority for source in held_sources):
                    continue
                references = list(dict.fromkeys([*proof.citations, *sorted(documents)]))
                if len(references) > 8:
                    continue
                proof = proof.model_copy(update={"topic": "documents", "detail": detail, "citations": references,
                                                 "budget": None})
            elif proof.topic != "documents" or PROJECT_DOCUMENTS not in refs or any(
                not same_condition(item, proof, trace) or not facts_in(item) <= refs for item in held
            ):
                continue
            findings = [item for item in initial.findings if item not in held]
            if len(findings) >= 12:
                continue
            questions = [question for question in initial.questions if all(question != item.detail for item in held)
                         and not any(term in normalize(question) for term in retired)]
            tasks = [task for task in initial.tasks if not any(term in normalize(task.title) for term in retired)]
            updated = initial.model_copy(update={
                "findings": [*findings, proof], "missing_documents": [], "questions": questions, "tasks": tasks,
            })
            return updated, {"agent": specialist, "topic": proof.topic, "status": proof.status,
                             "detail": proof.detail, "citations": proof.citations}
    return None


def resolve_allocation_check(
    research: Research, initial: AgentReview, proposals: list[AgentFinding], confirmed: set[str], trace: Trace,
) -> tuple[AgentReview, dict] | None:
    for proof in proposals:
        facts = facts_in(proof)
        if (proof.topic != "budget" or proof.status != "cumple" or proof.budget is None
                or proof.quote is None or not facts or not facts <= confirmed):
            continue
        replacement = [item for item in initial.findings if same_condition(item, proof, trace)]
        if not replacement or any(not facts_in(item) <= facts for item in replacement):
            continue
        terms = research.verify_budget(proof.budget)
        if terms["status"] != "cumple":
            continue
        citation, quote = proof.quote.citation, evidence_text(proof, trace)
        candidate = Finding(detail=f"{proof.detail}\nPasaje {citation} «{quote}»", citations=proof.citations)
        _, allocation = verify_allocations(research, [candidate])
        if len(allocation) != 1 or allocation[0].status != "cumple":
            continue
        computed = allocation[0]
        kept = [item for item in initial.findings if item not in replacement]
        updated = initial.model_copy(update={"findings": [*kept, proof]})
        return updated, {"agent": "revisor", "topic": "budget", "status": "cumple",
                         "detail": computed.detail, "citations": computed.citations}
    return None


def audit_review(
    research: Research, initial: AgentReview, corrections: dict[str, list[AgentFinding]], trace: Trace,
) -> tuple[AgentReview, list[dict]]:
    def checked(review):
        return consolidate(research, review, trace.citations, observed_excerpts=trace.excerpts)[0]

    baseline = checked(initial)
    original_checks = {check.id: check.status for check in baseline.checks}
    confirmed = {
        item["citation"]["id"] for record in research.get_dossier(sorted(research.case.facts)[:20])["facts"]
        if record["status"] == "confirmado" for item in record["observations"]
    }
    if research.case.documents:
        confirmed.add(PROJECT_DOCUMENTS)
    verified = {
        author: assess_findings(
            research, initial.model_copy(update={"findings": findings}), trace.citations, trace.excerpts,
        )[1]
        for author, findings in corrections.items()
    }
    if original_checks.get("review_budget") == "cumple" and baseline.recommendation == "preparar":
        for proof in verified.get("revisor", []):
            if (proof.topic != "budget" or proof.status != "pendiente" or not facts_in(proof)
                    or not facts_in(proof) <= confirmed or len(initial.findings) >= 12):
                continue
            citation, quote = proof.quote.citation, evidence_text(proof, trace)
            candidate = Finding(detail=f"{proof.detail}\nPasaje {citation} «{quote}»", citations=proof.citations)
            _, allocations = verify_allocations(research, [candidate])
            if not allocations or allocations[0].status != "pendiente":
                continue
            constraint = allocations[0]
            if type(fact(research.case, constraint.id)["value"]) is not int:
                continue
            proposed = initial.model_copy(update={"recommendation": "aclarar", "summary": constraint.detail,
                                                  "findings": [*initial.findings, proof]})
            if checked(proposed).recommendation == "aclarar":
                return proposed, [{"agent": "revisor", "topic": "budget", "status": "pendiente",
                                   "detail": constraint.detail, "citations": constraint.citations}]
    current = initial
    accepted = []
    settled = set()
    if original_checks.get("review_documents") == "pendiente" and original_checks.get("deadline") == "cumple":
        document_resolution = resolve_document_check(research, current, verified, confirmed, trace)
        if document_resolution:
            current, correction = document_resolution
            accepted.append(correction)
            settled.add("documents")
    if original_checks.get("review_budget") == "pendiente" and original_checks.get("deadline") == "cumple":
        allocation_resolution = resolve_allocation_check(research, current, verified.get("revisor", []), confirmed, trace)
        if allocation_resolution:
            current, correction = allocation_resolution
            accepted.append(correction)
            settled.add("budget")
    for author, findings in verified.items():
        for correction in findings:
            if correction.topic in settled:
                continue
            facts = facts_in(correction)
            condition = f"review_{correction.topic}"
            if not facts or not facts <= confirmed or condition not in original_checks:
                continue
            if baseline.recommendation == "descartar" and (
                correction.topic not in {"applicant", "scope"} or correction.status != "bloquea"
            ):
                continue
            matches = [finding for finding in current.findings if same_condition(finding, correction, trace)]
            if any(finding.status == correction.status and facts <= facts_in(finding) for finding in matches):
                continue
            if correction.status == "bloquea" and baseline.recommendation != "descartar":
                corroborated = any(
                    alternate.status == "bloquea" and same_condition(correction, alternate, trace)
                    and facts.intersection(facts_in(alternate))
                    for other, entries in verified.items() if other != author for alternate in entries
                )
                if not corroborated:
                    continue

            # Resolve an already cited pending condition only when the correction adds facts
            # and accounts for the observations that were in the draft.
            superseded = [
                finding for finding in matches
                if finding.status == "pendiente" and correction.status == "cumple"
                and facts_in(finding) < facts
            ]
            retained = [finding for finding in current.findings if finding not in superseded]
            if len(retained) >= 12:
                continue
            proposal = current.model_copy(update={"findings": [*retained, correction]})
            provisionally_checked = checked(proposal)
            status = {check.id: check.status for check in provisionally_checked.checks}
            # Keep every completed original check and a conclusive original disposition.
            if any(status[key] != value for key, value in original_checks.items() if value != "pendiente"):
                continue
            if baseline.recommendation != "aclarar" and provisionally_checked.recommendation != baseline.recommendation:
                continue
            current = proposal
            accepted.append({
                "agent": author, "topic": correction.topic, "status": correction.status,
                "detail": correction.detail, "citations": correction.citations,
            })

    if baseline.recommendation == "aclarar" and accepted:
        proposed = current.model_copy(update={
            "recommendation": "preparar",
            "summary": "La revisión de las constancias y las cláusulas permite preparar el proyecto interno.",
        })
        final = checked(proposed)
        current_checks = {check.id: check.status for check in final.checks}
        advanced = any(current_checks[key] != "pendiente" for key in original_checks
                       if original_checks[key] == "pendiente")
        if advanced and final.recommendation == "preparar":
            return proposed, accepted
        if advanced and final.recommendation == "descartar":
            block = next((item for item in accepted if item["status"] == "bloquea"), None)
            if block:
                return current.model_copy(update={"recommendation": "descartar", "summary": block["detail"]}), accepted

    if baseline.recommendation == "descartar" and original_checks.get("deadline") == "cumple":
        confirmed_findings = {
            author: [item for item in findings if facts_in(item) <= confirmed]
            for author, findings in verified.items()
        }
        remedy = separate_application_correction(current, confirmed_findings, trace)
        if remedy is not None:
            proposed, correction = remedy
            if checked(proposed).recommendation == "aclarar":
                return proposed, [*accepted, correction]
        reopened, relief = reopen_after_removed_restriction(current, confirmed_findings, trace)
        if relief:
            proposed = reopened.model_copy(update={"recommendation": "preparar", "summary": relief[0]["detail"]})
            result = checked(proposed)
            if result.recommendation != "descartar":
                return proposed.model_copy(update={"recommendation": result.recommendation}), [*accepted, *relief]

    return current, accepted
