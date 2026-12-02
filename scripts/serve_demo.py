"""Mesa de revisión local para expedientes sintéticos y dictámenes de Grants."""

import argparse
from collections import OrderedDict
import hmac
import json
import os
from pathlib import Path
from secrets import token_urlsafe
from threading import Lock
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

from grants.cli import run_review
from grants.corpus import Corpus, PAGE_ID
from grants.gemini_connection import RequestPacer
from grants.models import Digest, Dossier, ROOT, content_id
from grants.projects import Draft, create_project, list_projects, require_approvable
from grants.research import PROJECT_DOCUMENTS, PROJECT_EVIDENCE, Research


RECORDED = {
    "aba2-unsigned-explanation": "aba-team.json",
    "hhs-before-revision": "hhs-approved-draft.json",
    "saef-competitive-after-extension": "team-saef.json",
    "worc-rural-consortium": "worc-revalidated.json",
}
SINGLE_RECORDS = {"aba2-unsigned-explanation": "aba-single.json"}


class ReviewRequest(BaseModel):
    case: str = Field(max_length=100)
    mode: Literal["fixed", "triage", "single", "team", "recorded", "recorded_single", "benchmark"]


class ApprovalRequest(BaseModel):
    digest: Digest
    approved_by: str = Field(min_length=1, max_length=100)
    confirmed: Literal[True]


