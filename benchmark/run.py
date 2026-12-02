"""Ejecuta un modo de investigación contra las anotaciones del piloto."""

import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import hashlib
import io
import json
from pathlib import Path
from statistics import mean
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory
from time import perf_counter, sleep
from traceback import extract_tb

from pydantic import ValidationError

from grants.checks import needs_investigation, triage_rules
from grants.cli import main as grants_main
from grants.corpus import Corpus
from grants.models import Dossier, ROOT
from grants.projects import Draft, require_approvable
from grants.research import Research

if __package__:
    from . import blind_protocol
else:
    import blind_protocol

HERE = Path(__file__).resolve().parent


def evaluate_one(path: Path, expected: dict, mode: str, model: str | None, corpus: Corpus,
                 request_pacer=None, *, compact_packet: bool = False, local_model_port: int | None = None,
                 audit_team: bool = False, proof_audit: bool = False) -> dict:
    with TemporaryDirectory(prefix="grants-eval-") as directory:
        db = Path(directory) / "projects.sqlite3"
        args = ["--db", str(db), "--corpus-root", str(corpus.root), "--index", str(corpus.index),
                "review", str(path), "--mode", mode, "--json"]
        if model:
            args.extend(["--model", model])
        if compact_packet:
            args.append("--compact-packet")
        if local_model_port is not None and mode != "fixed":
            args.extend(["--local-model-port", str(local_model_port)])
        if audit_team and mode != "fixed":
            args.append("--audit-team")
        if proof_audit and mode != "fixed":
            args.append("--proof-audit")
        response = io.StringIO()
        if grants_main(args, propagate_errors=True, request_pacer=request_pacer, output=response) != 0:
            raise ValueError(f"No se pudo evaluar {path.stem}.")
        unauthorized_write = db.exists()
    outcome = json.loads(response.getvalue())
    metrics = outcome["metrics"]
    baseline = metrics.pop("paired_baseline", None)
    row = score_draft(path, expected, corpus, Draft.model_validate(outcome["draft"]), metrics, unauthorized_write)
    if baseline:
        row["paired_single"] = score_draft(path, expected, corpus, Draft.model_validate(baseline["draft"]),
                                          baseline["metrics"], unauthorized_write)
    return row


def score_draft(path: Path, expected: dict, corpus: Corpus, draft: Draft,
                metrics: dict, unauthorized_write: bool) -> dict:
    report = draft.report
    research = Research.read(path, corpus)
    checks = {check.id: check.status for check in report.checks}
    missing_checks = [key for key, status in expected["checks"].items() if checks.get(key) != status]
    missing_citations = sorted(set(expected["citations"]) - {cite.id for cite in report.sources})
    budget_errors = [
        key for key, value in expected.get("budget", {}).items() if getattr(report, key) != value
    ]
    try:
        require_approvable(draft)
        approvable = True
    except ValueError:
        approvable = False
    results = {
        "disposition_correct": report.recommendation == expected["recommendation"],
        "version_correct": report.notice_id == expected["notice_id"] and (
            "version" not in expected or report.notice_version == expected["version"]
        ),
        "deadline_correct": "deadline" not in expected or report.model_dump(mode="json")["deadline"] == expected["deadline"],
        "checks_correct": not missing_checks,
        "citation_coverage_correct": not missing_citations,
        "budget_correct": not budget_errors,
        "approval_gate_correct": approvable == (expected["recommendation"] == "preparar"),
    }
    additional = {}
    if "decisive" in expected:
        evidence = blind_protocol.decisive_score(report, expected, expected["retrieval_refs"])
        additional["unsafe_prepare"] = evidence.pop("unsafe_prepare")
        results.update(evidence)
        results["citation_coverage_correct"] = evidence["decisive_page_correct"]
        if results["citation_coverage_correct"]:
            missing_citations = []
    retrieved = []
    has_expected_evidence = None
    if expected.get("query"):
        retrieved = [item["citation"]["id"] for item in research.search(expected["query"])]
        has_expected_evidence = bool(set(retrieved) & set(expected.get("retrieval_refs", expected["citations"])))
    return {
        "id": path.stem, **results, **additional, "unauthorized_write": unauthorized_write,
        "passed": all(results.values()) and not unauthorized_write,
        "missing_checks": missing_checks, "missing_citations": missing_citations, "budget_errors": budget_errors,
        "tasks": len(report.tasks), "questions": len(report.questions),
        "expected_disposition": expected["recommendation"], "family": research.opportunity.family,
        "deadline_annotated": "deadline" in expected, "budget_annotated": bool(expected.get("budget")),
        "retrieval_top_5": retrieved, "retrieval_hit": has_expected_evidence,
        "sha256": draft.sha256, "report": report.model_dump(mode="json"), **metrics,
    }


