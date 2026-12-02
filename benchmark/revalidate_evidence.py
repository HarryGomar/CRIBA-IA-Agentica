"""Revalida dos respuestas capturadas con las comprobaciones actuales."""

import argparse
import json
from pathlib import Path

from grants.checks import triage_rules
from grants.corpus import Corpus
from grants.models import AgentReview, ROOT, content_id
from grants.projects import Draft, require_approvable
from grants.research import Research
from grants.review import consolidate


def revalidate(output: Path) -> None:
    source = ROOT / "benchmark" / "evidence" / "triage-live-evidence-gate.json"
    prior = json.loads(source.read_bytes())
    corpus = Corpus()
    if prior["configuration"]["corpus_sha256"] != corpus.fingerprint:
        raise ValueError("La revalidación requiere el corpus de la ejecución capturada.")
    cases = {row["id"]: row for row in prior["cases"]}
    output.mkdir(parents=True, exist_ok=True)
    measurements = []
    for case_id in ("worc-rural-consortium", "rped-eligible-partnership"):
        row = cases[case_id]
        old = Draft.model_validate({"sha256": row["sha256"], "report": row["report"]})
        old.require_intact()
        path = ROOT / "data" / "synthetic" / "generated" / f"{case_id}.json"
        research = Research.read(path, corpus)
        if content_id(research.case) != old.report.dossier_sha256:
            raise ValueError(f"Cambió el expediente {case_id} desde la ejecución capturada.")
        response = next(step for step in reversed(row["tool_steps"]) if step["tool"] == "set_model_response")
        review = AgentReview.model_validate(response["args"])
        if any(item.quote and item.quote.excerpt is not None for item in review.findings):
            raise ValueError("Esta revalidación utiliza los pasajes literales guardados en la respuesta.")
        rules = triage_rules(research.case, research.opportunity)
        report, invalid = consolidate(research, review, set(row["retrieved_citations"]), rule_result=rules)
        draft = Draft.of(report)
        measurements.append({
            "case": case_id, "before": old.report.recommendation, "after": report.recommendation,
            "before_sha256": old.sha256, "after_sha256": draft.sha256,
            "request_usd": report.request_usd, "ceiling_usd": report.ceiling_usd,
            "review_checks": [check.model_dump(mode="json") for check in report.checks if check.id.startswith("review_")],
        })
        if case_id == "worc-rural-consortium":
            require_approvable(draft)
            metrics = {key: row[key] for key in ("mode", "route", "seconds", "input_tokens", "output_tokens", "tool_steps")}
            metrics.update(model=prior["configuration"]["model"], revalidated=True,
                           source_sha256=old.sha256, invalid_citation_ids=invalid)
            save(output / "worc-revalidated.json", {"draft": draft.model_dump(mode="json"), "metrics": metrics})
    save(output / "guard-replay.json", {
        "measurement": "revalidation_of_captured_model_responses", "fresh_model_calls": 0,
        "source": source.name, "corpus_sha256": corpus.fingerprint, "cases": measurements,
    })


def save(path: Path, value: dict) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    revalidate(parser.parse_args().out_dir)
