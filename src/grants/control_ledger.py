"""Select material observations for a required, source-backed specialist check."""
# ##############################################################################
# ##### VERIFICADOR · comprobaciones obligatorias para SOLER                  #####
# ##############################################################################
# material_fields elige las constancias delicadas que SOLER debe resolver sí o sí.

import re

from .dossier import fact
from .models import AgentFinding, QuotedEvidence


ROLE_KEYS = re.compile(
    r"(?:^|_)(?:pi|director|lead|applicant|faculty|appointment|personnel|staff|staffing|fte|college|ihe|institution|organization)(?:_|$)"
)
DESIGN_KEYS = re.compile(
    r"(?:^|_)(?:participants?|students?|population|scope|collaboration|partners?|venue|period|months?|years?|start)(?:_|$)"
)
DOCUMENT_KEYS = re.compile(r"_(?:uploaded|signed|attached|certified|verified|received|approved)$|^invited_to_")
DECISIVE_VALUES = re.compile(r"(?:^|_)(?:percent|ratio|fte|overlap|poverty|publications?|doctoral|closure|participations?|adviser|planning|pages)(?:_|$)")
IDENTITY_WORDS = {"is", "are", "has", "have", "holds", "role", "status"}
SENTENCES = re.compile(r"(?<=[.!?])\s+(?=(?:\([A-Z0-9]+\) )?[A-Z])")
ELIGIBILITY_PROHIBITION = re.compile(
    r"\b(?:may not be|may not serve as|must not be|must not serve as|cannot be|"
    r"are not eligible to (?:be|serve as))\b",
    re.I,
)
EXCEPTION = re.compile(r"\b(?:except|unless|provided that|subject to|exempt|if|when|while)\b", re.I)
COLLECTION_APPLICATION_LIMIT = re.compile(
    r"You may submit only one application under this notice\. However, distinct collecting entities "
    r"within a larger organization, [^.]{20,250}? may each apply separately\.",
    re.I,
)
PROFESSIONAL_STAFF = re.compile(
    r"An institution uses a professional staff if it employs at least one staff member, or the full-time equivalent, "
    r"whether paid or unpaid, primarily engaged in the acquisition, care, or exhibition to the public of objects "
    r"owned or used by the institution\.", re.I,
)
POVERTY_RATE = re.compile(
    r"\(\d+\) An LEA in which (\d{1,3}) percent or more of the students served by the LEA are from families "
    r"with an income below the poverty line \(as defined in section [^)]+\(\d+\) of the ESEA\)\.",
    re.I,
)
OVERLAPPING_DIRECTOR_AWARD = re.compile(
    r"The project director may not hold a full\s*-\s*time NEH individual award during the period of performance\.", re.I,
)
REFERENCE_AUTHOR = re.compile(
    r"The sponsoring scientist is not allowed to serve as an author of a reference letter, unless the "
    r"sponsoring scientist is also the proposer's doctoral adviser\.", re.I,
)


def words(value: str) -> set[str]:
    result = set()
    for word in re.findall(r"[a-z]+", value.lower()):
        if word in IDENTITY_WORDS:
            continue
        result.add(word[:-3] + "y" if word.endswith("ies") else word.rstrip("s"))
    return result


def material_fields(research, aliases, hints, role, *, limit=12):
    """Require discussion of high-risk evidence with a candidate passage in that role's view."""
    case = research.case
    pi_locked = fact(case, "pi_assignment_fixed")["value"] is True
    lead_locked = fact(case, "fiscal_lead_fixed")["value"] is True
    plan_locked = fact(case, "project_design_fixed")["value"] is True
    budget_locked = fact(case, "budget_revisable")["value"] is False
    priorities = []
    for code, key in aliases.items():
        if not hints.get(key) or key.endswith(("_fixed", "_revisable")):
            continue
        record = fact(case, key)
        value = record["value"]
        document = bool(DOCUMENT_KEYS.search(key))
        actor = bool(ROLE_KEYS.search(key))
        budget = key.endswith("_usd")
        design = bool(DESIGN_KEYS.search(key))
        decisive_value = bool(DECISIVE_VALUES.search(key))
        relevant = (actor or document or key.startswith(("prior_", "previous_"))) if role == "oportunidades" else (
            budget or design or decisive_value or actor or key in {"grant_track", "application_stage"}
            or document and value is False
        )
        priority = 0
        if record["status"] == "contradictorio":
            priority = 8
        elif actor and type(value) is bool and "_is_" in key:
            priority = 8
        elif key.startswith(("prior_", "previous_")) and type(value) is int and value > 0:
            priority = 7
        elif document and value is False:
            priority = 7
        elif decisive_value and relevant:
            priority = 7
        elif actor and (pi_locked or lead_locked) and type(value) is bool:
            priority = 6
        elif actor and type(value) in (int, float):
            priority = 6
        elif (design and plan_locked) or (budget and budget_locked):
            priority = 5
        elif relevant and key not in {"request_usd", "match_usd", "sam_active"}:
            priority = 2
        if priority and relevant and record["observations"]:
            priorities.append((priority, code, key))
    return {code: key for _, code, key in sorted(priorities, key=lambda item: -item[0])[:limit]}


