"""Contratos de entrada, evidencia, revisión y aprobación."""
# ##############################################################################
# ##### CONTRATOS · modelos Pydantic compartidos                              #####
# ##############################################################################
# Dossier, Citation, Finding, AgentReview, Report… content_id = sha256 del contenido.

from datetime import date
import hashlib
import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StringConstraints, model_validator

ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "data" / "processed" / "evidence.sqlite3"
PROJECTS = ROOT / "runtime" / "projects.sqlite3"

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=3000)]
Key = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")]
Digest = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
EvidenceId = Annotated[str, StringConstraints(
    pattern=r"^(?:[0-9]+:p[1-9][0-9]{0,4}|exp:[A-Za-z0-9][A-Za-z0-9_-]{0,79}:[0-9]+)$"
)]
Disposition = Literal["descartar", "aclarar", "preparar"]
ReviewTopic = Literal["applicant", "scope", "budget", "documents", "amendment", "other"]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Observation(Record):
    value: StrictBool | StrictInt | Label
    source: Text
    observed_on: date


class Dossier(Record):
    id: Key
    opportunity: Key
    as_of: date
    synthetic: StrictBool
    organization: Label
    project_title: Label
    project_summary: Text
    facts: dict[Key, list[Observation]]
    documents: list[Label] = Field(default_factory=list, max_length=40)


class Citation(Record):
    id: str
    title: str
    available_on: date
    section: str | None = None
    url: str | None = None
    version: str | None = None
    pdf_page: int | None = None
    sha256: Digest | None = None
    retrieved_on: date | None = None
    observed_value: StrictBool | StrictInt | Label | None = None


class Check(Record):
    id: Key
    status: Literal["cumple", "bloquea", "pendiente"]
    detail: Text
    citations: list[str] = Field(default_factory=list)


class Finding(Record):
    detail: Text
    citations: list[str] = Field(min_length=1, max_length=8)


class Task(Record):
    title: Label
    owner: Literal["Desarrollo", "Programa", "Finanzas", "Cumplimiento"]


class Review(Record):
    recommendation: Disposition
    summary: Text
    findings: list[Finding] = Field(max_length=12)
    questions: list[Label] = Field(max_length=16)
    missing_documents: list[Label] = Field(max_length=16)
    tasks: list[Task] = Field(max_length=16)


class BudgetTerms(Record):
    minimum_usd: int | None = Field(default=None, ge=0)
    ceiling_usd: int | None = Field(default=None, ge=1)
    match_basis_points: int = Field(ge=0)
    match_basis: Literal["federal", "total"]
    match_excluded_costs_field: Key | None = None

    @model_validator(mode="after")
    def check_bounds(self):
        if self.minimum_usd is not None and self.ceiling_usd is not None and self.minimum_usd > self.ceiling_usd:
            raise ValueError("El mínimo excede el máximo.")
        if self.match_basis == "total" and self.match_basis_points >= 10_000:
            raise ValueError("La contrapartida sobre el costo total debe ser inferior al 100%.")
        if self.match_excluded_costs_field is not None and self.match_basis != "federal":
            raise ValueError("Los costos excluidos se aplican al monto federal.")
        return self


class QuotedEvidence(Record):
    citation: EvidenceId
    text: str | None = Field(default=None, min_length=16, max_length=450)
    excerpt: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def one_anchor(self):
        if (self.text is None) == (self.excerpt is None):
            raise ValueError("Elige un pasaje recuperado por número o copia su texto literal.")
        return self


class AgentFinding(Finding):
    citations: list[EvidenceId] = Field(min_length=1, max_length=8)
    topic: ReviewTopic = "other"
    status: Literal["cumple", "bloquea", "pendiente", "informa"] = "informa"
    quote: QuotedEvidence | None = None
    budget: BudgetTerms | None = None


MAX_AUDIT_FINDINGS = 24


class AgentReview(Review):
    findings: list[AgentFinding] = Field(max_length=MAX_AUDIT_FINDINGS)


class Report(Review):
    findings: list[Finding] = Field(max_length=MAX_AUDIT_FINDINGS + 4)
    dossier_id: Key
    dossier_sha256: Digest
    organization: Label
    project_title: Label
    synthetic: bool
    opportunity: Key
    opportunity_title: Label
    as_of: date
    notice_id: str | None
    notice_version: str | None
    deadline: date | None
    deadline_time_et: str | None
    request_usd: int | None
    match_usd: int | None
    required_match_usd: int | None
    category: Literal["A", "B"] | None
    ceiling_usd: int | None
    checks: list[Check]
    sources: list[Citation]


def canonical(record: BaseModel) -> str:
    return json.dumps(
        record.model_dump(mode="json"), ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )


def content_id(record: BaseModel) -> str:
    return hashlib.sha256(canonical(record).encode("utf-8")).hexdigest()
