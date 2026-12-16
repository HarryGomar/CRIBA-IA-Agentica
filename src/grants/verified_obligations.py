"""Evaluate page-bound obligations over independently dated dossier records."""
# ##############################################################################
# ##### VERIFICADOR · obligaciones con pasaje y fecha                         #####
# ##############################################################################
# dated_finding decide cumple / bloquea / pendiente según el cálculo y el «candado».

import re

from .dossier import fact
from .models import AgentFinding, BudgetTerms, QuotedEvidence
from .requirement_dimensions import applies_to_priority
from .research import Research, normalize


PERIOD_LIMIT = re.compile(
    r"\bProject Period:\s*(?:(?:For grants under Absolute Priority \d+,\s*)?"
    r"up to \d{1,3} months\.(?:\s+For grants under Absolute Priority \d+,\s*up to \d{1,3} months\.)*)",
    re.I,
)
PERIOD_BRANCH = re.compile(r"(?:For grants under Absolute Priority \d+,\s*)?up to (\d{1,3}) months\.", re.I)
DOCUMENT_LENGTH = re.compile(
    r"\bThe ([\w-]+(?: [\w-]+){0,6}) must not exceed (\d{1,3}) (?:[\w-]+ )?pages\.",
    re.I,
)
TRACK_DESCRIPTION_LENGTH = re.compile(
    r"\bFor ((?:Track \d+(?:, | and )?){1,5}) proposals, it must not exceed (\d{1,3}) "
    r"(?:[\w-]+ )?pages\.", re.I,
)
COMMUNITY_LETTERS = re.compile(
    r"\bSigned letters demonstrating broad community support for the proposal from at least (\d+|\w+) "
    r"established community organizations representing diverse populations\.", re.I,
)
REQUIRED_SEPARATE_PRIORITIES = re.compile(
    r"\bEach application should address only one priority\. Applicants may apply for a .{1,160}? "
    r"but must submit two separate applications \(one for each ALN\)\.", re.I,
)
REQUIRED_TEAM_ROLES = re.compile(
    r"\b(?:Your |The )?project team must include at least one ([^,.;]{6,125}), and at least one ([^.;]{6,125})\.",
    re.I,
)
PRIORITY_COUNT = "absolute_priority_count"
COMBINED_PRIORITIES = "national_and_regional_priorities_in_same_application"
PERIOD_AWARDS = re.compile(
    r"(?:For grants under Absolute Priority \d+,\s*)?"
    r"(?:We will not make an award exceeding|We will not award a grant for more than|Maximum Award:)\s*"
    r"\$[\d,]+(?:(?: for an? (?:entire )?(?:project|budget) period of \d{1,3} months|"
    r" for a single budget period of \d{1,3} months| for a single \d{1,3}-month budget period| for a grant project"
    r"| for the entire project period of \d{1,3} months| per project"
    r"(?: for a project period of \d{1,3} months)?| per year))?"
    r"(?: or an award that exceeds \$[\d,]+ for any single budget period)?\.", re.I,
)
EXPLICIT_MATCH = re.compile(
    r"(?:An applicant proposing a project that meets Absolute Priority \d+[^.!?]{0,125}|all applicants) "
    r"must (?:obtain matching funds or in-kind donations equal to|include non-Federal matching funds in the amount of) "
    r"at least \d{1,3}(?:\.\d+)? percent of (?:its grant award|their budgets)\.", re.I,
)
SCHOLAR_SUPPORT = re.compile(
    r"\bAt least (\d{1,2}) percent of the total award over the project period "
    r"\(i\.e\., up to \d{1,3} months\) will be used for scholar support\b", re.I,
)
AMENDMENT_TARGET = re.compile(
    r"\bIn FR Doc\. (\d{4})[–—-](\d{5}),.{0,1800}?(?:following|after) the heading\s+[^\w]*Maximum Award:[^\w]*"
    r"remove\s+[^\w]*\$(\d[\d,]*)(?: for a single budget period of 12 months)[^\w]*"
    r"and add, in its place,\s+[^\w]*(\$\d[\d,]* for a single budget period of 12 months in year one,\s*"
    r"\$\d[\d,]* for a single budget period of 12 months in years two through (?:three|four|five|six|seven|\d+))",
    re.I,
)
ANNUAL_SEGMENTS = re.compile(
    r"\$(\d[\d,]*) for a single budget period of 12 months in year one,\s*"
    r"\$(\d[\d,]*) for a single budget period of 12 months in years two through (three|four|five|six|seven|\d+)",
    re.I,
)
LATER_YEARS = {"three": 3, "four": 4, "five": 5, "six": 6, "seven": 7}
FIRST_YEAR = "first_year_request_usd"
LATER_PEAK = "peak_later_year_request_usd"


