"""Hechos del solicitante disponibles en la fecha de evaluación."""
# ##############################################################################
# ##### EVIDENCIA · constancias fechadas del expediente                       #####
# ##############################################################################
# fact(): cada dato con sus observaciones hasta la fecha de corte y su estado:
# confirmado (un valor), contradictorio (varios) o desconocido (ninguno).

from .models import Citation, Dossier


def fact(dossier: Dossier, key: str) -> dict:
    observations = [
        {
            "value": item.value,
            "citation": Citation(
                id=f"exp:{key}:{number}", title=item.source, available_on=item.observed_on,
                observed_value=item.value,
            ).model_dump(mode="json"),
        }
        for number, item in enumerate(dossier.facts.get(key, []), start=1)
        if item.observed_on <= dossier.as_of
    ]
    values = {(type(item["value"]), item["value"]) for item in observations}
    # Un valor = confirmado; varios distintos = contradictorio; ninguno = desconocido.
    status = {0: "desconocido", 1: "confirmado"}.get(len(values), "contradictorio")
    return {
        "key": key,
        "status": status,
        "value": observations[0]["value"] if status == "confirmado" else None,
        "observations": observations,
    }