def create_app(db: Path, model: str, rpm: int) -> FastAPI:
    app = FastAPI(title="Grants", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    token = token_urlsafe(32)
    pacer = RequestPacer(rpm)
    corpus = Corpus()
    receipts = ROOT / "benchmark" / "evidence"
    evaluation = json.loads((receipts / "triage-live-evidence-gate.json").read_bytes())
    fixed = json.loads((receipts / "grants-demo-benchmark.json").read_bytes())["mode_results"]["fixed"]
    scored = {row["id"]: row for row in evaluation["cases"] if row["report"] is not None}
    baseline = {row["id"]: row for row in fixed["cases"]}
    coverage = json.loads((ROOT / "benchmark" / "coverage.json").read_bytes())["cases"]
    dossier_home = ROOT / "data" / "synthetic" / "generated"
    dossiers = {key: dossier_home / f"{key}.json" for key in coverage}
    cases = {key: Dossier.model_validate_json(path.read_bytes()) for key, path in dossiers.items()}
    if any(not case.synthetic for case in cases.values()):
        raise ValueError("La mesa de demo solo admite los expedientes sintéticos del benchmark.")
    drafts: OrderedDict[str, Draft] = OrderedDict()
    drafts_lock = Lock()
    review_lock = Lock()

    def require_browser(x_grants_session: str = Header(default="")) -> None:
        if not hmac.compare_digest(x_grants_session, token):
            raise HTTPException(403, "Abre la mesa de Grants en esta sesión.")

    def dossier_path(key: str) -> Path:
        if key not in dossiers:
            raise HTTPException(404, "Expediente desconocido.")
        return dossiers[key]

    @app.get("/", response_class=HTMLResponse)
    def home():
        return HTMLResponse((ROOT / "docs" / "demo" / "index.html").read_text(encoding="utf-8")
                            .replace("__GRANTS_SESSION__", token), headers={"Cache-Control": "no-store"})

    @app.get("/api/cases", dependencies=[Depends(require_browser)])
    def list_cases():
        return [{"id": key, "title": case.project_title, "organization": case.organization,
                 "as_of": case.as_of, "opportunity": case.opportunity,
                 "recorded": key in RECORDED and (receipts / RECORDED[key]).exists(),
                 "recorded_single": key in SINGLE_RECORDS and (receipts / SINGLE_RECORDS[key]).exists()}
                for key, case in cases.items()]

    @app.get("/api/evaluation", dependencies=[Depends(require_browser)])
    def eval_results():
        return {"summary": evaluation["summary"], "baseline": fixed["summary"], "cases": [
            {"id": key, "program": row["report"]["opportunity"],
             "fixed": baseline[key]["report"]["recommendation"], "recommendation": row["report"]["recommendation"],
             "expected": row["expected_disposition"], "passed": row["passed"], "route": row["route"],
             "missing_citations": row["missing_citations"], "missing_checks": row["missing_checks"],
             "invalid_citations": row["invalid_citation_ids"]}
            for key, row in scored.items()
        ]}

    @app.post("/api/reviews", dependencies=[Depends(require_browser)])
    def review(body: ReviewRequest):
        path = dossier_path(body.case)
        if not review_lock.acquire(blocking=False):
            raise HTTPException(409, "Hay una revisión en curso. Intenta de nuevo cuando termine.")
        try:
            if body.mode in {"recorded", "recorded_single"}:
                recordings = SINGLE_RECORDS if body.mode == "recorded_single" else RECORDED
                filename = recordings.get(body.case)
                if filename is None or not (receipts / filename).exists():
                    raise HTTPException(404, "Este expediente carece de una ejecución de demo guardada.")
                saved = json.loads((receipts / filename).read_bytes())
                draft = Draft.model_validate(saved["draft"])
                metrics = {**saved["metrics"], "recorded": True}
            elif body.mode == "benchmark":
                row = scored.get(body.case)
                if row is None:
                    raise HTTPException(404, "El expediente no tiene un dictamen puntuado.")
                draft = Draft.model_validate({"sha256": row["sha256"], "report": row["report"]})
                fields = ("route", "input_tokens", "output_tokens", "seconds", "tool_steps", "invalid_citation_ids")
                metrics = {**{field: row[field] for field in fields if field in row}, "recorded": True}
            else:
                paired = body.mode in {"single", "team"}
                draft, metrics = run_review(
                    path, corpus, body.mode, model, request_pacer=pacer, compact_packet=paired, audit_team=paired,
                    proof_audit=paired,
                )
            draft.require_intact()
            actual_case = Research.read(path, corpus).case
            if not actual_case.synthetic or draft.report.dossier_sha256 != content_id(actual_case):
                raise ValueError("El expediente cambió desde que se generó este dictamen.")
        except TimeoutError:
            raise HTTPException(504, "Gemini agotó el tiempo de revisión. Puedes volver a intentarlo.") from None
        except (ValueError, OSError) as exc:
            raise HTTPException(422, str(exc)) from None
        finally:
            review_lock.release()
        approvable = False
        if body.mode != "benchmark":
            try:
                require_approvable(draft)
                approvable = True
            except ValueError:
                pass
        if approvable:
            with drafts_lock:
                drafts[draft.sha256] = draft
                drafts.move_to_end(draft.sha256)
                if len(drafts) > 50:
                    drafts.popitem(last=False)
        return {"draft": draft, "metrics": metrics, "approvable": approvable}

    @app.get("/api/evidence/{case}/{reference}", dependencies=[Depends(require_browser)])
    def evidence(case: str, reference: str):
        research = Research.read(dossier_path(case), corpus)
        source = research.citation(reference)
        if source is None:
            raise HTTPException(404, "No se encontró esa fuente a la fecha del expediente.")
        locator = PAGE_ID.fullmatch(reference)
        page = research.page(locator[1], int(locator[2]), compare_version=True) if locator else None
        summaries = {PROJECT_EVIDENCE: research.case.project_summary, PROJECT_DOCUMENTS: "\n".join(research.case.documents)}
        text = page["text"] if page else summaries.get(reference)
        return {"source": source, "text": text, "applicable": page["applicable"] if page else True}

    @app.get("/api/projects", dependencies=[Depends(require_browser)])
    def projects():
        return list_projects(db)

    @app.post("/api/projects", dependencies=[Depends(require_browser)])
    def approve(body: ApprovalRequest):
        with drafts_lock:
            draft = drafts.get(body.digest)
        if draft is None:
            raise HTTPException(409, "Abre el dictamen exacto antes de confirmarlo.")
        case = Research.read(dossier_path(draft.report.dossier_id), corpus).case
        if content_id(case) != draft.report.dossier_sha256:
            raise HTTPException(409, "El expediente cambió. Genera otro dictamen para revisar.")
        try:
            project_id, created = create_project(db, draft, approved_digest=body.digest, approved_by=body.approved_by)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from None
        return {"id": project_id, "created": created, "tasks": len(draft.report.tasks)}

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--db", type=Path, default=ROOT / "runtime" / "web-demo.sqlite3")
    parser.add_argument("--model", default="gemini-3.1-flash-lite")
    parser.add_argument("--requests-per-minute", type=int, default=12)
    args = parser.parse_args()
    if __package__:
        from .gemini_credential import apply_saved_key
    else:
        from gemini_credential import apply_saved_key
    apply_saved_key(os.environ)
    uvicorn.run(create_app(args.db, args.model, args.requests_per_minute), host="127.0.0.1", port=args.port,
                access_log=False)


if __name__ == "__main__":
    main()
