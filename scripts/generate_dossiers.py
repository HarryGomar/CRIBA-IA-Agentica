"""Genera expedientes ficticios reproducibles a partir de escenarios documentados."""

import argparse
from datetime import date, timedelta
import json
from pathlib import Path
from random import Random

from grants.models import Dossier, ROOT

SEED = 11310
DATA = ROOT / "data" / "synthetic"


def generate(out: Path, seed: int = SEED) -> list[Path]:
    original, expanded = (
        json.loads((DATA / name).read_bytes()) for name in ("scenarios.json", "expanded_scenarios.json")
    )
    profiles = {**original["profiles"], **expanded["profiles"]}
    scenarios = [*original["cases"], *expanded["cases"]]
    random = Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for scenario in scenarios:
        profile = profiles[scenario["profile"]]
        as_of = date.fromisoformat(scenario.get("as_of", profile["as_of"]))
        observed_on = (as_of - timedelta(days=3)).isoformat()
        inputs = dict(profile["facts"])
        inputs["request_usd"] += random.randrange(-20_000, 20_001, 1000)
        inputs.update(scenario.get("facts", {}))
        facts = {}
        for key, value in inputs.items():
            if value is None:
                continue
            if not isinstance(value, list):
                value = [{"value": value, "source": f"Expediente ficticio {scenario['id']} · {key}"}]
            facts[key] = [{"observed_on": observed_on, **record} for record in value]
        dossier = Dossier.model_validate({
            "id": scenario["id"], "opportunity": profile["opportunity"], "as_of": as_of, "synthetic": True,
            "organization": scenario.get("organization", profile["organization"]),
            "project_title": profile["project_title"],
            "project_summary": scenario.get("summary", profile["summary"]), "facts": facts,
            "documents": scenario.get("documents", []),
        })
        path = out / f"{dossier.id}.json"
        payload = dossier.model_dump_json(indent=2) + "\n"
        if path.exists() and path.read_text(encoding="utf-8") != payload:
            raise ValueError(f"Ya hay un expediente diferente en {path}. Elige otra carpeta de salida.")
        if not path.exists():
            path.write_text(payload, encoding="utf-8")
        paths.append(path)
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--out", type=Path, default=DATA / "generated")
    args = parser.parse_args()
    try:
        paths = generate(args.out, args.seed)
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
    print(f"{len(paths)} expedientes sintéticos en {args.out.resolve()}")


if __name__ == "__main__":
    main()
