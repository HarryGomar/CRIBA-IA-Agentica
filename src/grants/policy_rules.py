"""Evaluate requirements only when the cited wording supports their comparisons."""
# ##############################################################################
# ##### VERIFICADOR · reglas que declara LUIS → comprobación                  #####
# ##############################################################################
# read_policy_rule convierte la lectura del especialista (campo, operación,
# umbral) en una comparación sobre el expediente, solo si el texto la respalda.

from decimal import Decimal
import re

from .dossier import fact
from .requirement_dimensions import is_route_identifier, uses_identifier_as_count
from .research import normalize


SCALAR_OPERATIONS = ("required", "prohibited", "minimum", "maximum", "below", "exact", "submissions")
RULE_OPERATIONS = (*SCALAR_OPERATIONS, "all", "any")
NUMBERS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20,
}
NUMBER = r"\$?([\d,]+(?:\.\d+)?|" + "|".join(NUMBERS) + r")(?:\s+(thousand|million))?\b"
RULE_LIMIT = {
    "minimum": re.compile(r"\b(?:at least|minimum of|no less than|not less than|will not make an award for less than)\s+" + NUMBER),
    "maximum": re.compile(r"\b(?:up to|no more than|not more than|maximum of|not exceed|limited to|will not make an award exceeding)\s+" + NUMBER),
    "below": re.compile(r"(?<!no )(?<!not )\b(?:less than|not including|below)\s+" + NUMBER),
    "exact": re.compile(r"\b(?:exactly|must be)\s+" + NUMBER),
    "submissions": re.compile(r"\b(?:only|at most|no more than)\s+" + NUMBER + r"\s+(?:applications?|proposals?)\b"),
}
PERCENT_MINIMUM = re.compile(NUMBER + r"\s*(?:percent|%)\s+or more\b")
REQUIRED = re.compile(r"\b(?:must|shall|require[sd]?|are conditioned upon|by invitation only|only if)\b")
PROHIBITED = re.compile(r"\b(?:may not|must not|cannot|ineligible|not eligible|not allowed|will not be accepted|prohibited)\b")
SEPARATE = re.compile(r"\b(?:must|require[sd]?\b.{0,85}) be a different person (?:than|from)\b")
QUALIFIED = re.compile(r"\b(?:unless|except|other than|provided that|if applicable|when applicable)\b")
CONDITIONAL = re.compile(r"\b(?:if|when|unless|except|other than|provided that|during(?: the)? period of performance)\b")
TEMPORAL_TERMS = frozenset({"overlap", "during", "concurrent", "coincide", "timing"})
ADVISORY = re.compile(r"\b(?:encouraged|recommend(?:ed)?|estimated|typical|anticipated|expected)\b")
LOCKS = {
    "applicant": ("fiscal_lead_fixed", "pi_assignment_fixed", "partnership_fixed", "institutional_slot_fixed"),
    "scope": ("project_design_fixed", "collaboration_fixed", "partnership_fixed", "participant_roster_fixed"),
    "budget": ("budget_revisable",),
    "documents": ("application_evidence_fixed",),
}
COMMON_WORDS = {"award", "propos", "project", "request", "amount", "grant", "applic", "prior", "confirm", "plan"}


def rule_words(text: str) -> set[str]:
    words = (re.sub(r"(?:ations?|ments?|ings?|ies|s)$", "", word) for word in re.findall(r"[a-z]{3,}", normalize(text)))
    return set(words) - COMMON_WORDS


def limit_in_clause(text: str, operation: str, threshold: int, *, percent: bool = False) -> bool:
    limits = set()
    patterns = [RULE_LIMIT[operation]]
    if percent and operation == "minimum":
        patterns.append(PERCENT_MINIMUM)
    for pattern in patterns:
        for match in pattern.finditer(text):
            amount = match[1]
            number = NUMBERS[amount] if amount in NUMBERS else Decimal(amount.replace(",", ""))
            scale = {"thousand": 1000, "million": 1_000_000}.get(match[2], 1)
            limits.add(number * scale)
    return limits == {threshold}


