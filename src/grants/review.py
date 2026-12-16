"""Consolida la revisión con las condiciones y fuentes verificadas."""
# ##############################################################################
# ##### VERIFICADOR · consolidate (último filtro antes de CRIBA)              #####
# ##############################################################################
# Une hallazgos de los agentes con las reglas calculadas en el Report final;
# descarta citas que no existen o que no se consultaron.

import re

from .checks import RulesResult, check_rules
from .dossier import fact
from .eligibility_terms import EXTENSION_BUDGET, explicitly_covers_match
from .evidence_controls import component_limits, locked_branch_violation, locked_component_violation
from .finance_audit import (
    award_limits, combined_budget_terms, corrected_annual_caps, correct_typed_match, drop_estimated_bounds, drop_unquoted_bounds,
    locked_award_violation, verify_allocations,
)
from .models import AgentFinding, Check, Finding, QuotedEvidence, Report, Review, Task, content_id
from .operative_constraints import locked_condition
from .research import Research, normalize
from .requirement_dimensions import uses_identifier_as_count
from .explicit_thresholds import threshold_findings
from .verified_obligations import locked_verified_obligation, replaced_annual_limits

PACKAGES = {
    "349940": [
        ("SF-424 y registro SAM/UEI", "Cumplimiento"),
        ("SF-424A y narrativa presupuestal", "Finanzas"),
        ("Narrativa del proyecto", "Programa"),
        ("ETA-9143 y anexos de cada sitio de obra", "Programa"),
        ("Narrativa de contrapartida o prueba de exención", "Finanzas"),
    ],
    "305740": [
        ("SF-424 y SF-424A", "Finanzas"),
        ("Narrativa del sistema longitudinal", "Programa"),
        ("Evaluación de riesgos financieros", "Finanzas"),
    ],
    "hhs": [
        ("SF-424 y SF-424A", "Finanzas"),
        ("Descripción del proyecto y plan de sitios piloto", "Programa"),
        ("Documentación de estatus legal", "Cumplimiento"),
    ],
}

DISPOSITION_ORDER = {"preparar": 0, "aclarar": 1, "descartar": 2}
REVIEW_TOPICS = {
    "applicant": "elegibilidad del solicitante principal",
    "scope": "encaje del proyecto con el programa y su población objetivo",
    "budget": "monto y contrapartida aplicables",
    "documents": "documentos requeridos y responsables",
}
CONSORTIUM_LEAD = "consortia (track 3) projects must be led by a two-year ihe"
FARMWORKER_SCOPE = "eligible migrant and seasonal farmworkers and their dependents"
IVTP_RELEASE = "within 18 months (at the time of enrollment in hvrp)"
IVTP_RECENT = "veterans recently released (within the last 18 months from the date of hvrp enrollment)"
FILING_RECORD = re.compile(r"_(?:uploaded|attached|signed|certified)$|(?:^|_)(?:certification|certified|attestation)(?:_|$)")
APPLICANT_ELIGIBILITY = re.compile(r"\b(?:eligible applicants?|eligible to apply|an entity must be|who may submit)\b", re.I)


def verified_repairability(research: Research, finding: AgentFinding, quote: str, observed: set[str]) -> AgentFinding:
    if finding.topic != "applicant" or finding.status != "bloquea" or not APPLICANT_ELIGIBILITY.search(quote):
        return finding
    fields = {ref.split(":")[1] for ref in finding.citations if ref.startswith("exp:")}
    if not any(key == "applicant_type" or key.startswith(("applicant_is_", "lead_is_", "consortium_lead_"))
               or key.endswith(("_entity_confirmed", "_act_eligible")) for key in fields):
        return finding
    lock = fact(research.case, "fiscal_lead_fixed")
    refs = [item["citation"]["id"] for item in lock["observations"]]
    citations = list(dict.fromkeys([*finding.citations, *refs]))
    if lock["value"] is False and set(refs) <= observed and len(citations) <= 8:
        return finding.model_copy(update={"status": "pendiente", "citations": citations})
    return finding


def replaced_sources(research: Research, observed: set[str]) -> set[tuple[str, int]]:
    amendments = {doc.id for doc in research.active_docs if doc.kind == "amendment"}
    pages = {}
    for reference in observed:
        source, _, number = reference.partition(":p")
        if source in amendments and number.isdecimal():
            if page := research.page(source, int(number)):
                pages[reference] = page["text"]
    return {(notice, old_limit) for _, notice, old_limit, _ in replaced_annual_limits(research, pages)}


