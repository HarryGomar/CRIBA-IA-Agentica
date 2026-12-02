"""Verify the frozen imported assets using only the Python standard library."""

import hashlib
import json
from pathlib import Path
import sys


def main():
    root = Path(__file__).resolve().parents[1]
    manifest_path = root / "sources" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    failures = []
    count = 0
    for entry in manifest["files"]:
        path = (root / entry["path"]).resolve()
        if not path.is_relative_to(root):
            failures.append(f"Ruta fuera del proyecto: {entry['path']}")
            continue
        if not path.is_file():
            failures.append(f"Falta: {entry['path']}")
            continue
        content = path.read_bytes()
        if len(content) != entry["bytes"]:
            failures.append(f"Tamano distinto: {entry['path']}")
        if hashlib.sha256(content).hexdigest() != entry["sha256"]:
            failures.append(f"SHA-256 distinto: {entry['path']}")
        count += 1

    api_dir = root / "data" / "raw" / "grants_gov" / "api"
    api_files = sorted(api_dir.glob("*.json"))
    for path in api_files:
        try:
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
            data = payload["data"]
            if path.name.startswith("opportunity_"):
                expected_id = int(path.stem.split("_")[1])
                if data["id"] != expected_id:
                    failures.append(f"ID inconsistente: {path.name}")
            else:
                if not isinstance(data["oppHits"], list):
                    failures.append(f"Resultados invalidos: {path.name}")
        except (ValueError, KeyError, TypeError) as exc:
            failures.append(f"JSON invalido: {path.name}: {exc}")

    if failures:
        print("Verificacion fallida:")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print(f"OK: {count} archivos importados coinciden con el manifiesto SHA-256.")
    print(f"OK: {len(api_files)} respuestas JSON se pueden leer y tienen la estructura esperada.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
