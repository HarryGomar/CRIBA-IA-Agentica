"""Check the revised arithmetic against the 60 development cases without model calls."""

import argparse
import json
from pathlib import Path

from grants.corpus import Corpus
from grants.models import AgentReview, ROOT
from grants.proof_audit import corroborate_budget, evidence_fields, specialist_pages, specialist_passages
from grants.research import Research
from grants.review import consolidate

if __package__:
    from .blind_protocol import verify
else:
    from blind_protocol import verify


def measure() -> dict:
    directory = ROOT / "benchmark/blind_fresh"
    source = ROOT / "benchmark/evidence/blind-fresh-gemini.json"
    corpus = Corpus(directory / "corpus", directory / "evidence.sqlite3")
    verify(directory, corpus)
    baseline = json.loads(source.read_bytes())["mode_results"]["team"]["cases"]
    labels = json.loads((directory / "gold.json").read_bytes())["cases"]
    empty = AgentReview(recommendation="aclarar", summary="Verificar presupuesto.", findings=[],
                        questions=[], missing_documents=[], tasks=[])
    rows = []
    for recorded in baseline:
        key = recorded["id"]
        expected = labels[key]
        if not expected["budget"] and "review_budget" not in expected["checks"]:
            continue
        research = Research.read(directory / "dossiers" / f"{key}.json", corpus)
        pages = specialist_pages(corpus.policy_pages(research.active_docs), research, "revisor")
        passages = specialist_passages(pages, research, "revisor")
        records = research.get_dossier(list(research.case.facts))["facts"]
        fields = evidence_fields({str(index): entry["citation"]["id"] for index, entry in enumerate(
            item for record in records for item in record["observations"]
        )})
        review, receipts = corroborate_budget(research, empty, passages, fields)
        refs = {ref for receipt in receipts for ref in receipt["citations"]}
        report, rejected = consolidate(research, review, refs)
        if rejected:
            raise ValueError(f"{key}: citas rechazadas en la comprobación aritmética.")
        budget = next(check for check in report.checks if check.id == "review_budget")
        captured = next(item for item in recorded["report"]["checks"] if item["id"] == "review_budget")
        amounts = {name: getattr(report, name) for name in expected["budget"]}
        rechecked = {name: value if value is not None else recorded["report"][name] for name, value in amounts.items()}
        rows.append({
            "case": key, "expected_amounts": expected["budget"],
            "captured_amounts": {name: recorded["report"][name] for name in expected["budget"]},
            "rechecked_amounts": rechecked, "budget_correct_before": recorded["budget_correct"],
            "budget_correct_after": rechecked == expected["budget"],
            "expected_budget_status": expected["checks"].get("review_budget"),
            "captured_budget_status": captured["status"],
            "arithmetic_status": budget.status if receipts else None,
            "verified_calculations": receipts,
        })
    annotated = [row for row in rows if row["expected_amounts"]]
    return {
        "method": "Source retrieval and deterministic arithmetic on the development cohort. No generated reports.",
        "fresh_model_calls": 0, "source": source.name, "cases_with_budget_checks": len(rows),
        "annotated_calculations": len(annotated),
        "correct_before": sum(row["budget_correct_before"] for row in annotated),
        "correct_after": sum(row["budget_correct_after"] for row in annotated),
        "locked_violations_confirmed": [row["case"] for row in rows
                                        if row["expected_budget_status"] == "bloquea" == row["arithmetic_status"]],
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = measure()
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({key: value for key, value in result.items() if key != "rows"}, ensure_ascii=False))
