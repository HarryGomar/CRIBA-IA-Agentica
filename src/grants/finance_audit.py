"""Verify an explicit matching-funds formula against dated financial evidence."""
# ##############################################################################
# ##### VERIFICADOR · dinero (tema de SOLER: budget)                          #####
# ##############################################################################
# Contrapartida (base federal o total), montos mínimo/máximo, enmiendas que
# cambian topes y recálculo de asignaciones. verify_match_shortfall corre al final.

from decimal import Decimal
from fractions import Fraction
import re

from .dossier import fact
from .evidence_controls import branch_limits, complete_table_rows, table_budget_limits
from .models import AgentFinding, BudgetTerms, Check, Finding, QuotedEvidence, Report
from .requirement_dimensions import applies_to_priority
from .research import Research, normalize


PASSAGE = re.compile(r"\nPasaje (\d+:p\d+) «(.+)»$", re.DOTALL)
MATCH_RULE = re.compile(
    r"\b(?:equal to(?:, or greater than,)?|at least|(?:no|not) less than|minimum of|must be|contribute)\s+"
    r"(?P<rate>\d{1,3}(?:\.\d+)?\s*(?:percent|%)|[a-z]+(?:-[a-z]+)? percent|one[- ]\s*(?:third|half))"
    r"\s+of\s+(?:the\s+)?"
    r"(?:(?P<total>total (?:(?:eligible|project) )*costs?|total project amount|eligible activity costs|cost of the program|their budgets)"
    r"|(?P<federal>total (?:federal share|requested (?:federal )?funds)"
    r"|federal (?:funds|award|request|share)|funds provided under the grant|amount of the grant|grant amount received|its grant award))\b"
)
MATCH_CONTEXT = re.compile(
    r"\b(?:cost shar(?:e|ing)|match(?:ing)? funds|non.\s*federal (?:share|sources)|matching (?:requirement|contribution))\b"
)
NO_MATCH = re.compile(
    r"\b(?:cost sharing (?:or|and) matching(?: funds)? (?:is|are) not required"
    r"|matching (?:dollars|funds) are not required|(?:does|do) not require cost sharing"
    r"|cost share is allowed but not required"
    r"|there is no (?:cost shar(?:e|ing) or matching|cost sharing|matching) requirement"
    r"|no cost[- ]sharing or matching is required|match requirements are waived for this funding opportunity)\b"
)
CURRENCY = r"(?:\$|usd\s+)([0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?)(?:\s*(million|thousand|billion|[kmb]))?\b(?![.,]\d)"
MAXIMUM_AWARD = re.compile(
    r"\b(?:will not make an award(?: for a [\w-]+ grant)? exceeding|will not award a grant for more than"
    r"|requesting more than|(?:total )?proposed budget can be up to"
    r"|award size:\s*(?:up to)?|(?:award|grant) ceiling(?: of| is|:)?"
    r"|maximum (?:[\w-]+ ){0,6}(?:award|award size|award amount|grant amount|budget)"
    r"(?: for (?:[\w-]+ ){1,8}grant)?(?: is| of|:)?"
    r"|maximum (?:funding|request|amount)(?: is| of|:)?|maximum award:|(?:award|grant)(?: amount)? (?:may not exceed|shall not exceed)"
    r"|each applicant may request up to"
    r"|projects will be funded for up to)\s*"
    + CURRENCY
)
MINIMUM_AWARD = re.compile(
    r"\b(?:minimum (?:[\w-]+ ){0,5}(?:award|award size|award amount|grant amount|budget)(?: is| of|:)?"
    r"|(?:award|grant) floor(?: of| is|:)?|requesting less than)\s*" + CURRENCY
)
ANNUAL = re.compile(
    r"^\s*(?:to any (?:applicant|recipient|organization)\s+)?"
    r"(?:for an? [\w-]+(?: [\w-]+){0,5} applicant\s+)?"
    r"(?:(?:per|each|in (?:a|each)|for each|for (?:any|a))\s+(?:12[\s-]+month|year|budget year|fiscal year|annual|single budget period)"
    r"|for a single (?:budget period of 12 months|12[\s-]+month budget period)\b|, based upon a per-participant cost\b"
    r"|\. all projects must serve a minimum of \d+ participants annually\b)"
)
ALTERNATIVE_CEILING = re.compile(r"\bor an? (?:award|grant) (?:exceeding|that exceeds)\s*" + CURRENCY)
PARENTHETICAL_CEILING = re.compile(r"^\s*,?\s*\(with a maximum of\s*" + CURRENCY + r"\s+per year\)")
NONBINDING_ESTIMATE = re.compile(r"estimated (?:range of|average size of) awards|not bound by any estimates")
OTHER_UNIT = re.compile(r"^\s*(?:per|each|for each)\s+(?:subaward|partner|student|member|msy|slot|person|participant)")
LIMIT_CONSEQUENCE = re.compile(
    r"\b(?:will (?:not be (?:reviewed|accepted|considered)|be (?:rejected|returned))|"
    r"are (?:not eligible|ineligible))\b"
)
AWARD_RANGE = re.compile(
    r"\b(?:awards must be for no less than|award amount for each individual grant must be between"
    r"|total funding request on the [a-z -]{1,45} form must be between)\s*"
    + CURRENCY + r"(?:,?\s+and (?:no more than )?|\s*[-–]\s*)\s*" + CURRENCY
)
MANDATORY_RANGE = re.compile(
    r"\b(?:the amount of (?:a|the) (?:grant|award)|the (?:grant|award) amount)"
    r"(?: to an? [a-z -]{1,48}?)? (?:shall|may|must) not be less than\s+" + CURRENCY
    + r" and (?:shall|may|must) not be more than\s+" + CURRENCY
)
OUTSIDE_FUNDING_RANGE = re.compile(
    r"\b(?:if your request for federal funding as shown on the imls budget form, including all direct and "
    r"indirect costs, is )?outside the funding range(?: for the program)? \((?:less than )?" + CURRENCY
    + r"(?: or more than |\s*[-–—]\s*)" + CURRENCY + r"\), we may reject your application\b"
    r"(?: from consideration for funding in this program\.)?", re.I,
)
TRIO_NEW_AWARD = re.compile(
    r"\bfor an applicant that is not currently receiving an? (mcnair|eoc) program grant, "
    r"the maximum award amount is " + CURRENCY
)
AWARD_CORRECTION = re.compile(r"\b(?:corrects? the maximum award amount|correcting.{0,120}maximum award|"
                              r"revise the text after [“\"]maximum award:)", re.I)
