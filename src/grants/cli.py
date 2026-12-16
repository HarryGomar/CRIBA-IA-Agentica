"""Comandos de ingestión, investigación, aprobación y consulta."""
# ##############################################################################
# ##### COMANDO grants + run_review (lo llama CRIBA)                          #####
# ##############################################################################
# run_review: lee expediente y aviso vigente → corre los agentes (research_compact)
# → consolidate → Draft. También guarda el borrador solo de HARRY (paired_baseline)
# para comparar 1 agente contra 3.

import argparse
import asyncio
from datetime import date
import json
from pathlib import Path
import sqlite3
import sys
from time import perf_counter
from typing import TYPE_CHECKING, TextIO

from pydantic import ValidationError

from .checks import needs_investigation, triage_rules
from .corpus import Corpus
from .models import INDEX, PROJECTS, ROOT
from .projects import Draft, create_project, list_projects, require_approvable
from .research import Research
from .review import consolidate

if TYPE_CHECKING:
    from google.adk.models.base_llm import BaseLlm

    from .gemini_connection import RequestPacer


# Lo llama CRIBA (conversation.revisar_expediente) con compact_packet, audit_team y proof_audit.
def run_review(
    path: Path, corpus: Corpus, mode: str, model: "str | BaseLlm | None" = None,
    *, request_pacer: "RequestPacer | None" = None, compact_packet: bool = False, audit_team: bool = False,
    proof_audit: bool = False,
) -> tuple[Draft, dict]:
    started = perf_counter()
    research = Research.read(path, corpus)
    rules = triage_rules(research.case, research.opportunity) if mode == "triage" else None
    if mode == "fixed" or (rules is not None and not needs_investigation(rules)):
        report, invalid = consolidate(research, rule_result=rules)
        metrics = {"mode": mode, "route": "rules", "tool_calls": [], "input_tokens": 0, "output_tokens": 0}
    else:
        from .agents import DEFAULT_MODEL, research_with_adk

        model = model or DEFAULT_MODEL
        investigate = research_with_adk
        if compact_packet:
            from .compact_agents import research_compact

            investigate = research_compact
        options = {"audit_team": True} if audit_team else {}
        if proof_audit:
            options["proof_audit"] = True
        review, trace = asyncio.run(investigate(research, path, mode, model, request_pacer=request_pacer, **options))
        report, invalid = consolidate(
            research, review, trace.citations, rule_result=rules, observed_excerpts=trace.excerpts,
        )
        if audit_team and mode == "team":
            from .finance_audit import verify_match_shortfall

            report, verified_match = verify_match_shortfall(research, report)
            if verified_match:
                trace.corrections.append(verified_match)
        metrics = {
            "mode": mode, "route": "agent", "model": model if isinstance(model, str) else model.model,
            "agents": sorted(trace.agents),
            "tool_calls": trace.tool_calls, "tool_steps": trace.tool_steps,
            "retrieved_citations": sorted(trace.citations), "input_tokens": trace.input_tokens,
            "output_tokens": trace.output_tokens,
            **({"usage_by_agent": trace.usage_by_agent} if trace.usage_by_agent else {}),
            **({"handoffs": trace.handoffs} if trace.handoffs else {}),
        }
        if compact_packet:
            metrics["protocol"] = "proof_audit" if proof_audit else "draft_and_audit" if audit_team else "compact_packet"
        if trace.baseline is not None and trace.baseline_usage is not None:
            baseline_citations, baseline_excerpts = trace.baseline_evidence or (trace.citations, trace.excerpts)
            original, rejected = consolidate(
                research, trace.baseline, baseline_citations, observed_excerpts=baseline_excerpts,
            )
            seconds, inputs, outputs = trace.baseline_usage
            baseline_metrics = {
                key: metrics[key] for key in ("model", "route", "tool_calls", "tool_steps", "retrieved_citations", "protocol")
            }
            if proof_audit:
                baseline_metrics.update(retrieved_citations=sorted(baseline_citations),
                                        tool_calls=[name for name in trace.tool_calls if name != "read_policy_pages"],
                                        tool_steps=[step for step in trace.tool_steps if step["tool"] != "read_policy_pages"])
            # Borrador solo de HARRY: sirve para comparar 1 agente contra el equipo de 3.
            metrics["paired_baseline"] = {
                "draft": Draft.of(original).model_dump(mode="json"),
                "metrics": {**baseline_metrics, "mode": "single", "agents": ["elegibilidad"],
                            "seconds": round(seconds, 3), "input_tokens": inputs, "output_tokens": outputs,
                            "invalid_citation_ids": rejected, "origin": "borrador compartido"},
            }
            metrics["corrections"] = trace.corrections
            if trace.rejected_audits:
                metrics["rejected_audits"] = trace.rejected_audits
    metrics["invalid_citation_ids"] = invalid
    metrics["seconds"] = round(perf_counter() - started, 3)
    return Draft.of(report), metrics


