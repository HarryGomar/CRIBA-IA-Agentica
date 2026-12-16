"""Verify application quotas using prior submissions plus the current candidate."""
# ##############################################################################
# ##### VERIFICADOR · cupos de solicitudes (caso EPA blind24-09)              #####
# ##############################################################################
# Regla «no more than two applications» → previas + la actual ≤ límite.
# EPA: 2 previas + 1 = 3 > 2 → bloquea (cupo fijo) → descartar.

import re

from .dossier import fact
from .policy_rules import NUMBERS
from .research import Research, normalize
from .verified_obligations import dated_finding


PERSONNEL = re.compile(
    r"\bNo individual may appear as (?P<role>Senior Personnel|PI or co-PI)"
    r"(?: \([^)]{1,90}\))? on more than (?P<limit>\w+) (?:[a-zA-Z0-9-]+ )?proposals? "
    r"submitted in response to this solicitation\."
    r"(?: In the event that an individual exceeds this limit,[^.]{15,280}will be returned without review"
    r"(?:, without exception)?\.)?", re.I,
)
PI_SUBMISSIONS = re.compile(
    r"\bIf an individual is listed as (?P<role>PI or co-PI) on more than (?P<limit>\w+) proposals? "
    r"to this solicitation, all proposals in excess of the limit for any person will be returned without review"
    r"(?: in the reverse order received)?\.", re.I,
)
# Regla por organización (la del caso EPA: «Lead Applicants may submit no more than two…»).
ORG_SUBMISSIONS = re.compile(
    r"\b(?:(?:An?|Each) )?(?P<role>institution|organization|lead applicants?) "
    r"may submit (?:up to|no more than|only) "
    r"(?P<limit>\w+) (?:eligible )?(?:applications?|proposals?) "
    r"(?:in response to this solicitation|under this (?:competition|NOFO)|per deadline)"
    r"(?:, and receive no more than \w+ awards, as explained in Section [IVX]+\. Excess applications will not be reviewed)?\.",
    re.I,
)
ROLE_FIELDS = {
    "senior personnel": re.compile(r"\bsenior personnel\b"),
    "pi or co-pi": re.compile(r"\b(?:pi|principal investigator)\b"),
    "institution": re.compile(r"\b(?:institution|organization|lead institution)\b"),
    "organization": re.compile(r"\b(?:institution|organization|lead institution)\b"),
    "lead applicant": re.compile(r"\blead applicant\b"),
    "lead applicants": re.compile(r"\blead applicant\b"),
}


def quota_fields(research: Research, role: str) -> list[str]:
    return [key for key in research.case.facts if key.startswith(("prior_", "previous_"))
            and (key.endswith(("_submissions", "_proposals", "_applications")) or "_submissions_" in key)
            and ROLE_FIELDS[role].search(key.replace("_", " "))]


# Para cada regla de cupo: lee el límite del aviso y el campo de envíos previos del expediente.
def submission_findings(research: Research, pages: dict[str, str]):
    checked = {}
    for page, fragment in pages.items():
        text = " ".join(fragment.split())
        for pattern in (PERSONNEL, PI_SUBMISSIONS, ORG_SUBMISSIONS):
            for rule in pattern.finditer(text):
                role = normalize(rule["role"])
                word = normalize(rule["limit"])
                capacity = int(word) if word.isdigit() else NUMBERS.get(word)
                fields = quota_fields(research, role)
                if capacity is None or len(fields) != 1:
                    continue
                field = fields[0]
                prior = fact(research.case, field)["value"]
                # Envíos previos + la candidatura actual (EPA: 2 + 1 = 3).
                slots = prior + 1 if type(prior) is int and prior >= 0 else None
                lock = "institutional_slot_fixed" if pattern is ORG_SUBMISSIONS else "pi_assignment_fixed"
                if slots is None:
                    detail = f"Conciliar las solicitudes previas. El aviso permite hasta {capacity} con la candidatura actual."
                else:
                    detail = f"El aviso admite {capacity} solicitud(es). Constan {prior} previas y la actual suma {slots}."
                # fits = cabe en el límite. Con el candado (cupo fijo) un exceso es «bloquea».
                result = dated_finding(research, page, rule[0], "applicant", (field,),
                                       fits=slots <= capacity if slots is not None else None, detail=detail, lock=lock)
                if not result:
                    continue
                key = (field, capacity)
                if key not in checked or len(result.quote.text) > len(checked[key].quote.text):
                    checked[key] = result
    return list(checked.values())
