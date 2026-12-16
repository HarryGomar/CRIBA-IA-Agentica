"""Executable conditions from published notices, applied only to retrieved authority."""
# ##############################################################################
# ##### VERIFICADOR · reglas del aviso aplicadas al pasaje citado             #####
# ##############################################################################
# Junta los verificadores (cupos, montos, fechas, roles…) y los ata a la cláusula
# recuperada (bind_clauses). Lo llama compact_agents después de los 3 agentes.

from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from typing import Callable

from .dossier import fact
from .control_ledger import (collecting_entity_limits, education_poverty_rate, explicit_role_prohibitions,
                             individual_award_overlap, professional_staffing, reference_author_eligibility)
from .evidence_controls import branch_limits, compiled_findings, component_limits
from .explicit_thresholds import threshold_findings
from .finance_audit import award_limits, corrected_award_findings, match_requirement
from .models import MAX_AUDIT_FINDINGS, AgentFinding, AgentReview, BudgetTerms, QuotedEvidence
from .operative_constraints import conditions
from .eligibility_terms import schedule_terms
from .research import Research, normalize
from .submission_limits import submission_findings
from .verified_obligations import verified_finance, verified_limits


@dataclass(frozen=True)
class ClauseCheck:
    document: str | None
    phrase: str
    topic: str
    keys: tuple[str, ...]
    assess: Callable
    detail: str | Callable
    terms: BudgetTerms | None = None
    optional: tuple[str, ...] = ()
    submission_deadline: bool = False
    review_conflicts: bool = False


def decision(fits, fixed=False):
    return "cumple" if fits else "bloquea" if fixed else "pendiente"


def bounds(minimum=None, ceiling=None, *, rate=0, basis="federal"):
    return BudgetTerms(minimum_usd=minimum, ceiling_usd=ceiling, match_basis_points=rate, match_basis=basis)


def matches(terms, minimum=0, ceiling=None):
    rate = terms.match_basis_points
    basis = 10_000 if terms.match_basis == "federal" else 10_000 - rate
    return lambda f, day: decision(type(f[0]) is int and type(f[1]) is int and minimum <= f[0] and (ceiling is None or f[0] <= ceiling)
                                   and f[1] * basis >= f[0] * rate)


def award_window(values, deadline):
    ended, active, lineage, _, fixed = values
    if type(active) is not bool or type(lineage) is not bool:
        return None
    eligible = active or (type(ended) is str and within_years(date.fromisoformat(ended), deadline, 7))
    return decision(lineage and eligible, fixed is True)


def within_years(ended: date, deadline: date, years: int) -> bool:
    year = deadline.year - years
    day = min(deadline.day, monthrange(year, deadline.month)[1])
    return date(year, deadline.month, day) <= ended <= deadline


def cohort_requirement(values, *, all_participants=False):
    eligible, total, qualifier, fixed, *adjustments = values
    if type(eligible) is not int or type(total) is not int or not 0 <= eligible <= total or total <= 0:
        return None
    locked = fixed is True and True not in adjustments
    if all_participants:
        return decision(eligible == total and qualifier is True, locked)
    return decision(eligible * 2 >= total, locked)


def coordinator_requirement(values):
    total, staffed, priority, revisable = values
    if priority != 3 or type(total) is not int or type(staffed) is not int or total <= 0 or staffed < 0:
        return None
    return decision(staffed >= total, revisable is False)


def describe_match(values, day):
    request, share = values
    required = (request + 2) // 3
    return f"Con USD {request:,} federales, el 25% del costo total requiere USD {required:,}. Se acreditan USD {share:,}."


def member_service_cost(values, day):
    grant, request, years, unit_cost = values
    if grant != "Cost Reimbursement" or any(type(value) is not int or value <= 0 for value in (request, years, unit_cost)):
        return None
    return decision(request == unit_cost * years and request <= 25_000 * years)


NURSING_MATCH = bounds(rate=2000)
SCALING_MATCH = bounds(rate=1500)
EDA_MATCH = bounds(rate=5000, basis="total")
EPA_PROJECT_MATCH = bounds(rate=2500, basis="total")
SHARED_FACTS = {
    "sam_active", "applicant_type", "grant_track", "grant_type", "track", "absolute_priority",
    "request_usd", "match_usd", "budget_revisable", "student_participants", "schoolwide_eligible_schools",
}
BASE_BUDGET_FACTS = {"request_usd", "match_usd", "budget_revisable", "grant_track", "grant_type", "absolute_priority"}


