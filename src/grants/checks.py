"""Verificadores deterministas del piloto, con referencias al anuncio aplicable."""
# ##############################################################################
# ##### VERIFICADOR · reglas fijas de los programas piloto (sin IA)           #####
# ##############################################################################
# Los 6 puntos de YouthBuild, WDQI, Workforce Analytics y WORC calculados con código.
# Modo «fixed»/«triage» de cli.run_review y base del dictamen en review.consolidate.

from collections.abc import Callable
from datetime import date

from .corpus import Document, Opportunity
from .dossier import fact
from .models import Check, Disposition, Dossier, Record

WORC7_NOTICE = "352898"
WORC7_AWARD_MIN = 2_000_000
WORC7_AWARD_MAX = 8_000_000


class RulesResult(Record):
    checks: list[Check]
    requires_review: bool = False
    category: str | None = None
    request_usd: int | None = None
    match_usd: int | None = None
    required_match_usd: int | None = None
    ceiling_usd: int | None = None

    @property
    def recommendation(self) -> Disposition:
        statuses = {check.status for check in self.checks}
        if "bloquea" in statuses:
            return "descartar"
        if "pendiente" in statuses:
            return "aclarar"
        return "preparar"


class Rules:
    def __init__(self, dossier: Dossier, notice: Document):
        self.dossier = dossier
        self.notice = notice
        self.result = RulesResult(
            checks=[], request_usd=self.value("request_usd", int), match_usd=self.value("match_usd", int)
        )

    def value(self, key: str, expected_type: type):
        value = fact(self.dossier, key)["value"]
        return value if type(value) is expected_type else None

    def add(self, key, status, detail, page, facts=(), source: Document | None = None):
        references = [f"{(source or self.notice).id}:p{page}"]
        for field in facts:
            references.extend(item["citation"]["id"] for item in fact(self.dossier, field)["observations"])
        self.result.checks.append(Check(id=key, status=status, detail=detail, citations=references))

    def require(
        self, key: str, label: str, page: int, expected_type: type = bool,
        accepts: Callable = bool, hard: bool = True,
    ) -> None:
        evidence = fact(self.dossier, key)
        value = self.value(key, expected_type)
        if value is None:
            self.add(key, "pendiente", f"{label}. Evidencia {evidence['status']}.", page, (key,))
        elif not accepts(value):
            self.add(key, "bloquea" if hard else "pendiente", f"{label}. El expediente no lo acredita.", page, (key,))
        else:
            self.add(key, "cumple", label, page, (key,))

    def budget(self, floor: int, ceiling: int, page: int, unit: str = ""):
        self.result.ceiling_usd = ceiling
        self.require(
            "request_usd", f"Solicitud federal de USD {floor:,} a {ceiling:,}{unit}", page,
            int, lambda amount: floor <= amount <= ceiling, hard=False,
        )


YOUTHBUILD_TYPES = {
    "state_government", "county_government", "local_government", "special_district",
    "school_district", "public_university", "nonprofit_university", "tribal_government",
    "housing_authority", "tribal_organization", "nonprofit", "insular_government",
}


def youthbuild(rules: Rules) -> None:
    rules.require("applicant_type", "Tipo de solicitante admitido", 4, str, YOUTHBUILD_TYPES.__contains__)
    rules.require("youthbuild_2024", "La entidad no recibió fondos de YouthBuild FY 2024", 4,
                  accepts=lambda value: value is False)
    rules.require("local_presence", "Presencia física en las comunidades objetivo", 4)
    rules.require("youth_project", "Preaprendizaje y servicios para jóvenes en desventaja", 3)
    rules.require("construction_housing", "Formación en construcción con práctica en vivienda asequible", 8)

    prior = rules.value("youthbuild_prior_funding", bool)
    success = rules.value("youthbuild_prior_success", bool)
    category_facts = ("youthbuild_prior_funding", "youthbuild_prior_success")
    if prior is None or (prior and success is None):
        rules.add("category", "pendiente", "Confirmar financiamiento previo y éxito para fijar categoría y tope.",
                  4, category_facts)
    else:
        category = "A" if prior and success else "B"
        rules.result.category = category
        rules.add("category", "cumple", f"Categoría {category} según los antecedentes acreditados.", 4, category_facts)
        rules.budget(1_000_000, 2_000_000 if category == "A" else 1_500_000, 4)

    applicant_type = rules.value("applicant_type", str)
    waiver = rules.value("match_waiver", bool)
    waiver_possible = applicant_type in {"insular_government", "tribal_government", "tribal_organization"}
    if waiver_possible and waiver is None:
        rules.add("match_waiver", "pendiente", "Verificar la excepción de contrapartida aplicable.",
                  5, ("applicant_type", "match_waiver"))
    elif waiver_possible and waiver:
        rules.result.required_match_usd = 0
        rules.add("match_waiver", "cumple", "Exención de contrapartida documentada.", 5,
                  ("applicant_type", "match_waiver"))
        if applicant_type in {"tribal_government", "tribal_organization"}:
            rules.require("tribal_leveraged_resources", "Compromiso tribal de recursos adicionales",
                          5, hard=False)
    elif rules.result.request_usd is not None and rules.result.request_usd > 0:
        required = (rules.result.request_usd + 3) // 4
        rules.result.required_match_usd = required
        rules.require("match_usd", f"Contrapartida verificable de al menos USD {required:,} (25% federal)", 5,
                      int, lambda amount: amount >= required, hard=False)
    else:
        rules.add("match_usd", "pendiente", "Confirmar el monto federal para calcular la contrapartida.",
                  5, ("request_usd",))


