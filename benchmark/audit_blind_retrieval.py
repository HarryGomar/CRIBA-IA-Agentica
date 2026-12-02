"""Inspect which frozen clauses survive the MCP evidence packet before any model call."""

import argparse
import asyncio
import json
from pathlib import Path

from grants.agents import Trace
from grants.compact_agents import evidence_packet
from grants.corpus import Corpus
from grants.proof_audit import OWNERS, specialist_pages, specialist_passages
from grants.research import Research, normalize

from blind_protocol import BLIND, verify


async def audit(directory: Path = BLIND, *, proof_audit: bool = False) -> dict:
    corpus = Corpus(root=directory / "corpus", index=directory / "evidence.sqlite3")
    seal = verify(directory, corpus)
    labels = json.loads((directory / "gold.json").read_bytes())["cases"]
    results = []
    for path in sorted((directory / "dossiers").glob("*.json")):
        trace = Trace()
        research = Research.read(path, corpus)
        packet = await evidence_packet(research, path, trace, proof_audit=proof_audit, specialists=proof_audit)
        decisive = labels[path.stem]["decisive"]
        targets = set(seal["accepted_clause_pages"][path.stem])
        clause = normalize(decisive["clause"])
        matches = [
            {"handle": handle, "citation": citation, "excerpt": number}
            for handle, (citation, number) in packet.clauses.items()
            if citation in targets and clause in normalize(trace.excerpts[citation, number])
        ]
        row = {
            "id": path.stem, "expected_page": decisive["citation"], "matches": matches,
            "page_in_packet": any(citation in targets for citation, _ in packet.clauses.values()),
            "policy_characters": len(packet.policy), "dossier_characters": len(packet.dossier),
            "mcp_calls": len(trace.tool_calls),
        }
        if proof_audit:
            topic = decisive["check"].removeprefix("review_")
            owner = OWNERS.get(topic)
            views = {role: specialist_pages(packet.policy_pages, research, role) for role in set(OWNERS.values())}
            row["specialist_matches"] = {role: sorted(page for page in targets if clause in normalize(view.get(page, "")))
                                         for role, view in sorted(views.items())}
            row["assigned_specialist_has_clause"] = bool(row["specialist_matches"].get(owner)) or topic == "deadline"
            row["indexed_matches"] = {
                role: [handle for handle, (page, text) in specialist_passages(view, research, role).items()
                       if page in targets and clause in normalize(text)]
                for role, view in sorted(views.items())
            }
        results.append(row)
    return {
        "corpus_sha256": seal["corpus_sha256"], "cases": len(results),
        "clauses_in_packet": sum(bool(row["matches"]) for row in results), "rows": results,
        **({
            "clauses_for_assigned_specialists": sum(row["assigned_specialist_has_clause"] for row in results),
            "clauses_in_indexed_passages": sum(any(row["indexed_matches"].values()) for row in results),
        } if proof_audit else {}),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=BLIND)
    parser.add_argument("--proof-audit", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = asyncio.run(audit(args.directory, proof_audit=args.proof_audit))
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        with args.out.open("x", encoding="utf-8") as stream:
            stream.write(text)
    print(f'{report["clauses_in_packet"]}/{report["cases"]} cláusulas decisivas en el paquete')