# The document id selects a published version. The clause, applicability and dated inputs must all match.
CLAUSES = (
    ClauseCheck(None, "You must limit the narrative for Planning applications to ten single-spaced pages; limit the narrative "
                      "for Implementation applications to fifteen single-spaced pages.",
                "documents", ("grant_track", "narrative_pages"),
                lambda f, day: decision(f[1] <= {"planning": 10, "implementation": 15}[normalize(f[0])], f[2] is True)
                if normalize(f[0]) in {"planning", "implementation"} else None,
                "La narrativa de {0} registra {1} páginas. Se comprobó el máximo de esta modalidad.",
                optional=("application_evidence_fixed",), review_conflicts=True),
    ClauseCheck(None, "The project director(s) may not serve as the institutional grant administrator.",
                "applicant", ("project_director_is_institutional_grant_administrator",
                              "institutional_grant_administrator_identified"),
                lambda f, day: decision(f[0] is False and f[1] is True, f[2] is True),
                "Administración institucional acreditada: {1}. Coincide con la dirección del proyecto: {0}.",
                optional=("pi_assignment_fixed",), review_conflicts=True),
    ClauseCheck(None, "written and published a nonfiction book with a university press or trade press; OR • "
                      "written and published at least three nonfiction articles or essays in general-interest publications "
                      "that reach a large national or international audience.",
                "applicant", ("qualifying_nonfiction_book_published",
                              "qualifying_general_interest_nonfiction_articles_published_count", "publications_listed_on_resume"),
                lambda f, day: decision((f[0] is True or f[1] >= 3) and f[2] is True, f[3] is True),
                "Publicación previa admisible: libro {0}, artículos {1}, constancia en el currículum {2}.",
                optional=("pi_assignment_fixed",), review_conflicts=True),
    ClauseCheck(None, "May not have previously been a principal investigator or co-principal investigator of an NSF award "
                      "(other than a graduate research fellowship or an award in support of a conference or workshop);",
                "applicant", ("prior_nsf_pi_or_copi_award", "prior_nsf_award_is_grad_fellowship_or_conference"),
                lambda f, day: decision(f[0] is False or f[1] is True, f[2] is True),
                "Premio anterior con función de investigación principal: {0}. Excepción verificada: {1}.",
                optional=("pi_assignment_fixed",), review_conflicts=True),
    ClauseCheck(None, "A PI or co-PI of an active INCLUDES Alliance may not be a PI or co-PI on a proposal under this "
                      "solicitation, if the Alliance would still be active at the start of the new award. "
                      "This limit does not include conference proposals.",
                "applicant", ("active_includes_alliance_pi_or_co_pi", "prior_alliance_still_active_at_new_award_start",
                              "is_conference_proposal"),
                lambda f, day: decision(not (f[0] is True and f[1] is True and f[2] is False), f[3] is True),
                "Función en la alianza actual: {0}. Traslape al inicio: {1}. La propuesta es de conferencia: {2}.",
                optional=("pi_assignment_fixed",), review_conflicts=True),
    ClauseCheck(None, "Landmarks workshops designed for K-12 educators must include two separate sessions of five to seven "
                      "days each for two different groups of participants (week one and week two).",
                "scope", ("grant_track", "workshop_sessions", "workshop_session_days", "distinct_workshop_participant_groups"),
                lambda f, day: decision(f[1] == 2 and 5 <= f[2] <= 7 and f[3] is True, f[4] is True)
                if "k-12" in normalize(f[0]) else None,
                "El proyecto K-12 registra {1} sesiones de {2} días. Grupos distintos: {3}.",
                optional=("project_design_fixed",), review_conflicts=True),
    ClauseCheck(None, "Attachment 2: History of awards (conditionally required) If the project has received previous "
                      "support from any federal or nonfederal sources, including NEH, list the sources, dates, and amounts of these funds.",
                "documents", ("prior_project_support_received", "award_history_uploaded"),
                lambda f, day: decision(f[0] is False or f[1] is True, f[2] is True),
                "Apoyo anterior para el proyecto: {0}. Historial de fondos adjunto: {1}.",
                optional=("application_evidence_fixed",), review_conflicts=True),
    ClauseCheck(None, "Network Connector and Design and Development Launch Pilot proposals must include a letter of "
                      "collaboration from a leader of major partnering projects or organizations.",
                "documents", ("grant_track", "major_partner_leader_collaboration_letter_uploaded"),
                lambda f, day: decision(f[1] is True, f[2] is True) if normalize(f[0]) in
                {"network connector", "design and development launch pilot"} else None,
                "La modalidad {0} exige la carta del responsable del socio principal. Constancia: {1}.",
                optional=("application_evidence_fixed",), review_conflicts=True),
    ClauseCheck(None, "If more than one host institution is identified, one must be designated as the primary host institution.",
                "scope", ("host_institutions_count", "primary_host_institution_designated"),
                lambda f, day: decision(f[0] <= 1 or f[1] is True, f[2] is True),
                "Número de sedes: {0}. Designación de sede principal: {1}.",
                optional=("project_design_fixed",), review_conflicts=True),
    ClauseCheck(None, "must have had an NSF award that ended no more than seven (7) years prior to the full proposal deadline date or be a current NSF award recipient.",
                "applicant", ("nsf_award_end_date", "active_nsf_award", "qualifying_nsf_lineage", "grant_track"), award_window,
                lambda values, deadline: (f"El plazo de referencia es {deadline.isoformat()}. El premio previo terminó el "
                                          f"{values[0]}. Vigencia actual: {values[1]}. Vínculo de investigación: {values[2]}."),
                optional=("project_lineage_fixed",), submission_deadline=True),
    ClauseCheck(None, "at least half of the student participants must be recruited from academic institutions where research opportunities in STEM are limited",
                "scope", ("limited_research_students", "student_participants", "grant_track"),
                lambda f, day: cohort_requirement(f) if f[2] == "REU Site" else None,
                "El expediente acredita {0} de {1} estudiantes de instituciones con oportunidades limitadas. El mínimo es la mitad.",
                optional=("participant_roster_fixed", "participant_roster_revisable")),
    ClauseCheck(None, "Undergraduate student participants in either REU Sites or REU Supplements must be U.S. citizens, U.S. nationals, or U.S. permanent residents.",
                "scope", ("eligible_residency_students", "student_participants", "students_are_undergraduates"),
                lambda f, day: cohort_requirement(f, all_participants=True),
                "El expediente acredita residencia admisible para {0} de {1} estudiantes. Constancia de licenciatura: {2}.",
                optional=("participant_roster_fixed",)),
    ClauseCheck("329319", "must propose to serve a minimum of two or more full-service community schools eligible for a schoolwide program",
                "scope", ("schoolwide_eligible_schools", "absolute_priority"),
                lambda f, day: decision(f[0] >= 2, f[2] is True) if f[1] == 3 else None,
                "La prioridad absoluta 3 exige dos escuelas elegibles. El expediente acredita {0}.",
                optional=("school_roster_fixed",)),
    ClauseCheck("329319", "has a full-time coordinator of pipeline services at such school",
                "scope", ("schoolwide_eligible_schools", "full_time_site_coordinators", "absolute_priority"),
                lambda f, day: coordinator_requirement(f),
                "Se acredita coordinación de tiempo completo en {1} de {0} escuelas.",
                optional=("coordinator_roster_revisable",)),
    ClauseCheck("329319", "applicant shall provide matching funds through non- Federal contributions, either in cash or in-kind donations.",
                "budget", ("nonfederal_in_kind_documented", "match_usd"),
                lambda f, day: decision(f[0] is True and type(f[1]) is int and f[1] > 0),
                "Constancia del aporte local en especie: {0}. Importe acreditado: USD {1:,}."),
    ClauseCheck("283153", "a minimum of 25% of the total project amount", "budget", ("request_usd", "match_usd"),
                matches(EPA_PROJECT_MATCH), describe_match, EPA_PROJECT_MATCH),
    ClauseCheck("283153", "required to award exactly 25% (no more and no less) of the funds received from EPA to eligible subrecipients",
                "budget", ("request_usd", "qualifying_subawards_usd", "qualified_subrecipients"),
                lambda f, day: decision(type(f[0]) is int and type(f[1]) is int and f[0] > 0 and f[1] * 4 == f[0] and f[2] is True),
                "Subadjudicaciones por USD {1:,} de USD {0:,} federales. Elegibilidad de los receptores acreditada: {2}."),
    ClauseCheck("279169", "The qualifying partnership agreement must be signed by both parties",
                "documents", ("government_cbo_agreement_signed", "applicant_type", "grant_track"),
                lambda f, day: decision(f[0] is True) if f[2] in {"local_government", "state_government", "tribal_government"} else None,
                "El acuerdo de la modalidad {2} tiene ambas firmas acreditadas: {0}."),
    ClauseCheck("279169", "a qualifying partnership must include a subaward agreement from the direct recipient of EPA funds to the partnering CBO(s).",
                "documents", ("planned_cbo_subaward", "government_cbo_agreement_signed", "cbo_letter_signed", "grant_track"),
                lambda f, day: decision(f[0] is True) if f[3] in {"local_government", "state_government", "tribal_government"} else None,
                "La entidad comunitaria figura como subadjudicataria: {0}. Convenio: {1}. Carta de la entidad: {2}."),
    ClauseCheck("350649", "new applicants can apply for Cost Reimbursement, Education Award Program (EAP), and Professional Corps grants but cannot apply for Full Cost Fixed Amount grants.",
                "applicant", ("new_americorps_applicant", "grant_type"),
                lambda f, day: decision(False, f[2] is True) if f[:2] == (True, "Full Cost Fixed Amount") else None,
                "La constancia identifica una primera solicitud bajo Full Cost Fixed Amount.",
                optional=("grant_type_fixed",)),
    ClauseCheck("350649", "tribal organizations that are controlled, authorized, or chartered by Federally recognized Indian Tribes are also eligible",
                "applicant", ("applicant_type", "eligible_tribal_sponsor"),
                lambda f, day: decision(False, f[2] is True) if f[:2] == ("private_nonprofit_without_tribal_authority", False) else None,
                "La organización privada carece de control, autorización o carta constitutiva de una tribu reconocida.",
                optional=("fiscal_lead_fixed",)),
    ClauseCheck("350649", "Cost Reimbursement grants must include the living allowance in the budget",
                "budget", ("grant_type", "living_allowance_budgeted"),
                lambda f, day: decision(f[1] is True) if f[0] == "Cost Reimbursement" else None,
                "La modalidad Cost Reimbursement exige presupuestar la manutención. Partida documentada: {1}."),
    ClauseCheck("350649", "Match requirements are waived for this funding opportunity.",
                "budget", ("grant_type", "request_usd", "match_usd"),
                lambda f, day: matches(bounds())(f[1:], day) if f[0] == "Cost Reimbursement" else None,
                "La dispensa se aplica a Cost Reimbursement. La aportación obligatoria es USD 0.", bounds()),
    ClauseCheck("350649", "Table: Maximum Cost per MSY Grant Program Maximum Native Nations Program (cost reimbursement) $25,000",
                "budget", ("grant_type", "request_usd", "member_service_years", "federal_cost_per_msy_usd"), member_service_cost,
                "La solicitud de USD {1:,} cubre {2} años de servicio a USD {3:,} por año de servicio. El límite es USD 25,000 por MSY."),
    ClauseCheck("23538", "PFI-TT projects will be funded for up to $550,000 for 18-24 months per award",
                "budget", ("grant_track", "request_usd", "project_months"),
                lambda f, day: decision(f[1] <= 550_000 and 18 <= f[2] <= 24) if f[0] == "PFI-TT" else None,
                "La petición PFI-TT es de USD {1:,} por {2} meses. La modalidad admite hasta USD 550,000 durante 18 a 24 meses.",
                optional=("budget_revisable",)),
    ClauseCheck("23538", "Cost Sharing Requirements: Inclusion of voluntary committed cost sharing is prohibited.",
                "budget", ("request_usd", "match_usd"), lambda f, day: decision(f[0] > 0 and f[1] == 0),
                "La convocatoria prohíbe comprometer contrapartida voluntaria. Se registran USD {1:,} de aporte.", bounds()),
    ClauseCheck("23601", "Cost Sharing Requirements: Inclusion of voluntary committed cost sharing is prohibited.",
                "budget", ("request_usd", "match_usd"), lambda f, day: decision(f[0] > 0 and f[1] == 0),
                "La convocatoria prohíbe comprometer contrapartida voluntaria. Se registran USD {1:,} de aporte.", bounds()),
    ClauseCheck("23601", "Recovery of indirect costs (F&A) is prohibited on Participant Support Costs in REU Site proposals",
                "budget", ("grant_track", "participant_support_indirect_usd"),
                lambda f, day: decision(f[1] == 0) if f[0] == "REU Site" else None,
                "El aviso excluye los indirectos del apoyo a participantes. El expediente asigna USD {1:,} a indirectos en ese renglón."),
    ClauseCheck("291405", "State workforce agencies must subgrant to one or more local workforce development boards", "applicant",
                ("applicant_type", "local_wdb_subgrants"), lambda f, day: decision(f[1] >= 1) if f[0] == "state_workforce_agency" else None,
                "La agencia estatal documentó {1} juntas locales como subadjudicatarias."),
    ClauseCheck("291405", "Eligible applicants for the Support to Communities grant funds are State workforce agencies", "applicant",
                ("applicant_type", "fiscal_lead_fixed"),
                lambda f, day: decision(f[0] in {"state_workforce_agency", "outlying_area", "tribal_government", "tribal_organization"}, f[1] is True),
                "La entidad líder registrada es {0}. El expediente confirma si puede modificarse esa designación: {1}."),
    ClauseCheck("291405", "This program does not require cost sharing or matching funds", "budget", ("request_usd", "match_usd"),
                matches(bounds()), "La convocatoria permite contrapartida de USD 0. El expediente registra USD {1:,}.", bounds()),
    ClauseCheck("291405", "may use up to 10 percent of grant funds for these services", "budget",
                ("request_usd", "treatment_recovery_usd", "applicant_type", "personally_affected_workers"),
                lambda f, day: decision(10 * f[1] <= f[0]) if f[2:] == ("state_workforce_agency", True) and f[0] > 0 else None,
                "La partida documenta USD {1:,} de USD {0:,}. El tope aplicable a la agencia estatal es 10%."),
    ClauseCheck("301362", "applicants must provide signed documentation of commitments", "documents", ("hiring_employer_signatures",),
                lambda f, day: "cumple" if f[0] >= 2 else None, "Se acreditaron {0} compromisos de contratación firmados."),
    ClauseCheck("301362", "A minimum of two (2) employer partners who are committed to hiring", "documents",
                ("hiring_employer_signatures", "employer_association_represents_two"),
                lambda f, day: decision(f[0] >= 2 or f[1] is True),
                "El expediente acredita {0} compromisos de empleadores. Asociación que cubre dos: {1}."),
    ClauseCheck("301362", "must be at least 17 years old and not currently enrolled in secondary school", "scope",
                ("oldest_age", "enrolled_in_secondary_school", "fixed_participant_population"),
                lambda f, day: decision(f[0] >= 17 and f[1] is False, f[2] is True) if f[0] < 17 or f[1] is True else None,
                "La mayor edad registrada es {0}. Matrícula en secundaria: {1}. Cohorte fija: {2}."),
    ClauseCheck("301362", "the applicant must include the SAA as a partner", "documents",
                ("proposes_rap", "recognized_saa_state", "saa_mou_signed"),
                lambda f, day: decision(f[2] is True) if f[:2] == (True, True) else None,
                "La propuesta de aprendizaje registrado requiere acreditar a la agencia estatal asociada. Convenio firmado: {2}."),
    ClauseCheck("321369", "equal to 20 percent of the total Federal share of costs", "budget", ("request_usd", "match_usd"),
                matches(NURSING_MATCH), "La contrapartida es 20% de USD {0:,} federales. Las constancias acreditan USD {1:,}.", NURSING_MATCH),
    ClauseCheck("322103", "Eligible lead applicants include nonprofit healthcare organizations", "applicant",
                ("applicant_type", "fiscal_lead_fixed"),
                lambda f, day: decision(False, f[1] is True) if f[0] == "for_profit_investment_holding" else None,
                "El aviso admite organizaciones de salud sin fines de lucro como líderes. El operador aquí es un holding de inversión."),
    ClauseCheck("322103", "education/training providers including community colleges", "applicant", ("applicant_type",),
                lambda f, day: "cumple" if f[0] == "public_community_college" else None,
                "La enmienda incluye a los colegios comunitarios entre los proveedores de educación que pueden liderar."),
    ClauseCheck("321369", "applicants must provide signed documentation of commitments", "documents",
                ("employer_count_signed", "education_partner_signed", "worker_partner_signed", "wioa_partner_signed"),
                lambda f, day: decision(f[0] >= 4 and all(value is True for value in f[1:])),
                "El expediente acredita {0} compromisos de empleadores y firmas de los socios de educación, trabajadores y empleo."),
    ClauseCheck("321369", "Applications that include both training tracks will be considered nonresponsive", "scope",
                ("nursing_track", "project_design_fixed"),
                lambda f, day: decision(False, f[1] is True) if f[0] == "both_nursing_training_tracks" else None,
                "El diseño incluye las dos vías de capacitación y la convocatoria exige escoger una."),
    ClauseCheck("339332", "The Development Track grants are not required to provide matching funds", "budget",
                ("infrastructure_track", "request_usd", "match_usd"),
                lambda f, day: "cumple" if f[0] == "development" and f[1] > 0 else None,
                "Development admite USD 0 de contrapartida obligatoria. El expediente registra USD {2:,}.", bounds()),
    ClauseCheck("339332", "contribute 15 percent of the total requested funds", "budget",
                ("infrastructure_track", "request_usd", "match_usd"),
                lambda f, day: matches(SCALING_MATCH)(f[1:], day) if f[0] == "scaling" else None,
                "Scaling exige 15% de USD {1:,} solicitados. La aportación documentada es USD {2:,}.", SCALING_MATCH),
    ClauseCheck("339332", "are not eligible to apply for the second round of funding as a lead applicant", "applicant",
                ("round_one_lead_award", "submission_round", "fiscal_lead_fixed"),
                lambda f, day: decision(False, f[2] is True) if f[:2] == (True, 2) else None,
                "La entidad recibió la subvención como líder en la primera ronda y busca liderar la segunda."),
    ClauseCheck("351241", "continuously received less than $100,000 since October 18, 2016", "applicant",
                ("incumbent_grantee", "received_below_100000_continuously_since_20161018", "formula_combined_usd"),
                lambda f, day: "cumple" if f[:2] == (True, True) else None,
                "El historial documentado acredita la excepción de continuidad para beneficiarios existentes."),
    ClauseCheck("351241", "would receive at least $100,000 under the funding formula", "applicant",
                ("incumbent_grantee", "formula_combined_usd", "applies_public_law_102_477"),
                lambda f, day: decision(f[1] >= 100_000) if f[0] is False and f[2] is False else None,
                "La fórmula de la entidad nueva arroja USD {1:,} contra el mínimo de USD 100,000. Debe acreditarse el área aplicable."),
    ClauseCheck("351241", "other than institutions of higher education", "applicant",
                ("applicant_type", "fiscal_lead_fixed", "qualifies_as_tribal_organization"),
                lambda f, day: decision(False, f[1] is True) if f[0] == "nonprofit_institution_of_higher_education" and f[2] is False else None,
                "La universidad no reúne la categoría tribal ni el tipo de organización sin fines de lucro que admite el aviso."),
    ClauseCheck("350951", "Grantor Verification Letter (include if the chart is not signed by the Grantor)", "documents",
                ("past_performance_applicable", "grantor_signed_performance_chart", "grantor_verification_letter_signed"),
                lambda f, day: decision(f[1] is True or f[2] is True) if f[0] is True else None,
                "Firma del cuadro: {1}. Carta de verificación firmada: {2}. El requisito se cumple con cualquiera de las dos."),
    ClauseCheck("327137", "matching non-federal share of at least 50 percent of the total project cost", "budget",
                ("request_usd", "match_usd", "nonfederal_match_verified"),
                lambda f, day: matches(EDA_MATCH)(f[:2], day) if f[2] is True else "pendiente",
                "El presupuesto solicita USD {0:,} federales y acredita USD {1:,} de contrapartida. Aplica una proporción de uno a uno.", EDA_MATCH),
    ClauseCheck("327137", "final reporting requirements, are completed and submitted to EDA prior to November 1, 2023", "applicant",
                ("prior_stem_award_active", "prior_report_completion", "prior_completion_fixed"),
                lambda f, day: decision(date.fromisoformat(f[1]) < date(2023, 11, 1), f[2] is True) if f[0] is True else None,
                "La adjudicación anterior acredita como fecha de cierre {1}. El límite para terminar es el 1 de noviembre de 2023."),
    ClauseCheck("23510", "Level 1 projects have a maximum award of $400,000", "budget", ("iuse_track", "request_usd"),
                lambda f, day: decision(f[1] <= 400_000) if f[0] == "esl_level_1" else None,
                "Para ESL Level 1, la solicitud de USD {1:,} se coteja con el tope de USD 400,000.", bounds(ceiling=400_000)),
    ClauseCheck("23510", "no more than three IUSE: EDU proposals submitted during the period of October 1 through September 30", "applicant",
                ("pi_other_submissions_fiscal_year", "pi_assignment_fixed"), lambda f, day: decision(f[0] < 3, f[1] is True),
                "La persona investigadora ya tiene {0} solicitudes este año fiscal. La solicitud actual suma una."),
    ClauseCheck("23510", "An individual may serve as PI or co-PI on no more than three IUSE: EDU proposals", "applicant",
                ("pi_other_submissions_fiscal_year",), lambda f, day: "cumple" if 0 <= f[0] < 3 else None,
                "La persona investigadora tiene {0} solicitudes previas este año fiscal. Con la actual queda dentro del límite."),
    ClauseCheck("23510", "The maximum award size is $200,000 for a single institution proposal", "budget",
                ("iuse_track", "institution_count", "request_usd"),
                lambda f, day: decision(f[2] <= 200_000) if f[:2] == ("ict_capacity_building", 1) else None,
                "La propuesta de capacitación institucional de una entidad solicita USD {2:,}. El máximo es USD 200,000.", bounds(ceiling=200_000)),
    ClauseCheck("24503", "for a duration of at least six weeks during the summer", "scope",
                ("project_type", "summer_research_weeks"), lambda f, day: decision(f[1] >= 6) if f[0] == "ret_site" else None,
                "El sitio RET documenta {1} semanas de investigación de verano."),
    ClauseCheck("24503", "may not exceed $600,000 for up to three years, for up to $200,000 per year", "budget",
                ("request_usd", "peak_annual_request_usd", "project_years", "project_type"),
                lambda f, day: decision(f[0] <= 600_000 and f[1] <= 200_000 and f[2] <= 3) if f[3] == "ret_site" else None,
                "Monto total de USD {0:,}, pico anual de USD {1:,} y duración de {2} años.", bounds(ceiling=600_000)),
    ClauseCheck("24503", "The PI must be a full-time Engineering and/or Computer Science faculty member", "applicant",
                ("pi_full_time", "pi_assignment_fixed"), lambda f, day: decision(f[0] is True, f[1] is True),
                "Nombramiento de tiempo completo: {0}. Designación fija: {1}."),
    ClauseCheck("24503", "The PI must be a full-time Engineering and/or Computer Science faculty member", "applicant",
                ("pi_full_time", "submitting_department", "pi_primary_job"),
                lambda f, day: "cumple" if f[0] is True and f[1] in {"engineering", "computer science"} and f[2] == "research and teaching" else None,
                "El investigador pertenece a {1} y documenta un nombramiento de tiempo completo para {2}."),
    ClauseCheck("24503", "The PI, Co-PI, and main project personnel cannot be the evaluator", "documents",
                ("evaluator_is_key_personnel", "external_evaluator_identified"), lambda f, day: decision(f == (False, True)),
                "El plan identifica evaluador externo: {1}. La persona propuesta pertenece al equipo principal: {0}."),
    ClauseCheck("23586", "The cost sharing requirement for Track 2 and Track 3 is waived for proposals submitted through August 2026", "budget",
                ("track", "match_usd", "requests_voluntary_cost_share"),
                lambda f, day: decision(f[1] == 0 and f[2] is False) if f[0] in {2, 3} and day <= date(2026, 8, 31) else None,
                "La dispensa vigente para Track {0} fija el monto obligatorio en cero.", bounds()),
    ClauseCheck("23586", "at least one nonprofit organization that has a demonstrated capacity to provide expertise or support", "documents",
                ("track", "nonprofit_partner_committed"), lambda f, day: decision(f[1] is True) if f[0] in {2, 3} else None,
                "Al menos un socio sin fines de lucro debe comprometerse. Compromiso acreditado: {1}."),
    ClauseCheck("23586", "Scholarship recipients must be undergraduate students who have attained at least junior status", "scope",
                ("track", "academic_year_at_award", "fixed_participant_population"),
                lambda f, day: decision(f[1] >= 3, f[2] is True) if f[0] == 1 else None,
                "El expediente propone becarios de año {1} al otorgamiento. La cohorte está fijada: {2}."),
    ClauseCheck("23586", "at least one education faculty member from an education department or equivalent", "applicant",
                ("track", "education_faculty_on_pi_team", "pi_assignment_fixed"),
                lambda f, day: decision(f[1] is True, f[2] is True) if f[0] in {1, 2, 3} else None,
                "Integrante de facultad de educación en el equipo investigador: {1}. Asignación fija: {2}."),
)