def assess_population(research: Research, finding: AgentFinding, quote: str) -> AgentFinding:
    """Bind cohort exclusions to population evidence, including the reviewed alternatives."""
    if finding.topic not in {"scope", "applicant"} or finding.status != "bloquea":
        return finding
    text = normalize(quote)
    fixed = fact(research.case, "fixed_participant_population")
    record: list[dict] = []
    if FARMWORKER_SCOPE in text:
        population = fact(research.case, "supports_eligible_farmworkers_or_dependents")
        if population["value"] is not False:
            return finding
        record = [population, fixed]
        excluded = fixed["value"] is True
        detail = ("La población definida no incluye trabajadores agrícolas migrantes o estacionales elegibles ni sus dependientes."
                  if excluded else "Confirmar la población que se inscribirá y su vínculo con trabajadores agrícolas elegibles.")
    elif IVTP_RELEASE in text:
        category = fact(research.case, "category")
        soonest = fact(research.case, "months_until_release_soonest")
        recent = fact(research.case, "recently_released_participants")
        value = soonest["value"]
        if category["value"] != 3 or type(value) is not int:
            return finding
        page = finding.quote.citation
        if not research.verified_quote(page, IVTP_RECENT, governing=True):
            return finding
        record = [category, soonest, recent, fixed]
        excluded = value > 18 and type(recent["value"]) is int and recent["value"] == 0 and fixed["value"] is True
        detail = (f"La cohorte fija de Categoría 3 incluye a personas cuya primera liberación sería en {value} meses "
                  "y registra cero participantes liberados recientemente. Queda fuera de ambas vías de inscripción."
                  if excluded else "Verificar las fechas de inscripción y la elegibilidad en ambas vías de liberación de IVTP.")
    else:
        return finding
    evidence = [item["citation"]["id"] for field in record for item in field["observations"]]
    references = list(dict.fromkeys([finding.quote.citation, *evidence, *finding.citations]))
    if len(references) > 8:
        return finding
    return finding.model_copy(update={"topic": "scope", "status": "bloquea" if excluded else "pendiente",
                                      "detail": detail, "citations": references})


def assess_findings(research: Research, review: Review | None, observed: set[str],
                    observed_excerpts: dict[tuple[str, int], str] | None = None):
    candidates = []
    rejected = set()
    revised_caps = corrected_annual_caps(research, observed) if review else {}
    revised_amounts = {amount for _, amount in revised_caps.values()}
    replaced = replaced_sources(research, observed) if review else set()
    for finding in review.findings if review else []:
        invalid = set(finding.citations) - observed
        invalid.update(key for key in finding.citations if research.citation(key) is None)
        anchor = finding.quote if isinstance(finding, AgentFinding) else None
        quote = anchor.text if anchor else None
        if anchor and anchor.excerpt is not None:
            quote = (observed_excerpts or {}).get((anchor.citation, anchor.excerpt))
        if anchor and (
            not quote or anchor.citation not in finding.citations or not research.verified_quote(
                anchor.citation, quote, governing=finding.topic in {"applicant", "scope", "budget"}
            )
        ):
            invalid.add(anchor.citation)
        if invalid:
            rejected.update(invalid)
            continue
        if anchor and anchor.excerpt is not None:
            quote = research.complete_excerpt(anchor.citation, quote)
            anchor = QuotedEvidence(citation=anchor.citation, text=quote)
            finding = finding.model_copy(update={"quote": anchor})
        if anchor:
            keys = [ref.split(":")[1] for ref in finding.citations if ref.startswith("exp:")]
            if uses_identifier_as_count(quote, keys):
                continue
            finding = assess_population(research, finding, quote)
            stale_annual_cap = finding.topic == "budget" and any(
                field == "annual_request_usd" and bound == "ceiling"
                and ((anchor.citation.split(":p")[0], amount) in replaced or
                     len(revised_amounts) == 1 and anchor.citation not in revised_caps and amount not in revised_amounts)
                for field, bound, amount in award_limits(quote)
            )
            if stale_annual_cap:
                finding = finding.model_copy(update={"status": "informa", "budget": None,
                                                     "detail": "Una corrección vigente sustituye este máximo anual."})
            if (finding.topic == "scope" and finding.status in {"bloquea", "pendiente"}
                    and EXTENSION_BUDGET.search(quote) and re.search(r"\bmay extend\b", normalize(quote))):
                finding = finding.model_copy(update={"status": "informa",
                                                     "detail": "El pasaje regula el presupuesto de una posible extensión."})
            if finding.status == "bloquea":
                finding = verified_repairability(research, finding, quote, observed)
                evidence_lock = fact(research.case, "application_evidence_fixed")
                lock_refs = {item["citation"]["id"] for item in evidence_lock["observations"]}
                keys = {ref.split(":")[1] for ref in finding.citations if ref.startswith("exp:")}
                substantive = keys - {"application_evidence_fixed", "grant_track", "grant_type", "documents"}
                if (evidence_lock["value"] is False and lock_refs <= observed and substantive
                        and all(FILING_RECORD.search(key) for key in substantive)
                        and len(set(finding.citations) | lock_refs) <= 8):
                    # A missing document can remain an open requirement even when filed under scope.
                    finding = finding.model_copy(update={"status": "pendiente",
                                                         "citations": list(dict.fromkeys([*finding.citations, *sorted(lock_refs)]))})
            finding = drop_estimated_bounds(finding, quote)
            finding = drop_unquoted_bounds(finding, quote)
            if (finding.budget and any(finding.budget.ceiling_usd == limit for _, limit in component_limits(quote))
                    and ("request_usd", "ceiling", finding.budget.ceiling_usd) not in award_limits(quote)):
                finding = finding.model_copy(update={
                    "budget": finding.budget.model_copy(update={"ceiling_usd": None}),
                })
            finding = correct_typed_match(research, finding, quote)
        candidates.append((finding, anchor, quote))

    # A literal applicant-type clause cannot alone establish project scope.
    applicant_passages = {
        (anchor.citation, normalize(quote)) for finding, anchor, quote in candidates
        if anchor and finding.topic == "applicant" and finding.status == "cumple"
    }
    sourced = []
    verified = []
    for finding, anchor, quote in candidates:
        detail = finding.detail
        if anchor:
            if finding.topic == "scope" and finding.status == "cumple" and (
                anchor.citation, normalize(quote)
            ) in applicant_passages:
                continue
            detail = f"{detail[:2400]}\nPasaje {anchor.citation} «{quote}»"
            verified.append(finding)
        sourced.append(Finding(detail=detail, citations=finding.citations))
    return sourced, verified, rejected


