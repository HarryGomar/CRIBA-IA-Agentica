"""Check explicit filing and schedule constraints in the applicable notice."""
# ##############################################################################
# ##### VERIFICADOR · fechas y periodos del aviso                             #####
# ##############################################################################
# Ventanas de inclusión y subperiodos contra constancias fechadas.

from datetime import date
import re

from .dossier import fact
from .models import AgentFinding, QuotedEvidence
from .research import Research, normalize


EXACT_PROJECT_PERIOD = re.compile(r"\bProject Period: (\d{1,3}) months\.", re.I)
PLANNING_PERIOD = re.compile(
    r"\bA grant awarded by the Secretary under this competition may be for a period of not more than (\d+) years, "
    r"of which the grantee may use not more than (\d+) months for planning and program design\.", re.I,
)
MONTHS = {month: number for number, month in enumerate(
    "January February March April May June July August September October November December".split(), start=1)}
DATE = r"(" + "|".join(MONTHS) + r") (\d{1,2}), (\d{4})"
START_WINDOW = re.compile(r"\bYour period of performance must start between " + DATE + r",? and " + DATE + r"\.", re.I)
DEADLINE_BRANCH = re.compile(r"\bif you apply for the [A-Za-z]+ \d{4} deadline,\s*$", re.I)
QUALITATIVE_MATCH = re.compile(
    r"\brequires that each grantee contribute non-federal resources, which may be in cash or in[- ]+kind, towards "
    r"its project for each fiscal year after the first fiscal year in which the project is funded by the Department\.", re.I,
)
MATCH_FIELD = "provides_nonfederal_support_each_year_after_first"
ORG_SLOTS = re.compile(r"\bLimit on Number of Proposals per Organization: (\d+)(?: per lead institution)?", re.I)
ORG_SLOT_FIELD = "prior_same_lead_institution_proposals"
EXTENSION_BUDGET = re.compile(r"\bApplicants must submit annual budgets for a \d{1,3}[- ]month project period\b", re.I)


def as_date(groups):
    month, day, year = groups
    return date(int(year), MONTHS[month.capitalize()], int(day))


def explicitly_covers_match(research: Research, finding: AgentFinding) -> bool:
    """Recognize a verified contribution rule that specifies time but no minimum amount."""
    if finding.status != "cumple" or not finding.quote or not finding.quote.text:
        return False
    observation = fact(research.case, MATCH_FIELD)
    ids = {entry["citation"]["id"] for entry in observation["observations"]}
    return (observation["value"] is True and ids <= set(finding.citations)
            and bool(QUALITATIVE_MATCH.search(normalize(finding.quote.text))))


def schedule_terms(research: Research, passages: dict[str, list[str]]) -> list[AgentFinding]:
    """Resolve inclusion windows and planning subperiods from confirmed dated records."""
    found = {}
    facts = research.case.facts
    records = {name: fact(research.case, name) for name in (
        "project_months", "planning_months", "project_design_fixed", "project_start_date", MATCH_FIELD,
        ORG_SLOT_FIELD, "institutional_slot_fixed",
    ) if name in facts}

    def value(key):
        return records.get(key, {}).get("value")

    def add(page, quote, topic, keys, fits, detail, *, lock=None):
        if any(not records.get(key, {}).get("observations") for key in keys):
            return
        if lock and lock in records:
            keys = (*keys, lock)
        references = [entry["citation"]["id"] for key in keys for entry in records[key]["observations"]]
        if len(references) > 7 or not research.verified_quote(page, quote, governing=True):
            return
        status = "cumple" if fits is True else "bloquea" if fits is False and value(lock) is True else "pendiente"
        found.setdefault((page, topic, keys), AgentFinding(
            topic=topic, status=status, detail=detail, citations=[page, *references],
            quote=QuotedEvidence(citation=page, text=quote),
        ))

    months = value("project_months")
    planning = value("planning_months")
    for page, fragments in passages.items():
        text = " ".join(max(fragments, key=len).split()) if fragments else ""
        if type(months) is int and (match := EXACT_PROJECT_PERIOD.search(text)):
            limit = int(match[1])
            add(page, match[0], "scope", ("project_months",), months == limit,
                f"El aviso fija un periodo de {limit} meses. El expediente registra {months} meses.", lock="project_design_fixed")
        if type(months) is int and type(planning) is int and (match := PLANNING_PERIOD.search(text)):
            total_limit, own_limit = int(match[1]) * 12, int(match[2])
            add(page, match[0], "scope", ("project_months", "planning_months"), months <= total_limit and planning <= own_limit,
                f"La planeación abarca {planning} meses de un máximo de {own_limit} en un proyecto de {months} meses.",
                lock="project_design_fixed")
        # «If you apply for the March 2025 deadline, your period of performance must start between …» depende de la
        # fecha límite; explicit_thresholds la compara con la ventana vigente. Aquí solo cuenta una ventana sin condición.
        unconditional = next((rule for rule in START_WINDOW.finditer(text)
                              if not DEADLINE_BRANCH.search(text[max(0, rule.start() - 60):rule.start()])), None)
        if isinstance(start := value("project_start_date"), str) and (match := unconditional):
            try:
                starting = date.fromisoformat(start)
                first, last = as_date(match.groups()[:3]), as_date(match.groups()[3:])
            except ValueError:
                continue
            add(page, match[0], "scope", ("project_start_date",), first <= starting <= last,
                f"El inicio registrado es {starting}. El aviso permite inicios del {first} al {last}.", lock="project_design_fixed")
        if MATCH_FIELD in records and (match := QUALITATIVE_MATCH.search(text)):
            add(page, match[0], "budget", (MATCH_FIELD,), value(MATCH_FIELD),
                "El aviso exige aportaciones no federales después del primer año. El expediente registra si se acreditan.")
        if ORG_SLOT_FIELD in records and (match := ORG_SLOTS.search(text)):
            count = value(ORG_SLOT_FIELD)
            limit = int(match[1])
            add(page, match[0], "applicant", (ORG_SLOT_FIELD,), count + 1 <= limit if type(count) is int else None,
                f"El aviso permite {limit} propuesta(s) por institución. El expediente registra {count if count is not None else 'un número por conciliar'} antes de este envío.",
                lock="institutional_slot_fixed")
    return list(found.values())