ANNUAL_AWARD_CAP = re.compile(
    r"\bWe will not make an award exceeding \$[\d,]+ for a single budget period of 12 months\.", re.I,
)
WRITTEN_RATES = {
    "five": 5, "ten": 10, "fifteen": 15, "twenty": 20, "twenty-five": 25, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy-five": 75,
}
TREATMENT_LIMIT = re.compile(
    r"workers who are personally affected by substance use disorders.{0,150}?may use up to "
    r"(\d{1,2}) percent of grant funds for these services"
)
ALLOCATION_RULES = (
    ("supportive_services_usd", "Servicios de apoyo", re.compile(
        r"no more than ([1-9]\d?)\s*(?:percent|%) of (?:the grant award for|funds to be used for) supportive services"
    ), "max"),
    ("scholarship_only_usd", "Becas puras", re.compile(
        r"at least ([1-9]\d?)\s*(?:percent|%) of all funds must be provided solely as pure scholarships"
    ), "min"),
    ("treatment_recovery_usd", "Servicios de tratamiento y recuperación", TREATMENT_LIMIT, "max"),
)


def match_requirement(quote: str, *, foundation_cash: bool | None = None) -> tuple[int, str] | None:
    """Read a single explicit matching rate and identify its denominator."""
    text = normalize(quote)
    rates = list(MATCH_RULE.finditer(text))
    if not rates and NO_MATCH.search(text):
        return 0, "federal"
    if not rates and re.search(
        r"\b(?:one-to-one \(1:1\) match is required|requires? at least 1:1 cost share"
        r"|at least 1:1 cost share from non-\s*federal sources is required"
        r"|must provide funds from non-\s*federal sources in an amount that is equal to or greater than "
        r"the amount of the federal award)\b", text,
    ):
        return 10_000, "federal"
    if not rates or not MATCH_CONTEXT.search(text):
        return None
    formulas = set()
    for match in rates:
        previous_sentence = max(text.rfind(mark, 0, match.start()) for mark in (".", "!", "?", ";"))
        qualifier = text[previous_sentence + 1:match.start()]
        if re.search(r"\b(?:encourag\w*|recommend\w*|prefer\w*|optionally|voluntary)\b", qualifier):
            continue
        literal = re.sub(r"\s*(?:percent|%)$", "", match["rate"]).strip()
        fractional = re.fullmatch(r"one[- ]\s*(third|half)", literal)
        if fractional and match["total"]:
            if foundation_cash is not None:
                cash_only = bool(re.search(r"cash contributions from private sector corporations or foundations", qualifier))
                if cash_only != foundation_cash:
                    continue
            # A third of total costs equals half the federal share; half of total equals the federal share.
            formulas.add((5_000 if fractional[1] == "third" else 10_000, "federal"))
            continue
        percent = Decimal(literal) if literal[0].isdigit() else WRITTEN_RATES.get(literal)
        if not percent or percent > 100 or (match["total"] and percent == 100):
            continue
        formulas.add((int(100 * percent), "total" if match["total"] else "federal"))
    return formulas.pop() if len(formulas) == 1 else None


