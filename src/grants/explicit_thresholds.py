"""Check stated dates, durations, allocations and required documents against the file."""
# ##############################################################################
# ##### VERIFICADOR · fechas, duraciones, asignaciones y documentos           #####
# ##############################################################################
# Requisitos que se pueden calcular, siempre atados a su pasaje.

from datetime import date
from decimal import Decimal
import re

from .dossier import fact
from .eligibility_terms import DATE, MONTHS, as_date
from .policy_rules import NUMBERS
from .research import normalize
from .verified_obligations import dated_finding


DURATION_LIMIT = re.compile(
    r"\b(?:Maximum award duration is (?P<months>\d+) months\."
    r"|the grants cannot be longer than (?P<years>\w+) years in duration, and no extensions will be granted\.)", re.I,
)
START_PERIOD = re.compile(r"\bProjects must start between " + DATE + r",? and " + DATE + r"\.", re.I)
CALENDAR_BRANCH = re.compile(
    r"\bIf you apply for the (" + "|".join(MONTHS) + r") (\d{4}) deadline, your period of performance must start between ("
    + "|".join(MONTHS) + r") (\d{1,2}) and " + DATE + r"\.", re.I,
)
ADMINISTRATIVE_COST_LIMIT = re.compile(
    r"\ban eligible entity may use not more than (\d{1,2}(?:\.\d+)?) percent of the funds received under this program "
    r"for the administrative costs of carrying out its responsibilities under this program\.", re.I,
)
SITE_CORROBORATION = re.compile(
    r"\bApplicants must include a letter (?:in Appendix [A-Z] )?from at least one site that indicates agreement "
    r"to serve as [^.]{8,160}\.", re.I,
)


def threshold_findings(research, pages):
    """Keep independently calculable requirements attached to their governing passage."""
    findings = {}
    start = fact(research.case, "project_start_date")["value"]
    try:
        start = date.fromisoformat(start) if isinstance(start, str) else None
    except ValueError:
        start = None
    _, window = research.opportunity.deadline_at(research.case.as_of)
    for page, body in pages.items():
        text = " ".join(body.split())
        for rule in DURATION_LIMIT.finditer(text):
            years = rule["years"].lower() if rule["years"] else ""
            amount = int(rule["months"]) if rule["months"] else 12 * NUMBERS.get(years, 0)
            duration = fact(research.case, "project_months")["value"]
            if amount > 0:
                result = dated_finding(research, page, rule[0], "scope", ("project_months",),
                                       fits=duration <= amount if type(duration) is int else None,
                                       detail=f"El periodo puede durar hasta {amount} meses. El expediente indica {duration}.",
                                       lock="project_design_fixed")
                if result:
                    findings.setdefault(("project_months", amount), result)
        for pattern in (START_PERIOD, CALENDAR_BRANCH):
            for rule in pattern.finditer(text):
                if pattern is CALENDAR_BRANCH:
                    if window is None or (window.closes_on.year, window.closes_on.month) != (int(rule[2]), MONTHS[rule[1].capitalize()]):
                        continue
                    last = as_date(rule.groups()[4:])
                    first = date(last.year, MONTHS[rule[3].capitalize()], int(rule[4]))
                else:
                    first, last = as_date(rule.groups()[:3]), as_date(rule.groups()[3:])
                result = dated_finding(research, page, rule[0], "scope", ("project_start_date",),
                                       fits=first <= start <= last if start else None,
                                       detail=f"El plazo para iniciar va del {first} al {last}. Inicio al corte: {start or 'por confirmar'}.",
                                       lock="project_design_fixed")
                if result:
                    findings.setdefault(("project_start_date", first, last), result)
        for rule in ADMINISTRATIVE_COST_LIMIT.finditer(text):
            rate = Decimal(rule[1])
            keys = ("request_usd", "administrative_cost_usd")
            total, costs = (fact(research.case, key)["value"] for key in keys)
            fits = costs * 100 <= rate * total if type(total) is int and type(costs) is int else None
            result = dated_finding(research, page, rule[0], "budget", keys, fits=fits,
                                   detail=f"Los costos administrativos se comparan con el máximo de {rate}% del monto federal.",
                                   lock="budget_revisable", fixed_value=False)
            if result:
                findings.setdefault(("administrative_cost_usd", rate), result)
        for rule in SITE_CORROBORATION.finditer(text):
            words = normalize(rule[0])
            candidates = [key for key in research.case.facts if key.endswith("_site_letter_uploaded")
                          and all(token in words for token in key.removesuffix("_site_letter_uploaded").split("_"))]
            if len(candidates) != 1:
                continue
            key = candidates[0]
            result = dated_finding(research, page, rule[0], "documents", (key,),
                                   fits=fact(research.case, key)["value"],
                                   detail="La candidatura debe acreditar el acuerdo de al menos un centro de desarrollo.",
                                   lock="application_evidence_fixed")
            if result:
                findings.setdefault((key,), result)
    return list(findings.values())