def unopposed_blocks(research: Research, findings: list[AgentFinding]) -> list[AgentFinding]:
    hard = [item for item in findings if item.quote and item.topic in {"applicant", "scope"}
            and any(key.startswith("exp:") for key in item.citations)]
    evidence_lock = fact(research.case, "application_evidence_fixed")
    if evidence_lock["value"] is True:
        lock_refs = {record["citation"]["id"] for record in evidence_lock["observations"]}
        hard.extend(item for item in findings if item.topic == "documents" and item.quote and item.quote.text
                    and lock_refs <= set(item.citations)
                    and any(key.startswith("exp:") and key not in lock_refs for key in item.citations)
                    and re.search(r"\b(?:required|must|cannot|not allowed|will not be accepted)\b",
                                  normalize(item.quote.text)))

    def condition(item):
        quote = item.quote
        return item.topic, quote.citation, quote.excerpt, normalize(quote.text or "")

    def observations(item):
        refs = {ref for ref in item.citations if ref.startswith("exp:") and not ref.endswith(":0")}
        material = {ref for ref in refs if ref.split(":")[1] not in {
            "applicant_type", "grant_track", "grant_type", "project_stage", "sam_active",
        } and not ref.split(":")[1].endswith(("_fixed", "_revisable"))}
        return material or refs

    supported = [item for item in hard if item.status == "cumple"]
    hard.extend(item for item in findings if item.topic in {"budget", "documents"}
                and item.status == "bloquea" and item.quote and item.quote.text
                and any(candidate.status == "bloquea" and set(candidate.citations) <= set(item.citations)
                        for candidate in threshold_findings(research, {item.quote.citation: item.quote.text})))
    return [item for item in hard if item.status == "bloquea" and not any(
        condition(item) == condition(other) and observations(item) <= observations(other) for other in supported
    )] + [
        item for item in findings if locked_award_violation(research, item) or locked_component_violation(research, item)
        or locked_branch_violation(research, item) or locked_condition(research, item)
        or locked_verified_obligation(research, item)
    ]