def wdqi(rules: Rules) -> None:
    rules.require("applicant_type", "Solicitante principal es una agencia estatal de fuerza laboral", 10,
                  str, lambda value: value == "state_workforce_agency")
    rules.require("wdqi_data_project", "Proyecto de desarrollo o mejora de un sistema longitudinal estatal", 4)
    rules.require("wdqi_prior_count", "Menos de tres subvenciones WDQI previas", 10, int,
                  lambda value: 0 <= value < 3)
    active = rules.value("wdqi_active_award", bool)
    if active:
        def ends_in_time(value: str) -> bool:
            try:
                return date.fromisoformat(value) <= date(2021, 6, 30)
            except ValueError:
                return False

        rules.require("wdqi_active_end", "El periodo de la subvención activa termina a más tardar el 30 de junio",
                      10, str, ends_in_time)
    else:
        rules.require("wdqi_active_award", "Sin subvención WDQI activa", 10, accepts=lambda value: value is False)
    rules.budget(1, 2_900_000, 9)
    rules.result.required_match_usd = 0


def workforce_analytics(rules: Rules) -> None:
    revised = rules.notice.id == "326576"
    site_page = 8 if revised else 7
    rules.require("applicant_type", "Institución de educación superior pública o sin fines de lucro, o entidad "
                  "pública o sin fines de lucro dedicada a investigación o bienestar infantil", 15, str,
                  {"public_university", "nonprofit_university", "public_research", "nonprofit_research",
                   "public_child_welfare", "nonprofit_child_welfare"}.__contains__)
    rules.require("child_welfare_analytics", "El proyecto desarrolla analítica de la fuerza laboral de bienestar infantil", 4)
    rules.require("pilot_site_count", "Plan para al menos seis sitios piloto de bienestar infantil", site_page,
                  int, lambda count: count >= 6, hard=False)
    rules.require("tribal_site", "El plan incluye al menos un sitio tribal", site_page, hard=False)
    if revised:
        rules.require("distinct_jurisdictions", "La modificación exige representación de varias jurisdicciones distintas",
                      site_page, hard=False)
    rules.budget(1_000_000, 1_270_000, 14 if revised else 13, " para el primer periodo presupuestal")
    rules.result.required_match_usd = 0


VALIDATORS = {
    "349940": youthbuild, "305740": wdqi, "325605": workforce_analytics, "326576": workforce_analytics,
}