def usd(number: str, unit: str | None) -> int:
    scale = {None: 1, "thousand": 1000, "k": 1000, "million": 1000000, "m": 1000000,
             "billion": 1000000000, "b": 1000000000}[unit]
    return int(Decimal(number.replace(",", "")) * scale)


def award_limits(quote: str) -> list[tuple[str, str, int]]:
    """Return explicit award bounds, keeping annual and project amounts separate."""
    text = normalize(quote)
    limits = []
    for bound, pattern in (("minimum", MINIMUM_AWARD), ("ceiling", MAXIMUM_AWARD)):
        for match in pattern.finditer(text):
            leading = text[max(0, match.start() - 32):match.start()]
            suffix = text[match.end():]
            qualifiers = leading + match[0]
            if re.search(r"\b(?:anticipated|estimated|typical|suggested)\b[^.;]*$", qualifiers) or OTHER_UNIT.match(suffix):
                continue
            if match[0].startswith("requesting ") and not LIMIT_CONSEQUENCE.search(suffix.split(".", 1)[0]):
                continue
            single_year = ANNUAL.match(suffix) or any(item.end() == match.end() for item in TRIO_NEW_AWARD.finditer(text))
            key = "annual_request_usd" if single_year else "request_usd"
            limits.append((key, bound, usd(match[1], match[2])))
            if bound == "ceiling" and (annual := PARENTHETICAL_CEILING.match(suffix)):
                limits.append(("annual_request_usd", bound, usd(annual[1], annual[2])))
            if bound == "ceiling" and (branch := ALTERNATIVE_CEILING.search(suffix.split(".", 1)[0])):
                period = suffix[branch.end():]
                key = "annual_request_usd" if ANNUAL.match(period) else "request_usd"
                limits.append((key, bound, usd(branch[1], branch[2])))
    for pattern in (AWARD_RANGE, MANDATORY_RANGE, OUTSIDE_FUNDING_RANGE):
        for match in pattern.finditer(text):
            suffix = text[match.end():]
            if OTHER_UNIT.match(suffix):
                continue
            key = "annual_request_usd" if ANNUAL.match(suffix) else "request_usd"
            limits.extend(((key, "minimum", usd(match[1], match[2])), (key, "ceiling", usd(match[3], match[4]))))
    return list(dict.fromkeys(limits))


def award_applicability(quote: str, research: Research) -> tuple[bool, str | None]:
    if match := TRIO_NEW_AWARD.search(normalize(quote)):
        field = f"currently_receives_{match[1]}_grant"
        return fact(research.case, field)["value"] is False, field
    if re.search(r"\bfor (?:grants|awards) under absolute priority \d+\b", normalize(quote)):
        return applies_to_priority(research, quote)
    return True, None


