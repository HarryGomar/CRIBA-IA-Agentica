"""Crea los dos expedientes reales de Per Scholas a partir de hechos públicos verificados.

Solo se registran hechos con fuente pública consultada el 27 de noviembre de 2026. Lo que Desarrollo aún no ha
decidido o no es público (monto solicitado, cartas de apoyo, compromisos de contrapartida) se deja fuera: el
sistema debe tratarlo como desconocido.
Uso: uv run --locked python benchmark/caso_real_perscholas/crear_expedientes.py
"""

import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CONSULTA = "2026-11-27"
PROPUBLICA = "https://projects.propublica.org/nonprofits/organizations/43252955"
FAQ = "https://www.perscholas.org/learners/learner-faqs/"
ABOUT = "https://www.perscholas.org/about/"
LOCATIONS = "https://www.perscholas.org/locations/"
GOVERNMENT = "https://www.perscholas.org/about/partners-and-supporters/government-partners/"

HECHOS = {
    "applicant_type": ("nonprofit", f"ProPublica Nonprofit Explorer, Per Scholas Inc, EIN 04-3252955: «Designated as a 501(c)(3)» · {PROPUBLICA}"),
    "irs_501c3": (True, f"ProPublica Nonprofit Explorer, Per Scholas Inc: «Designated as a 501(c)(3)» · {PROPUBLICA}"),
    "state_workforce_agency": (False, f"Per Scholas se describe como «a national nonprofit» y «state-licensed training provider»; no como agencia estatal · {FAQ}"),
    "local_workforce_development_board": (False, f"Per Scholas se describe como «a national nonprofit» y «state-licensed training provider»; no como junta local de desarrollo de fuerza laboral · {FAQ}"),
    "state_licensed_training_provider": (True, f"«As a state-licensed training provider, we're subject to…» · {FAQ}"),
    "training_free_to_learners": (True, f"«provides no-cost, accelerated career training to adults» · {FAQ}"),
    "operating_cities": (25, f"«Per Scholas operates in 25+ U.S. cities with in-person campuses» · {ABOUT} · {LOCATIONS}"),
    "annual_revenue_usd": (80836241, f"Formulario 990, año fiscal terminado en diciembre de 2025: «Revenue $80,836,241» · {PROPUBLICA}"),
    "dol_eta_funding_through_partner": (True, f"Iniciativa con Capital IDEA Houston «leveraging funding awarded by the U.S. Department of Labor (DOL) Employment and Training Administration» · {GOVERNMENT}"),
}

RESUMEN = (
    "Per Scholas Inc (EIN 04-3252955) es una organización sin fines de lucro 501(c)(3) con sede en el Bronx, Nueva York, "
    "que ofrece formación tecnológica sin costo para adultos (soporte de TI, ciberseguridad, nube, software y técnicos "
    "de centros de datos) en más de 25 ciudades de Estados Unidos. Desarrollo evalúa si puede presentarse como "
    "solicitante principal. Este expediente contiene solo hechos públicos verificados el 27 de noviembre de 2026. "
    "Aún no hay monto solicitado, cartas de apoyo de gobiernos ni compromisos de contrapartida: esos datos son desconocidos."
)

CASOS = {
    "perscholas-b2s-2027": ("EDA-B2S-2027", "Per Scholas ante Build to Scale FY2027"),
    "perscholas-ndwg-2026": ("ETA-TEGL-09-24-CH1", "Per Scholas ante National Dislocated Worker Grants"),
}


def main() -> None:
    destino = AQUI / "dossiers"
    destino.mkdir(exist_ok=True)
    for caso, (convocatoria, titulo) in CASOS.items():
        expediente = {
            "id": caso,
            "opportunity": convocatoria,
            "as_of": CONSULTA,
            "synthetic": False,
            "organization": "Per Scholas Inc",
            "project_title": titulo,
            "project_summary": RESUMEN,
            "facts": {clave: [{"value": valor, "source": fuente, "observed_on": CONSULTA}]
                      for clave, (valor, fuente) in HECHOS.items()},
            "documents": [],
        }
        (destino / f"{caso}.json").write_text(json.dumps(expediente, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(destino / f"{caso}.json")


if __name__ == "__main__":
    main()