def clause_findings(research: Research, passages: dict[str, list[str]], *, authority_audit: bool = False) -> list[AgentFinding]:
    """Bind a governing passage to exactly the confirmed observations used to evaluate it."""
    found = []
    documents = {page.split(":p")[0] for page in passages}
    for rule in CLAUSES:
        if rule.document is not None and rule.document not in documents:
            continue
        records = [fact(research.case, key) for key in rule.keys]
        if any(not record["observations"] for record in records):
            continue
        optional = [fact(research.case, key) for key in rule.optional]
        conflicts = any(record["status"] == "contradictorio" for record in [*records, *optional])
        if conflicts and not rule.review_conflicts:
            continue
        records.extend(optional)
        values = tuple(record["value"] for record in records)
        refs = [entry["citation"]["id"] for record in records for entry in record["observations"]]
        if len(refs) > 7:
            continue
        reference_day = research.case.as_of
        if rule.submission_deadline:
            _, window = research.opportunity.deadline_at(reference_day)
            if not window:
                continue
            reference_day = window.closes_on
        try:
            if conflicts:
                status = "pendiente"
                detail = "Conciliar las constancias contradictorias que determinan el requisito citado."
            else:
                status = rule.assess(values, reference_day)
                detail = rule.detail(values, reference_day) if callable(rule.detail) else rule.detail.format(*values)
        except (TypeError, ValueError):
            continue
        if not status:
            continue
        phrase = normalize(rule.phrase)
        source = next((page for page, texts in passages.items() if (rule.document is None or page.split(":p")[0] == rule.document)
                       and any(phrase in normalize(text) for text in texts)
                       and research.verified_quote(page, rule.phrase, governing=True)), None)
        if source:
            found.append(AgentFinding(topic=rule.topic, status=status, detail=detail,
                                      quote=QuotedEvidence(citation=source, text=rule.phrase),
                                      citations=[source, *refs], budget=rule.terms))
    longest = {page: max(texts, key=len) for page, texts in passages.items() if texts}
    checked_authority = [*verified_finance(research, longest), *verified_limits(research, longest),
                         *submission_findings(research, longest), *threshold_findings(research, longest)] if authority_audit else []
    computed = [*checked_authority, *compiled_findings(research, passages), *explicit_role_prohibitions(research, longest),
                *collecting_entity_limits(research, longest), *professional_staffing(research, longest),
                *education_poverty_rate(research, longest), *individual_award_overlap(research, longest),
                *reference_author_eligibility(research, longest), *conditions(research, passages),
                *schedule_terms(research, passages), *corrected_award_findings(research, set(passages))]
    existing = {(item.topic, normalize(item.quote.text), tuple(item.citations[1:])) for item in computed}
    return [*computed, *(item for item in found
                         if (item.topic, normalize(item.quote.text), tuple(item.citations[1:])) not in existing)]


