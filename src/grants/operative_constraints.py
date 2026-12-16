"""Compute qualified grant conditions from retrieved literal passages."""
# ##############################################################################
# ##### VERIFICADOR · rol, rama, cohorte y presentación                       #####
# ##############################################################################
# Recalcula condiciones del pasaje literal contra los valores fechados.

import re

from .dossier import fact
from .finance_audit import OUTSIDE_FUNDING_RANGE, award_limits
from .models import AgentFinding, BudgetTerms, QuotedEvidence
from .research import Research, normalize


ROLE_SEPARATION = re.compile(
    r"\b(?:We require that|It is required that|[A-Z]{2,8} requires that) the (?P<first>[\w -]{3,60}?) be a different person "
    r"(?:than|from) the (?P<second>[\w -]{3,60}?)\.", re.I,
)
NOMINATION = re.compile(
    r"If you are tenured or on a tenure track and teach full time at an institution of higher education "
    r"that is not exempt from nomination, your institution must nominate you to apply for a Summer Stipend\.", re.I,
)
STIPEND_TERM = re.compile(
    r"Summer Stipends support two consecutive months of research and writing\. "
    r"You must work full[- ]time on your project\.", re.I,
)
TRIO_PARTICIPANTS = re.compile(
    r"At least two[- ]thirds of the students to be served will be low[- ]+income individuals who are "
    r"first[- ]+generation college students[;.]", re.I,
)
DISTINCT_TARGET_AREA = re.compile(
    r"An applicant may submit more than one application for an? [\w -]{2,40} Program grant so long as each "
    r"application describes a project that serves a different target area \(34 CFR \d+\.\d+\(a\)\)\.", re.I,
)
LETTER_OF_INTENT = re.compile(
    r"\b[\w ]{3,45}? full proposal deadline\s*[-–]\s*if you submitted a letter of intent then you can "
    r"submit the full proposal\.", re.I,
)
OUTRIGHT_BRANCH = re.compile(
    r"If you are applying to the (?P<branch>[\w -]{3,40}?) level, you may request up to "
    r"\$(?P<ceiling>[\d,]+) in outright funds\. You may not request federal matching funds at this stage\.", re.I,
)


def status(fits, locked):
    return "cumple" if fits is True else "bloquea" if fits is False and locked is True else "pendiente"


def field_name(label):
    return re.sub(r"\W+", "_", normalize(label)).strip("_")


