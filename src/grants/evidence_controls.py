"""Apply published proposal controls to confirmed records, without program IDs."""
# ##############################################################################
# ##### VERIFICADOR · topes por partida y por modalidad                       #####
# ##############################################################################
# Lee topes de partidas, ramas y tablas de financiamiento del pasaje recuperado.

from calendar import month_name, monthrange
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
import re

from .dossier import fact
from .models import AgentFinding, BudgetTerms, QuotedEvidence
from .research import Research, normalize


SECTION = re.compile(r"\bproject type\s+(\d{1,2})\b", re.I)
TYPE_RANGE = re.compile(
    r"\bProject Type (\d{1,2})\s*:[^:]{1,140}Budget: Range from \$[\d,]+ to \$[\d,.]+(?: million)? "
    r"Number of years: Range from (\d+(?:\.\d+)?) to (\d+(?:\.\d+)?) years(?: in duration)?", re.I,
)
SUBMISSION = re.compile(
    r"(?:(?:Funding of partnering (?:organizations|institutions) (?:must|should) be requested via sub[- ]?awards[.;]?"
    r"|a single organization must serve as the lead and all other organizations as sub[- ]?awardees\.) )?"
    r"(?:(?:Separately submitted collaborative proposals|Collaborative proposals (?:arranged|submitted) as separate submissions "
    r"from multiple organizations) (?:will not be accepted(?: in response to this solicitation)?"
    r"|will be returned without review|are not permitted)"
    r"|Separate collaborative proposals \(as described under PAPPG Chapter [\w.]+\) will be returned without review)\.?", re.I,
)
SUBMISSION_PORTAL = re.compile(
    r"(?:All )?[Cc]ollaborative proposals submitted as separate submissions from multiple organizations "
    r"must be submitted (?:via|through|using) (Research\.gov|Grants\.gov)\.", re.I,
)
PAGE_LIMIT = re.compile(
    r"(?:The proposal section labeled |The )?(Project Description|Departmental Letter)(?:: This section)? "
    r"(?:is limited to(?: a maximum of)?|may not exceed|must not exceed|should be no more than) (\d+) pages"
    r"(?: in length|, including text as well as any graphic or illustrative materials)?"
    r"(?:\.(?: Submissions that exceed this limit will be returned\.)?|(?= and ))", re.I,
)
SUBMISSION_ROLE = re.compile(
    r"(?:The )?collaborative partner\(s\) may not be listed as co-principal investigator\(s\) on the cover page\.?", re.I,
)
FORMAL_SCOPE = re.compile(
    r"(?:The [A-Z][A-Z -]+ Program|the program) does not support activities primarily focused on "
    r"formal educational systems or outcomes\.", re.I,
)
RANK_AGE = re.compile(
    r"at that rank for at least (\d{1,2}) years by the proposal submission date\.", re.I,
)
ASSOCIATE = re.compile(r"at the Associate Professor rank \(or equivalent[^)]{0,120}\)", re.I)
LETTER_PAIR = re.compile(
    r"All [\w -]{1,45}? proposals must include letters from a\) the partner\(s\) describing the nature "
    r"of the collaboration.{1,150}?as well as b\) the departmental chairperson", re.I,
)
MUSEUM = re.compile(
    r"Non[- ]pro(?:fi|\x00)t, non[- ]academic organizations:\s*(Independent museums, observatories, "
    r"research (?:laboratories|labs), professional societies and similar organizations "
    r"(?:located )?in the U\.S\.)", re.I,
)
ACCREDITED_IHE = re.compile(
    r"Institutions of Higher Education \(IHEs\) [-–] Two- and four-year IHEs \(including community colleges\) "
    r"accredited in, and having a campus located in the U\.?S\.?, acting on behalf of their faculty members\.",
    re.I,
)
NSF_COST_SHARE = re.compile(
    r"Cost Sharing(?: Requirements)?:\s*Inclusion of voluntary committed cost sharing is prohibited\.", re.I,
)
NO_COST_SHARE = re.compile(r"(?:This (?:competition|program) does not require cost sharing or matching)\.", re.I)
DIRECT_COST = re.compile(
    r"up to \$([\d,]+) for other direct costs(?: in support of the research advancement and training plan\.)?", re.I,
)
SALARY = re.compile(r"up to (?:a total of )?(\d+(?:\.\d+)?) months of salary", re.I)
TENURE = re.compile(r"\bBe untenured(?:; and Have not previously received a [A-Z][A-Z -]{1,25} award\.|[.;])", re.I)
PRIOR_AWARD = re.compile(r"Have not previously received a ([A-Z][A-Z -]{1,25}) award\.")
UNAFFILIATED = re.compile(r"Unaffiliated individuals are not eligible to submit proposals in response to this solicitation\.", re.I)
YEARS = {name: index for index, name in enumerate(
    ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"), start=1)}
TRACK_CEILING = re.compile(
    r"\((?P<branch>[A-Z]{2,8})\) with durations up to (?P<years>\d+|[a-z]+) years "
    r"and budgets up to \$(?P<ceiling>[\d,]+)\b",
)
NAMED_TRACK_CEILING = re.compile(
    r"\b[A-Z][\w-]*(?: [A-Z][\w-]*){1,9} \((?P<branch>[A-Z][A-Z0-9-]{1,12})\) "
    r"[-–—:] up to \$(?P<ceiling>[\d,]+) for up to (?P<years>\d+|[a-z]+) years\.?",
)
BRANCH_REQUEST_CEILING = re.compile(
    r"\b(?P<branch>(?:Level|Tier|Phase|Track) (?:[IVX]+|[A-Z]|\d+)) "
    r"(?:applicants|proposals) may request up to \$(?P<ceiling>[\d,]+)\b", re.I,
)
TOTAL_BRANCH_LIMIT = (
    r"(?:with a total maximum budget of|can request a total budget of up to) "
    r"\$(?P<ceiling>[\d,]+) and a (?:maximum )?duration of (?:up to )?"
    r"(?P<length>\d+|[a-z]+) (?P<unit>months?|years?)\."
)
TABLE_BUDGET = (
    r"\$(?P<minimum>[\d,]+)\s*[-–—]\s*\$(?P<ceiling>[\d,]+) "
    r"(?:(?P<none>No cost share required\b\.?|Cost share is not required\b\.?)"
    r"|(?P<fixed_share>At least 1:1 cost share from non-\s*federal sources is required\.)"
    r"|Requests of more than \$(?P<trigger>[\d,]+) in [A-Z]{2,12} funds "
    r"require at least 1:1 cost share from non-\s*federal sources\."
    r"(?: To calculate the minimum required cost share, subtract (?P<component>[\w -]{1,45}) costs "
    r"\(direct costs only\) from the total requested [A-Z]{2,12} funds \(direct and indirect costs\)\.)?)"
)
IMLS_TABLE_HEADING = re.compile(r"\bProject Type IMLS Award Amount Cost Share Requirement\s+", re.I)
IMLS_TABLE_END = re.compile(r"\s+Learn more about Cost Sharing\b", re.I)
AREA_CEILING = re.compile(
    r"\bArea \((?P<area>\d+)\) [\w -]{3,110}? for the (?P<level>Campus|Region) awards "
    r"will be supported (?:at |for )?up to \$(?P<dollars>[\d,]+)(?: total)? for up to (?P<years>\d+)\s*years\.?",
    re.I,
)
TRACK_AWARD_CEILING = re.compile(
    r"\bWe will not make an? (?P<name>[A-Z]{2,12} (?P<length>short|long)-term) (?:project )?award exceeding "
    r"\$(?P<dollars>[\d,]+) for a single (?:budget|project) period of \d+ months\.", re.I,
)
TRACK_PERIODS = re.compile(
    r"\b(?P<name>[A-Z]{2,12}) short-term projects: Up to (?P<short>\d+) months\. "
    r"(?P=name) long-term projects: Up to (?P<long>\d+) months\.", re.I,
)
PROJECT_PERIOD = re.compile(r"\b(?:Project Period:|Duration:) Up to (\d+) months(?: of support may be requested)?\.", re.I)
EXACT_PERIOD = re.compile(
    r"\b(?:(?:The )?project (?:duration|period) must be (?P<months>\d+) months\."
    r"|(?:Therefore, )?we may reject any application that does not propose a (?P<years>\w+)-\s*year project period "
    r"as reflected on the applicant[’']s ED 524 form, Section A, and budget narrative form, "
    r"submitted as a part of the application\.)",
    re.I,
)
PERIOD_CHOICES = re.compile(r"\bProject Period: Either (\d+) months or (\d+) months\.", re.I)
START_DATES = re.compile(
    r"(?:If you apply to the (?P<round>[A-Z][a-z]+)(?: (?P<year>20\d\d))? deadline, your "
    r"(?:project|period of performance)|(?P<short_round>[A-Z][a-z]+) deadline: projects) must start between "
    r"(?P<first_month>[A-Z][a-z]+) (?P<first_day>\d{1,2})(?:, (?P<first_year>20\d\d))?,? and "
    r"(?P<last_month>[A-Z][a-z]+) (?P<last_day>\d{1,2}), (?P<last_year>20\d\d)\."
)
MONTHS = {name: month for month, name in enumerate(month_name) if month}
FIXED_START = re.compile(r"\bProjects? must (?:start|begin) on ([A-Z][a-z]+) (\d{1,2}), (20\d\d)\.")
AWARD_YEAR_START = re.compile(
    r"\b(?:The postdoctoral appointment|Projects?) must (?:start|begin) between "
    r"([A-Z][a-z]+) (\d{1,2}) and ([A-Z][a-z]+) (\d{1,2}) of the year of the award\."
)
NEW_AWARD_FORMULA = re.compile(
    r"For an applicant that is not currently receiving a (?P<program>[A-Z]{2,10}) Program grant, "
    r"the maximum award amount is \$(?P<ceiling>[\d,]+), based upon a per-participant "
    r"cost of no more than \$(?P<rate>[\d,]+) and a minimum of (?P<participants>\d+) participants\."
)
FIRST_GRANT_ANNUAL_FORMULA = re.compile(
    r"For an applicant that is not currently receiving a (?P<program>[A-Z][a-z]+(?: [A-Z][a-z]+){0,3}) Program grant, "
    r"the maximum award amount is \$(?P<ceiling>[\d,]+)\. All projects must serve a minimum of "
    r"(?P<participants>\d+) participants annually and have a per participant cost of no more than \$(?P<rate>[\d,]+)\."
)
INVITATION_ONLY = re.compile(
    r"\b(?:Full proposal is by invitation only|selected applicants will be invited to submit "
    r"full proposals \(Invited Full Proposals\)\.)",
    re.I,
)
CONTINUATION_INCREASE = re.compile(
    r"(?:Additionally, )?no funding will be awarded for increases in years two through seven\.", re.I,
)
ANNUAL_PROPOSAL_LIMIT = re.compile(r"\bIndividuals? may submit only (\d+|[a-z]+) proposals? per year\.", re.I)
ROLE_COMPETITION_LIMIT = re.compile(
    r"\bAn individual may (?:participate|serve) as [^.!?]{5,130}? on only (?P<limit>\d+|[a-z]+)"
    r"(?: \(\d+\))? proposals? (?:submitted to the (?P<program>[A-Z0-9-]{2,14}) program )?"
    r"per annual (?:(?P<round>[A-Z0-9-]{2,14}) )?competition\.",
    re.I,
)
PI_SINGLE_YEAR = re.compile(
    r"An individual may be the principal investigator \(PI\) or co-PI for only one proposal for this program; "
    r"i\.e\., no investigator, PI or co-PI, can be listed on the NSF proposal cover sheet on more than one proposal "
    r"to the [\w -]{3,60} Program per year\.",
    re.I,
)
INSTITUTIONAL_TRACK_LIMIT = re.compile(
    r"\bmaximum of (\d+|[a-z]+) proposals in Tracks (\d+) and (\d+), "
    r"with no more than [a-z]+ \((\d+)\) submissions? in Track \2 and "
    r"no more than [a-z]+ \((\d+)\) submissions? in Track \3\.", re.I,
)
RECIPIENT_CEILING = re.compile(
    r"The maximum annual amount an applicant may receive under this program for a 12-\s*month budget period is "
    r"\$(?P<base>[\d,]+) or the amount equivalent to the product of \$(?P<rate>[\d,]+) multiplied by "
    r"the institution[’']s total number of (?P<grant>\w+) Grant recipients in FY (?P<year>20\d\d), "
    r"whichever amount is greater\.", re.I,
)
CASH_AID_MATCH = re.compile(
    r"must provide matching funds, in cash, from non-Federal funds, in an amount that is not less than "
    r"(\d+) percent of the total amount of the [\w -]{3,45} Program funds used for this aid\.", re.I,
)
CASH_AID_EXEMPTION = re.compile(
    r"This matching requirement does not apply to a grant recipient that is an IHE eligible to receive "
    r"funds under part A or part B of title III or under title V of the HEA\.", re.I,
)
LICENSE_FEES = re.compile(r"\bSoftware license fees are not allowed\.", re.I)
ABSTRACT_PRIORITY = re.compile(
    r"\bApplicants must include in the one-page abstract submitted with the application a statement indicating whether "
    r"the competitive preference priority is addressed\.", re.I,
)
TRACK_PARTICIPATION_LIMIT = re.compile(
    r"\bAn individual may serve as PI, co-PI, or other senior(?:/key)? personnel on only (?P<limit>\d+|[a-z]+) "
    r"(?P<tracks>[a-z]+(?: or [a-z]+){1,3}) proposals? submitted to the [\w -]{3,48} program per competition\.", re.I,
)
EXPERTISE_REQUIREMENT = re.compile(r"\bAll proposals shall include at least one PI/co-PI with expertise relevant to ([A-Z]{2,8})\.")
LEAD_DEGREES = re.compile(
    r"\bOnly U\.S\. Institutions of Higher Education \(IHEs\)[^.]{25,320}?grant ([a-z ]{4,25}) degrees "
    r"at the undergraduate, masters, and doctoral [a-z ]{3,34} level may submit proposals as the lead university\.", re.I,
)
EXPLICIT_AWARD_LIMIT = re.compile(
    r"\bWe will not make an award exceeding \$(?P<maximum>[\d,]+) (?:to any applicant )?(?P<period>"
    r"per project for a project period of \d+ months|per 12[- ]month budget period|"
    r"for a single budget period of 12 months)\.", re.I,
)
YEAR_AWARD_TABLE = re.compile(r"\bYear Allowable Maximum Budget((?: \d{1,2} \$[\d,]+){2,10})(?! \d{1,2} \$)")
CLASSIFIED_MATCH = re.compile(
    r"\b(?P<class>[A-Z]{2,4}/[A-Z]{1,4}): [A-Za-z ]{5,60} - required cost sharing level is "
    r"(?P<rate>\d{1,2})% of the allocation of the NSF budget to the lead or core partner university", re.I,
)
INSTITUTIONAL_AUTHORITY = re.compile(
    r"\bEligible Applicants: HBCUs, TCCUs, MSIs, and private nonprofit organizations that have legal "
    r"authority to enter into grants and cooperative agreements with the federal government on behalf of "
    r"an HBCU, TCCU, or MSI\.", re.I,
)
FULL_TIME_APPOINTMENT = re.compile(
    r"\bPIs and co-PIs must hold full-time positions at the proposing organization in STEM, STEM education, "
    r"Education, or a related discipline with a research emphasis in STEM education\.", re.I,
)
REQUIRED_NARRATIVE_SECTION = re.compile(
    r'\bthe Project Description must include a separate section labeled ["“]([A-Za-z ]{3,55})["”]\.', re.I,
)
SIZE_CEILING = re.compile(
    r"\b(?P<branch>[A-Z][a-z]+ RPP) proposals \(maximum of \$(?P<ceiling>[\d,]+) for up to (?P<years>\d+) years"
    r", plus funds for embedded Research Experiences for Undergraduates supplements\)",
)
LEVEL_CEILING = re.compile(
    r"\b(?P<branch>[A-Z]{2,8} Level \d+): Up to (?P<years>\d+) Years with a maximum budget of "
    r"\$(?P<ceiling>[\d,]+)\.?",
)
NUMBERED_DESCRIPTION = re.compile(r"\bProject Description \((\d+)-page limit\)", re.I)
MENTORING_LIMIT = re.compile(r"\bMentoring Plan for [^()]{3,65} \(up to (\d+) pages\)", re.I)
COORDINATION_LIMIT = re.compile(
    r'\ba "Management and Coordination Plan" must be submitted as a Supplementary Document '
    r"and may not exceed (\d+|[a-z]+) pages\.", re.I,
)
DEPARTMENT_VERIFICATION = re.compile(
    r"(?:The )?Department Chair's/Dean's letter must explicitly verify each of the PI eligibility criteria\.", re.I,
)
INDEPENDENT_EVALUATION = re.compile(
    r"(?:All )?[A-Z]{2,10} proposals must include a detailed evaluation plan, executed by an experienced and independent evaluator"
)
PARTICIPANT_FEE = re.compile(r"\b[A-Za-z][A-Za-z0-9-]{2,16} projects may not charge participants an application or participation fee\.")
PERSON_LIMIT = re.compile(
    r"An individual may be listed as PI, co-PI, and/or senior/key personnel on only "
    r"(\d+|[a-z]+) proposals submitted in response to this solicitation\.", re.I,
)
FUNDER_LETTER = re.compile(
    r"Proposers must not include letters of collaboration from any of the participating industry partners listed in this solicitation\.", re.I,
)
FUNDER_PARTICIPATION = re.compile(r"A partner company is not permitted to participate in proposals to the program\.", re.I)
PUBLIC_PRODUCT = re.compile(
    r"Proposers are not restricted from making use of the widely accessible products or services of industry partners\.", re.I,
)
AFFILIATION_EXCEPTION = re.compile(
    r"Such individuals may participate if they \(i\) hold a primary appointment at another organization not partnered on the program "
    r".{1,240}?do so strictly in their capacity at that other organization\.", re.I,
)
HOME_AND_HOST_LETTERS = re.compile(
    r"At least one letter must be included from \(i\) a supervisory administrator at the home institution; "
    r"\(ii\) a primary research collaborator at the host site; and \(iii\) the administrative manager\(s\) at the host institution\.", re.I,
)
RANK_EXCLUSION = re.compile(
    r"Faculty members who are associate professors, full professors, or have equivalent appointments with or without "
    r"tenure/tenure-equivalency, are not eligible to serve as PI for a ([A-Z]{2,12}) award\.",
)
JOINT_SIGNATURES = re.compile(
    r"In the case of joint appointments, the letter must be signed by both department heads and the DPSI PI\.", re.I,
)
SUMMARY_LIMIT = re.compile(
    r"The project summary may not exceed one page and must consist of three clearly labeled sections", re.I,
)
EXTRA_PAGES = re.compile(
    r"(?:^|(?<=\. ))[A-Z]{2,8} proposals exceeding (\d+) pages in length will be returned without review\. "
    r"References do not count as part of the page limits\.",
)
JOINT_WORK = (
    (re.compile(r"the project team must include civic partners working together with researchers to develop, pilot, and evaluate the proposed project\.", re.I),
     "civic_partner_active", True, "project_design_fixed", "El equipo debe incluir un socio cívico operativo."),
    (re.compile(r"A grantee under this competition may not award subgrants to entities to directly carry out project activities described in its application\.", re.I),
     "planned_direct_subgrants", False, "project_design_fixed", "El aviso prohíbe subadjudicar la ejecución directa."),
    (re.compile(r"Prospective PIs are not allowed to submit identical or substantively similar proposals to multiple NSF programs\.", re.I),
     "duplicate_submission_to_nsf", False, "project_design_fixed", "La convocatoria prohíbe duplicar el envío en otro programa."),
)
REQUIRED_TRAINING = re.compile(
    r"\bproposers responding to this solicitation must include a plan to equip students and upskill the workforce "
    r"to enable [\w -]{4,70}\.", re.I,
)
OPERATING_COST = re.compile(
    r"\bEvery project must include an estimate of its annual operational cost if it were to become fully operational\.", re.I,
)
SUPPLEMENTARY_PAIR = re.compile(
    r"\b([A-Z][A-Z0-9-]{2,15}) proposals must include two additional documents uploaded under other supplementary documents\.",
)
PARTNERSHIP_DURATION = re.compile(
    r"\bProposals for ([\w -]{4,65}) concepts may request up to (\d+|[a-z]+) years of support\.", re.I,
)


def component_limits(quote: str) -> tuple[tuple[str, Decimal], ...]:
    """Extract named line-item ceilings from the cited passage."""
    return tuple((field, Decimal(match[1].replace(",", "")))
                 for field, pattern in (("other_direct_costs_usd", DIRECT_COST), ("pi_salary_months", SALARY))
                 for match in pattern.finditer(quote))


def number(value):
    if type(value) not in {str, int}:
        return None
    try:
        result = Decimal(value)
    except InvalidOperation:
        return None
    return result if result.is_finite() and result >= 0 else None


def locked_component_violation(research: Research, finding: AgentFinding) -> bool:
    if finding.topic != "budget" or not finding.quote or not finding.quote.text:
        return False
    lock = fact(research.case, "budget_revisable")
    if lock["value"] is not False:
        return False
    for field, cap in component_limits(finding.quote.text):
        component = fact(research.case, field)
        value = number(component["value"])
        refs = [row["citation"]["id"] for entry in (lock, component) for row in entry["observations"]]
        if value is not None and value > cap and set(refs) <= set(finding.citations):
            return True
    return False


def branch_limits(text, value):
    """Read the exact branch's budget and duration ceilings, normalizing duration to months."""
    for field, pattern, supplement in (
        ("grant_track", TRACK_CEILING, None),
        ("grant_track", NAMED_TRACK_CEILING, None),
        ("grant_track", LEVEL_CEILING, None),
        ("size_class", SIZE_CEILING, "embedded_reu_usd"),
    ):
        if not isinstance(selected := value(field), str):
            continue
        for match in pattern.finditer(text):
            if normalize(selected) != normalize(match["branch"]):
                continue
            years = number(match["years"]) or YEARS.get(match["years"])
            if years is not None:
                yield field, match[0], int(match["ceiling"].replace(",", "")), years * 12, "project_years", supplement
    selected = normalize(str(value("grant_track")))
    for match in AREA_CEILING.finditer(text):
        if re.search(rf"\barea \({match['area']}\)", selected) and match["level"].lower() in selected.split():
            yield "grant_track", match[0], int(match["dollars"].replace(",", "")), int(match["years"]) * 12, "project_years", None
    track = value("grant_track")
    if isinstance(track, str) and track:
        track = re.escape(" ".join(track.split()))
        for match in re.finditer(rf"\b{track}\s+{TOTAL_BRANCH_LIMIT}", text, re.I):
            quantity = number(match["length"]) or YEARS.get(match["length"].lower())
            if quantity is not None:
                in_years = match["unit"].lower().startswith("year")
                field = "project_years" if in_years else "project_months"
                yield "grant_track", match[0], int(match["ceiling"].replace(",", "")), quantity * (12 if in_years else 1), field, None


def applies_to_term(selected, name, length):
    return isinstance(selected, str) and re.match(rf"^{re.escape(name)} {length}-term\b", selected, re.I) is not None


def table_budget_limits(text: str, selected: str, requested: int) -> list[tuple[str, BudgetTerms]]:
    """Interpret an exact funding row for the selected category and its matching denominator."""
    track = re.escape(" ".join(selected.split()))
    if not track:
        return []
    rows = []
    literal = " ".join(text.split())
    for match in re.finditer(rf"(?<![\w-]){track}\s+{TABLE_BUDGET}", literal, re.I):
        prefix = literal[:match.start()].rstrip()
        if prefix and not (prefix.endswith((".", ":", ";", ")"))
                           or re.search(r"\b(?:cost share requirements?|no cost share required)$", prefix, re.I)):
            continue
        minimum = int(match["minimum"].replace(",", ""))
        ceiling = int(match["ceiling"].replace(",", ""))
        proportional = match["fixed_share"] or (match["trigger"] and requested > int(match["trigger"].replace(",", "")))
        rate = 10_000 if proportional else 0
        excluded = None
        if rate and (component := match["component"]):
            excluded = re.sub(r"[^a-z0-9]+", "_", component.lower()).strip("_") + "_direct_costs_usd"
        quote = match[0]
        heading = next(reversed(list(IMLS_TABLE_HEADING.finditer(literal, 0, match.start()))), None)
        if heading and (end := IMLS_TABLE_END.search(literal, match.end())) and end.start() - heading.end() <= 450:
            # Keep the branches and adjoining notes visible while evaluating only the selected row.
            quote = literal[heading.end():end.start()]
        rows.append((quote, BudgetTerms(minimum_usd=minimum, ceiling_usd=ceiling,
                                       match_basis_points=rate, match_basis="federal",
                                       match_excluded_costs_field=excluded)))
    return rows


def complete_table_rows(fragments, selected, requested):
    """Prefer a complete table row when an overlapping fragment omits the denominator."""
    candidates = {quote: terms for text in fragments for quote, terms in table_budget_limits(text, selected, requested)}
    return [(quote, terms) for quote, terms in candidates.items()
            if not any(quote != other and quote in other for other in candidates)]


def locked_branch_violation(research: Research, finding: AgentFinding) -> bool:
    if finding.topic != "budget" or finding.status != "bloquea" or not finding.quote or not finding.quote.text:
        return False
    certified = compiled_findings(research, {finding.quote.citation: [finding.quote.text]})
    return any(item.topic == "budget" and item.status == "bloquea" and item.quote == finding.quote
               and set(item.citations) <= set(finding.citations) for item in certified)


def anniversary(start: date, years: int) -> date:
    year = start.year + years
    return date(year, start.month, min(start.day, monthrange(year, start.month)[1]))


def compiled_findings(research: Research, passages: dict[str, list[str]]) -> list[AgentFinding]:
    """Read controls in the passages the caller actually retrieved."""
    records = {key: fact(research.case, key) for key in research.case.facts}
    findings = defaultdict(list)

    def value(key):
        return records.get(key, {}).get("value")

    track = re.fullmatch(r"(?:project )?type\s+(\d{1,2})", normalize(str(value("grant_track"))))
    track_number = track[1] if track else None
    _, window = research.opportunity.deadline_at(research.case.as_of)
    precise_period = {source.split(":p")[0] for source, fragments in passages.items()
                      if any(EXACT_PERIOD.search(" ".join(fragment.split())) for fragment in fragments)}

    def record(source, quote, topic, keys, status, detail, *, optional=(), terms=None, limit=None):
        if any(not records.get(key, {}).get("observations") for key in keys):
            return
        fields = [*keys, *(key for key in optional if records.get(key, {}).get("observations"))]
        cited = [source, *(item["citation"]["id"] for key in fields for item in records[key]["observations"])]
        if len(cited) > 8 or not research.verified_quote(source, quote, governing=True):
            return
        if any(records[key]["status"] == "contradictorio" for key in fields):
            status = "pendiente"
            detail = "Las constancias vigentes discrepan. Confirmar los valores de esta obligación antes de preparar."
        finding = AgentFinding(topic=topic, status=status, detail=detail, citations=cited,
                               quote=QuotedEvidence(citation=source, text=quote), budget=terms)
        # A shorter excerpt can repeat the same control. Disagreeing limits require a verified branch.
        findings[(topic, keys)].append((limit, finding))

    def branch(text, position):
        headings = list(SECTION.finditer(text[max(0, position - 320):position]))
        return not headings or headings[-1][1] == track_number

    for source, fragments in passages.items():
        if isinstance(selected := value("grant_track"), str) and type(request := value("request_usd")) is int:
            for quote, terms in complete_table_rows(fragments, selected, request):
                calculation = research.verify_budget(terms)
                required = calculation["required_match_usd"]
                keys = ["grant_track", "request_usd", "match_usd"]
                if terms.match_excluded_costs_field:
                    keys.append(terms.match_excluded_costs_field)
                enough = calculation["status"] == "cumple"
                fixed = value("budget_revisable") is False and required is not None
                status = "cumple" if enough else "bloquea" if fixed else "pendiente"
                detail = (f"La modalidad admite USD {terms.minimum_usd:,} a USD {terms.ceiling_usd:,}. "
                          f"Con la base aplicable, requiere USD {required:,} de contrapartida."
                          if required is not None else "Acreditar los costos directos excluidos de la base de contrapartida.")
                record(source, quote, "budget", tuple(keys), status, detail,
                       optional=("budget_revisable",), terms=terms,
                       limit=(terms.minimum_usd, terms.ceiling_usd, required))
        for fragment in fragments:
            text = " ".join(fragment.split())
            for match in BRANCH_REQUEST_CEILING.finditer(text):
                amount = number(value("request_usd"))
                if normalize(str(value("grant_track"))) != normalize(match["branch"]) or amount is None:
                    continue
                ceiling = int(match["ceiling"].replace(",", ""))
                status = "cumple" if amount <= ceiling else "bloquea" if value("budget_revisable") is False else "pendiente"
                record(source, match[0], "budget", ("grant_track", "request_usd"), status,
                       f"La modalidad {match['branch']} permite hasta USD {ceiling:,}. La solicitud registra USD {amount:,}.",
                       optional=("budget_revisable",), terms=BudgetTerms(ceiling_usd=ceiling, match_basis_points=0,
                                                                         match_basis="federal"), limit=ceiling)
            if (match := FULL_TIME_APPOINTMENT.search(text)) and type(full_time := value("pi_employed_full_time")) is bool:
                affiliated = value("affiliated_to_applicant")
                discipline = normalize(str(value("pi_discipline")))
                meets_discipline = discipline in {"stem", "stem education", "education"}
                if discipline != "none" and value("pi_research_emphasis_in_stem_education") is True:
                    meets_discipline = True
                ready = full_time and affiliated is True and meets_discipline
                disproved = not full_time or affiliated is False
                status = "cumple" if ready else "bloquea" if disproved and value("pi_assignment_fixed") is True else "pendiente"
                record(source, match[0], "applicant", ("pi_employed_full_time",), status,
                       "El aviso exige que la persona designada tenga un puesto de tiempo completo en la institución titular "
                       "y una disciplina admisible.",
                       optional=("affiliated_to_applicant", "pi_discipline", "pi_assignment_fixed",
                                 "pi_research_emphasis_in_stem_education"))
            for match in REQUIRED_NARRATIVE_SECTION.finditer(text):
                field = normalize(match[1]).replace(" ", "_") + "_section_uploaded"
                if type(attached := value(field)) is bool:
                    record(source, match[0], "documents", (field,), "cumple" if attached else "pendiente",
                           f"La descripción debe incluir una sección separada titulada {match[1]}.")
            for match in TRACK_PARTICIPATION_LIMIT.finditer(text):
                tracks = normalize(match["tracks"])
                field = f"prior_{tracks.replace(' ', '_')}_submissions"
                count = number(value(field))
                maximum = number(match["limit"]) or YEARS.get(match["limit"].lower())
                selected = normalize(str(value("grant_track")))
                if count is None or maximum is None or not any(selected.startswith(track) for track in tracks.split(" or ")):
                    continue
                fits = count + 1 <= maximum
                status = "cumple" if fits else "bloquea" if value("pi_assignment_fixed") is True else "pendiente"
                record(source, match[0], "applicant", (field,), status,
                       f"Contando esta propuesta, la persona participa en {count + 1} de un máximo de {maximum}.",
                       optional=("grant_track", "pi_assignment_fixed"), limit=maximum)
            for match in EXPERTISE_REQUIREMENT.finditer(text):
                field = f"{match[1].lower()}_expert_pi_confirmed"
                if type(observed := value(field)) is bool:
                    status = "cumple" if observed else "bloquea" if value("pi_assignment_fixed") is True else "pendiente"
                    record(source, match[0], "applicant", (field,), status,
                           f"El requisito exige acreditar al menos un integrante con experiencia en {match[1]}.",
                           optional=("pi_assignment_fixed",))
            for match in LEAD_DEGREES.finditer(text):
                discipline = normalize(match[1]).replace(" ", "_")
                keys = tuple(f"{discipline}_{degree}_degree" for degree in ("undergraduate", "masters", "doctoral"))
                if all(type(value(key)) is bool for key in keys):
                    ready = all(value(key) is True for key in keys)
                    status = "cumple" if ready else "bloquea" if value("fiscal_lead_fixed") is True else "pendiente"
                    record(source, match[0], "applicant", keys, status,
                           f"La convocatoria exige que la titular otorgue licenciatura, maestría y doctorado en {discipline}.",
                           optional=("applicant_type", "fiscal_lead_fixed"))
            for match in EXPLICIT_AWARD_LIMIT.finditer(text):
                field = "request_usd" if match["period"].lower().startswith("per project") else "annual_request_usd"
                amount, maximum = number(value(field)), int(match["maximum"].replace(",", ""))
                if amount is None:
                    continue
                status = "cumple" if amount <= maximum else "bloquea" if value("budget_revisable") is False else "pendiente"
                record(source, match[0], "budget", (field,), status,
                       f"El monto comprobado es USD {amount:,} frente al máximo de USD {maximum:,} del periodo aplicable.",
                       optional=("budget_revisable", "project_months"), limit=maximum)
            for match in YEAR_AWARD_TABLE.finditer(text):
                rows = [(f"year{year}_request_usd", int(ceiling.replace(",", "")))
                        for year, ceiling in re.findall(r"(\d{1,2}) \$([\d,]+)", match[1])]
                amounts = [(field, maximum, number(value(field))) for field, maximum in rows]
                if not all(amount is not None for _, _, amount in amounts):
                    continue
                excess = next(((field, maximum, amount) for field, maximum, amount in amounts if amount > maximum), None)
                status = "cumple" if excess is None else "bloquea" if value("budget_revisable") is False else "pendiente"
                detail = "Cada anualidad documentada respeta su máximo." if excess is None else (
                    f"El importe de {excess[0]} es USD {excess[2]:,} frente al máximo de USD {excess[1]:,}.")
                record(source, match[0], "budget", tuple(field for field, _ in rows), status, detail,
                       optional=("budget_revisable",), limit=tuple(rows))
            for match in CLASSIFIED_MATCH.finditer(text):
                if normalize(str(value("lead_corenetwork_carnegie_class"))) != normalize(match["class"]):
                    continue
                rate = int(match["rate"])
                if value("match_percent_each_participating_university") != rate:
                    continue
                amount, contribution = number(value("request_usd")), number(value("match_usd"))
                if amount is None or contribution is None:
                    continue
                minimum = (amount * rate + 99) // 100
                record(source, match[0], "budget", ("lead_corenetwork_carnegie_class", "request_usd", "match_usd"), 
                       "cumple" if contribution >= minimum else "pendiente",
                       f"Las instituciones acreditan una tasa de {rate}% de la asignación federal. El mínimo es USD {minimum:,}.",
                       optional=("match_percent_each_participating_university", "match_certified_for_all_partners", "budget_revisable"),
                       terms=BudgetTerms(match_basis_points=rate * 100, match_basis="federal"), limit=rate)
            if match := INSTITUTIONAL_AUTHORITY.search(text):
                applicant = value("applicant_type")
                if applicant in {"minority_serving_institution", "hbcu", "tribal_college_or_university", "private_nonprofit"}:
                    authorized = (value("nonprofit_authority_for_supported_ihe") if applicant == "private_nonprofit"
                                  else value("eligible_serving_institution"))
                    status = "cumple" if authorized is True else "bloquea" if value("fiscal_lead_fixed") is True else "pendiente"
                    record(source, match[0], "applicant", ("applicant_type",), status,
                           "El aviso permite presentar a las instituciones enumeradas y exige representación acreditada a organizaciones privadas.",
                           optional=("eligible_serving_institution", "nonprofit_authority_for_supported_ihe", "fiscal_lead_fixed"))
            if (match := LICENSE_FEES.search(text)) and (amount := number(value("software_license_fees_usd"))) is not None:
                status = "cumple" if amount == 0 else "bloquea" if value("budget_revisable") is False else "pendiente"
                record(source, match[0], "budget", ("software_license_fees_usd",), status,
                       f"El expediente registra USD {amount:,} en licencias de software. El aviso prohíbe esa partida.",
                       optional=("budget_revisable",), limit=0)
            if match := ABSTRACT_PRIORITY.search(text):
                key = "abstract_priority_statement_uploaded"
                qualifiers = tuple(key for key in research.case.facts if key.endswith("_priority_addressed"))
                record(source, match[0], "documents", (key,), "cumple" if value(key) is True else "pendiente",
                       "El resumen debe declarar si el expediente solicita la preferencia competitiva.",
                       optional=qualifiers)
            for match in ANNUAL_PROPOSAL_LIMIT.finditer(text):
                previous, maximum = number(value("proposals_this_year")), number(match[1]) or YEARS.get(match[1].lower())
                if previous is None or maximum is None:
                    continue
                fits = previous + 1 <= maximum
                status = "cumple" if fits else "bloquea" if value("pi_assignment_fixed") is True else "pendiente"
                record(source, match[0], "applicant", ("proposals_this_year",), status,
                       f"Contando la solicitud en revisión serían {previous + 1} presentaciones de un máximo de {maximum}.",
                       optional=("pi_assignment_fixed",), limit=maximum)
            for match in ROLE_COMPETITION_LIMIT.finditer(text):
                program = (match["program"] or match["round"] or "").casefold()
                candidates = [key for key in records if program and key.startswith(f"prior_{program}_")
                              and "competition" in key and re.search(r"submission|participation", key)]
                if len(candidates) != 1:
                    continue
                key = candidates[0]
                previous = number(value(key))
                maximum = number(match["limit"]) or YEARS.get(match["limit"].lower())
                if previous is None or maximum is None:
                    continue
                total = previous + 1
                status = "cumple" if total <= maximum else (
                    "bloquea" if value("pi_assignment_fixed") is True else "pendiente"
                )
                record(source, match[0], "applicant", (key,), status,
                       f"Con la solicitud actual, la persona participa {total} veces en la competencia. El máximo es {maximum}.",
                       optional=("pi_assignment_fixed",), limit=maximum)
            if match := PI_SINGLE_YEAR.search(text):
                candidates = [key for key in records if key.startswith("prior_") and "pi" in key.split("_")
                              and "proposal" in key and key.endswith("_in_year")]
                if len(candidates) == 1 and (previous := number(value(candidates[0]))) is not None:
                    status = "cumple" if previous == 0 else (
                        "bloquea" if value("pi_assignment_fixed") is True else "pendiente"
                    )
                    record(source, match[0], "applicant", (candidates[0],), status,
                           f"Con esta propuesta se registrarían {previous + 1} participaciones de la persona en el año.",
                           optional=("pi_assignment_fixed",), limit=1)
            for match in INSTITUTIONAL_TRACK_LIMIT.finditer(text):
                total = number(match[1]) or YEARS.get(match[1].lower())
                tracks = {match[2]: int(match[4]), match[3]: int(match[5])}
                selected = re.fullmatch(r"track (\d+)", normalize(str(value("grant_track"))))
                if total is None or not selected or selected[1] not in tracks:
                    continue
                keys = {track: f"prior_track{track}_submissions" for track in tracks}
                counts = {track: number(value(field)) for track, field in keys.items()}
                if any(count is None for count in counts.values()):
                    continue
                proposed = counts[selected[1]] + 1
                combined = sum(counts.values()) + 1
                fits = proposed <= tracks[selected[1]] and combined <= total
                status = "cumple" if fits else "bloquea" if value("institutional_slot_fixed") is True else "pendiente"
                record(source, match[0], "applicant", ("grant_track", *keys.values()), status,
                       f"Con esta solicitud serían {proposed} presentaciones de la modalidad y {combined} entre ambas.",
                       optional=("institutional_slot_fixed",), limit=(total, *tracks.values()))
            for match in TRACK_PERIODS.finditer(text):
                months = number(value("project_months"))
                for length in ("short", "long"):
                    if months is None or not applies_to_term(value("grant_track"), match["name"], length):
                        continue
                    maximum = int(match[length])
                    status = "cumple" if months <= maximum else "bloquea" if value("project_design_fixed") is True else "pendiente"
                    record(source, match[0], "scope", ("grant_track", "project_months"), status,
                           f"La vigencia registrada es de {months} meses. La modalidad permite hasta {maximum}.",
                           optional=("project_design_fixed",), limit=maximum)
            for match in PROJECT_PERIOD.finditer(text) if source.split(":p")[0] not in precise_period else ():
                months, maximum = number(value("project_months")), int(match[1])
                if months is not None:
                    status = "cumple" if months <= maximum else "bloquea" if value("project_design_fixed") is True else "pendiente"
                    record(source, match[0], "scope", ("project_months",), status,
                           f"La vigencia registrada es de {months} meses. El aviso permite hasta {maximum}.",
                           optional=("project_design_fixed",), limit=maximum)
            for match in EXACT_PERIOD.finditer(text):
                expected = number(match["months"])
                if match["years"]:
                    years = number(match["years"]) or YEARS.get(match["years"].lower())
                    expected = years * 12 if years is not None else None
                months = number(value("project_months"))
                if expected is None or months is None:
                    continue
                status = "cumple" if months == expected else (
                    "bloquea" if value("project_design_fixed") is True else "pendiente"
                )
                record(source, match[0], "scope", ("project_months",), status,
                       f"El expediente prevé {months} meses. La convocatoria exige {expected}.",
                       optional=("project_design_fixed",), limit=expected)
            for match in PERIOD_CHOICES.finditer(text):
                months = number(value("project_months"))
                if months is None:
                    continue
                options = (int(match[1]), int(match[2]))
                status = "cumple" if months in options else "bloquea" if value("project_design_fixed") is True else "pendiente"
                record(source, match[0], "scope", ("project_months",), status,
                       f"El aviso permite {options[0]} o {options[1]} meses. El expediente registra {months}.",
                       optional=("project_design_fixed",), limit=options)
            if window and isinstance(proposed := value("project_start_date"), str):
                for pattern in (FIXED_START, AWARD_YEAR_START):
                    for match in pattern.finditer(text):
                        keys = ("project_start_date",)
                        try:
                            if pattern is FIXED_START:
                                lower = upper = date(int(match[3]), MONTHS[match[1]], int(match[2]))
                            else:
                                year = value("award_year")
                                if type(year) is not int:
                                    continue
                                lower = date(year, MONTHS[match[1]], int(match[2]))
                                upper = date(year, MONTHS[match[3]], int(match[4]))
                                keys = (*keys, "award_year")
                            start = date.fromisoformat(proposed)
                        except (ValueError, KeyError):
                            continue
                        status = "cumple" if lower <= start <= upper else (
                            "bloquea" if value("project_design_fixed") is True else "pendiente"
                        )
                        record(source, match[0], "scope", keys, status,
                               f"El inicio registrado es {start}. La ventana del aviso va de {lower} a {upper}.",
                               optional=("project_design_fixed",), limit=(lower, upper))
                for match in START_DATES.finditer(text):
                    if MONTHS.get(match["round"] or match["short_round"]) != window.closes_on.month:
                        continue
                    if match["year"] and int(match["year"]) != window.closes_on.year:
                        continue
                    try:
                        last = date(int(match["last_year"]), MONTHS[match["last_month"]], int(match["last_day"]))
                        first_year = int(match["first_year"] or match["last_year"])
                        first = date(first_year, MONTHS[match["first_month"]], int(match["first_day"]))
                        if not match["first_year"] and first > last:
                            first = first.replace(year=first.year - 1)
                        actual = date.fromisoformat(proposed)
                    except (KeyError, ValueError):
                        continue
                    status = "cumple" if first <= actual <= last else (
                        "bloquea" if value("project_design_fixed") is True else "pendiente"
                    )
                    record(source, match[0], "scope", ("project_start_date",), status,
                           f"La fecha prevista es {actual}, con una ventana del {first} al {last}.",
                           optional=("project_design_fixed",), limit=(first, last))
            if value("applicant_type") in {"accredited_us_public_university", "accredited_us_private_university"}:
                for match in ACCREDITED_IHE.finditer(text):
                    record(source, match[0], "applicant", ("applicant_type",), "cumple",
                           "El aviso admite universidades acreditadas con sede en Estados Unidos.")
            for match in (*NEW_AWARD_FORMULA.finditer(text), *FIRST_GRANT_ANNUAL_FORMULA.finditer(text)):
                incumbent = f"receives_current_{match['program'].lower().replace(' ', '_')}_grant"
                headcount = "annual_participants" if "participants annually" in match[0] else "planned_student_participants"
                amount = number(value("annual_request_usd"))
                participants = number(value(headcount))
                if value(incumbent) is not False or amount is None or participants is None:
                    continue
                ceiling = int(match["ceiling"].replace(",", ""))
                per_participant = int(match["rate"].replace(",", ""))
                minimum = int(match["participants"])
                maximum = min(ceiling, participants * per_participant)
                status = "cumple" if amount <= maximum else "bloquea" if value("budget_revisable") is False else "pendiente"
                keys = (incumbent, "annual_request_usd", headcount)
                record(source, match[0], "budget", keys, status,
                       f"La anualidad de USD {amount:,} tiene un máximo de USD {maximum:,} para {participants} participantes.",
                       optional=("budget_revisable",), limit=maximum)
                status = "cumple" if participants >= minimum else "bloquea" if value("participant_roster_fixed") is True else "pendiente"
                record(source, match[0], "scope", (incumbent, headcount), status,
                       f"El mínimo es {minimum} participantes. Constan {participants}.",
                       optional=("participant_roster_fixed",), limit=minimum)
            if normalize(str(value("application_stage"))) in {"full proposal", "phase ii"}:
                for match in INVITATION_ONLY.finditer(text):
                    key = ("phase_ii_invitation_received" if "phase_ii_invitation_received" in records
                           else "invited_to_submit_full_proposal")
                    invited = value(key)
                    fixed = value("fiscal_lead_fixed") is True and invited is False
                    status = "cumple" if invited is True else "bloquea" if fixed else "pendiente"
                    record(source, match[0], "applicant", ("application_stage", key), status,
                           "La etapa completa requiere una invitación vigente del financiador.",
                           optional=("fiscal_lead_fixed",))
            for match in CONTINUATION_INCREASE.finditer(text):
                for year in range(2, 8):
                    fields = (f"year{year - 1}_request_usd", f"year{year}_request_usd")
                    before, after = (number(value(field)) for field in fields)
                    if before is None or after is None:
                        continue
                    status = "cumple" if after <= before else "bloquea" if value("budget_revisable") is False else "pendiente"
                    record(source, match[0], "budget", fields, status,
                           f"El año {year} solicita USD {after:,} frente a USD {before:,} el año anterior. No se financian aumentos.",
                           optional=("budget_revisable",), limit=before)
            for match in TRACK_AWARD_CEILING.finditer(text):
                amount = number(value("request_usd"))
                if amount is None or not applies_to_term(value("grant_track"), match["name"].split()[0], match["length"].lower()):
                    continue
                maximum = int(match["dollars"].replace(",", ""))
                status = "cumple" if amount <= maximum else "bloquea" if value("budget_revisable") is False else "pendiente"
                record(source, match[0], "budget", ("grant_track", "request_usd"), status,
                       f"La solicitud de USD {amount:,} tiene un máximo de USD {maximum:,} para su modalidad.",
                       optional=("budget_revisable", "project_months"), limit=maximum)
            for match in RECIPIENT_CEILING.finditer(text):
                field = f"fy{match['year']}_{match['grant'].lower()}_recipient_count"
                count, amount = number(value(field)), number(value("annual_request_usd"))
                if count is None or amount is None:
                    continue
                base, rate = (int(match[key].replace(",", "")) for key in ("base", "rate"))
                maximum = max(base, rate * count)
                status = "cumple" if amount <= maximum else "bloquea" if value("budget_revisable") is False else "pendiente"
                record(source, match[0], "budget", ("annual_request_usd", field), status,
                       f"El máximo anual es USD {maximum:,} con {count:,} beneficiarios. Se solicitan USD {amount:,}.",
                       optional=("budget_revisable",), limit=maximum)
            aid, cash, exempt = (value(key) for key in ("annual_grant_aid_usd", "annual_nonfederal_cash_for_grant_aid_usd",
                                                       "title_iii_or_v_eligible"))
            if type(aid) is int and type(cash) is int and type(exempt) is bool:
                keys = ("annual_grant_aid_usd", "annual_nonfederal_cash_for_grant_aid_usd", "title_iii_or_v_eligible")
                if exempt and (match := CASH_AID_EXEMPTION.search(text)):
                    record(source, match[0], "budget", keys, "cumple",
                           "La constancia de elegibilidad acredita la exención de la contrapartida sobre la ayuda.",
                           optional=("ss_uses_grant_aid", "match_usd"))
                if not exempt and (match := CASH_AID_MATCH.search(text)):
                    required = (aid * int(match[1]) + 99) // 100
                    status = "cumple" if cash >= required else "bloquea" if value("budget_revisable") is False else "pendiente"
                    record(source, match[0], "budget", keys, status,
                           f"El aporte en efectivo es USD {cash:,} y la ayuda exige USD {required:,}.",
                           optional=("ss_uses_grant_aid", "match_usd", "budget_revisable"), limit=required)
            for match in TYPE_RANGE.finditer(text):
                years = number(value("project_years"))
                if match[1] == track_number:
                    low, high = Decimal(match[2]), Decimal(match[3])
                    status = "pendiente"
                    if years is not None:
                        status = "cumple" if low <= years <= high else "bloquea" if value("project_design_fixed") is True else "pendiente"
                    record(source, match[0], "scope", ("grant_track", "project_years"),
                           status, f"La modalidad Type {track_number} admite de {low} a {high} años."
                           + (f" El expediente registra {years}." if years is not None else " Confirmar la duración."),
                           optional=("project_design_fixed",), limit=(low, high))
            for match in PAGE_LIMIT.finditer(text):
                key = "description_pages" if normalize(match[1]) == "project description" else "department_letter_pages"
                pages = number(value(key))
                if not branch(text, match.start()):
                    continue
                limit = int(match[2])
                record(source, match[0], "documents", (key,), "cumple" if pages is not None and pages <= limit else "pendiente",
                       (f"El expediente registra {pages} páginas. " if pages is not None else "Confirmar la extensión. ")
                       + f"La cláusula fija un máximo de {limit}.",
                       optional=("grant_track", "description_revisable") if key == "description_pages" else
                       ("department_letter_revisable", "department_letter_signed"), limit=limit)
            for match in RANK_EXCLUSION.finditer(text):
                if normalize(str(value("grant_track"))) == normalize(match[1]) and isinstance(value("pi_rank"), str):
                    rank = value("pi_rank")
                    if rank not in {"assistant_professor", "associate_professor", "full_professor"}:
                        continue
                    allowed = rank == "assistant_professor"
                    record(source, match[0], "applicant", ("pi_rank",),
                           "cumple" if allowed else "bloquea" if value("pi_assignment_fixed") is True else "pendiente",
                           f"El registro del cargo {'satisface' if allowed else 'incumple'} el requisito de rango.",
                           optional=("pi_assignment_fixed", "grant_track"))
            for match in JOINT_SIGNATURES.finditer(text):
                if value("joint_appointment") is True:
                    signed = value("signed_department_heads")
                    ready = type(signed) is int and signed >= 2 and value("dpsi_pi_signed") is True
                    record(source, match[0], "documents", ("joint_appointment", "signed_department_heads", "dpsi_pi_signed"),
                           "cumple" if ready else "pendiente",
                           "Las dos jefaturas y el PI institucional firmaron." if ready else
                           "Confirmar las dos firmas departamentales y la firma del PI institucional.")
            for match in SUMMARY_LIMIT.finditer(text):
                pages, sections = value("project_summary_pages"), value("summary_sections")
                ready = type(pages) is int and pages == 1 and type(sections) is int and sections == 3
                record(source, match[0], "documents", ("project_summary_pages", "summary_sections"),
                       "cumple" if ready else "pendiente",
                       "El resumen debe reunir tres secciones en una página.", optional=("summary_revisable",))
            for match in EXTRA_PAGES.finditer(text):
                narrative = number(value("description_pages"))
                maximum = int(match[1])
                if narrative is not None:
                    record(source, match[0], "documents", ("description_pages",),
                           "cumple" if narrative <= maximum else "pendiente",
                           f"La narrativa registra {narrative} páginas de un máximo de {maximum}, aparte de las referencias.",
                           optional=("description_revisable", "references_pages"), limit=maximum)
            for pattern, field, allowed, lock, detail in JOINT_WORK:
                observed = value(field)
                if type(observed) is bool and (match := pattern.search(text)):
                    status = "cumple" if observed == allowed else "bloquea" if value(lock) is True else "pendiente"
                    record(source, match[0], "scope", (field,), status, detail, optional=(lock,))
            for match in REQUIRED_TRAINING.finditer(text):
                key = "workforce_training_plan_uploaded"
                record(source, match[0], "documents", (key,), "cumple" if value(key) is True else "pendiente",
                       "Verificar la inclusión del plan de formación de estudiantes y trabajadores.")
            for match in OPERATING_COST.finditer(text):
                key = "annual_operating_cost_usd"
                amount = number(value(key))
                record(source, match[0], "documents", (key,), "cumple" if amount is not None else "pendiente",
                       f"Consta el costo operativo anual estimado en USD {amount:,}." if amount is not None
                       else "Falta la estimación anual de operación.")
            for match in SUPPLEMENTARY_PAIR.finditer(text):
                keys = ("grant_track", "technical_plan_uploaded", "sustainability_plan_uploaded")
                # The appendix must identify which two plans the clause refers to.
                appendix = text[match.end():match.end() + 2100].casefold()
                if (normalize(str(value(keys[0]))) == normalize(match[1])
                        and "technical plan" in appendix and "sustainability plan" in appendix):
                    ready = all(value(key) is True for key in keys[1:])
                    record(source, match[0], "documents", keys, "cumple" if ready else "pendiente",
                           "La modalidad requiere adjuntar tanto el plan técnico como el de sostenibilidad.")
            for match in PARTNERSHIP_DURATION.finditer(text):
                years = number(value("project_years"))
                maximum = number(match[2]) or YEARS.get(match[2].lower())
                if normalize(str(value("grant_track"))) == normalize(match[1]) and years is not None and maximum is not None:
                    status = "cumple" if years <= maximum else "bloquea" if value("project_design_fixed") is True else "pendiente"
                    record(source, match[0], "scope", ("grant_track", "project_years"), status,
                           f"La modalidad permite hasta {maximum} años y el expediente registra {years}.",
                           optional=("project_design_fixed",), limit=maximum)
            for pattern, prefix in ((NUMBERED_DESCRIPTION, "description"), (MENTORING_LIMIT, "mentoring_plan"),
                                    (COORDINATION_LIMIT, "management_plan")):
                key = f"{prefix}_pages"
                pages = number(value(key))
                if pages is None:
                    continue
                for match in pattern.finditer(text):
                    maximum = number(match[1]) or YEARS.get(match[1].lower())
                    if maximum is not None and branch(text, match.start()):
                        record(source, match[0], "documents", (key,), "cumple" if pages <= maximum else "pendiente",
                               f"El documento registra {pages} páginas. La cláusula permite hasta {maximum}.",
                               optional=(f"{prefix}_revisable",), limit=maximum)
            for pattern, key, wording in (
                (DEPARTMENT_VERIFICATION, "department_letter_verified", "la certificación completa de la jefatura"),
                (INDEPENDENT_EVALUATION, "external_evaluator_independent", "la evaluación independiente"),
            ):
                if type(confirmed := value(key)) is not bool:
                    continue
                for match in pattern.finditer(text):
                    record(source, match[0], "documents", (key,), "cumple" if confirmed else "pendiente",
                           f"El expediente {'acredita' if confirmed else 'debe acreditar'} {wording}.",
                           optional=("evaluation_plan_revisable", "grant_track") if pattern is INDEPENDENT_EVALUATION else ())
            for match in PARTICIPANT_FEE.finditer(text):
                fee = number(value("application_fee_usd"))
                if fee is not None:
                    fixed = value("participant_fee_fixed") is True
                    record(source, match[0], "scope", ("application_fee_usd",),
                           "cumple" if not fee else "bloquea" if fixed else "pendiente",
                           f"El expediente registra un cobro de USD {fee:,}. El aviso exige participación sin cuota.",
                           optional=("participant_fee_fixed",))
            for match in PERSON_LIMIT.finditer(text):
                fields = ("prior_proposals_as_pi", "prior_proposals_as_senior_personnel")
                if "prior_proposals_as_copi" in records:
                    fields = (*fields, "prior_proposals_as_copi")
                amounts = [value(key) for key in fields]
                maximum = number(match[1]) or YEARS.get(match[1].lower())
                if maximum is not None and all(type(count) is int and count >= 0 for count in amounts):
                    total = sum(amounts) + 1
                    fixed = value("pi_assignment_fixed") is True
                    record(source, match[0], "applicant", fields,
                           "cumple" if total <= maximum else "bloquea" if fixed else "pendiente",
                           f"La persona figura en {total} propuestas al incluir este envío. La cláusula permite {maximum}.",
                           optional=("pi_assignment_fixed",), limit=maximum)
            for match in FUNDER_LETTER.finditer(text):
                if type(uploaded := value("industry_funder_letter_uploaded")) is bool:
                    record(source, match[0], "documents", ("industry_funder_letter_uploaded",),
                           "pendiente" if uploaded else "cumple",
                           "Retirar la carta del financiador antes de enviar." if uploaded else "El expediente cumple la prohibición de adjuntar cartas del financiador.",
                           optional=("attachments_revisable", "uses_industry_funder_product"))
            for match in FUNDER_PARTICIPATION.finditer(text):
                if type(participates := value("industry_funder_collaboration")) is bool:
                    fixed = value("collaboration_fixed") is True
                    record(source, match[0], "scope", ("industry_funder_collaboration",),
                           "cumple" if not participates else "bloquea" if fixed else "pendiente",
                           "El convenio incluye al financiador." if participates else "El financiador queda fuera del equipo proponente.",
                           optional=("collaboration_fixed",))
            for match in PUBLIC_PRODUCT.finditer(text):
                if (value("uses_industry_funder_product") is True and value("publicly_available_product_only") is True
                        and value("industry_funder_collaboration") is False):
                    record(source, match[0], "scope", ("uses_industry_funder_product", "publicly_available_product_only",
                                                      "industry_funder_collaboration"),
                           "cumple", "La compra está disponible al público y el proveedor no participa en la propuesta.",
                           optional=("industry_funder_letter_uploaded",))
            for match in AFFILIATION_EXCEPTION.finditer(text):
                if (value("affiliated_with_industry_funder") is True and value("participates_in_company_capacity") is False
                        and value("pi_primary_appointment") == "us_academic_tenure_track"):
                    record(source, match[0], "applicant", ("affiliated_with_industry_funder", "pi_primary_appointment",
                                                         "participates_in_company_capacity"),
                           "cumple", "El nombramiento principal es universitario y la persona participa por esa institución.")
            for match in HOME_AND_HOST_LETTERS.finditer(text):
                fields = ("home_supervisor_letter_signed", "host_collaborator_letter_signed", "host_admin_letter_signed")
                if re.search(r"\bfor RII Track-4:NSF\b", text[max(0, match.start() - 50):match.start()], re.I):
                    ready = all(value(key) is True for key in fields)
                    if normalize(str(value("grant_track"))) == "rii track-4:nsf":
                        record(source, match[0], "documents", ("grant_track", *fields),
                               "cumple" if ready else "pendiente",
                               "El expediente registra las tres cartas." if ready else "Confirmar las tres cartas de la modalidad.")
            for field, quote, ceiling, months_max, period_field, supplement in branch_limits(text, value):
                amount = number(value("request_usd"))
                extra = number(value(supplement)) if supplement else Decimal(0)
                if amount is not None and extra is not None and extra <= amount:
                    applies = amount - extra
                    ready = applies <= ceiling
                    fixed = value("budget_revisable") is False
                    keys = (field, "request_usd", supplement) if supplement else (field, "request_usd")
                    record(source, quote, "budget", keys, "cumple" if ready else "bloquea" if fixed else "pendiente",
                           f"La modalidad {value(field)} admite USD {ceiling:,}. El monto sin suplementos es USD {applies:,}.",
                           optional=("budget_revisable", period_field), limit=ceiling)
                alternate = "project_months" if period_field == "project_years" else "project_years"
                if value(period_field) is None and value(alternate) is not None:
                    period_field, alternate = alternate, period_field
                duration = number(value(period_field))
                if duration is not None:
                    months = duration * (12 if period_field == "project_years" else 1)
                    secondary = number(value(alternate))
                    consistent = secondary is None or secondary * (12 if alternate == "project_years" else 1) == months
                    fixed = value("project_design_fixed") is True
                    status = "pendiente" if not consistent else (
                        "cumple" if months <= months_max else "bloquea" if fixed else "pendiente"
                    )
                    detail = (f"La modalidad {value(field)} admite {months_max} meses. El cronograma registra {months} meses."
                              if consistent else "Las duraciones en años y meses discrepan.")
                    optional = ("project_design_fixed", alternate) if secondary is not None else ("project_design_fixed",)
                    record(source, quote, "scope", (field, period_field), status, detail, optional=optional, limit=months_max)
            for match in TENURE.finditer(text):
                if type(tenured := value("pi_tenured")) is bool:
                    fixed = value("pi_assignment_fixed") is True
                    record(source, match[0], "applicant", ("pi_tenured",),
                           "cumple" if not tenured else "bloquea" if fixed else "pendiente",
                           "La persona designada tiene definitividad." if tenured else "La persona designada sigue sin definitividad.",
                           optional=("pi_assignment_fixed",))
            for match in PRIOR_AWARD.finditer(text):
                field = "previous_" + normalize(match[1]).replace(" ", "_").replace("-", "_") + "_award"
                if type(previous := value(field)) is bool:
                    fixed = value("pi_assignment_fixed") is True
                    record(source, match[0], "applicant", (field,),
                           "cumple" if not previous else "bloquea" if fixed else "pendiente",
                           f"La constancia {'registra' if previous else 'descarta'} una adjudicación {match[1]} previa.",
                           optional=("pi_assignment_fixed",))
            for match in UNAFFILIATED.finditer(text):
                if value("applicant_type") == "unaffiliated_individual":
                    record(source, match[0], "applicant", ("applicant_type",),
                           "bloquea" if value("fiscal_lead_fixed") is True else "pendiente",
                           "La convocatoria excluye a la persona solicitante sin afiliación.",
                           optional=("fiscal_lead_fixed",))
            for match in SUBMISSION.finditer(text):
                subawards = value("collaboration_as_subawards")
                key = "separately_submitted_partner_proposals"
                if key not in records and (subawards is not None or value("collaborative_proposal") is True):
                    key = "separate_awards"
                separate = value(key)
                if not branch(text, match.start()):
                    continue
                locked = separate is True and value("collaboration_fixed") is True
                requires_subawards = normalize(match[0]).startswith(("funding of partnering", "a single organization"))
                fit = separate is False and (subawards is True or not requires_subawards)
                detail = ("Las constancias fijan dos envíos separados y el aviso exige subadjudicaciones." if locked else
                          "Las constancias acreditan una propuesta con subadjudicaciones." if fit else
                          "Acreditar un envío conjunto con subadjudicaciones para los participantes.")
                record(source, match[0], "scope" if locked or key == "separate_awards" else "documents",
                       (key,),
                       "bloquea" if locked else "cumple" if fit else "pendiente", detail,
                       optional=("collaboration_as_subawards", "collaboration_fixed", "grant_track"))
            if value("separately_submitted_partner_proposals") is True and records.get("submission_channel", {}).get("observations"):
                for match in SUBMISSION_PORTAL.finditer(text):
                    portal = value("submission_channel")
                    if not branch(text, match.start()):
                        continue
                    required = match[1]
                    fits = isinstance(portal, str) and normalize(portal) == normalize(required)
                    fixed = isinstance(portal, str) and not fits and value("submission_channel_revisable") is False
                    record(source, match[0], "scope" if fixed else "documents",
                           ("separately_submitted_partner_proposals", "submission_channel"),
                           "cumple" if fits else "bloquea" if fixed else "pendiente",
                           f"Para envíos colaborativos separados el aviso exige {required}. "
                           + (f"El expediente registra {portal}." if isinstance(portal, str) else "Confirmar la plataforma elegida."),
                           optional=("submission_channel_revisable",), limit=normalize(required))
            for match in SUBMISSION_ROLE.finditer(text):
                record(source, match[0], "documents", ("partner_is_copi",),
                       "cumple" if value("partner_is_copi") is False else "pendiente",
                       "La portada debe registrar a la persona colaboradora bajo otra función." if value("partner_is_copi") else
                       "La portada acredita a la persona colaboradora con una función distinta de co-PI.",
                       optional=("cover_page_revisable",))
            for match in LETTER_PAIR.finditer(text):
                fit = value("partner_letter_signed") is True and value("department_letter_signed") is True
                record(source, match[0], "documents", ("partner_letter_signed", "department_letter_signed"),
                       "cumple" if fit else "pendiente",
                       "Las dos cartas constan firmadas en el expediente." if fit else "Acreditar las dos cartas firmadas.")
            for match in FORMAL_SCOPE.finditer(text):
                formal = value("formal_instruction_only")
                if type(formal) is not bool:
                    continue
                record(source, match[0], "scope", ("formal_instruction_only",),
                       "cumple" if not formal else "bloquea" if value("project_design_fixed") is True else "pendiente",
                       "El alcance documentado es de enseñanza formal." if formal else "El alcance registrado es de aprendizaje informal.",
                       optional=("project_design_fixed",))
            for match in MUSEUM.finditer(text):
                if value("applicant_type") == "us_nonprofit_museum":
                    record(source, match[1], "applicant", ("applicant_type",), "cumple",
                           "La lista de solicitantes incluye al museo sin fines de lucro de EE. UU.",
                           optional=("grant_track",))
            for match in RANK_AGE.finditer(text):
                if not window or value("pi_rank") != "associate_professor" or not ASSOCIATE.search(text[:match.start()]):
                    continue
                since, planned = value("pi_rank_since"), value("planned_submission_date")
                if not isinstance(since, str) or not isinstance(planned, str):
                    continue
                try:
                    earliest = anniversary(date.fromisoformat(since), int(match[1]))
                    submit = date.fromisoformat(planned)
                except (ValueError, OverflowError):
                    continue
                fit = max(window.opens_on or date.min, earliest) <= submit <= window.closes_on
                failed = earliest > window.closes_on and value("pi_assignment_fixed") is True
                record(source, match[0], "applicant", ("pi_rank", "pi_rank_since", "planned_submission_date"),
                       "cumple" if fit else "bloquea" if failed else "pendiente",
                       f"El aniversario exigido es {earliest}. El envío está previsto para {submit} y el plazo cierra el {window.closes_on}.",
                       optional=("pi_assignment_fixed",), limit=int(match[1]))
            if research.opportunity.agency == "NSF":
                for match in NSF_COST_SHARE.finditer(text):
                    amount = number(value("match_usd"))
                    voluntary = value("voluntary_committed_cost_sharing")
                    fits = amount == 0 and voluntary is not True
                    status = "cumple" if fits else (
                        "bloquea" if amount is not None and value("budget_revisable") is False else "pendiente"
                    )
                    record(source, match[0], "budget", ("request_usd", "match_usd"),
                           status,
                           "La sección de contrapartida prohíbe el compromiso voluntario.",
                           optional=("budget_revisable", "voluntary_committed_cost_sharing"),
                           terms=BudgetTerms(match_basis_points=0, match_basis="federal"))
            for match in NO_COST_SHARE.finditer(text):
                amount = number(value("match_usd"))
                record(source, match[0], "budget", ("match_usd",), "cumple" if amount is not None else "pendiente",
                       "El aviso fija en cero la contrapartida obligatoria.",
                       optional=("request_usd",), terms=BudgetTerms(match_basis_points=0, match_basis="federal"))
            for field, pattern, units in (
                ("other_direct_costs_usd", DIRECT_COST, "USD de otros costos directos"),
                ("pi_salary_months", SALARY, "meses de salario de la persona investigadora"),
            ):
                amount = number(value(field))
                if field not in records:
                    continue
                for match in pattern.finditer(text):
                    maximum = Decimal(match[1].replace(",", ""))
                    status = "pendiente"
                    if amount is not None:
                        status = "cumple" if amount <= maximum else "bloquea" if value("budget_revisable") is False else "pendiente"
                    record(source, match[0], "budget", (field,), status,
                           (f"El expediente registra {amount:,.2f} {units}. " if amount is not None else "Confirmar la partida. ")
                           + f"El máximo de esa partida es {maximum:,.2f}.",
                           optional=("budget_revisable",), limit=maximum)
    return [items[0][1] for items in findings.values()
            if len({(limit, item.status) for limit, item in items}) == 1]