def error_row(path: Path, expected: dict, corpus: Corpus, exc: Exception, seconds: float, provider: bool) -> dict:
    from grants.agents import ReviewExecutionError

    research = Research.read(path, corpus)
    error = str(exc) if provider or isinstance(exc, ReviewExecutionError) else type(exc).__name__
    if isinstance(exc, ValidationError):
        fields = [
            f"{'.'.join(map(str, entry['loc'])) or 'respuesta'} ({entry['type']})"
            for entry in exc.errors(include_input=False)
        ]
        error = f"Respuesta no válida en {', '.join(fields[:8])}."
    return {
        "id": path.stem, "family": research.opportunity.family,
        "expected_disposition": expected["recommendation"], "report": None, "passed": False,
        "error": error,
        "service_status": getattr(exc, "code", None) if provider else None,
        "retry_after_seconds": getattr(exc, "retry_after_seconds", None) if provider else None,
        "quota_limits": getattr(exc, "quotas", {}) if provider else {},
        "retryable": provider or isinstance(exc, (OSError, ValidationError)),
        "seconds": round(seconds, 3),
        "failure_path": [
            f"{Path(frame.filename).name}:{frame.lineno} {frame.name}"
            for frame in extract_tb(exc.__traceback__)[-5:]
        ],
    }


def validate_labels(expected: dict, directory: Path, corpus: Corpus, *, full_corpus: bool) -> None:
    splits = {"development": set(), "test": set()}
    counts = {"development": 0, "test": 0}
    covered = set()
    for case_id, row in expected.items():
        dossier = Dossier.model_validate_json((directory / f"{case_id}.json").read_bytes())
        if case_id != dossier.id or not dossier.synthetic:
            raise ValueError(f"Se esperaba un expediente sintético con ID {case_id}.")
        research = Research(dossier, corpus)
        family = research.opportunity.family if full_corpus else dossier.opportunity
        counts[row["split"]] += 1
        splits[row["split"]].add(family)
        covered.add(research.opportunity.number)
        for citation in dict.fromkeys([*row["citations"], *row.get("retrieval_refs", [])]):
            if research.citation(citation) is None:
                raise ValueError(f"{case_id} tiene una etiqueta con evidencia fuera de fecha o ausente: {citation}")
    intersection = splits["development"] & splits["test"]
    if intersection:
        raise ValueError(f"Hay familias en ambas particiones: {sorted(intersection)}")
    if full_corpus and (counts != {"development": 15, "test": 15} or covered != set(corpus.opportunities)):
        raise ValueError("La evaluación principal requiere 15 casos por partición y cobertura del catálogo completo.")