def write_draft(path: Path, draft: Draft) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(draft.model_dump_json(indent=2) + "\n")


def print_json(value, output: TextIO | None = None) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=False), file=output)


def approve(path: Path, db: Path) -> int:
    if not sys.stdin.isatty():
        raise ValueError("La aprobación requiere una terminal interactiva.")
    draft = Draft.model_validate_json(path.read_bytes())
    require_approvable(draft)
    print_json(draft.model_dump(mode="json"))
    label = "simulación histórica" if draft.report.synthetic else "proyecto de preparación"
    print(f"Revisa el contenido exacto del {label}. Para salir, pulsa Enter en la confirmación.")
    approved_by = input("Nombre de quien aprueba: ").strip()
    confirmation = input(f"Escribe APROBAR {draft.sha256} para crear el proyecto: ").strip()
    if confirmation != f"APROBAR {draft.sha256}" or not approved_by:
        print("Aprobación cancelada.")
        return 1
    project_id, created = create_project(db, draft, approved_digest=draft.sha256, approved_by=approved_by)
    print(f"Proyecto {project_id} " + ("registrado." if created else "ya registrado."))
    return 0


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(prog="grants", description="Investiga y prepara solicitudes de financiamiento.")
    cli.add_argument("--corpus-root", type=Path, default=ROOT, help="Raíz del catálogo e inventario de fuentes.")
    cli.add_argument("--index", type=Path, default=INDEX)
    cli.add_argument("--db", type=Path, default=PROJECTS)
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("ingest", help="Regenerar el índice de evidencia del corpus congelado.")
    catalog = sub.add_parser("catalog", help="Mostrar las convocatorias y versiones del corpus local.")
    catalog.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    catalog.add_argument("--query", default="")
    evidence = sub.add_parser("evidence", help="Abrir una página citada del expediente.")
    evidence.add_argument("dossier", type=Path)
    evidence.add_argument("reference", help="Identificador de página, por ejemplo 349940:p4.")
    live = sub.add_parser("search-live", help="Buscar convocatorias abiertas en Grants.gov.")
    live.add_argument("keyword")
    model_status = sub.add_parser("model-status", help="Verificar que Gemini acepta esta conexión y modelo.")
    model_status.add_argument("--model")
    review = sub.add_parser("review", help="Investigar un expediente y presentar un dictamen.")
    review.add_argument("dossier", type=Path)
    review.add_argument("--mode", choices=("fixed", "triage", "single", "team"), default="fixed")
    review.add_argument("--model")
    review.add_argument("--local-model-port", type=int, help="Puerto del modelo local para el paquete acotado.")
    review.add_argument("--compact-packet", action="store_true", help="Preparar un paquete MCP común y acotado.")
    review.add_argument("--proof-audit", action="store_true", help="Auditar cada obligación con páginas y hechos fechados.")
    review.add_argument("--audit-team", action="store_true", help="Auditar el mismo borrador con dos especialistas.")
    review.add_argument("--requests-per-minute", type=int, help="Espaciar llamadas de modelo según la cuota.")
    review.add_argument("--out", type=Path, help="Guardar el borrador para la aprobación.")
    review.add_argument("--json", action="store_true", help="Mostrar dictamen y métricas en JSON.")
    approval = sub.add_parser("approve", help="Confirmar el contenido y crear el proyecto en SQLite.")
    approval.add_argument("draft", type=Path)
    sub.add_parser("projects", help="Consultar proyectos y tareas ya aprobados.")
    return cli