def supplemental_checks(rules: Rules, opportunity: Opportunity) -> None:
    active = {doc.id: doc for doc in opportunity.documents_at(rules.dossier.as_of)}
    primary = rules.notice.id
    if primary == "347399":
        rules.require("applicant_type", "Solicitante principal es una agencia estatal de fuerza laboral",
                      7, str, lambda value: value == "state_workforce_agency")
        excluded = {"colorado", "connecticut", "pennsylvania", "virginia"}
        rules.require("applicant_state", "Jurisdicción sin exclusión por subvención activa", 7, str,
                      lambda value: value.strip().casefold() not in excluded)
        state_check = rules.result.checks[-1]
        rules.result.checks[-1] = state_check.model_copy(update={"id": "wdqi_state"})
    elif primary == "346363" and rules.value("territory", str) in {
        "US Virgin Islands", "Northern Mariana Islands",
    }:
        allowed = rules.value("funding_track", str) == "base" and 0 < (rules.result.request_usd or 0) <= 75_000
        rules.add("saef_track", "cumple" if allowed else "pendiente",
                  "Para este territorio, solo fondos base por hasta USD 75,000.",
                  9, ("territory", "funding_track", "request_usd"))
    elif primary == "350265":
        lead = rules.value("community_college_lead", bool)
        if lead is not None:
            amendment = active.get("350601")
            rules.add("scc_lead", "cumple" if lead else "bloquea",
                      "Un community college elegible debe liderar el consorcio.",
                      1 if amendment else 4, ("community_college_lead",), source=amendment)
    elif "343729" in active and rules.value("wpy_round4_award", bool) is True:
        rules.add("wpy_round4_award", "bloquea", "La adjudicación de ronda 4 excluye presentar a ronda 5.",
                  1, ("wpy_round4_award",), source=active["343729"])
    elif primary == WORC7_NOTICE:
        rules.budget(WORC7_AWARD_MIN, WORC7_AWARD_MAX, 12)
        rules.result.required_match_usd = 0
        within_range = rules.result.checks[-1].status == "cumple"
        rules.add("review_budget", "cumple" if within_range else "pendiente",
                  "El monto está dentro del rango y el anuncio no exige contrapartida."
                  if within_range else "Acreditar una solicitud de USD 2,000,000 a 8,000,000.",
                  6, ("request_usd",))
        rules.result.checks[-1].citations.insert(0, f"{WORC7_NOTICE}:p12")
    elif primary == "342581":
        rules.budget(1, 5_000_000, 2)
        requested = rules.result.request_usd
        if requested and requested > 0:
            rules.result.required_match_usd = requested
            rules.require("match_usd", f"Contrapartida documentada de USD {requested:,} o más (1:1)",
                          11, int, lambda amount: amount >= requested, hard=False)
    elif primary == "301518":
        rules.budget(500_000, 10_000_000, 16)
        rules.result.required_match_usd = 0
        requested = rules.result.request_usd
        if requested and requested > 0:
            required = (requested + 3) // 4
            rules.require("leveraged_usd", f"Recursos apalancados de al menos USD {required:,} (25% federal)",
                          21, int, lambda amount: amount >= required, hard=False)


def check_rules(dossier: Dossier, opportunity: Opportunity) -> RulesResult:
    notice = opportunity.notice_at(dossier.as_of)
    if notice is None:
        return RulesResult(checks=[
            Check(id="notice", status="pendiente", detail="No hay versión publicada en la fecha de evaluación.")
        ])
    rules = Rules(dossier, notice)
    source, window = opportunity.deadline_at(dossier.as_of)
    if window is None:
        rules.add("deadline", "pendiente", "Confirmar el plazo de la convocatoria.", 1)
    else:
        status, detail = deadline_check(dossier.as_of, window)
        rules.add("deadline", status, detail, window.page, source=source)
    validator = VALIDATORS.get(notice.id)
    if validator is None:
        rules.result.requires_review = True
        if notice.id not in {"342581", "301518", WORC7_NOTICE}:
            rules.require(
                "request_usd", "El expediente documenta el monto federal solicitado",
                window.page if source == notice else 1, int, lambda value: value > 0, hard=False,
            )
        supplemental_checks(rules, opportunity)
    else:
        validator(rules)
    return rules.result