def bind_clauses(research: Research, review: AgentReview, passages: dict[str, list[str]],
                 *, observed_excerpts: dict[tuple[str, int], str] | None = None,
                 certified: list[AgentFinding] | None = None) -> tuple[AgentReview, list[dict]]:
    if certified is None:
        certified = clause_findings(research, passages)
    if not certified:
        return review, []

    def fact_keys(item):
        return {key.split(":")[1] for key in item.citations if key.startswith("exp:") and not key.endswith(":0")}

    def quote_text(item):
        if not item.quote:
            return ""
        if item.quote.excerpt:
            return (observed_excerpts or {}).get((item.quote.citation, item.quote.excerpt), "")
        return item.quote.text or ""

    retained = []
    for old in review.findings:
        peers = [item for item in certified if item.topic == old.topic]
        literal = quote_text(old)
        keys = fact_keys(old)
        material = keys - SHARED_FACTS
        if old.status == "cumple" and old.quote and any(
            item.status in {"bloquea", "pendiente"}
            and item.quote.citation.split(":p")[0] == old.quote.citation.split(":p")[0]
            and (normalize(item.quote.text) in normalize(literal) or (material and material <= fact_keys(item)))
            for item in peers
        ):
            continue
        if old.topic == "budget" and any(item.budget is not None for item in peers):
            explicit_bound = award_limits(literal) or component_limits(literal) or any(
                branch_limits(literal, lambda key: fact(research.case, key)["value"]),
            )
            matching = match_requirement(literal) is not None or "match_usd" in keys and keys <= BASE_BUDGET_FACTS
            if (old.budget is not None or old.status == "pendiente") and matching and not explicit_bound:
                continue
            if old.budget is not None:
                # Keep a separately sourced award bound and replace the draft's matching assumptions.
                old = old.model_copy(update={"budget": None})
        if old.status != "cumple":
            correction = [item for item in peers if item.status != old.status]
            supported = set().union(*(fact_keys(item) for item in correction))
            normalized = normalize(literal)
            same_clause = old.quote and any(
                item.quote.citation.split(":p")[0] == old.quote.citation.split(":p")[0]
                and (normalize(item.quote.text) in normalized
                     or len(normalized) >= 40 and normalized in normalize(item.quote.text))
                for item in correction
            )
            unsupported_class_exclusion = (
                old.topic == "applicant" and material <= {"fiscal_lead_fixed"} and "applicant_type" in keys and old.quote
                and any(item.status == "cumple" and "applicant_type" in fact_keys(item)
                        and item.quote.citation.split(":p")[0] == old.quote.citation.split(":p")[0]
                        for item in correction)
            )
            if same_clause or (material and material <= supported) or unsupported_class_exclusion:
                continue
            if old.quote and material and any(
                item.topic != old.topic and material <= fact_keys(item)
                and item.quote.citation.split(":p")[0] == old.quote.citation.split(":p")[0]
                for item in certified
            ):
                # A misfiled assertion about the same dated facts belongs under its actual rule.
                continue
        retained.append(old)
    coverage = {item.topic for item in certified}
    retained.sort(key=lambda item: (item.topic in coverage, item.status == "cumple"))
    # Keep distinct proofs of binding conditions, including the ones the dossier already satisfies.
    merged = sorted([*certified, *retained], key=lambda item: item.status == "cumple")[:MAX_AUDIT_FINDINGS]
    primary = min(certified, key=lambda item: ("bloquea", "pendiente", "cumple").index(item.status))
    corrected = review.model_copy(update={"findings": merged, "recommendation": "preparar", "summary": primary.detail})
    receipt = [{"agent": "validacion", "topic": item.topic, "status": item.status, "detail": item.detail,
                "citations": item.citations} for item in certified]
    return corrected, receipt
