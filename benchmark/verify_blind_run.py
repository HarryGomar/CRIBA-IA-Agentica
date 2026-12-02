"""Recheck a completed comparison against its pre-registered sources and scores."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

if __package__:
    from .analyze_blind import MODES, analyze
    from .blind_protocol import ANCHOR, verify
    from .run import score_draft
else:
    from analyze_blind import MODES, analyze
    from blind_protocol import ANCHOR, verify
    from run import score_draft

from grants.corpus import Corpus
from grants.models import ROOT, content_id
from grants.projects import Draft
from grants.research import Research


SCORES = (
    "disposition_correct", "checks_correct", "deadline_correct", "version_correct",
    "decisive_page_correct", "decisive_clause_correct", "decisive_facts_correct",
    "citation_coverage_correct", "budget_correct", "approval_gate_correct",
    "unsafe_prepare", "passed",
)
ROLES = {"single": {"elegibilidad"}, "team": {"elegibilidad", "oportunidades", "revisor"}}


def require(condition, description):
    if not condition:
        raise ValueError(description)


def registered_result(directory: Path, filename: str, digest: str) -> dict:
    data = (directory / filename).read_bytes()
    require(sha256(data).hexdigest() == digest, f"Cambió la huella registrada de {filename}.")
    return json.loads(data)


def publication_checks(plan: dict, results: dict) -> dict[str, bool]:
    team, single = results["team"], results["single"]
    checks = {metric: team[metric] > single[metric] for metric in plan["primary"]}
    thresholds = plan.get("publication_thresholds")
    if thresholds is None:
        return checks
    minimums = {
        "decision_gain": team["disposition_correct"] - single["disposition_correct"],
        "complete_report_gain": team["passed"] - single["passed"],
        "team_complete_reports": team["passed"],
    }
    require(set(thresholds) == {*minimums, "team_premature_preparations"}
            and all(type(thresholds[key]) is int and thresholds[key] > 0 for key in minimums)
            and type(thresholds["team_premature_preparations"]) is int
            and thresholds["team_premature_preparations"] >= 0, "Umbrales de publicación inválidos.")
    checks.update({key: value >= thresholds[key] for key, value in minimums.items()})
    checks["team_premature_preparations"] = team["unsafe_prepare"] <= thresholds["team_premature_preparations"]
    return checks


def audit_run(run_path: Path, provider_plan: Path | None = None) -> dict:
    run = json.loads(run_path.read_bytes())
    config = run["configuration"]
    directory = ROOT / config["blind_dataset"]
    plan = json.loads((directory / "protocol.json").read_bytes())
    corpus = Corpus(directory / "corpus", directory / "evidence.sqlite3")
    seal = verify(directory, corpus)
    seal_digest = sha256((directory / "lock.json").read_bytes()).hexdigest()
    model = plan["live_model"]
    if provider_plan:
        change = json.loads(provider_plan.read_bytes())
        blocked = registered_result(provider_plan.parent, change["failed_file"], change["failed_run_sha256"])
        require(change["seal_sha256"] == seal_digest and change["previous_model"] == model,
                "El cambio de proveedor corresponde a otra cohorte.")
        require(blocked["configuration"]["blind_lock_sha256"] == config["blind_lock_sha256"]
                and blocked["configuration"]["model"] == model and blocked["blocker"]
                and not any(row["report"] for role in ("single", "team") for row in blocked["mode_results"][role]["cases"]),
                "El cambio requiere un intento inicial bloqueado sin dictámenes de agentes.")
        model = change["live_model"]
        if attempt := change.get("prior_blocked_run"):
            prior = registered_result(provider_plan.parent, attempt["file"], attempt["sha256"])
            require(prior["configuration"]["blind_lock_sha256"] == config["blind_lock_sha256"] and prior["blocker"]
                    and any(row.get("quota_limits", {}).get("requests_per_day")
                            for row in prior["mode_results"]["team"]["cases"]),
                    "El intento intermedio debe corresponder a la cohorte y documentar un límite diario.")
        if probe_file := change.get("development_probe_file"):
            probe = registered_result(provider_plan.parent, probe_file, change["development_probe_sha256"])
            require(probe["configuration"]["model"] == model and not probe["blocker"]
                    and set(probe["configuration"]["case_ids"]).isdisjoint(config["case_ids"])
                    and all(probe["mode_results"][role]["summary"]["completed"] for role in ROLES),
                    "La prueba del modelo debe usar casos distintos con ambos modos.")
    comparison = analyze(run_path, directory / "lock.json")
    require(run["blocker"] is None and comparison["completed_full_comparison"], "Faltan dictámenes.")
    require(config["model"] == model and config["protocol"] == plan["agent_protocol"]
            and config["connection"] in {"gemini_developer_api", "google_cloud"}, "Configuración de proveedor distinta.")
    require(config["corpus_sha256"] == seal["corpus_sha256"], "Huella de corpus distinta.")
    require(all(sha256((ROOT / path).read_bytes()).hexdigest() == digest
                for path, digest in plan["implementation_sha256"].items()), "Cambió el código registrado.")
    gold = json.loads((directory / "gold.json").read_bytes())["cases"]
    quote_count = 0
    for mode in MODES:
        rows = run["mode_results"][mode]["cases"]
        require(len(rows) == len(gold) and {row["id"] for row in rows} == set(gold), f"Faltan pares en {mode}.")
        for row in rows:
            case_id = row["id"]
            reference = f"{mode}/{case_id}"
            require(row["report"] is not None and not row["unauthorized_write"], f"Dictamen o autorización en {reference}.")
            if mode in ROLES:
                require(row["model"] == config["model"] and row["route"] == "agent"
                        and set(row["agents"]) == ROLES[mode] and row["input_tokens"] > 0
                        and row["output_tokens"] > 0, f"Traza de Gemini ausente en {reference}.")
                require(("read_policy_pages" in row["tool_calls"]) == (mode == "team"), f"Lectura del equipo en {reference}.")
                if mode == "single":
                    require(row["origin"] == "borrador compartido", f"Borrador distinto en {reference}.")
            dossier_path = directory / "dossiers" / f"{case_id}.json"
            research = Research.read(dossier_path, corpus)
            draft = Draft.model_validate({"sha256": row["sha256"], "report": row["report"]})
            draft.require_intact()
            report = draft.report
            require(report.dossier_id == case_id and report.dossier_sha256 == content_id(research.case),
                    f"Expediente distinto en {reference}.")
            ledger = {item.id: item for item in report.sources}
            for evidence_id, source in ledger.items():
                require(research.citation(evidence_id) == source, f"Fuente o fecha incorrecta en {reference}: {evidence_id}.")
            for item in [*report.checks, *report.findings]:
                require(set(item.citations) <= ledger.keys(), f"Cita ausente del registro en {reference}.")
            for finding in report.findings:
                quote = ANCHOR.search(finding.detail)
                if quote:
                    citation, literal = quote.groups()
                    require(citation in finding.citations and research.verified_quote(citation, literal, governing=True),
                            f"Pasaje sin respaldo en {reference}: {citation}.")
                    quote_count += 1
            expected = {**gold[case_id], "retrieval_refs": seal["accepted_clause_pages"][case_id]}
            recomputed = score_draft(dossier_path, expected, corpus, draft, {}, False)
            require(all(row[metric] == recomputed[metric] for metric in SCORES), f"Puntuación distinta en {reference}.")
    results = comparison["same_cases"]
    checks = publication_checks(plan, results)
    receipt = {
        "seal_sha256": seal_digest,
        "run_sha256": sha256(run_path.read_bytes()).hexdigest(),
        "model": comparison["model"], "matched": len(comparison["matched"]), "reports_verified": 3 * len(gold),
        "literal_quotes_verified": quote_count,
        "decisions": {mode: results[mode]["disposition_correct"] for mode in MODES},
        "complete_reports": {mode: results[mode]["passed"] for mode in MODES},
        "publish_html": all(checks.values()),
    }
    if "publication_thresholds" in plan:
        receipt["publication_thresholds"] = plan["publication_thresholds"]
        receipt["publication_checks"] = checks
        receipt["premature_preparations"] = {mode: results[mode]["unsafe_prepare"] for mode in MODES}
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--provider-plan", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit_run(args.run, args.provider_plan), ensure_ascii=False, indent=2))
