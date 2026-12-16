"""Herramientas MCP de solo lectura, limitadas a un expediente y fecha."""
# ##############################################################################
# ##### EVIDENCIA · servidor MCP de solo lectura                              #####
# ##############################################################################
# Herramientas que llama el PROGRAMA en compact_agents.evidence_packet (y los
# agentes en agents.py). Limitado a un expediente y una fecha; read_only_hint.

import argparse
from pathlib import Path

from mcp.server import MCPServer
from mcp.types import ToolAnnotations

from .corpus import Corpus
from .models import BudgetTerms, INDEX, ROOT, content_id
from .research import Research


def make_server(research: Research) -> MCPServer:
    server = MCPServer("grants_evidence", log_level="WARNING")
    # Todas las herramientas son de solo lectura y no salen del corpus congelado.
    read_only = ToolAnnotations(read_only_hint=True, open_world_hint=False)

    @server.tool(annotations=read_only)
    def find_opportunities(query: str) -> dict:
        """Find published candidates in the frozen catalog. Only the selected case can be reviewed here."""
        return {"candidates": research.find_opportunities(query)}

    @server.tool(annotations=read_only)
    def get_opportunity() -> dict:
        """Get the chosen funding opportunity, document IDs, publication dates, and applicable version."""
        return research.details()

    @server.tool(annotations=read_only)
    def search_evidence(query: str, source_id: str | None = None) -> dict:
        """Search applicable English PDFs by keywords, optionally within one document ID."""
        return {"evidence": research.search(query, source_id)}

    @server.tool(annotations=read_only)
    def read_page(source_id: str, page: int, compare_version: bool = False) -> dict:
        """Read one 1-based PDF page. Set compare_version only to compare a superseded notice."""
        record = research.page(source_id, page, compare_version)
        return {"evidence": [record]} if record else {"error": "Página fuera del expediente o fecha."}

    @server.tool(annotations=read_only)
    def read_policy_pages(offset: int = 0) -> dict:
        """Read a batch of applicable source pages. Use next_offset to read the remaining pages."""
        if offset < 0:
            raise ValueError("La posición de lectura debe ser no negativa.")
        batch_size = 24
        pages = research.corpus.policy_pages(research.active_docs, offset=offset, limit=batch_size + 1)
        return {"pages": pages[:batch_size], "next_offset": offset + batch_size if len(pages) > batch_size else None}

    @server.tool(annotations=read_only)
    def get_dossier(keys: list[str] | None = None) -> dict:
        """Read the project and list fact keys. Pass selected keys for dated observations and contradictions."""
        return research.get_dossier(keys)

    @server.tool(annotations=read_only)
    def verify_conditions() -> dict:
        """Calculate the fixed eligibility, deadline, federal award range and matching checks."""
        return research.verify()

    @server.tool(annotations=read_only)
    def get_review_context() -> dict:
        """Retrieve the dated dossier, governing version, verified checks and candidate PDF excerpts together."""
        return research.review_context()

    @server.tool(annotations=read_only)
    def verify_budget(
        minimum_usd: int | None, ceiling_usd: int | None, match_basis_points: int, match_basis: str,
    ) -> dict:
        """Check the case budget against source-backed terms. 25% is 2500 bps. Basis is federal or total project cost."""
        return research.verify_budget(BudgetTerms(
            minimum_usd=minimum_usd, ceiling_usd=ceiling_usd,
            match_basis_points=match_basis_points, match_basis=match_basis,
        ))

    return server


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dossier", type=Path, required=True)
    parser.add_argument("--dossier-sha")
    parser.add_argument("--corpus-root", type=Path, default=ROOT)
    parser.add_argument("--index", type=Path, default=INDEX)
    args = parser.parse_args()
    research = Research.read(args.dossier, Corpus(root=args.corpus_root, index=args.index))
    if args.dossier_sha and content_id(research.case) != args.dossier_sha:
        parser.error("El expediente cambió durante la evaluación.")
    make_server(research).run(transport="stdio")


if __name__ == "__main__":
    main()