def main(
    argv: list[str] | None = None, *, propagate_errors: bool = False,
    request_pacer: "RequestPacer | None" = None, output: TextIO | None = None,
) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "ingest":
            print_json(Corpus(root=args.corpus_root, index=args.index).ingest())
        elif args.command == "catalog":
            entries = []
            for opp in Corpus(root=args.corpus_root, index=args.index).opportunities.values():
                if args.query.casefold() in f"{opp.number} {opp.title}".casefold():
                    _, window = opp.deadline_at(args.as_of)
                    entries.append({
                        "number": opp.number, "title": opp.title, "as_of": args.as_of.isoformat(),
                        "family": opp.family, "version": opp.version_at(args.as_of),
                        "deadline": window.closes_on.isoformat() if window else None,
                    })
            print_json(entries)
        elif args.command == "evidence":
            from .corpus import PAGE_ID

            research = Research.read(args.dossier, Corpus(root=args.corpus_root, index=args.index))
            locator = PAGE_ID.fullmatch(args.reference)
            page = research.page(locator[1], int(locator[2]), compare_version=True) if locator else None
            if not page:
                raise ValueError("La página no está disponible para este expediente y fecha.")
            print_json(page)
        elif args.command == "search-live":
            from .grants_gov import search_live

            print_json(search_live(args.keyword))
        elif args.command == "model-status":
            from .gemini_connection import DEFAULT_MODEL, check_model

            print_json(check_model(args.model or DEFAULT_MODEL))
        elif args.command == "review":
            if args.proof_audit and not args.audit_team:
                raise ValueError("La auditoría de evidencia requiere --audit-team.")
            if args.audit_team and (not args.compact_packet or args.mode not in {"single", "team"}):
                raise ValueError("La auditoría del borrador requiere --compact-packet y un modo ADK.")
            if args.requests_per_minute is not None:
                from .gemini_connection import RequestPacer

                request_pacer = RequestPacer(args.requests_per_minute)
            model = args.model
            if args.local_model_port is not None:
                from .local_model import LocalReviewModel, local_endpoint

                if not model or not args.compact_packet or args.mode not in {"single", "team"}:
                    raise ValueError("El servidor local requiere modelo y paquete acotado en modo single o team.")
                local_endpoint(args.local_model_port)
                model = LocalReviewModel(model=model, port=args.local_model_port)
            draft, metrics = run_review(
                args.dossier, Corpus(root=args.corpus_root, index=args.index), args.mode, model,
                request_pacer=request_pacer, compact_packet=args.compact_packet, audit_team=args.audit_team,
                proof_audit=args.proof_audit,
            )
            if args.out:
                write_draft(args.out, draft)
            if args.json:
                print_json({"draft": draft.model_dump(mode="json"), "metrics": metrics}, output)
            else:
                print_report(draft)
        elif args.command == "approve":
            return approve(args.draft, args.db)
        elif args.command == "projects":
            print_json(list_projects(args.db))
    except ValidationError as exc:
        if propagate_errors:
            raise
        for error in exc.errors(include_input=False, include_url=False):
            print(f"{'.'.join(map(str, error['loc']))} · {error['msg']}", file=sys.stderr)
        return 1
    except TimeoutError:
        if propagate_errors:
            raise
        print("Se agotó el tiempo de espera de la operación.", file=sys.stderr)
        return 1
    except (OSError, ValueError, EOFError, sqlite3.Error) as exc:
        if propagate_errors:
            raise
        print(str(exc) or "Se interrumpió la operación.", file=sys.stderr)
        return 1
    return 0


def print_report(draft: Draft) -> None:
    report = draft.report
    print(f"{report.recommendation.upper()}  {report.opportunity_title}")
    profile = "Expediente sintético" if report.synthetic else "Expediente de trabajo"
    print(f"{profile} · {report.organization} · {report.as_of}")
    print(report.summary)
    print(f"Versión: {report.notice_version or 'pendiente'} · Cierre: {report.deadline or 'pendiente'}")
    if report.request_usd is not None:
        print(f"Solicitud federal: USD {report.request_usd:,}")
    if report.required_match_usd is not None:
        print(f"Contrapartida mínima: USD {report.required_match_usd:,}")
    if report.match_usd is not None:
        print(f"Contrapartida documentada: USD {report.match_usd:,}")
    for check in report.checks:
        cites = ", ".join(check.citations)
        print(f"- {check.status.upper()} {check.detail}" + (f" [{cites}]" if cites else ""))
    for finding in report.findings:
        print(f"- {finding.detail} [{', '.join(finding.citations)}]")
    if report.questions:
        print("\nPor aclarar")
        for question in report.questions:
            print(f"- {question}")
    if report.missing_documents:
        print("\nDocumentos pendientes")
        for document in report.missing_documents:
            print(f"- {document}")
    if report.tasks:
        print("\nTareas propuestas")
        for task in report.tasks:
            print(f"- {task.title} · {task.owner}")
    if report.sources:
        print("\nFuentes")
        for source in report.sources:
            location = f" · PDF p. {source.pdf_page} · {source.section or source.version}" if source.pdf_page else ""
            if source.observed_value is not None:
                value = json.dumps(source.observed_value, ensure_ascii=False)
                location = f" · {source.available_on} · {value}"
            print(f"- {source.id} · {source.title}{location}")
    print(f"\nIdentificador del dictamen: {draft.sha256}")
