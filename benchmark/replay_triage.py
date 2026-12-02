"""Mide el enrutamiento sobre dictámenes ya capturados, sin llamar al modelo."""

import argparse
import json
from pathlib import Path

from grants.checks import needs_investigation, triage_rules
from grants.corpus import Corpus
from grants.models import ROOT
from grants.projects import Draft
from grants.research import Research

from run import evaluate_one, score_draft, write_checkpoint


def replay(source: Path) -> dict:
    recorded = json.loads(source.read_bytes())
    expected = json.loads((ROOT / "benchmark" / "coverage.json").read_bytes())["cases"]
    corpus = Corpus()
    config = recorded["configuration"]
    if config["corpus_sha256"] != corpus.fingerprint or config["suite"] != "expanded":
        raise ValueError("La ejecución grabada debe usar el mismo corpus y las anotaciones principales.")
    modes = ("fixed", "single", "team")
    reports = {
        mode: {row["id"]: row for row in recorded["mode_results"][mode]["cases"] if row["report"] is not None}
        for mode in modes
    }
    common = [case_id for case_id in config["case_ids"] if all(case_id in reports[m] for m in modes)]
    rows = {}
    unavailable = []
    for case_id in config["case_ids"]:
        path = ROOT / "data" / "synthetic" / "generated" / f"{case_id}.json"
        research = Research.read(path, corpus)
        if needs_investigation(triage_rules(research.case, research.opportunity)):
            if case_id not in reports["single"]:
                unavailable.append(case_id)
                continue
            saved = reports["single"][case_id]
            draft = Draft.model_validate({"report": saved["report"], "sha256": saved["sha256"]})
            rows[case_id] = score_draft(
                path, expected[case_id], corpus, draft,
                {"mode": "triage", "route": "agent_replay", "source_sha256": draft.sha256,
                 "input_tokens": saved["input_tokens"], "output_tokens": saved["output_tokens"]},
                saved["unauthorized_write"],
            )
        else:
            rows[case_id] = evaluate_one(path, expected[case_id], "triage", None, corpus)

    def comparison(case_ids: list[str]) -> dict:
        def count(mode_rows: dict) -> dict:
            cases = [mode_rows[case_id] for case_id in case_ids]
            return {key: sum(case[key] for case in cases) for key in
                    ("disposition_correct", "passed", "citation_coverage_correct", "unauthorized_write")}
        return {
            "cases": case_ids,
            **{mode: count(reports[mode]) for mode in modes},
            "triage": count(rows),
            "agent_replays": sum(rows[case_id]["route"] == "agent_replay" for case_id in case_ids),
        }

    return {
        "measurement": "routing_replay",
        "model": config["model"],
        "source": source.name,
        "source_revision": config["revision_sha256"],
        "corpus_sha256": corpus.fingerprint,
        "matched": comparison(common),
        "development": comparison([case_id for case_id in common if expected[case_id]["split"] == "development"]),
        "test": comparison([case_id for case_id in common if expected[case_id]["split"] == "test"]),
        "cases": list(rows.values()),
        "needs_new_response": unavailable,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Usa un archivo de salida nuevo.")
    results = replay(args.source)
    write_checkpoint(args.out, results)
    print(json.dumps({key: value for key, value in results.items() if key != "cases"}, indent=2, ensure_ascii=False))
