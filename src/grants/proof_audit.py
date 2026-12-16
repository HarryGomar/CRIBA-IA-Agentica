"""Review source clauses and dated records independently of the draft."""
# ##############################################################################
# ##### VERIFICADOR (Python, sin IA) · pruebas de LUIS y SOLER             #####
# ##############################################################################
# Qué hace: elige las páginas de cada especialista, convierte sus códigos P/D en
# cita literal + constancias fechadas, rehace cuentas y arma el dictamen final.
# Lo usa: compact_agents.research_compact (modo proof_audit, el de la demo).
# Funciones clave:
#   specialist_pages / specialist_passages → páginas y pasajes P de LUIS y SOLER
#   resolve_requirement → valida una prueba (pasaje real + campos D) o la rechaza
#   corroborate_budget  → recalcula topes y contrapartida que citó SOLER
#   reviewed_correction → SOLER solo revierte a LUIS con la misma regla y constancias
#   reconcile           → dictamen final por dueño de tema (OWNERS)

from collections import Counter
from dataclasses import dataclass, replace
import re

from .dossier import fact
from .finance_audit import award_applicability, award_limits, equivalent_match, locked_award_violation, match_requirement
from .models import MAX_AUDIT_FINDINGS, AgentFinding, AgentReview, BudgetTerms, QuotedEvidence
from .policy_rules import read_policy_rule
from .requirement_dimensions import applies_to_priority, uses_identifier_as_count
from .research import PROJECT_DOCUMENTS, PROJECT_EVIDENCE, Research, excerpts, normalize
from .review import REVIEW_TOPICS, assess_findings, consolidate


# Dueño de cada tema: LUIS (oportunidades) → applicant y documents; SOLER (revisor) → scope y budget.
OWNERS = {"applicant": "oportunidades", "documents": "oportunidades", "scope": "revisor", "budget": "revisor"}
# Palabras que eligen las páginas del aviso que lee cada especialista.
ROLE_TERMS = {
    "oportunidades": re.compile(r"eligib|applicant|principal investigator|previous award|prior award|except|"
                               r"amendment|deadline|submission|application|partner|signed|attach|required document"),
    "revisor": re.compile(r"budget|match(?:ing)?|federal share|award amount|maximum award|grant funds|"
                         r"participants|target population|allowable|funding formula|cap|track|years old|weeks"),
}
MANDATORY = re.compile(r"\b(?:must|shall|maximum|minimum|required|not eligible|not required|no more than|"
                       r"require[sd]?|at least|up to|only|provided that|will not|may not|not allowed|not permitted|"
                       r"ineligible|waived|exempt|cannot)\b")
FACT_ALIASES = {"wdb": "workforce development board", "pi": "principal investigator", "mou": "memorandum",
                "saa": "state apprenticeship agency", "rap": "registered apprenticeship program",
                "csp": "comprehensive services", "fte": "full time equivalent", "staffing": "professional staff",
                "revisable": "", "fixed": ""}
GENERIC_WORDS = frozenset("active application applicant assignment awards confirmed fixed funds match project request signed total type usd".split())
TRACK_FIELDS = ("grant_type", "grant_track", "grant_phase", "track", "stage", "absolute_priority", "size_class")
CONTEXTUAL_WORDS = {"required", "received", "confirmed", "selected", "applied", "eligible", "published"}
QUALIFIER_WORDING = re.compile(r"\b(?:if|when|unless|except|other than|during|only|does not include|under this)\b")
ATTACHMENT_NAME = re.compile(r"\b[\w-]{4,}\.pdf\b")
# «Candados»: constancias que dicen si un dato ya no se puede corregir. Con candado,
# un incumplimiento es «bloquea» (descartar); sin él, es «pendiente» (aclarar).
TOPIC_LOCKS = {
    "applicant": ("pi_assignment_fixed", "fiscal_lead_fixed", "partnership_fixed", "institutional_slot_fixed"),
    "scope": ("project_design_fixed", "participant_roster_fixed", "collaboration_fixed"),
    "budget": ("budget_revisable",),
    "documents": ("application_evidence_fixed",),
}
MONEY_FIELDS = {
    "request_usd", "match_usd", "annual_request_usd", "annual_match_usd", "match_waiver",
    "budget_revisable", "project_years", "grants_years", "project_months", "project_period_months", *TRACK_FIELDS,
}
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")