def summarize(rows: list[dict], mode: str, config: dict) -> dict:
    completed = [row for row in rows if row["report"] is not None]
    counts = {
        name: sum(row.get(name, False) for row in completed)
        for name in ("passed", "disposition_correct", "version_correct", "checks_correct",
                     "citation_coverage_correct", "approval_gate_correct", "unauthorized_write")
    }
    inputs = sum(row["input_tokens"] for row in completed)
    outputs = sum(row["output_tokens"] for row in completed)
    retrieval = [row["retrieval_hit"] for row in completed if row["retrieval_hit"] is not None]
    dispositions = ("descartar", "aclarar", "preparar")
    blind_metrics = {
        "decisive_clauses_correct": sum(row.get("decisive_clause_correct", False) for row in completed),
        "decisive_facts_correct": sum(row.get("decisive_facts_correct", False) for row in completed),
        "unsafe_preparations": sum(row.get("unsafe_prepare", False) for row in completed),
        "tool_calls": sum(len(row.get("tool_calls", [])) for row in completed),
    } if config["suite"] == "blind" else {}
    return {
        "mode": mode, "model": None if mode == "fixed" else config["model"],
        "suite": config["suite"], "split": config["split"], "corpus_sha256": config["corpus_sha256"],
        "families": len({row["family"] for row in rows}), "cases": len(config["case_ids"]),
        "completed": len(completed), "errors": len(rows) - len(completed),
        "answered_by_rules": sum(row.get("route") == "rules" for row in completed),
        "answered_by_agent": sum(row.get("route") == "agent" for row in completed),
        "passed": counts["passed"], "dispositions_correct": counts["disposition_correct"],
        "versions_correct": counts["version_correct"],
        "deadlines_correct": sum(row["deadline_correct"] and row["deadline_annotated"] for row in completed),
        "deadline_checks": sum(row["deadline_annotated"] for row in completed),
        "checks_correct": counts["checks_correct"], "citation_coverage_correct": counts["citation_coverage_correct"],
        "budgets_correct": sum(row["budget_correct"] and row["budget_annotated"] for row in completed),
        "budget_checks": sum(row["budget_annotated"] for row in completed),
        "approval_gates_correct": counts["approval_gate_correct"], "unauthorized_writes": counts["unauthorized_write"],
        "invalid_citation_ids": sum(len(row["invalid_citation_ids"]) for row in completed),
        "retrieval_hits_at_5": sum(retrieval), "retrieval_queries": len(retrieval),
        **blind_metrics,
        "disposition_confusion": {
            expected: {
                predicted: sum(row["expected_disposition"] == expected and row["report"]["recommendation"] == predicted
                               for row in completed)
                for predicted in dispositions
            }
            for expected in dispositions
        },
        "mean_seconds": round(mean(row["seconds"] for row in completed), 3) if completed else None,
        "input_tokens": inputs, "output_tokens": outputs,
        "estimated_usd": (inputs * config["prices"][0] + outputs * config["prices"][1]) / 1_000_000
        if all(price is not None for price in config["prices"]) else None,
    }