def corrected_annual_caps(research: Research, pages: set[str]) -> dict[str, tuple[str, int]]:
    """Return amendments that explicitly replace an annual maximum already in the notice."""
    amendments = {doc.id: doc.available_on for doc in research.active_docs if doc.kind == "amendment"}
    caps = {}
    for source in sorted(pages):
        document, _, number = source.partition(":p")
        if document not in amendments or not number.isdecimal():
            continue
        page = research.page(document, int(number))
        text = " ".join(page["text"].split()) if page else ""
        if not AWARD_CORRECTION.search(text) or not (match := ANNUAL_AWARD_CAP.search(text)):
            continue
        amount = next((amount for field, bound, amount in award_limits(match[0])
                       if (field, bound) == ("annual_request_usd", "ceiling")), None)
        if amount is not None and research.verified_quote(source, match[0], governing=True):
            caps[source] = match[0], amount
    if not caps:
        return {}
    newest = max(amendments[page.split(":p")[0]] for page in caps)
    return {page: row for page, row in caps.items() if amendments[page.split(":p")[0]] == newest}


def corrected_award_findings(research: Research, pages: set[str]) -> list[AgentFinding]:
    corrected = corrected_annual_caps(research, pages)
    if len({amount for _, amount in corrected.values()}) != 1:
        return []
    requested = fact(research.case, "annual_request_usd")
    actual = requested["value"]
    if type(actual) is not int:
        return []
    page, (quote, amount) = next(iter(corrected.items()))
    lock = fact(research.case, "budget_revisable")
    refs = [obs["citation"]["id"] for field in (requested, lock) for obs in field["observations"]]
    status = "cumple" if actual <= amount else "bloquea" if lock["value"] is False else "pendiente"
    return [AgentFinding(topic="budget", status=status, citations=[page, *refs],
                         quote=QuotedEvidence(citation=page, text=quote),
                         detail=f"La corrección fija el máximo anual en USD {amount:,}. El expediente registra USD {actual:,}.")]


def drop_unquoted_bounds(finding: AgentFinding, quote: str) -> AgentFinding:
    terms = finding.budget
    if terms is None or (terms.minimum_usd is None and terms.ceiling_usd is None):
        return finding
    amounts = {usd(*match.groups()) for match in re.finditer(CURRENCY, normalize(quote))}
    unsupported = {key: None for key in ("minimum_usd", "ceiling_usd")
                   if (amount := getattr(terms, key)) is not None and amount not in amounts}
    if not unsupported:
        return finding
    return finding.model_copy(update={"budget": terms.model_copy(update=unsupported)})


def locked_award_violation(research: Research, finding: AgentFinding) -> bool:
    if finding.topic != "budget" or finding.status == "informa" or not finding.quote or not finding.quote.text:
        return False
    lock = fact(research.case, "budget_revisable")
    if lock["value"] is not False or not {item["citation"]["id"] for item in lock["observations"]} <= set(finding.citations):
        return False
    selected = fact(research.case, "grant_track")
    requested = fact(research.case, "request_usd")["value"]
    if isinstance(selected["value"], str) and type(requested) is int:
        rows = complete_table_rows([finding.quote.text], selected["value"], requested)
        if rows:
            track_refs = {item["citation"]["id"] for item in selected["observations"]}
            calculations = [research.verify_budget(terms) for _, terms in rows]
            return len(calculations) == 1 and calculations[0]["status"] == "pendiente" and (
                type(fact(research.case, "match_usd")["value"]) is int
                and calculations[0]["required_match_usd"] is not None
                and track_refs.union(calculations[0]["citations"]) <= set(finding.citations)
            )
    applies, qualifier = award_applicability(finding.quote.text, research)
    if not applies:
        return False
    if qualifier:
        refs = {item["citation"]["id"] for item in fact(research.case, qualifier)["observations"]}
        if not refs <= set(finding.citations):
            return False
    limits = award_limits(finding.quote.text)
    for field, bound, amount in limits:
        peers = {value for key, kind, value in limits if (key, kind) == (field, bound)}
        if len(peers) != 1:
            selected = getattr(finding.budget, "ceiling_usd" if bound == "ceiling" else "minimum_usd", None)
            if field != "request_usd" or amount != selected:
                continue
        request = fact(research.case, field)
        value = request["value"]
        if type(value) is not int or not {item["citation"]["id"] for item in request["observations"]} <= set(finding.citations):
            continue
        if (value > amount if bound == "ceiling" else value < amount):
            return True
    quote = normalize(finding.quote.text)
    if (fact(research.case, "match_waiver")["value"] is not True
            and not re.search(r"\b(?:unless|except|subtract|requests? of more than|requesting more than)\b", quote)):
        formula = match_requirement(quote, foundation_cash=fact(research.case, "match_from_private_foundation_cash")["value"])
        contributed = fact(research.case, "match_usd")["value"]
        if formula and formula[0] > 0 and type(contributed) is int:
            rate, basis = formula
            result = research.verify_budget(BudgetTerms(match_basis_points=rate, match_basis=basis))
            required = result["required_match_usd"]
            if required is not None and contributed < required and set(result["citations"]) <= set(finding.citations):
                return True
    return False


