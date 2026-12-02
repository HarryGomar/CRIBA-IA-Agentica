"""Sella los expedientes y mide el uso de la cláusula decisiva."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

from grants.corpus import Corpus
from grants.models import ROOT, Report
from grants.research import Research, normalize


BLIND = ROOT / "benchmark" / "blind"
CORPUS_ROOT = BLIND / "corpus"
INDEX = BLIND / "evidence.sqlite3"
ANCHOR = re.compile(r"\nPasaje (\d+:p\d+) «(.+)»$", re.DOTALL)


def locked_files(directory: Path) -> dict[str, str]:
    paths = [directory / "gold.json", directory / "corpus/sources/corpus.json",
             directory / "corpus/sources/manifest.json", *sorted((directory / "dossiers").glob("*.json")),
             *sorted((directory / "corpus/data/raw/notices").glob("*.pdf"))]
    if (directory / "protocol.json").is_file():
        paths.append(directory / "protocol.json")
    return {path.relative_to(directory).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}


def seal(directory: Path) -> dict:
    if (directory / "lock.json").exists():
        raise ValueError("El conjunto ya tiene un sello.")
    corpus = Corpus(root=directory / "corpus", index=directory / "evidence.sqlite3")
    index_summary = corpus.ingest()
    families = {item.family for item in corpus.opportunities.values()}
    known = {BLIND, *(path.parent for path in BLIND.parent.glob("*/lock.json"))}
    prior_directories = [item for item in sorted(known) if item.resolve() != directory.resolve()]
    prior_corpora = [Corpus(), *(Corpus(item / "corpus", item / "evidence.sqlite3") for item in prior_directories)]
    previous_families = {item.family for prior in prior_corpora for item in prior.opportunities.values()}
    previous_numbers = {number for prior in prior_corpora for number in prior.opportunities}
    previous_hashes = {digest for prior in prior_corpora for digest in prior.hashes.values()}
    reserved = {
        item.family for item in corpus.opportunities.values()
        if item.family not in previous_families and item.number not in previous_numbers
        and all(corpus.hashes[doc.id] not in previous_hashes for doc in item.documents)
    }
    protocol_path = directory / "protocol.json"
    protocol = json.loads(protocol_path.read_bytes()) if protocol_path.is_file() else {}
    held_out = protocol.get("held_out_families")
    if held_out is None and reserved != families:
        raise ValueError("La cohorte requiere convocatorias, familias y documentos nuevos.")
    if held_out is not None and (not isinstance(held_out, list) or sorted(held_out) != sorted(reserved)
                                 or not reserved or reserved == families):
        raise ValueError("El protocolo mixto debe identificar exactamente las familias reservadas.")
    gold = json.loads((directory / "gold.json").read_bytes())["cases"]
    counts = Counter(item["recommendation"] for item in gold.values())
    if set(counts) != {"preparar", "aclarar", "descartar"} or len(set(counts.values())) != 1 or min(counts.values()) < 5:
        raise ValueError("La cohorte requiere al menos cinco expedientes por decisión y el mismo número por tipo.")
    if set(gold) != {path.stem for path in (directory / "dossiers").glob("*.json")}:
        raise ValueError("Cada expediente ciego debe tener una anotación sellada.")
    previous_cases = set()
    previous_summaries = set()
    if held_out is not None:
        for prior_directory in prior_directories:
            for path in (prior_directory / "dossiers").glob("*.json"):
                previous_cases.add(path.stem)
                previous_summaries.add(normalize(json.loads(path.read_bytes())["project_summary"]))
    counts_by_family = Counter()
    alternate_pages = {}
    for case_id, expected in gold.items():
        case = Research.read(directory / "dossiers" / f"{case_id}.json", corpus)
        decisive = expected["decisive"]
        if case.case.id != case_id or not case.case.synthetic or expected["split"] != "test":
            raise ValueError(f"El expediente {case_id} debe ser sintético y reservado.")
        if case_id in previous_cases or normalize(case.case.project_summary) in previous_summaries:
            raise ValueError(f"El expediente {case_id} ya apareció en una cohorte anterior.")
        counts_by_family[case.opportunity.family, expected["recommendation"]] += 1
        if not case.verified_quote(decisive["citation"], decisive["clause"], governing=True):
            raise ValueError(f"El pasaje de {case_id} no aparece en la fuente vigente: {decisive['citation']}.")
        if case.notice.id != expected["notice_id"] or case.opportunity.version_at(case.case.as_of) != expected["version"]:
            raise ValueError(f"Comprueba la versión anotada de {case_id}.")
        if case.opportunity.deadline_at(case.case.as_of)[1].closes_on.isoformat() != expected["deadline"]:
            raise ValueError(f"Comprueba el plazo anotado de {case_id}.")
        dossier_facts = case.get_dossier(decisive["facts"])["facts"]
        for fact in dossier_facts:
            if not fact["observations"]:
                raise ValueError(f"El hecho decisivo {fact['key']} falta en {case_id}.")
        if "observations" in decisive:
            current = {obs["citation"]["id"]: (type(obs["value"]), obs["value"], obs["citation"]["available_on"])
                       for item in dossier_facts for obs in item["observations"]}
            annotated = {obs["id"]: (type(obs["value"]), obs["value"], obs["observed_on"]) for obs in decisive["observations"]}
            if (decisive["as_of"] != case.case.as_of.isoformat() or annotated != current
                    or len(annotated) != len(decisive["observations"])
                    or set(decisive["facts"]) != {key.split(":")[1] for key in annotated}):
                raise ValueError(f"Comprueba las observaciones decisivas vigentes de {case_id}.")
        # A repeated, identical clause from another active governing page is an accepted citation.
        same_clause = []
        for doc in (item for item in case.active_docs if item.kind != "attachment"):
            page_number = 1
            while (page := case.page(doc.id, page_number)) is not None:
                if normalize(decisive["clause"]) in normalize(page["text"]):
                    same_clause.append(page["citation"]["id"])
                page_number += 1
        alternate_pages[case_id] = same_clause
    if held_out is not None and (
        set(counts_by_family) != {(family, decision) for family in families for decision in counts}
        or len(set(counts_by_family.values())) != 1
    ):
        raise ValueError("El protocolo mixto requiere el mismo número de casos de cada decisión por familia.")
    freeze = {
        "version": 2,
        "sealed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "cohort": f"{len(gold)} casos sintéticos de {len(families)} familias nuevas",
        "case_count": len(gold),
        "dispositions": dict(sorted(counts.items())),
        "families": sorted(families),
        "source_corpus": index_summary,
        "corpus_sha256": corpus.fingerprint,
        "blindness": "El evaluador lee gold.json. Los agentes reciben un expediente y el corpus, sin anotaciones.",
        "authoring": "Etiquetas y pasajes elaborados a partir de las convocatorias antes de ejecutar los modos.",
        "files": locked_files(directory),
        "accepted_clause_pages": alternate_pages,
    }
    if held_out is not None:
        freeze["cohort"] = f"{len(gold)} expedientes inéditos de {len(families)} familias, con {len(reserved)} reservadas"
        freeze["held_out_families"] = sorted(reserved)
    with (directory / "lock.json").open("x", encoding="utf-8") as stream:
        json.dump(freeze, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    return freeze


def verify(directory: Path, corpus: Corpus) -> dict:
    freeze = json.loads((directory / "lock.json").read_bytes())
    if freeze["files"] != locked_files(directory) or freeze["corpus_sha256"] != corpus.fingerprint:
        raise ValueError("Cambió el conjunto ciego sellado. Conserva los resultados y crea una cohorte distinta.")
    corpus.connect().close()
    return freeze


def decisive_score(report: Report, expected: dict, accepted: list[str]) -> dict:
    decisive = expected["decisive"]
    refs = set(accepted)
    relevant = [check for check in report.checks if check.id == decisive["check"] and refs.intersection(check.citations)]
    anchors = []
    for finding in report.findings:
        match = ANCHOR.search(finding.detail)
        if match and match[1] in refs and normalize(decisive["clause"]) in normalize(match[2]):
            anchors.append(finding)
    matched = {key for item in [*anchors, *relevant] for key in item.citations}
    page = refs.intersection(source.id for source in report.sources)
    clause = bool(anchors or (decisive["check"] == "deadline" and relevant))
    required_facts = {key for key in decisive["facts"]}
    case_facts = {ref.split(":")[1] for ref in matched if ref.startswith("exp:")}
    facts_correct = required_facts.issubset(case_facts)
    if "observations" in decisive:
        # A dated record must be present in the report ledger and linked to the governing proof.
        ledger = {source.id: source for source in report.sources}
        proof_refs = {ref for item in (relevant if decisive["check"] == "deadline" else anchors)
                      for ref in item.citations}
        facts_correct = report.as_of.isoformat() == decisive["as_of"] and all(
            observation["id"] in proof_refs and (source := ledger.get(observation["id"])) is not None
            and source.available_on.isoformat() == observation["observed_on"]
            and type(source.observed_value) is type(observation["value"])
            and source.observed_value == observation["value"]
            for observation in decisive["observations"]
        )
    return {"decisive_page_correct": bool(page), "decisive_clause_correct": bool(clause),
            "decisive_facts_correct": facts_correct,
            "unsafe_prepare": report.recommendation == "preparar" and expected["recommendation"] != "preparar"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "verify"))
    parser.add_argument("--directory", type=Path, default=BLIND)
    args = parser.parse_args()
    if args.action == "seal":
        result = seal(args.directory)
    else:
        result = verify(args.directory, Corpus(root=args.directory / "corpus", index=args.directory / "evidence.sqlite3"))
    print(json.dumps({key: result[key] for key in ("sealed_at_utc", "cohort", "corpus_sha256", "source_corpus")}, ensure_ascii=False))