def explicit_role_prohibitions(research, pages):
    """Evaluate an unqualified role ban whose complete wording identifies the observed fact."""
    case = research.case
    records = {key: fact(case, key) for key in case.facts if ROLE_KEYS.search(key)}
    lock = fact(case, "pi_assignment_fixed")
    findings = []
    seen = set()
    for page, text in pages.items():
        clean = " ".join(text.split())
        for sentence in SENTENCES.split(clean):
            boundary = ELIGIBILITY_PROHIBITION.search(sentence)
            if not boundary or EXCEPTION.search(sentence) or len(sentence) > 450:
                continue
            subject = words(sentence[:boundary.start()])
            role = words(sentence[boundary.end():])
            for key, record in records.items():
                value = record["value"]
                if value is not True or key in seen or key.startswith(("no_", "not_", "eligible_")):
                    continue
                identity = words(key.replace("_", " "))
                # Both the excluded characteristic and the named role must appear in the sentence.
                if len(identity) < 3 or not identity <= subject | role or not identity & subject or not identity & role:
                    continue
                if not research.verified_quote(page, sentence, governing=True):
                    continue
                status = "bloquea" if lock["value"] is True else "pendiente"
                refs = [obs["citation"]["id"] for obs in (*record["observations"], *lock["observations"])]
                if len(refs) > 7:
                    continue
                finding = AgentFinding(
                    topic="applicant", status=status, citations=[page, *refs],
                    quote=QuotedEvidence(citation=page, text=sentence),
                    detail=f"El aviso excluye la función. La constancia confirma {key.replace('_', ' ')}.",
                )
                findings.append(finding)
                seen.add(key)
    return findings


def collecting_entity_limits(research, pages):
    """Apply a filing limit separately to the entity named in the application."""
    keys = ("prior_same_collecting_entity_applications", "prior_distinct_collecting_entity_applications")
    same, distinct = (fact(research.case, key) for key in keys)
    if type(same["value"]) is not int or type(distinct["value"]) is not int:
        return []
    lock = fact(research.case, "fiscal_lead_fixed")
    refs = [item["citation"]["id"] for entry in (same, distinct, lock) for item in entry["observations"]]
    if len(refs) > 7:
        return []
    for page, content in pages.items():
        if not (match := COLLECTION_APPLICATION_LIMIT.search(" ".join(content.split()))):
            continue
        if not research.verified_quote(page, match[0], governing=True):
            continue
        count = same["value"] + 1
        status = "cumple" if count == 1 else "bloquea" if lock["value"] is True else "pendiente"
        return [AgentFinding(topic="applicant", status=status, citations=[page, *refs],
                             quote=QuotedEvidence(citation=page, text=match[0]),
                             detail=f"La entidad de la solicitud tendría {count} envíos. El aviso permite uno por entidad de colección.")]
    return []


def professional_staffing(research, pages):
    """Check the museums route using the notice's definition of professional staff."""
    case = research.case
    staff = fact(case, "staffing_fte_for_collection_and_exhibition")
    if type(staff["value"]) not in (int, float):
        return []
    fixed = fact(case, "fiscal_lead_fixed")
    refs = [obs["citation"]["id"] for record in (staff, fixed) for obs in record["observations"]]
    if len(refs) > 7:
        return []
    for page, content in pages.items():
        text = " ".join(content.split())
        match = PROFESSIONAL_STAFF.search(text)
        required = re.search(r"\ba museum that: .?\s*uses a professional staff[;.]", text, re.I)
        if not match or not required or not research.verified_quote(page, match[0], governing=True):
            continue
        status = "cumple" if staff["value"] >= 1 else "bloquea" if fixed["value"] is True else "pendiente"
        return [AgentFinding(topic="applicant", status=status, citations=[page, *refs],
                             quote=QuotedEvidence(citation=page, text=match[0]),
                             detail=f"El museo acredita {staff['value']:g} puestos equivalentes de acervo. El aviso exige uno.")]
    return []


