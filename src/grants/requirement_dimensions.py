"""Keep policy branches, counts and spending periods separate in source checks."""
# ##############################################################################
# ##### VERIFICADOR · modalidades y conteos                                   #####
# ##############################################################################
# Separa rutas (Track, Prioridad) de cantidades para no confundir «Prioridad 2» con 2.

import re

from .dossier import fact
from .research import normalize


PRIORITY = re.compile(r"\babsolute priorit(?:y|ies) (\d+)\b")
PRIORITY_COUNT = re.compile(
    r"\b(?:no more than|not more than|only|at most) (?:one|1) (?:absolute )?priorit(?:y|ies)\b"
)
SELECTED_PRIORITY = re.compile(r"\b(?:grant|track|category|proposal|project)[_ -]*(?:absolute[_ -]*)?priority\b")


def priority_ids(text: str) -> frozenset[int]:
    """Read explicitly named routes, including parallel alternatives in a single clause."""
    return frozenset(int(number) for number in PRIORITY.findall(normalize(text)))


def applies_to_priority(research, text: str) -> tuple[bool, str | None]:
    """Bind a route-specific clause to the applicant's dated selection."""
    choices = priority_ids(text)
    if not choices:
        return True, None
    selected = fact(research.case, "absolute_priority")
    if selected["observations"]:
        return type(selected["value"]) is int and selected["value"] in choices, "absolute_priority"
    track = fact(research.case, "grant_track")
    observed = priority_ids(track["value"]) if isinstance(track["value"], str) else frozenset()
    return len(observed) == 1 and observed <= choices, "grant_track"


def is_route_identifier(field: str) -> bool:
    return field in {"absolute_priority", "priority", "track", "grant_track", "phase", "grant_phase"} or bool(
        SELECTED_PRIORITY.fullmatch(field)
    )


def uses_identifier_as_count(text: str, keys) -> bool:
    """A value like Absolute Priority 2 identifies a route for exactly one submission."""
    return bool(PRIORITY_COUNT.search(normalize(text))) and any(is_route_identifier(key) for key in keys) and not any(
        "priorit" in key and "count" in key for key in keys
    )