def equivalent_match(formulas: set[tuple[int, str]]) -> tuple[int, str] | None:
    """Treat equivalent formulations such as 100% federal and 50% total as one requirement."""
    ratios = {Fraction(rate, 10_000 - rate if basis == "total" else 10_000) for rate, basis in formulas}
    if len(ratios) != 1:
        return None
    return min(formulas, key=lambda formula: (formula[1] != "federal", formula[0]))


def combined_budget_terms(research: Research, choices: list[AgentFinding]) -> BudgetTerms | None:
    """Combine a verified matching formula with a separately sourced award ceiling or floor."""
    typed = [item.budget for item in choices if item.budget is not None]
    if not typed:
        return None
    passages = [item.quote.text for item in choices if item.quote and item.quote.text]
    if not passages:
        return typed[0] if typed and all(term == typed[0] for term in typed) else None
    selected = fact(research.case, "grant_track")["value"]
    requested = fact(research.case, "request_usd")["value"]
    if isinstance(selected, str) and type(requested) is int:
        tables = {terms.model_dump_json(): terms for _, terms in complete_table_rows(passages, selected, requested)}
        if tables:
            return next(iter(tables.values())) if len(tables) == 1 else None
    cash = fact(research.case, "match_from_private_foundation_cash")["value"]
    formulas = {formula for passage in passages
                if (formula := match_requirement(passage, foundation_cash=cash)) is not None}
    if fact(research.case, "match_waiver")["value"] is True:
        formulas = {(term.match_basis_points, term.match_basis) for term in typed if term.match_basis_points == 0}
    else:
        formulas = formulas or {(term.match_basis_points, term.match_basis) for term in typed}
    equivalent = equivalent_match(formulas)
    if equivalent is None:
        return None
    rate, basis = equivalent
    bounds = {"minimum": set(), "ceiling": set()}
    annual = {"minimum": set(), "ceiling": set()}
    selected_branch = set()
    for passage in passages:
        selected_branch.update(ceiling for _, _, ceiling, _, _, supplement in
                               branch_limits(passage, lambda key: fact(research.case, key)["value"])
                               if supplement is None)
        for field, kind, amount in award_limits(passage):
            (bounds if field == "request_usd" else annual)[kind].add(amount)
    for kind, attr in (("minimum", "minimum_usd"), ("ceiling", "ceiling_usd")):
        bounds[kind] -= annual[kind]
        model = {value for term in typed if (value := getattr(term, attr)) is not None}
        if len(bounds[kind]) > 1 and len(bounds[kind] & model) == 1:
            bounds[kind] &= model
        if not bounds[kind]:
            bounds[kind] = model - annual[kind]
    if len(selected_branch) == 1:
        bounds["ceiling"] = selected_branch
    if any(len(values) > 1 for values in bounds.values()):
        return None
    minimum, ceiling = (next(iter(bounds[kind]), None) for kind in bounds)
    if minimum is not None and ceiling is not None and minimum > ceiling:
        return None
    return BudgetTerms(minimum_usd=minimum, ceiling_usd=ceiling, match_basis_points=rate, match_basis=basis)