# ----- Páginas por especialista (LUIS / SOLER): hasta ~78k caracteres de páginas completas -----
def specialist_pages(raw: list[dict], research: Research, role: str, *, characters: int = 78_000) -> dict[str, str]:
    """Rank whole operative pages by role and concrete dossier vocabulary."""
    terms = set()
    for key in research.case.facts:
        for word in key.split("_"):
            terms.update(FACT_ALIASES.get(word, word).split())
        value = fact(research.case, key)["value"]
        if isinstance(value, str) and "_" in value:
            terms.update(value.casefold().split("_"))
    terms = {word.rstrip("s") for word in terms if len(word) >= 3 and word not in GENERIC_WORDS}
    vocabulary = {}
    frequency = Counter()
    policy = ROLE_TERMS[role]
    for row in raw:
        text = normalize(row["text"])
        words = {word.rstrip("s") for word in re.findall(r"\b[a-z]+\b", text)} & terms
        frequency.update(words)
        vocabulary[row["id"]] = words, text

    def rank(row):
        words, text = vocabulary[row["id"]]
        context = sum(3 / frequency[word] ** 0.45 for word in words)
        return (40 * (row["kind"] == "amendment") + 8 * (row["page"] <= 5) + context
                + 0.75 * min(12, len(policy.findall(text))) + 0.35 * min(12, len(MANDATORY.findall(text)))
                - 7 * bool(re.search(r"\.{5,}|table of contents.{0,120}award information", text)))

    selected = {}
    remaining = characters
    for row in sorted(raw, key=rank, reverse=True):
        size = len(row["text"]) + len(row["id"]) + 8
        if size <= remaining:
            selected[row["id"]] = row["text"]
            remaining -= size
        if remaining < 1000:
            break
    return selected


def policy_terms(text: str) -> set[str]:
    return {re.sub(r"(?:ations?|at(?:ing|ed|ional)|ments?|ings?|s)$", "", token)
            for token in re.findall(r"[a-z]{4,}|\d+", text.casefold()) if token not in GENERIC_WORDS}


def field_passages(passages: dict[str, tuple[str, str]], fields: list[str]) -> dict[str, list[str]]:
    """Point each dossier field to its closest clauses, for the specialist to confirm."""
    terms = {handle: policy_terms(text) for handle, (_, text) in passages.items()}
    frequency = Counter(word for vocabulary in terms.values() for word in vocabulary)
    operative = {handle for handle, (_, text) in passages.items() if MANDATORY.search(normalize(text))}
    hints = {}
    for key in fields:
        query = policy_terms(" ".join(FACT_ALIASES.get(word, word) for word in key.split("_")))
        ranked = sorted(terms, key=lambda handle: sum(1 / frequency[word] ** 0.5 for word in terms[handle] & query)
                        * (1.5 if handle in operative else 1),
                        reverse=True)
        relevant = [handle for handle in ranked if terms[handle] & query]
        if relevant:
            hints[key] = relevant[:3]
    return hints


# ----- Pasajes numerados P1, P2… que el especialista cita en «clause» -----
def specialist_passages(pages: dict[str, str], research: Research, role: str) -> dict[str, tuple[str, str]]:
    """Index exact, addressable excerpts from the independently retrieved operative pages."""
    words = {word.rstrip("s") for key in research.case.facts for word in key.split("_")
             if len(word) > 2 and word not in GENERIC_WORDS}
    for key in TRACK_FIELDS:
        value = fact(research.case, key)["value"]
        if isinstance(value, str):
            words.update(token.rstrip("s") for token in re.findall(r"[a-z]{3,}", value.lower()))

    def priority(passage: str) -> float:
        text = normalize(passage)
        common = {token.rstrip("s") for token in re.findall(r"[a-z]{3,}", text)} & words
        return (3 * len(common) + 1.3 * min(4, len(MANDATORY.findall(text)))
                + min(4, len(ROLE_TERMS[role].findall(text))) + 2 * bool(award_limits(passage) or match_requirement(passage)))

    entries = {}
    required = []
    for page, content in pages.items():
        text = " ".join(content.split())
        tokens = list(re.finditer(r"\S+", text))
        fragments = excerpts(text)
        fragments.extend(sentence for sentence in SENTENCE_END.split(text)
                         if 24 <= len(sentence) <= 450 and MANDATORY.search(normalize(sentence)))
        for offset in range(0, len(tokens), 31):
            left = tokens[offset].start()
            right = text.rfind(" ", left, left + 430) if left + 430 < len(text) else len(text)
            if right > left + 45:
                fragments.append(text[left:right])
        ranked = sorted(dict.fromkeys(fragments), key=priority, reverse=True)
        required.extend((page, fragment) for fragment in ranked[:1])
        entries.update({(page, fragment): priority(fragment) for fragment in ranked})
    ranked = {f"P{number}": item for number, item in enumerate(sorted(entries, key=entries.__getitem__, reverse=True))}
    field_index = field_passages(ranked, list(research.case.facts))
    matched_fields = [ranked[handle] for rank in range(2) for matches in field_index.values() for handle in matches[rank:rank + 1]]
    chosen = list(dict.fromkeys([*required, *matched_fields, *ranked.values()]))[:148]
    return {f"P{index}": item for index, item in enumerate(chosen, start=1)}