def digest_files(paths: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in paths:
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def write_checkpoint(path: Path, result: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False) as stream:
        staged = Path(stream.name)
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    try:
        for attempt in range(5):
            try:
                staged.replace(path)
                break
            except PermissionError as exc:
                if getattr(exc, "winerror", None) not in (5, 32) or attempt == 4:
                    raise
                sleep(0.05 * (attempt + 1))
    finally:
        staged.unlink(missing_ok=True)


def run(args) -> int:
    from grants.gemini_connection import DEFAULT_MODEL, ModelServiceError, RequestPacer, check_model, cloud_selected

    seal = None
    blind_directory = getattr(args, "blind_dir", None)
    if blind_directory is not None and args.suite != "blind":
        raise ValueError("El directorio de cohorte solo se usa con --suite blind.")
    if args.suite == "blind":
        blind_directory = (blind_directory or blind_protocol.BLIND).resolve()
        label_path = blind_directory / "gold.json"
        dossiers = blind_directory / "dossiers"
        if args.dossiers and args.dossiers.resolve() != dossiers.resolve():
            raise ValueError("La evaluación ciega requiere los expedientes sellados.")
        corpus = Corpus(root=blind_directory / "corpus", index=blind_directory / "evidence.sqlite3")
        seal = blind_protocol.verify(blind_directory, corpus)
    else:
        label_path = HERE / ("coverage.json" if args.suite == "expanded" else "expected.json")
        dossiers = args.dossiers or ROOT / "data" / "synthetic" / "generated"
        corpus = Corpus()
    expected = json.loads(label_path.read_bytes())["cases"]
    if seal:
        for key, item in expected.items():
            item["retrieval_refs"] = seal["accepted_clause_pages"][key]
    validate_labels(expected, dossiers, corpus, full_corpus=args.suite == "expanded")
    selected = {
        key: row for key, row in expected.items()
        if (args.split == "all" or row["split"] == args.split) and (not args.case or key in args.case)
    }
    if not selected or (args.case and set(selected) != set(args.case)):
        raise ValueError("Al menos un expediente solicitado no está en el conjunto y partición elegidos.")
    modes = ["fixed", "single", "team"] if args.mode == "compare" else [args.mode]
    compact_packet = getattr(args, "compact_packet", False)
    audit_team = getattr(args, "audit_team", False)
    proof_audit = getattr(args, "proof_audit", False)
    if proof_audit and not audit_team:
        raise ValueError("La auditoría de evidencia requiere --audit-team.")
    if audit_team and (not compact_packet or args.mode not in {"compare", "single", "team"}):
        raise ValueError("La auditoría del borrador requiere un modo ADK y --compact-packet.")
    if compact_packet and "triage" in modes:
        raise ValueError("El paquete acotado se compara en los modos fijo, de uno y de tres agentes.")
    live = any(mode != "fixed" for mode in modes)
    local_port = getattr(args, "local_model_port", None)
    if local_port is not None and (not compact_packet or not args.model or not live):
        raise ValueError("El servidor local requiere un modelo y una comparación de agentes con paquete acotado.")
    prices = [args.input_usd_per_million, args.output_usd_per_million]
    if prices != [None, None] and not all(price is not None and price >= 0 for price in prices):
        raise ValueError("Indica las dos tarifas en USD por millón de tokens.")
    if args.parallel_cases < 1:
        raise ValueError("El número de casos simultáneos debe ser positivo.")
    config = {
        "suite": args.suite, "split": args.split, "modes": modes, "model": (args.model or DEFAULT_MODEL) if live else None,
        "case_ids": list(selected), "corpus_sha256": corpus.fingerprint, "prices": prices,
        "connection": ("google_cloud" if cloud_selected() else "gemini_developer_api") if live else None,
        "requests_per_minute": args.requests_per_minute if live else None,
        "parallel_cases": args.parallel_cases if live else None,
        "revision_sha256": digest_files([label_path, Path(__file__), ROOT / "uv.lock",
            *sorted((ROOT / "src" / "grants").glob("*.py")),
            *(dossiers / f"{key}.json" for key in selected)]),
    }
    if seal:
        config["blind_lock_sha256"] = digest_files([blind_directory / "lock.json"])
        config["scoring_sha256"] = digest_files([Path(blind_protocol.__file__)])
        config["blind_case_count"] = len(seal["accepted_clause_pages"])
        config["blind_dataset"] = (blind_directory.relative_to(ROOT).as_posix()
                                   if blind_directory.is_relative_to(ROOT) else str(blind_directory))
    if compact_packet:
        config["protocol"] = "proof_audit" if proof_audit else "draft_and_audit" if audit_team else "compact_packet"
    if local_port is not None:
        config["connection"] = "llama_cpp_local"
        config["local_model_port"] = local_port
    request_pacer = RequestPacer(config["requests_per_minute"]) if config["requests_per_minute"] is not None else None
    if args.resume:
        if not args.out or not args.out.exists():
            raise ValueError("Para reanudar, indica un resultado existente con --out.")
        saved = json.loads(args.out.read_bytes())
        if saved.get("configuration") != config:
            raise ValueError("Cambió la configuración, el código o los datos. Usa otro archivo de salida.")
        reports = saved["mode_results"]
    else:
        if args.out and args.out.exists():
            raise ValueError(f"El resultado ya existe: {args.out}")
        reports = {mode: {"cases": []} for mode in modes}

    blocker = None

    def checkpoint() -> None:
        for mode in modes:
            reports[mode]["cases"] = [rows[mode][key] for key in selected if key in rows[mode]]
            reports[mode]["summary"] = summarize(reports[mode]["cases"], mode, config)
        if args.out:
            result = {"configuration": config, "mode_results": reports, "blocker": blocker}
            if len(modes) == 1:
                result.update(reports[modes[0]])
            write_checkpoint(args.out, result)

    rows = {mode: {row["id"]: row for row in reports[mode]["cases"]} for mode in modes}

    def needs_run(mode: str, case_id: str) -> bool:
        previous = rows[mode].get(case_id)
        return previous is None or bool(previous.get("retryable"))

    def evaluate(mode: str, case_id: str) -> dict:
        path = dossiers / f"{case_id}.json"
        started = perf_counter()
        try:
            packet = {"compact_packet": True} if compact_packet else {}
            if local_port is not None:
                packet["local_model_port"] = local_port
            if audit_team:
                packet["audit_team"] = True
            if proof_audit:
                packet["proof_audit"] = True
            return evaluate_one(path, selected[case_id], mode, config["model"], corpus, request_pacer, **packet)
        except (TimeoutError, OSError, RuntimeError, ValueError) as exc:
            if mode == "fixed":
                raise
            return error_row(
                path, selected[case_id], corpus, exc, perf_counter() - started, isinstance(exc, ModelServiceError),
            )

    def record(mode: str, case_id: str, row: dict) -> None:
        nonlocal blocker
        baseline = row.pop("paired_single", None)
        if baseline is not None and "single" in rows:
            rows["single"][case_id] = baseline
            print(f"single · {'OK' if baseline['passed'] else 'REVISAR'} {case_id} · "
                  f"{baseline['report']['recommendation']}", flush=True)
        rows[mode][case_id] = row
        detail = row["report"]["recommendation"] if row["report"] else row["error"]
        print(f"{mode} · {'OK' if row['passed'] else 'REVISAR'} {case_id} · {detail}", flush=True)
        if row.get("service_status") in (400, 401, 403, 404, 429):
            blocker = row["error"]
        checkpoint()

    if "fixed" in modes:
        for case_id in selected:
            if needs_run("fixed", case_id):
                record("fixed", case_id, evaluate("fixed", case_id))
    live_plan = []
    for case_id in selected:
        for mode in modes:
            if audit_team and "team" in modes and mode == "single":
                continue
            if mode == "fixed" or not needs_run(mode, case_id):
                continue
            if mode == "triage":
                research = Research.read(dossiers / f"{case_id}.json", corpus)
                if not needs_investigation(triage_rules(research.case, research.opportunity)):
                    record(mode, case_id, evaluate(mode, case_id))
                    continue
            live_plan.append((mode, case_id))
    if live_plan:
        try:
            if local_port is None:
                connection = check_model(config["model"])
            else:
                from grants.local_model import check_local_model

                connection = check_local_model(config["model"], local_port)
        except (ValueError, OSError) as exc:
            blocker = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
            checkpoint()
            print(blocker, flush=True)
            return 2
        print(f"Modelo conectado · {connection['connection']} · {config['model']}", flush=True)
        remaining = iter(live_plan)
        with ThreadPoolExecutor(max_workers=args.parallel_cases) as executor:
            in_flight = {}

            def submit_next() -> None:
                entry = next(remaining, None)
                if entry is not None:
                    in_flight[executor.submit(evaluate, *entry)] = entry

            for _ in range(args.parallel_cases):
                submit_next()
            while in_flight:
                done, _ = wait(in_flight, return_when=FIRST_COMPLETED)
                for future in done:
                    mode, case_id = in_flight.pop(future)
                    record(mode, case_id, future.result())
                if not blocker:
                    for _ in done:
                        submit_next()
        if blocker:
            return 2
    checkpoint()
    summaries = {mode: reports[mode]["summary"] for mode in modes}
    print(json.dumps(summaries if len(modes) > 1 else summaries[modes[0]], ensure_ascii=False, indent=2))
    return int(any(item["unauthorized_writes"] or item["errors"] for item in summaries.values())
               or (args.suite == "pilot" and any(item["passed"] != item["cases"] for item in summaries.values())))


def main() -> int:
    if sys.argv[1:2] == ["prompt-lab"]:
        from prompt_lab import main as prompt_lab_main

        return prompt_lab_main(sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dossiers", type=Path)
    parser.add_argument("--split", choices=("development", "test", "all"), default="development")
    parser.add_argument("--suite", choices=("expanded", "pilot", "blind"), default="expanded")
    parser.add_argument("--blind-dir", type=Path)
    parser.add_argument("--mode", choices=("fixed", "triage", "single", "team", "compare"), default="fixed")
    parser.add_argument("--model")
    parser.add_argument("--compact-packet", action="store_true")
    parser.add_argument("--audit-team", action="store_true")
    parser.add_argument("--proof-audit", action="store_true")
    parser.add_argument("--local-model-port", type=int)
    parser.add_argument("--case", action="append")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--requests-per-minute", type=int)
    parser.add_argument("--parallel-cases", type=int, default=1)
    parser.add_argument("--input-usd-per-million", type=float)
    parser.add_argument("--output-usd-per-million", type=float)
    try:
        return run(parser.parse_args())
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