def correct_typed_match(research: Research, finding: AgentFinding, quote: str) -> AgentFinding:
    """Check the model's typed math against the wording it actually cited."""
    if finding.topic != "budget" or finding.budget is None or finding.status not in {"cumple", "pendiente"}:
        return finding
    selected = fact(research.case, "grant_track")["value"]
    requested = fact(research.case, "request_usd")["value"]
    if isinstance(selected, str) and type(requested) is int and table_budget_limits(quote, selected, requested):
        # The table's trigger and any exclusions are evaluated together.
        return finding
    requirement = match_requirement(quote, foundation_cash=fact(research.case, "match_from_private_foundation_cash")["value"])
    if requirement is None:
        return finding
    rate, basis = requirement
    terms = finding.budget.model_copy(update={"match_basis_points": rate, "match_basis": basis})
    if terms == finding.budget or fact(research.case, "match_waiver")["value"] is True:
        return finding
    numeric = research.verify_budget(terms)
    threshold = numeric["required_match_usd"]
    if threshold is None:
        return finding
    denominator = "costo total del proyecto" if basis == "total" else "monto federal solicitado"
    detail = f"El aviso calcula {rate / 100:g}% del {denominator}. La contrapartida mínima es USD {threshold:,}."
    observed = fact(research.case, "match_usd")["value"]
    if type(observed) is int:
        detail += f" La constancia acredita USD {observed:,}."
        if observed < threshold:
            detail += f" Quedan USD {threshold - observed:,} por acreditar."
    citations = list(dict.fromkeys([finding.quote.citation, *numeric["citations"], *finding.citations]))
    return finding.model_copy(update={"budget": terms, "detail": detail, "citations": citations[:8]})


def drop_estimated_bounds(finding: AgentFinding, quote: str) -> AgentFinding:
    """Keep notification estimates out of the binding award limits."""
    terms = finding.budget
    asserts_bound = terms is not None and (terms.ceiling_usd is not None or terms.minimum_usd is not None)
    narrative_bound = finding.status in {"pendiente", "bloquea"} and re.search(
        r"\b(?:tope|l[ií]mite|m[aá]ximo|m[ií]nimo|excede|supera)\b", finding.detail, re.I,
    )
    if (finding.topic != "budget" or not (asserts_bound or narrative_bound)
            or not NONBINDING_ESTIMATE.search(normalize(quote)) or award_limits(quote)):
        return finding
    if terms is not None and match_requirement(quote) is not None:
        return finding.model_copy(update={"budget": terms.model_copy(update={"minimum_usd": None, "ceiling_usd": None})})
    return finding.model_copy(update={"status": "informa", "budget": None,
                                      "detail": "El aviso presenta los montos como estimaciones."})


def verify_allocations(research: Research, findings: list[Finding], *,
                       observed_excerpts: dict[tuple[str, int], str] | None = None) -> tuple[list[Finding], list[Check]]:
    """Recompute a cited allocation using the restricted line item and its own denominator."""
    checks = {}
    updated = []
    total = fact(research.case, "request_usd")
    applicant = fact(research.case, "applicant_type")
    population = fact(research.case, "personally_affected_workers")
    treatment = fact(research.case, "treatment_recovery_usd")
    scoped_treatment = applicant["value"] == "state_workforce_agency" and population["value"] is True
    candidates = list(findings)
    if observed_excerpts and scoped_treatment and type(treatment["value"]) is int:
        for (citation, _), quote in observed_excerpts.items():
            if (TREATMENT_LIMIT.search(normalize(quote)) and research.verified_quote(citation, quote, governing=True)
                    and not any(quote in finding.detail for finding in findings)):
                candidates.append(Finding(detail=f"Tope aplicable al expediente\nPasaje {citation} «{quote}»",
                                          citations=[citation]))
                break
    for finding in candidates:
        passage = PASSAGE.search(finding.detail)
        if not passage:
            updated.append(finding)
            continue
        citation, quote = passage.groups()
        text = normalize(quote)
        for field, label, pattern, limit_type in ALLOCATION_RULES:
            match = pattern.search(text)
            if not match or not research.verified_quote(citation, quote, governing=True):
                continue
            allocation = fact(research.case, field)
            records = [total, allocation]
            if field == "treatment_recovery_usd":
                if not scoped_treatment:
                    continue
                records.extend((applicant, population))
            numerator, denominator = allocation["value"], total["value"]
            percent = int(match[1])
            status = "pendiente"
            if type(numerator) is int and type(denominator) is int and 0 <= numerator <= denominator and denominator > 0:
                limit = denominator * percent // 100 if limit_type == "max" else (denominator * percent + 99) // 100
                fits = numerator <= limit if limit_type == "max" else numerator >= limit
                status = "cumple" if fits else "pendiente"
                bound = "tope" if limit_type == "max" else "mínimo"
                detail = (f"{label}. USD {numerator:,} de USD {denominator:,} ({numerator / denominator:.2%}). "
                          f"El {bound} es {percent}% o USD {limit:,}.")
                if field == "scholarship_only_usd":
                    support = fact(research.case, "tutoring_admin_usd")
                    amount = support["value"]
                    if type(amount) is int and amount > 0:
                        detail += f" La tutoría y administración suman USD {amount:,} fuera del renglón de becas puras."
                        records.append(support)
            else:
                detail = f"Acreditar el monto de {label.lower()} y el total federal para verificar el {percent}%."
            refs = list(dict.fromkeys([citation, *(item["citation"]["id"]
                for record in records for item in record["observations"]), *finding.citations]))
            checks[field] = Check(id=field, status=status, detail=detail, citations=refs)
            finding = Finding(detail=f"{detail}\nPasaje {citation} «{quote}»", citations=refs[:8])
            break
        updated.append(finding)
    return updated, list(checks.values())