def assess_program(research: Research, rules: RulesResult, verified: list[AgentFinding]) -> None:
    existing = {check.id for check in rules.checks}
    for topic, label in REVIEW_TOPICS.items():
        if f"review_{topic}" in existing:
            continue
        choices = [item for item in verified if item.topic == topic and item.status != "informa"]
        if topic in {"applicant", "scope", "budget"}:
            choices = [item for item in choices if any(key.startswith("exp:") for key in item.citations)]
        budget_choices = choices
        blockers = unopposed_blocks(research, choices)
        if blockers:
            choices = blockers
        statuses = {item.status for item in choices}
        references = list(dict.fromkeys(key for item in choices for key in item.citations))
        status = "bloquea" if blockers else "cumple" if statuses == {"cumple"} else "pendiente"
        prioritized = sorted(choices, key=lambda item: item.status == "cumple")
        detail = prioritized[0].detail if prioritized else f"Verificar {label} con el anuncio y el expediente."
        if topic == "budget":
            budget = combined_budget_terms(research, budget_choices)
            if budget is not None:
                if budget.ceiling_usd is None and rules.ceiling_usd is not None:
                    budget = budget.model_copy(update={"ceiling_usd": rules.ceiling_usd})
                numeric = research.verify_budget(budget)
                if (
                    rules.ceiling_usd is not None and budget.ceiling_usd != rules.ceiling_usd
                    or rules.required_match_usd is not None and numeric["required_match_usd"] != rules.required_match_usd
                ):
                    status = "bloquea" if blockers else "pendiente"
                    detail = "La interpretación del presupuesto difiere del requisito comprobado."
                else:
                    rules.ceiling_usd = budget.ceiling_usd
                    rules.required_match_usd = numeric["required_match_usd"]
                    if numeric["status"] == "pendiente" and not blockers:
                        status = "pendiente"
                        required = numeric["required_match_usd"]
                        detail = (
                            f"Ajustar el presupuesto. Contrapartida calculada: USD {required:,}."
                            if required is not None else "Acreditar el monto y la contrapartida."
                        )
                references = list(dict.fromkeys([*references, *numeric["citations"]]))
            elif status == "cumple" and not any(explicitly_covers_match(research, item) for item in budget_choices):
                status = "pendiente"
                detail = "Confirmar el límite y la base de la contrapartida."
        rules.checks.append(Check(id=f"review_{topic}", status=status, detail=detail, citations=references))


def consortium_lead_constraint(
    research: Research, verified: list[AgentFinding], observed: set[str], excerpts: dict[tuple[str, int], str],
) -> tuple[Check, Finding] | None:
    track = fact(research.case, "track")
    lead = fact(research.case, "fiscal_lead_two_year_ihe")
    if track["value"] != 3 or lead["value"] is True:
        return None
    evidence = [item["citation"]["id"] for record in (track, lead) for item in record["observations"]]
    if not set(evidence) <= observed:
        return None
    for item in verified:
        anchor = item.quote
        quote = anchor.text or excerpts.get((anchor.citation, anchor.excerpt), "")
        if CONSORTIUM_LEAD not in normalize(quote) or not research.verified_quote(anchor.citation, quote, governing=True):
            continue
        disqualified = lead["value"] is False
        detail = ("Track 3 exige que la institución líder sea de dos años. El líder fiscal del expediente es de otro tipo."
                  if disqualified else "Confirmar que la institución que lidera Track 3 sea de dos años.")
        partners = fact(research.case, "two_year_subawardees")
        partners_refs = [entry["citation"]["id"] for entry in partners["observations"]]
        refs = [anchor.citation, *evidence]
        count = partners["value"]
        if type(count) is int and count >= 0 and set(partners_refs) <= observed and len(refs + partners_refs) <= 8:
            detail += f" El expediente registra {count} subbeneficiarios de dos años y el requisito de liderazgo se aplica por separado."
            refs.extend(partners_refs)
        return (Check(id="review_applicant", status="bloquea" if disqualified else "pendiente",
                      detail=detail, citations=refs),
                Finding(detail=f"{detail}\nPasaje {anchor.citation} «{quote}»", citations=refs[:8]))
    return None