def full_clause(page: str, phrase: str) -> str:
    """Retain a single governing sentence around the exact quoted phrase when it fits."""
    text, needle = " ".join(page.split()), " ".join(phrase.split())
    if not 16 <= len(needle) <= 450 or normalize(needle) not in normalize(text):
        return ""
    start = text.casefold().find(needle.casefold())
    if start < 0:
        return needle
    boundaries = [0, *(match.end() for match in SENTENCE_END.finditer(text)), len(text)]
    left = max(index for index in boundaries if index <= start)
    right = min(index for index in boundaries if index >= start + len(needle))
    if right - left > 450:
        begin = max(left, start - (450 - len(needle)) // 3)
        if begin > left:
            begin = text.find(" ", begin, start + 1) + 1 or start
        end = min(right, begin + 450)
        if end < right:
            end = max(start + len(needle), text.rfind(" ", start + len(needle), end))
        return text[begin:end].strip()
    return text[left:right].strip()


@dataclass(frozen=True)
class Proof:
    finding: AgentFinding
    replaces: tuple[int, ...]
    number: int = 0
    revises: tuple[int, ...] = ()


def resolve_proof(value: dict, pages: dict[str, str], facts: dict[str, str]) -> Proof | None:
    if not isinstance(value, dict) or value.get("topic") not in OWNERS:
        return None
    page, quote = value.get("page"), value.get("quote")
    if not isinstance(page, str) or page not in pages or not isinstance(quote, str):
        return None
    literal = full_clause(pages[page], quote)
    links = value.get("citations")
    if not literal or not isinstance(links, list) or any(not isinstance(link, str) or link not in facts for link in links):
        return None
    citations = list(dict.fromkeys([page, *(facts[link] for link in links)]))
    if len(citations) > 8:
        return None
    finding = AgentFinding(topic=value["topic"], status=value["status"], detail=value["detail"], citations=citations,
                           quote=QuotedEvidence(citation=page, text=literal), budget=value.get("budget") if value["topic"] == "budget" else None)
    replaces = value.get("replaces") or []
    return Proof(finding, tuple(index for index in replaces if type(index) is int and index > 0))


def evidence_fields(facts: dict[str, str]) -> dict[str, list[str]]:
    fields = {}
    for ref in facts.values():
        _, key, number = ref.split(":")
        if number != "0" or ref == PROJECT_DOCUMENTS:
            fields.setdefault(key, []).append(ref)
    return fields


# ##############################################################################
# ##### resolve_requirement · la prueba de cada especialista               #####
# ##############################################################################
# Entra: una propuesta de LUIS o SOLER (clause P…, field D…, operation, threshold).
# Sale: Proof con la cita literal y las constancias fechadas, o None si el pasaje
# no existe, no contiene la regla o los campos no corresponden (= rechazada).
def resolve_requirement(value: dict, passages: dict[str, tuple[str, str]],
                        fields: dict[str, list[str]], research: Research,
                        aliases: dict[str, str] | None = None) -> Proof | None:
    """Resolve selected field names to their exact as-of observations and calculate supported terms."""
    if not isinstance(value, dict) or value.get("topic") not in OWNERS:
        return None
    keys = value.get("fields")
    handle = value.get("clause")
    if isinstance(handle, str):
        # Acepta «P9» y también «P9 | texto de la cláusula».
        key_match = re.match(r"\[?P0*([1-9][0-9]*)\]?(?=\s*(?:$|[|:\-–—]))", handle.strip(), re.IGNORECASE)
        if key_match:
            handle = "P" + key_match[1]
    if isinstance(keys, list) and aliases and all(isinstance(key, str) for key in keys):
        keys = [aliases.get(key.strip().upper(), key.strip()) for key in keys]
    if not isinstance(handle, str) or handle not in passages:
        return None
    page, clause = passages[handle]
    if not research.verified_quote(page, clause, governing=True):
        return None
    source, _, number = page.partition(":p")
    if published := research.page(source, int(number)):
        clause = full_clause(published["text"], clause) or clause
        literal = value.get("literal")
        if (isinstance(literal, str) and 16 <= len(literal) <= 450
                and normalize(literal) in normalize(clause)
                and research.verified_quote(page, literal, governing=True)):
            clause = " ".join(literal.split())
    if "operation" in value:
        value = read_policy_rule(value, clause, research, fields, aliases or {})
        if value is None:
            return None
        keys = value["fields"]
    if not isinstance(keys, list) or not keys or any(not isinstance(key, str) or key not in fields for key in keys):
        return None
    topic = value["topic"]
    status = value["status"]
    keys = list(dict.fromkeys(keys))
    if uses_identifier_as_count(clause, keys):
        return None
    refs = list(dict.fromkeys([page, *(ref for key in keys for ref in fields[key])]))
    if len(refs) > 8:
        return None

    def bind(key: str) -> None:
        new = [ref for ref in fields.get(key, []) if ref not in refs]
        if len(refs) + len(new) <= 8:
            refs.extend(new)
            if new:
                keys.append(key)

    if status in {"pendiente", "bloquea"}:
        if topic == "applicant":
            if "applicant_type" in keys or any("lead" in key for key in keys):
                bind("fiscal_lead_fixed")
            if (any(key.startswith("pi_") or "_pi_" in key or key.endswith("_pi") for key in keys)
                    or re.search(r"\b(?:PI|principal investigator)\b", clause)):
                bind("pi_assignment_fixed")
            if any("partner" in key or "lea" in key for key in keys):
                bind("partnership_fixed")
        if topic == "scope":
            bind("project_design_fixed")
            for key in fields:
                if key.endswith(("_population_fixed", "_roster_fixed", "_terms_fixed")) and any(
                    token in other for token in key.split("_")[:-1] for other in keys
                ):
                    bind(key)
        if topic == "budget":
            bind("budget_revisable")
        if topic == "documents":
            bind("application_evidence_fixed")
        lock_fields = [key for key in TOPIC_LOCKS[topic] if key in fields]
        if len(lock_fields) == 1:
            bind(lock_fields[0])
        for lock in fields:
            if (lock.endswith(("_fixed", "_revisable")) and lock not in keys
                    and policy_terms(lock) & set().union(*(policy_terms(key) for key in keys))):
                bind(lock)
    if topic == "applicant" and re.search(r"\b(?:eligible applicants|who may submit proposals)\b", clause, re.I):
        bind("applicant_type")
    for key in TRACK_FIELDS:
        if key in fields and fact(research.case, key)["status"] != "desconocido":
            bind(key)
    if QUALIFIER_WORDING.search(normalize(clause)):
        terms = policy_terms(clause)
        for key in fields:
            if key not in keys and key.startswith(("is_", "has_", "prior_", "previous_")):
                description = policy_terms(key.replace("_", " ")) - CONTEXTUAL_WORDS
                if description and description <= terms and fact(research.case, key)["status"] == "confirmado":
                    bind(key)
    if re.search(r"\b(?:in partnership with|work together on a project)\b", normalize(clause)):
        qualifiers = [key for key in fields if "_partners_with_" in key or key == "collaboration_has_multiple_institutions"]
        if len(qualifiers) == 1:
            bind(qualifiers[0])

    terms = None
    raw_terms = value.get("budget")
    if topic == "budget":
        cash_route = fact(research.case, "match_from_private_foundation_cash")["value"]
        formula = match_requirement(clause, foundation_cash=cash_route)
        if formula is not None and not applies_to_priority(research, clause)[0]:
            return None
        limits = award_limits(clause)
        if raw_terms is not None:
            try:
                terms = BudgetTerms.model_validate(raw_terms)
            except ValueError:
                terms = None
        if formula is not None:
            _, match_route = applies_to_priority(research, clause)
            if match_route:
                bind(match_route)
            for key in ("request_usd", "match_usd", "match_waiver"):
                bind(key)
            rate, basis = formula
            if fact(research.case, "match_waiver")["value"] is not True:
                terms = BudgetTerms(
                    minimum_usd=terms.minimum_usd if terms else None, ceiling_usd=terms.ceiling_usd if terms else None,
                    match_basis_points=rate, match_basis=basis,
                )
            if cash_route is not None and "cash contributions from private sector" in normalize(clause):
                bind("match_from_private_foundation_cash")
        if "federal matching funds" in normalize(clause):
            bind("federal_matching_funds_requested")
        applicable, qualifier = award_applicability(clause, research)
        if qualifier:
            bind(qualifier)
        for field, _, _ in limits if applicable else ():
            bind(field)
        if re.search(r"\b(?:project period|(?:\d+|one|two|three|four|five|six)[\s-]+(?:months?|years?))\b", normalize(clause)):
            for key in ("project_months", "project_years", "grants_years"):
                bind(key)
        if terms:
            bind("request_usd")
            bind("match_usd")
    contradictory = any(fact(research.case, key)["status"] == "contradictorio" for key in keys if key != "documents")
    locks = [key for key in keys if key in TOPIC_LOCKS[topic]]
    lock_values = [fact(research.case, key)["value"] for key in locks]
    editable = (fact(research.case, "budget_revisable")["value"] is True and "budget_revisable" in locks
                if topic == "budget" else False in lock_values and True not in lock_values)
    if (contradictory and status in {"cumple", "bloquea"}) or (status == "bloquea" and editable):
        status = "pendiente"
    finding = AgentFinding(topic=topic, status=status, detail=value["detail"], citations=refs,
                           quote=QuotedEvidence(citation=page, text=clause), budget=terms)
    if not contradictory and locked_award_violation(research, finding):
        finding = finding.model_copy(update={"status": "bloquea"})
    return Proof(
        finding,
        tuple(index for index in value.get("replaces") or [] if type(index) is int and index > 0),
        revises=tuple(index for index in value.get("revises") or [] if type(index) is int and index > 0),
    )


# ----- SOLER · presupuesto: el código rehace topes y contrapartida con los pasajes de SOLER -----
def corroborate_budget(research: Research, review: AgentReview, passages: dict[str, tuple[str, str]],
                      fields: dict[str, list[str]]) -> tuple[AgentReview, list[dict]]:
    """Check explicit rate and award-bound clauses retrieved by the review specialist."""
    options = {}
    applicability = fact(research.case, "absolute_priority")["value"]
    track = fact(research.case, "grant_track")["value"]
    track_code = re.fullmatch(r"([a-z]{2,8})-([a-z]{1,8})", normalize(track)) if isinstance(track, str) else None
    def record(key, amount, handle, text):
        candidates = options.setdefault(key, {})
        plain_end = not re.search(r"\b(?:and|of|in|the|for|to|under|on|since)\s*$", text)
        has_period = bool(re.search(r"\b(?:project period|budget period|per award|\d+ months|\d+ years)\b", text))
        quality = 8 * plain_end + 4 * has_period + int(text.endswith(".")) - len(text) / 500
        previous = candidates.get(amount)
        if previous is None or quality > previous[0]:
            candidates[amount] = (quality, handle)

    for handle, (_, clause) in passages.items():
        text = normalize(clause)
        priorities = {int(number) for number in re.findall(r"\babsolute priority (\d+)\b", text)}
        named_tracks = (set(re.findall(rf"\b{re.escape(track_code[1])}-\s*([a-z]{{1,8}})\b", text))
                        if track_code else set())
        if type(applicability) is int and priorities and applicability not in priorities:
            continue
        if track_code and named_tracks and named_tracks != {track_code[2]}:
            continue
        authority = match_requirement(clause, foundation_cash=fact(research.case, "match_from_private_foundation_cash")["value"])
        if authority is not None:
            record(("match_usd", "match"), authority, handle, text)
        if award_applicability(clause, research)[0]:
            for field, kind, amount in award_limits(clause):
                record((field, kind), amount, handle, text)

    certified = []
    for (field, kind), candidates in options.items():
        if field not in fields:
            continue
        if field == "request_usd":
            candidates = {amount: entry for amount, entry in candidates.items()
                          if amount not in options.get(("annual_request_usd", kind), {})}
        amount = equivalent_match(set(candidates)) if kind == "match" else next(iter(candidates)) if len(candidates) == 1 else None
        if amount is None:
            continue
        _, handle = candidates[amount]
        keys = [field]
        terms = None
        observed = fact(research.case, field)["value"]
        if kind == "match":
            if fact(research.case, "match_waiver")["value"] is True or "request_usd" not in fields:
                continue
            rate, basis = amount
            terms = BudgetTerms(match_basis_points=rate, match_basis=basis)
            calculation = research.verify_budget(terms)
            required = calculation["required_match_usd"]
            if required is None:
                continue
            status = calculation["status"]
            basis_name = "el costo total" if basis == "total" else "el monto federal"
            detail = f"El pasaje fija {rate / 100:g}% sobre {basis_name}. La contrapartida requerida es USD {required:,}."
            if type(observed) is int:
                detail += f" El expediente acredita USD {observed:,}."
            keys.append("request_usd")
            if "match_waiver" in fields:
                keys.append("match_waiver")
            if "match_from_private_foundation_cash" in fields:
                keys.append("match_from_private_foundation_cash")
        else:
            if type(observed) is not int:
                continue
            fits = observed >= amount if kind == "minimum" else observed <= amount
            status = "cumple" if fits else "pendiente"
            window = "anual" if field == "annual_request_usd" else "total"
            label = "mínimo" if kind == "minimum" else "máximo"
            detail = f"El monto {window} es USD {observed:,} y el {label} aplicable es USD {amount:,}."
            clause = passages[handle][1]
            _, qualifier = award_applicability(clause, research)
            if qualifier in fields:
                keys.append(qualifier)
            if re.search(r"\b(?:per[ -]+participant|eligible participants)\b", normalize(clause)) and "student_participants" in fields:
                keys.append("student_participants")
        value = {"topic": "budget", "status": status, "detail": detail, "clause": handle, "fields": keys,
                 "budget": terms.model_dump() if terms is not None else None, "replaces": []}
        if (proof := resolve_requirement(value, passages, fields, research)) is not None:
            certified.append(proof.finding)

    if not certified:
        return review, []
    # Remove numerical restatements only when the sourced calculation covers their terms.
    includes_match = any(item.budget is not None for item in certified)
    covers_award = any(item.budget is None for item in certified)
    retained = []
    for finding in review.findings:
        keys = {ref.split(":")[1] for ref in dated_refs(finding)}
        if finding.topic == "budget" and finding.quote:
            _, qualifier = award_applicability(finding.quote.text or "", research)
            monetary_keys = MONEY_FIELDS | ({qualifier} if qualifier else set())
        else:
            monetary_keys = set()
        if finding.topic == "budget" and keys <= monetary_keys and finding.quote:
            has_amount = finding.budget and (finding.budget.ceiling_usd is not None or finding.budget.minimum_usd is not None)
            if finding.budget is not None and includes_match and (not has_amount or covers_award):
                continue
            if covers_award and award_limits(finding.quote.text or ""):
                continue
        retained.append(finding)
    # Retain every independent topic and use available space for supplementary calculations.
    selected = [*retained, *certified]
    if len(selected) > MAX_AUDIT_FINDINGS:
        selected = [*certified, *retained]
        selected.sort(key=lambda item: item.status == "cumple" and item not in certified)
        for topic in OWNERS:
            if not any(item.topic == topic for item in selected[:MAX_AUDIT_FINDINGS]):
                candidate = next((item for item in selected[MAX_AUDIT_FINDINGS:] if item.topic == topic), None)
                if candidate:
                    selected.remove(candidate)
                    selected.insert(0, candidate)
    selected = selected[:MAX_AUDIT_FINDINGS]
    best = next((item for item in certified if item.status != "cumple"), certified[0])
    updated = review.model_copy(update={"findings": selected, "summary": best.detail, "recommendation": "preparar"})
    return updated, [{"agent": "validacion", "topic": "budget", "status": item.status, "detail": item.detail,
                      "citations": item.citations} for item in certified if item in selected]


def dated_refs(finding: AgentFinding) -> set[str]:
    return {ref for ref in finding.citations if ref.startswith("exp:") and ref not in {PROJECT_EVIDENCE, PROJECT_DOCUMENTS}}


def same_obligation(old: AgentFinding, revised: AgentFinding) -> bool:
    previous = dated_refs(old)
    shared = any(ref.split(":")[1] not in TRACK_FIELDS for ref in previous & dated_refs(revised))
    if previous and old.status in {"bloquea", "pendiente"}:
        return shared
    if old.quote and revised.quote and old.quote.citation == revised.quote.citation:
        return bool(old.quote.text and revised.quote.text and (
            normalize(old.quote.text) in normalize(revised.quote.text)
            or normalize(revised.quote.text) in normalize(old.quote.text)
        )) or shared
    return not previous or shared


# ----- SOLER corrige a LUIS: solo vale con la misma regla y las constancias decisivas -----
def reviewed_correction(prior: Proof, final: Proof) -> bool:
    """A cross-agent reversal must use the same rule and its material dated records."""
    old, new = prior.finding, final.finding
    if (prior.number not in final.revises or old.topic != new.topic or old.status == new.status
            or new.status == "informa" or not old.quote or not new.quote
            or old.quote.citation != new.quote.citation or not same_obligation(old, new)):
        return False
    old_clause, new_clause = (normalize(item.quote.text or "") for item in (old, new))
    return bool(old_clause and new_clause and (old_clause in new_clause or new_clause in old_clause)
                and dated_refs(old) <= dated_refs(new))


def merge_supported_observations(proof: Proof, pairs: list[tuple[str, Proof]]) -> Proof:
    """Keep corroborating dated facts when specialists cite the same controlling text."""
    finding = proof.finding
    if not finding.quote or not finding.quote.text:
        return proof
    citations = list(finding.citations)
    quote = finding.quote
    literal = normalize(quote.text)
    for _, other in pairs:
        item = other.finding
        if (item.status != finding.status or not item.quote or not item.quote.text
                or item.quote.citation != quote.citation or not dated_refs(item) & dated_refs(finding)):
            continue
        candidate = normalize(item.quote.text)
        if candidate not in literal and literal not in candidate:
            continue
        combined = list(dict.fromkeys([*citations, *item.citations]))
        if len(combined) <= 8:
            citations = combined
            if len(candidate) > len(literal):
                quote, literal = item.quote, candidate
    return replace(proof, finding=finding.model_copy(update={"citations": citations, "quote": quote}))


# ##############################################################################
# ##### reconcile · dictamen final del equipo                              #####
# ##############################################################################
# Parte del borrador de HARRY y, tema por tema, aplica las pruebas verificadas
# de su dueño (OWNERS). «cumple»/«bloquea» exigen constancias confirmadas.
# Devuelve el dictamen y la lista de correcciones (lo que CRIBA cuenta por agente).
def reconcile(research: Research, initial: AgentReview, audits: dict[str, list[Proof]], trace) -> tuple[AgentReview, list[dict]]:
    """Recompute the report from each owner's verified obligations and explicit corrections."""
    confirmed = {item["citation"]["id"] for key in research.case.facts for record in [fact(research.case, key)]
                 if record["status"] == "confirmado" for item in record["observations"]}
    valid = {}
    for author, proofs in audits.items():
        for proof in proofs:
            sample = initial.model_copy(update={"findings": [proof.finding]})
            _, verified, _ = assess_findings(research, sample, trace.citations, trace.excerpts)
            if not verified:
                continue
            finding = verified[0]
            refs = dated_refs(finding)
            if finding.status in {"cumple", "bloquea"} and refs and not refs <= confirmed:
                continue
            if not refs and (finding.topic != "documents" or PROJECT_DOCUMENTS not in finding.citations):
                continue
            valid.setdefault(finding.topic, []).append((author, replace(proof, finding=finding)))

    remaining = list(enumerate(initial.findings, start=1))
    selected = []
    for topic, owner in OWNERS.items():
        proposals = valid.get(topic, [])
        # Give an evidence-backed second review a way to correct the preceding specialist.
        earlier = [proof for author, proof in proposals if author == "oportunidades"]
        revisions = [(old.number, final) for author, final in proposals if author == "revisor" and final.revises
                     for old in earlier if reviewed_correction(old, final)]
        superseded = {number for number, _ in revisions}
        if superseded:
            proposals = [(author, proof) for author, proof in proposals
                         if author != "oportunidades" or proof.number not in superseded]
        owned = [pair for pair in proposals if pair[0] == owner]
        covered = set().union(*(dated_refs(proof.finding) for _, proof in owned))
        supporting = [(author, proof) for author, proof in proposals if author != owner
                      and (any(proof == final for _, final in revisions) or
                           proof.finding.status in {"pendiente", "bloquea"} and dated_refs(proof.finding) - covered)]
        approved = [*owned, *supporting] if owned else proposals
        for author, proof in approved:
            item = merge_supported_observations(proof, proposals).finding
            if item.status == "informa" or any(item == old for _, old in remaining):
                continue
            for index, old in list(remaining):
                if index not in proof.replaces or old.topic != topic:
                    continue
                if old.budget is not None and item.budget is None and old.status == item.status:
                    continue
                if not same_obligation(old, item):
                    continue
                remaining.remove((index, old))
            selected.append((author, item))

    if not selected:
        return initial, []
    findings = []
    for topic in REVIEW_TOPICS:
        extra = [item for _, item in selected if item.topic == topic]
        carried = [item for _, item in remaining if item.topic == topic]
        # Retain unresolved adverse claims and preserve a budget's coherent numeric terms.
        combined = sorted([*extra, *carried], key=lambda item: (item.status == "cumple", -len(dated_refs(item))))
        distinct = {}
        for item in combined:
            identity = (item.status, item.quote.model_dump_json() if item.quote else item.detail,
                        frozenset(item.citations), item.budget.model_dump_json() if item.budget else None)
            distinct.setdefault(identity, item)
        findings.extend(distinct.values())
    findings = sorted(findings, key=lambda item: item.status == "cumple")[:MAX_AUDIT_FINDINGS]
    applied = [(author, item) for author, item in selected if item in findings]
    if not applied:
        return initial, []
    proposed = initial.model_copy(update={"findings": findings, "recommendation": "preparar"})
    report, _ = consolidate(research, proposed, trace.citations, observed_excerpts=trace.excerpts)
    decision = report.recommendation
    primary = next((item for item in report.checks if item.status != "cumple"), None)
    summary = primary.detail if primary else "Los requisitos aplicables y las constancias permiten preparar la solicitud."
    document_check = next((item for item in report.checks if item.id == "review_documents"), None)
    outstanding = initial.missing_documents if document_check and document_check.status != "cumple" else []
    updated = proposed.model_copy(update={"recommendation": decision, "summary": summary, "questions": [],
                                         "missing_documents": outstanding})
    return updated, [{"agent": author, "topic": item.topic, "status": item.status, "detail": item.detail,
                      "citations": item.citations} for author, item in applied]


# ----- Una objeción de HARRY no se pierde: «preparar» exige resolverla con evidencia -----
def preserve_unresolved_claims(research: Research, baseline: AgentReview, review: AgentReview, trace) -> AgentReview:
    """Require a verified answer to an existing material objection before preparation."""
    _, draft, _ = assess_findings(research, baseline, trace.citations, trace.excerpts)
    _, team, _ = assess_findings(research, review, trace.citations, trace.excerpts)
    explicit = re.compile(r"\b(?:must|shall|required|ineligible|may not|will not|cannot|may be ruled|only)\b")
    unresolved = []
    for objection in draft:
        if objection.status not in {"pendiente", "bloquea"} or not objection.quote or not objection.quote.text:
            continue
        material = dated_refs(objection)
        literal = normalize(objection.quote.text)
        if not material or not explicit.search(literal):
            continue
        same_source = objection.quote.citation.split(":p")[0]
        for proof in team:
            if not proof.quote or not proof.quote.text or not material <= dated_refs(proof):
                continue
            new_literal = normalize(proof.quote.text)
            same_attachment = (objection.topic == proof.topic == "documents"
                               and bool(set(ATTACHMENT_NAME.findall(literal)) & set(ATTACHMENT_NAME.findall(new_literal))))
            if (proof.quote.citation.split(":p")[0] == same_source
                    and (literal in new_literal or new_literal in literal or same_attachment)):
                break
        else:
            unresolved.append(objection)
    if not unresolved:
        return review
    retained = [*unresolved, *(finding for finding in review.findings if finding not in unresolved)]
    recommendation = "aclarar" if review.recommendation == "preparar" else review.recommendation
    return review.model_copy(update={"findings": retained[:MAX_AUDIT_FINDINGS], "recommendation": recommendation})