def dated_finding(research: Research, page: str, quote: str, topic: str, keys, *, fits, detail: str,
                  lock: str | None = None, fixed_value: bool = True) -> AgentFinding | None:
    records = [fact(research.case, key) for key in dict.fromkeys(keys)]
    if any(not record["observations"] for record in records):
        return None
    lock_record = fact(research.case, lock) if lock else None
    fixed = lock_record is not None and lock_record["value"] is fixed_value
    if lock_record is not None and lock_record["observations"]:
        records.append(lock_record)
    refs = list(dict.fromkeys(item["citation"]["id"] for record in records for item in record["observations"]))
    # La cita debe existir literalmente en esa página del aviso; si no, no hay hallazgo.
    if len(refs) > 7 or not research.verified_quote(page, quote, governing=True):
        return None
    # cumple si cabe; bloquea si no cabe Y el dato es fijo (candado); si no, pendiente.
    status = "cumple" if fits is True else "bloquea" if fits is False and fixed else "pendiente"
    return AgentFinding(topic=topic, status=status, citations=[page, *refs], detail=detail,
                        quote=QuotedEvidence(citation=page, text=quote))


def confirmed_role_field(research: Research, role: str) -> str | None:
    name = re.sub(r"[^a-z0-9]+", "_", normalize(role).split(" such as ", 1)[0]).strip("_")
    options = [key for key in research.case.facts if key in {
        name, name + "_confirmed", name + "_on_project_team", name + "_on_team",
    }]
    return options[0] if len(options) == 1 else None