def triage_rules(dossier: Dossier, opportunity: Opportunity) -> RulesResult:
    result = check_rules(dossier, opportunity)
    notice = opportunity.notice_at(dossier.as_of)
    if notice is None or not result.requires_review or result.recommendation == "descartar":
        return result
    rules = Rules(dossier, notice)
    rules.result = result
    active = {doc.id: doc for doc in opportunity.documents_at(dossier.as_of)}

    if notice.id == "345987" and rules.value("facility_type", str) in {
        "federal_prison", "federal_facility", "juvenile_facility",
    }:
        rules.add("review_scope", "bloquea", "Pathway Home 6 excluye centros federales y juveniles.",
                  8, ("facility_type",))
    if notice.id == "341523" and rules.value("youthbuild_award_foa", str) == "FOA-ETA-24-36":
        rules.add("review_applicant", "bloquea", "El anuncio excluye a quienes recibieron YouthBuild FY 2023.",
                  8, ("youthbuild_award_foa",))
    restart_amendment = active.get("350604")
    if notice.id == "350321" and restart_amendment and rules.value("applicant_type", str) in {
        "city_government", "county_government", "local_government",
    }:
        rules.add("review_applicant", "bloquea", "La enmienda excluye a gobiernos locales de la vía de intermediarios.",
                  1, ("applicant_type",), source=restart_amendment)
    if notice.id == "335820" and rules.value("job_corps_eligible_population", bool) is False:
        rules.add("review_scope", "bloquea", "La formación propuesta debe dirigirse a estudiantes elegibles de Job Corps.",
                  3, ("job_corps_eligible_population",))
        result.checks[-1].citations.append("335820:p10")
    if notice.id == "335352" and rules.value("paid_work_experience", bool) is False:
        rules.add("review_scope", "pendiente", "Reformular la propuesta para ofrecer experiencia laboral remunerada.",
                  21, ("paid_work_experience",))
    if notice.id == "328206" and rules.value("partner_cyber_training", bool) is True:
        if rules.value("applicant_cyber_training", bool) is not True:
            rules.add("review_applicant", "pendiente", "Acreditar la experiencia requerida de la entidad solicitante.",
                      9, ("applicant_cyber_training", "partner_cyber_training"))
    if notice.id == "341733":
        applicant = rules.value("applicant_type", str)
        if applicant in {"for_profit", "individual"}:
            rules.add("review_applicant", "bloquea", "Good Jobs Challenge excluye a personas y entidades con fines de lucro.",
                      19, ("applicant_type",))
        elif applicant == "nonprofit":
            cooperation = rules.value("political_subdivision_cooperation", bool)
            waiver = rules.value("eda_cooperation_waiver", bool)
            if cooperation is not True and waiver is not True:
                rules.add("review_applicant", "pendiente",
                          "Acreditar la cooperación con una subdivisión política estatal o la exención de EDA.",
                          19, ("applicant_type", "political_subdivision_cooperation", "eda_cooperation_waiver"))
    workforce_amendment = active.get("337925")
    if notice.id == "335898" and workforce_amendment and rules.value("saa_required", bool) is True:
        letter = rules.value("saa_letter_present", bool)
        explanation = rules.value("representative_explanation_signed", bool)
        if letter is not True and explanation is not True:
            rules.add("review_documents", "pendiente",
                      "Obtener la carta de la SAA o la explicación firmada por el representante autorizado.",
                      1, ("saa_required", "saa_letter_present", "representative_explanation_signed"),
                      source=workforce_amendment)
    if notice.id == "327445":
        rules.budget(1, 2_227_500, 4)
        result.required_match_usd = 0
        record_budget_result(result, {"request_usd"})
        if rules.value("applicant_type", str) == "nonprofit":
            partner = rules.value("ihe_signed_partner", bool)
            rules.add("review_applicant", "cumple" if partner is True else "pendiente",
                      "La organización sin fines de lucro debe acreditar una asociación con una IHE.",
                      4, ("applicant_type", "ihe_signed_partner"))
    if notice.id == "342581":
        record_budget_result(result, {"request_usd", "match_usd"})
    if notice.id == "301518":
        record_budget_result(result, {"request_usd", "leveraged_usd"})
    return result


def record_budget_result(result: RulesResult, required_checks: set[str]) -> None:
    checks = [check for check in result.checks if check.id in required_checks]
    if {check.id for check in checks} != required_checks:
        return
    checks = list({check.id: check for check in checks}.values())
    cited = list(dict.fromkeys(key for check in checks for key in check.citations))
    pending = any(check.status != "cumple" for check in checks)
    result.checks.append(Check(
        id="review_budget", status="pendiente" if pending else "cumple",
        detail="Ajustar el presupuesto o acreditar los recursos exigidos."
        if pending else "El expediente cubre los límites y recursos del anuncio.",
        citations=cited,
    ))


def needs_investigation(rules: RulesResult) -> bool:
    """Investigar solo cuando las reglas dejan abierta la preparación."""
    return rules.requires_review and rules.recommendation == "preparar"


def deadline_check(as_of, window):
    if as_of > window.closes_on:
        return "bloquea", f"El plazo venció el {window.closes_on}."
    if as_of < window.opens_on:
        return "pendiente", f"La siguiente ventana abre el {window.opens_on}."
    if not window.confirmed:
        return "pendiente", "El anuncio condiciona la reapertura. Confirma la disponibilidad de fondos y la ronda."
    if as_of == window.closes_on:
        return "pendiente", f"Confirmar hora de evaluación. El cierre es {window.time_et} ET."
    return "cumple", f"Plazo vigente a la fecha de evaluación: {window.closes_on}."