def conditions(research: Research, passages: dict[str, list[str]]) -> list[AgentFinding]:
    """Recheck role, branch, cohort and filing requirements against dated values."""
    records = {key: fact(research.case, key) for key in research.case.facts}
    found = {}

    def value(key):
        return records.get(key, {}).get("value")

    def number(key):
        result = value(key)
        return result if type(result) is int else None

    def add(page, quote, topic, keys, fits, detail, *, lock=None, terms=None):
        if any(not records.get(key, {}).get("observations") for key in keys):
            return
        locked = value(lock)
        if lock == "budget_revisable":
            locked = locked is False
        cited_keys = [*keys, lock] if locked is not None and lock in records else keys
        refs = [entry["citation"]["id"] for key in cited_keys for entry in records[key]["observations"]]
        if len(refs) > 7 or not research.verified_quote(page, quote, governing=True):
            return
        finding = AgentFinding(topic=topic, status=status(fits, locked), detail=detail, citations=[page, *refs],
                               quote=QuotedEvidence(citation=page, text=quote), budget=terms)
        identity = (page, topic, tuple(keys))
        found.setdefault(identity, finding)

    for page, fragments in passages.items():
        text = " ".join(max(fragments, key=len).split()) if fragments else ""
        for match in ROLE_SEPARATION.finditer(text):
            first, second = (field_name(match[key]) for key in ("first", "second"))
            for field in (f"{first}_is_{second}", f"{second}_is_{first}"):
                if field in records:
                    same = value(field)
                    add(page, match[0], "applicant", (field,), None if same is None else same is False,
                        f"El aviso exige que {match['first']} y {match['second']} sean personas distintas.",
                        lock="pi_assignment_fixed")
        nomination = ("full_time_faculty", "tenured_or_tenure_track", "institution_nomination_exempt",
                      "faculty_nomination_received")
        if all(key in records for key in nomination) and (match := NOMINATION.search(text)):
            full_time, tenured, waived, nominated = map(value, nomination)
            waived = waived is True or full_time is False or tenured is False
            required = full_time is True and tenured is True and value("institution_nomination_exempt") is False
            fits = True if waived or nominated is True else False if required and nominated is False else None
            add(page, match[0], "applicant", nomination, fits,
                "La nominación institucional aplica a la docencia de tiempo completo con plaza, salvo exención. "
                "La constancia vigente determina si la candidatura puede presentarse.", lock="institutional_slot_fixed")
        stipend = ("project_months", "consecutive_months", "full_time_on_project")
        if all(key in records for key in stipend) and (match := STIPEND_TERM.search(text)):
            months, consecutive, work = map(value, stipend)
            fits = None if None in (months, consecutive, work) else months == 2 and consecutive is True and work is True
            add(page, match[0], "scope", stipend, fits, "La beca exige dos meses consecutivos de dedicación completa.",
                lock="project_design_fixed")
        cohort = ("student_participants", "low_income_first_generation_students_count")
        total, qualifying = map(number, cohort)
        if total and qualifying is not None and (match := TRIO_PARTICIPANTS.search(text)):
            add(page, match[0], "scope", cohort, qualifying * 3 >= total * 2,
                f"El expediente confirma {qualifying} de {total} estudiantes con ambas condiciones. Se requieren dos tercios.",
                lock="participant_roster_fixed")
        area = ("other_eoc_application_submitted", "target_area_separate_from_prior_submission")
        if all(key in records for key in area) and (match := DISTINCT_TARGET_AREA.search(text)):
            other, separate = map(value, area)
            fits = True if other is False or separate is True else False if other is True and separate is False else None
            add(page, match[0], "scope", area, fits,
                "Si hay otra solicitud, el aviso exige que cada propuesta cubra una zona diferente.", lock="project_design_fixed")
        intent = ("grant_track", "adaptation_letter_of_intent_submitted", "letter_of_intent_submitted_by_deadline")
        if all(key in records for key in intent) and value("grant_track") == "Adaptation" and (match := LETTER_OF_INTENT.search(text)):
            submitted, timely = (value(key) for key in intent[1:])
            fits = None if None in (submitted, timely) else submitted is True and timely is True
            add(page, match[0], "documents", intent, fits,
                "El envío completo de Adaptation requiere una carta de intención registrada a tiempo.",
                lock="application_evidence_fixed")
        for match in OUTRIGHT_BRANCH.finditer(text):
            funds = "federal_matching_funds_requested"
            if normalize(str(value("grant_track"))) != normalize(match["branch"]):
                continue
            ceiling = int(match["ceiling"].replace(",", ""))
            requested = number("request_usd")
            matching = value(funds)
            fits = None if requested is None or matching is None else requested <= ceiling and matching is False
            add(page, match[0], "budget", ("grant_track", "request_usd", funds), fits,
                f"{match['branch']} admite fondos directos hasta USD {ceiling:,} y excluye fondos federales de contrapartida.",
                lock="budget_revisable", terms=BudgetTerms(ceiling_usd=ceiling, match_basis_points=0, match_basis="federal"))
        for match in OUTSIDE_FUNDING_RANGE.finditer(text):
            limits = {kind: amount for field, kind, amount in award_limits(match[0]) if field == "request_usd"}
            if len(limits) != 2:
                continue
            floor, ceiling = limits["minimum"], limits["ceiling"]
            requested = number("request_usd")
            fits = None if requested is None else floor <= requested <= ceiling
            add(page, match[0], "budget", ("request_usd",), fits,
                f"El formulario federal admite una solicitud de USD {floor:,} a USD {ceiling:,}.", lock="budget_revisable")
    return list(found.values())


def locked_condition(research: Research, finding: AgentFinding) -> bool:
    if (finding.topic not in {"budget", "documents"} or finding.status != "bloquea"
            or not finding.quote or not finding.quote.text):
        return False
    return any(item.topic == finding.topic and item.status == "bloquea" and set(item.citations) <= set(finding.citations)
               for item in conditions(research, {finding.quote.citation: [finding.quote.text]}))
