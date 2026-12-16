"""Búsqueda pública en vivo, separada del corpus de evaluación."""
# ##############################################################################
# ##### HERRAMIENTA DE CRIBA · buscar_en_grants_gov                           #####
# ##############################################################################
# Búsqueda en vivo en la API pública de Grants.gov. Separada del corpus de evaluación.

import html
import json
from urllib.request import Request, urlopen


def search_live(keyword: str) -> list[dict]:
    request = Request(
        "https://api.grants.gov/v1/api/search2",
        data=json.dumps({"keyword": keyword, "oppStatuses": "posted", "rows": 12}).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=20) as response:
        payload = json.load(response)
    if payload.get("errorcode", 0):
        raise ValueError("Grants.gov devolvió un error de búsqueda.")
    items = payload.get("data", {}).get("oppHits")
    if not isinstance(items, list):
        raise ValueError("Grants.gov no devolvió una lista de convocatorias.")
    return [
        {
            "id": item.get("id"), "number": item["number"], "title": html.unescape(item["title"]),
            "agency": item.get("agency"), "open_date": item.get("openDate"),
            "close_date": item.get("closeDate"), "status": item.get("oppStatus"),
        }
        for item in items
    ]