# Último paso del verificador: reglas calculadas + hallazgos validados = Report final.
def consolidate(
    research: Research, review: Review | None = None, observed_citations: set[str] | None = None,
    *, rule_result: RulesResult | None = None, observed_excerpts: dict[tuple[str, int], str] | None = None,
) -> tuple[Report, list[str]]:
    case, notice = research.case, research.notice
    rules = rule_result.model_copy(deep=True) if rule_result is not None else check_rules(case, research.opportunity)
    findings, verified, invalid_citations = assess_findings(
        research, review, observed_citations or set(), observed_excerpts,
    )
    leadership = None
    if rules.requires_review:
        assess_program(research, rules, verified)
        leadership = consortium_lead_constraint(research, verified, observed_citations or set(), observed_excerpts or {})
        if leadership:
            constraint, evidence = leadership
            rules.checks = [constraint if check.id == constraint.id else check for check in rules.checks]
            findings = [item for item in findings if CONSORTIUM_LEAD not in normalize(item.detail)] + [evidence]
        findings, allocations = verify_allocations(research, findings, observed_excerpts=observed_excerpts)
        check = next((item for item in rules.checks if item.id == "review_budget"), None)
        if check is not None and allocations:
            supported = next((item for item in allocations if item.status == "pendiente"), allocations[0])
            if supported.status == "pendiente" and check.status != "bloquea":
                check.status = "pendiente"
                check.detail = supported.detail
            elif check.status == "cumple":
                check.detail = supported.detail
            else:
                check.detail = f"{check.detail[:2400]} {supported.detail}"
            check.citations = list(dict.fromkeys([*supported.citations, *check.citations]))
    recommendation = rules.recommendation
    issues = [check.detail for check in rules.checks if check.status != "cumple"]
    questions = [check.detail[:180] for check in rules.checks if check.status == "pendiente"]
    if review:
        requested = review.recommendation if findings else "aclarar"
        if requested == "descartar" and not unopposed_blocks(research, verified):
            requested = "aclarar"
        if invalid_citations and requested == "preparar":
            requested = "aclarar"
        recommendation = max(recommendation, requested, key=DISPOSITION_ORDER.__getitem__)
        questions.extend(review.questions)

    package_key = notice.id if notice else ""
    if package_key in {"325605", "326576"}:
        package_key = "hhs"
    expected_documents = {
        title: owner for title, owner in PACKAGES.get(package_key, []) if title not in case.documents
    }
    missing = list(dict.fromkeys([*expected_documents, *(review.missing_documents if review else [])]))
    tasks = []
    if recommendation == "preparar":
        tasks = [
            Task(title=f"Preparar {title}", owner=owner)
            for title, owner in expected_documents.items()
        ]
        if review:
            known_titles = {task.title.casefold() for task in tasks}
            for proposed in review.tasks:
                if proposed.title.casefold() not in known_titles:
                    tasks.append(proposed)
                    known_titles.add(proposed.title.casefold())
        if not tasks:
            tasks.append(Task(title="Revisar el paquete de solicitud", owner="Desarrollo"))

    cited = dict.fromkeys(
        key for item in [*rules.checks, *findings] for key in item.citations
    )
    sources = []
    for key in cited:
        source = research.citation(key)
        if source is None:
            raise ValueError(f"La comprobación cita una página sin evidencia en el índice: {key}")
        sources.append(source)
    blocking = [check for check in rules.checks if check.status == "bloquea"]
    supported_pending = [check for check in rules.checks if check.status == "pendiente"
                         and any(":p" in ref for ref in check.citations)]
    if recommendation == "descartar" and blocking:
        summary = blocking[0].detail
    elif recommendation == "aclarar" and supported_pending:
        summary = supported_pending[0].detail
    elif leadership:
        summary = leadership[0].detail
    elif review and not invalid_citations and findings and recommendation == review.recommendation:
        summary = review.summary
    elif issues:
        summary = issues[0]
    elif recommendation == "aclarar":
        summary = "Falta verificar la evidencia necesaria para preparar la solicitud."
    else:
        summary = "Las condiciones comprobadas permiten preparar un proyecto interno."
    if invalid_citations:
        questions.append("Revisar las afirmaciones que llegaron sin citas recuperadas y verificables.")
    _, window = research.opportunity.deadline_at(case.as_of)
    report = Report(
        recommendation=recommendation, summary=summary,
        findings=findings,
        questions=list(dict.fromkeys(questions))[:16], missing_documents=missing[:16],
        tasks=tasks[:16], dossier_id=case.id, dossier_sha256=content_id(case),
        organization=case.organization, project_title=case.project_title, synthetic=case.synthetic,
        opportunity=research.opportunity.number, opportunity_title=research.opportunity.title,
        as_of=case.as_of, notice_id=notice.id if notice else None,
        notice_version=research.opportunity.version_at(case.as_of), deadline=window.closes_on if window else None,
        deadline_time_et=window.time_et if window else None, request_usd=rules.request_usd,
        match_usd=rules.match_usd, required_match_usd=rules.required_match_usd, category=rules.category,
        ceiling_usd=rules.ceiling_usd, checks=rules.checks, sources=sources,
    )
    return report, sorted(invalid_citations)