def verified_limits(research: Research, pages: dict[str, str]) -> list[AgentFinding]:
    """Recognize explicit project periods, required roles and filing constraints."""
    from .policy_rules import NUMBERS

    findings = {}
    for page, raw in pages.items():
        text = " ".join(raw.split())
        for period in PERIOD_LIMIT.finditer(text):
            for rule in PERIOD_BRANCH.finditer(period[0]):
                applies, route = applies_to_priority(research, rule[0])
                if not applies or route is None and "absolute priority" in normalize(period[0]):
                    continue
                quote = rule[0] if route else period[0]
                duration = fact(research.case, "project_months")["value"]
                limit = int(rule[1])
                keys = ("project_months", route) if route else ("project_months",)
                result = dated_finding(research, page, quote, "scope", keys,
                                       fits=duration <= limit if type(duration) is int else None,
                                       detail=f"El aviso admite hasta {limit} meses. Duración al corte: {duration}.",
                                       lock="project_design_fixed")
                if result:
                    findings.setdefault(("scope", limit, route), result)
        for rule in DOCUMENT_LENGTH.finditer(text):
            name, limit = normalize(rule[1]), int(rule[2])
            field = re.sub(r"[^a-z0-9]+", "_", name).strip("_") + "_pages"
            length = fact(research.case, field)["value"]
            result = dated_finding(research, page, rule[0], "documents", (field,),
                                   fits=length <= limit if type(length) is int else None,
                                   detail=f"El documento registra {length} páginas. El máximo es {limit}.",
                                   lock="application_evidence_fixed")
            if result:
                findings.setdefault(("documents", field, limit), result)
        selected = fact(research.case, "grant_track")["value"]
        for rule in TRACK_DESCRIPTION_LENGTH.finditer(text):
            choices = set(re.findall(r"track \d+", rule[1].casefold()))
            if not isinstance(selected, str) or normalize(selected) not in choices:
                continue
            field, limit = "description_pages", int(rule[2])
            length = fact(research.case, field)["value"]
            result = dated_finding(research, page, rule[0], "documents", ("grant_track", field),
                                   fits=length <= limit if type(length) is int else None,
                                   detail=f"{selected} admite {limit} páginas de descripción. El expediente registra {length}.",
                                   lock="application_evidence_fixed")
            if result:
                findings.setdefault(("documents", field, limit), result)
        for rule in COMMUNITY_LETTERS.finditer(text):
            lead = normalize(text[max(0, rule.start() - 330):rule.start()])
            if "applicants must include" not in lead:
                continue
            field = "community_support_letters_count"
            threshold = rule[1].casefold()
            limit = int(threshold) if threshold.isdigit() else NUMBERS.get(threshold)
            total = fact(research.case, field)["value"]
            if limit is None:
                continue
            result = dated_finding(research, page, rule[0], "documents", (field,),
                                   fits=total >= limit if type(total) is int else None,
                                   detail=f"Se requieren {limit} cartas de apoyo firmadas. Se acreditan {total} al corte.",
                                   lock="application_evidence_fixed")
            if result:
                findings.setdefault(("documents", field, limit), result)
        for rule in REQUIRED_SEPARATE_PRIORITIES.finditer(text):
            count = fact(research.case, PRIORITY_COUNT)["value"]
            combined = fact(research.case, COMBINED_PRIORITIES)["value"]
            fits = count == 1 and combined is False if type(count) is int and type(combined) is bool else None
            result = dated_finding(research, page, rule[0], "documents", (PRIORITY_COUNT, COMBINED_PRIORITIES),
                                   fits=fits, detail="El aviso exige solicitudes separadas para las dos líneas.",
                                   lock="application_evidence_fixed")
            if result:
                findings.setdefault(("documents", PRIORITY_COUNT), result)
        for rule in REQUIRED_TEAM_ROLES.finditer(text):
            keys = (confirmed_role_field(research, rule[1]), confirmed_role_field(research, rule[2]))
            if None in keys or keys[0] == keys[1]:
                continue
            values = [fact(research.case, key)["value"] for key in keys]
            fits = False if False in values else None if None in values else True
            result = dated_finding(research, page, rule[0], "scope", keys, fits=fits,
                                   detail="El equipo debe acreditar una persona de cada grupo exigido en el aviso.",
                                   lock="project_design_fixed")
            if result:
                findings.setdefault(("scope", keys), result)
    return list(findings.values())


def replaced_annual_limits(research: Research, pages: dict[str, str]):
    """Find amendments that name the original notice and replace its annual award ceiling."""
    published = {item.id: item for item in research.active_docs}
    for page, text in pages.items():
        document = published.get(page.split(":p")[0])
        if not document or document.kind != "amendment":
            continue
        for match in AMENDMENT_TARGET.finditer(" ".join(text.split())):
            target = match[1] + match[2]
            if target in published:
                yield page, target, int(match[3].replace(",", "")), match[4]


def revised_period_findings(research: Research, pages: dict[str, str]) -> list[AgentFinding]:
    findings = []
    for page, _, _, clause in replaced_annual_limits(research, pages):
        rule = ANNUAL_SEGMENTS.fullmatch(clause)
        first_limit, later_limit = (int(rule[index].replace(",", "")) for index in (1, 2))
        last_year = int(rule[3]) if rule[3].isdigit() else LATER_YEARS[rule[3].lower()]
        first = fact(research.case, FIRST_YEAR)["value"]
        later = fact(research.case, LATER_PEAK)["value"]
        duration = fact(research.case, "project_months")["value"]
        if type(duration) is not int or not 12 < duration <= 12 * last_year:
            continue
        fits = first <= first_limit and later <= later_limit if type(first) is int and type(later) is int else None
        result = dated_finding(
            research, page, clause, "budget", (FIRST_YEAR, LATER_PEAK, "project_months"), fits=fits,
            lock="budget_revisable", fixed_value=False,
            detail=(f"El aviso corregido fija USD {first_limit:,} para el primer año y USD {later_limit:,} "
                    f"para los años 2 a {last_year}. Constancias respectivas: {first} y {later}."),
        )
        if result:
            findings.append(result)
    return findings