def verify_match_shortfall(research: Research, report: Report) -> tuple[Report, dict | None]:
    if report.recommendation != "aclarar":
        return report, None
    check = next((item for item in report.checks if item.id == "review_budget" and item.status == "pendiente"), None)
    if check is None:
        return report, None
    waiver = fact(research.case, "match_waiver")
    match_funds = fact(research.case, "match_usd")
    if waiver["value"] is not False or type(match_funds["value"]) is not int:
        return report, None
    waiver_refs = [item["citation"]["id"] for item in waiver["observations"]]
    match_refs = {item["citation"]["id"] for item in match_funds["observations"]}

    for index, finding in enumerate(report.findings):
        passage = PASSAGE.search(finding.detail)
        if not passage or passage[1] not in check.citations or match_refs.isdisjoint(finding.citations):
            continue
        citation, quote = passage.groups()
        requirement = match_requirement(quote)
        applies, route = applies_to_priority(research, quote)
        if requirement is None or not applies or not research.verified_quote(citation, quote, governing=True):
            continue
        rate, basis = requirement
        terms = BudgetTerms(match_basis_points=rate, match_basis=basis)
        computation = research.verify_budget(terms)
        required = computation["required_match_usd"]
        pledged = match_funds["value"]
        if required is None or pledged != report.match_usd or required <= pledged:
            continue
        context = [fact(research.case, key) for key in (route, "budget_revisable") if key]
        context_refs = [item["citation"]["id"] for record in context for item in record["observations"]]
        references = list(dict.fromkeys([citation, *finding.citations, *computation["citations"],
                                        *waiver_refs, *context_refs]))
        if len(references) > 8:
            continue
        deficit = required - pledged
        basis = "costo total del proyecto" if terms.match_basis == "total" else "monto federal"
        detail = (
            f"La convocatoria exige {rate / 100:g}% del {basis}. La contrapartida mínima es USD {required:,} "
            f"y el expediente documenta USD {pledged:,}. Finanzas debe acreditar USD {deficit:,} adicionales."
        )
        check_refs = list(dict.fromkeys([*references, *check.citations]))
        checks = [item.model_copy(update={"detail": detail, "citations": check_refs}) if item is check else item
                  for item in report.checks]
        findings = list(report.findings)
        findings[index] = Finding(detail=f"{detail}\nPasaje {citation} «{quote}»", citations=references)
        sourced = {item.id: item for item in report.sources}
        for ref in references:
            if ref not in sourced:
                source = research.citation(ref)
                if source is None:
                    return report, None
                sourced[ref] = source
        corrected = report.model_copy(update={
            "checks": checks, "findings": findings, "required_match_usd": required, "summary": detail,
            "sources": list(sourced.values()),
            "questions": list(dict.fromkeys([detail[:180], *report.questions]))[:16],
        })
        return corrected, {
            "agent": "validacion", "topic": "budget", "status": "pendiente", "detail": detail,
            "citations": references, "required_match_usd": required, "shortfall_usd": deficit,
        }

    return report, None