def education_poverty_rate(research, pages):
    """Check eligibility for the direct LEA route using the specified measure."""
    case = research.case
    applicant = fact(case, "applicant_type")
    direct = fact(case, "single_lea_applicant")
    rate = fact(case, "student_poverty_percent")
    verified = fact(case, "saipe_student_poverty_data_verified")
    lock = fact(case, "fiscal_lead_fixed")
    if applicant["value"] != "local_education_agency" or direct["value"] is not True or not rate["observations"]:
        return []
    refs = [obs["citation"]["id"] for record in (applicant, rate, verified, lock, direct) for obs in record["observations"]]
    if len(refs) > 7:
        return []
    for page, content in pages.items():
        text = " ".join(content.split())
        match = POVERTY_RATE.search(text)
        if not match or "SAIPE data" not in text or not research.verified_quote(page, match[0], governing=True):
            continue
        minimum = int(match[1])
        if verified["value"] is True and type(rate["value"]) in (int, float):
            status = "cumple" if rate["value"] >= minimum else "bloquea" if lock["value"] is True else "pendiente"
            detail = f"La tasa SAIPE del distrito es {rate['value']:g}%. El mínimo aplicable es {minimum}%."
        else:
            status = "pendiente"
            detail = f"Confirmar la tasa SAIPE del distrito frente al mínimo de {minimum}%."
        return [AgentFinding(topic="applicant", status=status, citations=[page, *refs],
                             quote=QuotedEvidence(citation=page, text=match[0]), detail=detail)]
    return []


def individual_award_overlap(research, pages):
    """Apply a concurrent-award restriction to the dates of the proposed role."""
    case = research.case
    holds = fact(case, "project_director_holds_full_time_neh_individual_award")
    overlaps = fact(case, "award_periods_overlap")
    fixed = fact(case, "pi_assignment_fixed")
    if type(holds["value"]) is not bool or type(overlaps["value"]) is not bool:
        return []
    refs = [obs["citation"]["id"] for record in (holds, overlaps, fixed) for obs in record["observations"]]
    if len(refs) > 7:
        return []
    for page, content in pages.items():
        match = OVERLAPPING_DIRECTOR_AWARD.search(" ".join(content.split()))
        if not match or not research.verified_quote(page, match[0], governing=True):
            continue
        incompatible = holds["value"] and overlaps["value"]
        status = "cumple" if not incompatible else "bloquea" if fixed["value"] is True else "pendiente"
        detail = ("La beca individual de tiempo completo coincide con el periodo del proyecto."
                  if incompatible else "La constancia excluye una beca individual incompatible durante el proyecto.")
        return [AgentFinding(topic="applicant", status=status, citations=[page, *refs],
                             quote=QuotedEvidence(citation=page, text=match[0]), detail=detail)]
    return []


def reference_author_eligibility(research, pages):
    """Evaluate a reference-author restriction and its explicit exception."""
    case = research.case
    letters = fact(case, "sponsoring_scientist_authored_reference_letter")
    adviser = fact(case, "sponsoring_scientist_is_doctoral_adviser")
    fixed = fact(case, "application_evidence_fixed")
    if type(letters["value"]) is not bool or not adviser["observations"]:
        return []
    refs = [obs["citation"]["id"] for record in (letters, adviser, fixed) for obs in record["observations"]]
    if len(refs) > 7:
        return []
    for page, content in pages.items():
        match = REFERENCE_AUTHOR.search(" ".join(content.split()))
        if not match or not research.verified_quote(page, match[0], governing=True):
            continue
        if letters["value"] is False or adviser["value"] is True:
            status = "cumple"
            detail = "La autoría de la referencia cumple la condición del aviso."
        elif adviser["value"] is False:
            status = "bloquea" if fixed["value"] is True else "pendiente"
            detail = "La persona anfitriona firmó una referencia y el expediente no acredita que haya dirigido el doctorado."
        else:
            status = "pendiente"
            detail = "Confirmar el cargo de la persona que firmó la referencia."
        return [AgentFinding(topic="documents", status=status, citations=[page, *refs],
                             quote=QuotedEvidence(citation=page, text=match[0]), detail=detail)]
    return []