def verified_finance(research: Research, pages: dict[str, str], *, include_revisions: bool = True) -> list[AgentFinding]:
    """Calculate every identified bound against the dated value with the same unit."""
    from .finance_audit import award_limits, match_requirement

    findings = {}
    replacements = {(target, amount) for _, target, amount, _ in replaced_annual_limits(research, pages)}
    for page, raw in pages.items():
        text = " ".join(raw.split())
        source = page.split(":p")[0]
        for rule in PERIOD_AWARDS.finditer(text):
            quote = rule[0]
            applies, route = applies_to_priority(research, quote)
            limits = award_limits(quote)
            if not applies or not limits or any((source, amount) in replacements for _, _, amount in limits):
                continue
            keys = list(dict.fromkeys(field for field, _, _ in limits))
            amounts = {key: fact(research.case, key)["value"] for key in keys}
            if route:
                keys.append(route)
            if re.search(r"\bproject period of \d+ months\b", normalize(quote)) and "project_months" in research.case.facts:
                keys.append("project_months")
            fits = all(amounts[field] >= amount if bound == "minimum" else amounts[field] <= amount
                       for field, bound, amount in limits) if all(type(value) is int for value in amounts.values()) else None
            detail = "Montos al corte. " + " ".join(
                f"{'Anual' if field == 'annual_request_usd' else 'Total'}: USD {amounts[field]:,}. "
                f"{'Mínimo' if bound == 'minimum' else 'Máximo'}: USD {amount:,}."
                for field, bound, amount in limits if type(amounts[field]) is int
            )
            result = dated_finding(research, page, quote, "budget", keys, fits=fits, detail=detail,
                                   lock="budget_revisable", fixed_value=False)
            if result:
                findings.setdefault(("award", tuple(limits), route), result)
        for rule in EXPLICIT_MATCH.finditer(text):
            applies, route = applies_to_priority(research, rule[0])
            formula = match_requirement(rule[0])
            if not applies or formula is None:
                continue
            keys = ["request_usd", "match_usd"]
            if route:
                keys.append(route)
            waiver = fact(research.case, "match_waiver")
            if waiver["observations"]:
                keys.append("match_waiver")
            rate, basis = formula
            terms = BudgetTerms(match_basis_points=0 if waiver["value"] is True else rate, match_basis=basis)
            budget = research.verify_budget(terms)
            contributed = fact(research.case, "match_usd")["value"]
            required = budget["required_match_usd"]
            fits = contributed >= required if type(contributed) is int and required is not None else None
            if waiver["status"] == "contradictorio":
                fits = None
            result = dated_finding(research, page, rule[0], "budget", keys, fits=fits,
                                   detail=f"Contrapartida requerida: USD {required}. Constancia vigente: USD {contributed}.",
                                   lock="budget_revisable", fixed_value=False)
            if result:
                findings.setdefault(("match", formula, route), result.model_copy(update={"budget": terms}))
        for rule in SCHOLAR_SUPPORT.finditer(text):
            rate = int(rule[1])
            keys = ("request_usd", "scholar_support_usd")
            total, support = (fact(research.case, key)["value"] for key in keys)
            fits = support * 100 >= total * rate if type(total) is int and type(support) is int else None
            result = dated_finding(research, page, rule[0], "budget", keys, fits=fits,
                                   detail=f"El aviso reserva al menos {rate}% del monto al apoyo del alumnado.",
                                   lock="budget_revisable", fixed_value=False)
            if result:
                findings.setdefault(("allocation", rate, keys), result)
    return [*findings.values(), *(revised_period_findings(research, pages) if include_revisions else [])]


def locked_verified_obligation(research: Research, finding: AgentFinding) -> bool:
    """A known monetary violation is terminal only with the dated budget lock."""
    if finding.topic not in {"budget", "documents"} or finding.status != "bloquea" or not finding.quote or not finding.quote.text:
        return False
    pages = {finding.quote.citation: finding.quote.text}
    if finding.topic == "documents" or ANNUAL_SEGMENTS.fullmatch(finding.quote.text):
        source, number = finding.quote.citation.split(":p")
        page = research.page(source, int(number))
        if page:
            pages[finding.quote.citation] = page["text"]
    checks = verified_limits(research, pages) if finding.topic == "documents" else verified_finance(research, pages)
    return any(item.status == "bloquea" and item.quote.text == finding.quote.text
               and set(item.citations) <= set(finding.citations) for item in checks)