def compare_value(comparison, text, research, fields, aliases, *, grouped=False):
    if not isinstance(comparison, dict):
        return None
    operation = comparison.get("operation")
    field = aliases.get(comparison.get("field"), "")
    if operation not in SCALAR_OPERATIONS or field not in fields or field == "documents":
        return None
    literal = comparison.get("literal")
    if grouped and isinstance(literal, str):
        piece = normalize(literal)
        if len(piece) < 16 or piece not in text:
            return None
    else:
        piece = text
    if not rule_words(field.replace("_", " ")) & rule_words(piece):
        return None
    if "written and published" in piece and "_published" not in field and not field.startswith(("prior_", "previous_")):
        return None
    value = fact(research.case, field)["value"]
    label = field.replace("_", " ")
    if operation in {"required", "prohibited"}:
        wording = REQUIRED if operation == "required" else PROHIBITED
        separate_roles = operation == "prohibited" and "_is_" in field and SEPARATE.search(piece)
        if not wording.search(piece) and not separate_roles and not (grouped and operation == "required" and REQUIRED.search(text)):
            return None
        if operation == "required" and PROHIBITED.search(piece):
            return None
        if value is not None and type(value) is not bool:
            return None
        fits = None if value is None else value is (operation == "required")
        detail = f"{label}: {'sin confirmar' if value is None else 'sí' if value else 'no'}"
    else:
        threshold = comparison.get("threshold")
        if (is_route_identifier(field) and operation != "exact") or uses_identifier_as_count(piece, (field,)):
            return None
        if type(threshold) is not int or threshold < 0 or not limit_in_clause(
            piece, operation, threshold, percent=field.endswith("_percent"),
        ):
            return None
        if operation == "submissions" and not field.startswith(("prior_", "previous_")):
            return None
        if value is not None and type(value) is not int:
            return None
        actual = None if value is None else value + (operation == "submissions")
        fits = None if actual is None else {
            "minimum": lambda: actual >= threshold,
            "maximum": lambda: actual <= threshold,
            "below": lambda: actual < threshold,
            "exact": lambda: actual == threshold,
            "submissions": lambda: actual <= threshold,
        }[operation]()
        detail = f"{label}: {actual if actual is not None else 'sin confirmar'}, frente a {threshold}"
    return field, fits, detail


def read_policy_rule(proposal: dict, clause: str, research, fields, aliases) -> dict | None:
    """Convert the specialist's source interpretation into a check over the current dossier."""
    operation, topic = proposal.get("operation"), proposal.get("topic")
    if operation not in RULE_OPERATIONS or topic not in LOCKS:
        return None
    text = normalize(clause)
    if ADVISORY.search(text) or QUALIFIED.search(text) and not proposal.get("when"):
        return None
    grouped = operation in {"all", "any"}
    comparisons = proposal.get("comparisons") if grouped else [proposal]
    if not isinstance(comparisons, list) or not 1 <= len(comparisons) <= 4:
        return None
    if grouped and (len(comparisons) < 2 or not re.search(r"\b(?:or|either)\b" if operation == "any" else r"\band\b", text)):
        return None
    results = [compare_value(item, text, research, fields, aliases, grouped=grouped) for item in comparisons]
    if None in results:
        return None
    fields_used = [item[0] for item in results]
    if len(set(fields_used)) != len(fields_used):
        return None
    values = [item[1] for item in results]
    if operation == "any":
        fits = True if True in values else None if None in values else False
    elif operation == "all":
        fits = False if False in values else None if None in values else True
    else:
        fits = values[0]
    for code in proposal.get("related") or []:
        key = aliases.get(code, "")
        if key in fields and rule_words(key.replace("_", " ")) & rule_words(text):
            fields_used.append(key)
    applies = True
    when = proposal.get("when")
    if when is not None:
        if not isinstance(when, dict) or not CONDITIONAL.search(text):
            return None
        key = aliases.get(when.get("field"), "")
        expected = when.get("value")
        words = rule_words(key.replace("_", " "))
        if (key not in fields or key in fields_used or type(expected) is not bool
                or not (words & rule_words(text) or words & TEMPORAL_TERMS and "period of performance" in text)):
            return None
        condition = fact(research.case, key)["value"]
        if condition is not None and type(condition) is not bool:
            return None
        applies = None if condition is None else condition is expected
        fields_used.append(key)
    selected = aliases.get(proposal.get("selector"), "")
    if selected in fields and (qualifier := proposal.get("selected_value")) is not None:
        record = fact(research.case, selected)
        if (not isinstance(qualifier, str) or normalize(qualifier) not in text
                or normalize(str(record["value"])) != normalize(qualifier)):
            return None
        fields_used.append(selected)
    elif proposal.get("selector"):
        return None
    elif when is None and CONDITIONAL.search(text):
        return None
    lock_field = aliases.get(proposal.get("lock"), "")
    if not lock_field:
        if topic == "applicant":
            if re.search(r"\b(?:pi|principal investigator|project director)\b", text):
                lock_field = "pi_assignment_fixed"
            elif re.search(r"\b(?:partnership|consortium|collaboration|cooperation)\b", text):
                lock_field = "partnership_fixed"
            else:
                lock_field = "fiscal_lead_fixed"
        else:
            lock_field = LOCKS[topic][0]
    fixed = False
    if lock_field in LOCKS[topic] and lock_field in fields:
        lock = fact(research.case, lock_field)
        fixed = lock["value"] is (lock_field != "budget_revisable")
        fields_used.append(lock_field)
    status = ("cumple" if applies is False or applies is True and fits is True
              else "bloquea" if applies is True and fits is False and fixed else "pendiente")
    if applies is False:
        detail = f"La constancia de {key.replace('_', ' ')} excluye la aplicación de esta obligación."
    elif applies is None:
        detail = f"Confirmar si {key.replace('_', ' ')} activa el requisito."
    else:
        records = ". ".join(item[2] for item in results)
        outcome = "Cumple la condición citada." if fits is True else "Resolver la condición citada."
        detail = f"Constancias al corte. {records}. {outcome}"
    return {**proposal, "fields": fields_used, "status": status, "detail": detail, "replaces": []}
