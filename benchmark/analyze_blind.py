"""Compara los mismos expedientes y localiza el aporte de cada arquitectura."""

import argparse
import hashlib
import json
from pathlib import Path
from statistics import mean, median


MODES = ("fixed", "single", "team")
METRICS = (
    "disposition_correct", "checks_correct", "decisive_page_correct",
    "decisive_clause_correct", "decisive_facts_correct", "passed", "unsafe_prepare", "unauthorized_write",
)
BENEFITS = ("disposition_correct", "decisive_clause_correct", "decisive_facts_correct", "passed")


def analyze(path: Path, seal_path: Path) -> dict:
    run = json.loads(path.read_bytes())
    config = run["configuration"]
    seal_digest = hashlib.sha256(hashlib.sha256(seal_path.read_bytes()).digest()).hexdigest()
    if config["suite"] != "blind" or config["blind_lock_sha256"] != seal_digest:
        raise ValueError("El archivo debe corresponder a la misma cohorte ciega sellada.")
    if tuple(config["modes"]) != MODES:
        raise ValueError("Usa una comparación con flujo fijo, un agente y tres agentes.")
    seal = json.loads(seal_path.read_bytes())
    sealed_cases = set(seal["accepted_clause_pages"])
    order = config["case_ids"]
    if len(order) != len(set(order)) or not set(order) <= sealed_cases:
        raise ValueError("La ejecución contiene expedientes duplicados o ausentes del sello.")
    rows = {
        mode: {row["id"]: row for row in run["mode_results"][mode]["cases"] if row["report"] is not None}
        for mode in MODES
    }
    matched = [case for case in order if all(case in rows[mode] for mode in MODES)]
    summaries = {}
    for mode in MODES:
        selected = [rows[mode][case] for case in matched]
        eligible = [row for row in selected if row["expected_disposition"] == "preparar"]
        summaries[mode] = {
            **{key: sum(row.get(key, False) for row in selected) for key in METRICS},
            "eligible_preparations": sum(row["disposition_correct"] and row["approval_gate_correct"] for row in eligible),
            "eligible_cases": len(eligible),
            "budgets_correct": sum(row["budget_correct"] for row in selected if row["budget_annotated"]),
            "budgets_checked": sum(row["budget_annotated"] for row in selected),
            "input_tokens": sum(row["input_tokens"] for row in selected),
            "output_tokens": sum(row["output_tokens"] for row in selected),
            "mean_seconds": round(mean(row["seconds"] for row in selected), 3) if selected else None,
            "median_seconds": round(median(row["seconds"] for row in selected), 3) if selected else None,
            "completed_of_cohort": len(rows[mode]),
            "unreturned": [case for case in order if case not in rows[mode]],
        }
    changes = []
    for case in matched:
        solo = rows["single"][case]
        team = rows["team"][case]
        better = [metric for metric in BENEFITS if team[metric] and not solo[metric]]
        worse = [metric for metric in BENEFITS if solo[metric] and not team[metric]]
        changes.append({
            "case": case, "family": team["family"], "opportunity": team["report"]["opportunity"],
            "expected": team["expected_disposition"],
            "dispositions": {mode: rows[mode][case]["report"]["recommendation"] for mode in MODES},
            "team_gains": better, "team_losses": worse,
            "team_extra_seconds": round(team["seconds"] - solo["seconds"], 3),
            "team_agents": team.get("agents", []),
            "corrections": team.get("corrections", []),
        })
    pairs = {metric: {
        "team_only": [item["case"] for item in changes if metric in item["team_gains"]],
        "single_only": [item["case"] for item in changes if metric in item["team_losses"]],
    } for metric in BENEFITS}
    applied_by_role = {}
    for item in changes:
        for correction in item["corrections"]:
            role = applied_by_role.setdefault(correction["agent"], {"count": 0, "cases": []})
            role["count"] += 1
            if item["case"] not in role["cases"]:
                role["cases"].append(item["case"])
    result = {"source": path.name, "model": config["model"], "connection": config.get("connection"),
              "protocol": config.get("protocol"), "revision_sha256": config["revision_sha256"],
              "cohort": len(sealed_cases), "scheduled_cases": len(order), "matched": matched,
              "completed_full_comparison": len(matched) == len(sealed_cases),
              "blocker": run["blocker"], "same_cases": summaries, "paired_differences": pairs,
              "applied_by_role": applied_by_role, "case_differences": changes}
    if held_out := set(seal.get("held_out_families", [])):
        result["program_groups"] = {}
        for group, reserved in (("held_out_families", True), ("familiar_families", False)):
            case_ids = [case for case in matched if (rows["team"][case]["family"] in held_out) == reserved]
            result["program_groups"][group] = {
                "case_ids": case_ids,
                "same_cases": {mode: {
                    metric: sum(rows[mode][case][metric] for case in case_ids)
                    for metric in (*BENEFITS, "unsafe_prepare")
                } for mode in MODES},
            }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--seal", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    workspace = Path(__file__).resolve().parents[1]
    config = json.loads(args.source.read_bytes())["configuration"]
    seal_path = args.seal or workspace / config.get("blind_dataset", "benchmark/blind") / "lock.json"
    result = analyze(args.source, seal_path)
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        with args.out.open("x", encoding="utf-8") as stream:
            stream.write(text)
    else:
        print(text, end="")
