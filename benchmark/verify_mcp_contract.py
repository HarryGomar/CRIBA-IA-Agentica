"""Check the Grants server from a client outside the ADK workflow."""

import argparse
import asyncio
import json
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


ROOT = Path(__file__).resolve().parents[1]
TOOLS = {
    "find_opportunities", "get_opportunity", "search_evidence", "read_page", "read_policy_pages",
    "get_dossier", "verify_conditions", "get_review_context", "verify_budget",
}


async def call(session, tool, arguments):
    response = await session.call_tool(tool, arguments)
    if response.is_error:
        raise ValueError(f"MCP devolvió un error en {tool}.")
    return response.structured_content or json.loads(response.content[0].text)


async def inspect(directory: Path, case_id: str, checks):
    settings = StdioServerParameters(command=sys.executable, args=[
        "-m", "grants.mcp_server", "--dossier", str(directory / "dossiers" / f"{case_id}.json"),
        "--corpus-root", str(directory / "corpus"), "--index", str(directory / "evidence.sqlite3"),
    ])
    async with stdio_client(settings) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            info = await session.initialize()
            menu = (await session.list_tools()).tools
            assert {tool.name for tool in menu} == TOOLS
            assert all(tool.annotations and tool.annotations.read_only_hint for tool in menu)
            assert all(tool.description and tool.input_schema for tool in menu)
            return info.model_dump(mode="json", by_alias=True), await checks(session)


async def schools(session):
    arguments = {"query": "full-time coordinator of pipeline services", "source_id": "329319"}
    evidence = (await call(session, "search_evidence", arguments))["evidence"]
    assert evidence and all(row["citation"]["id"].startswith("329319:p") for row in evidence)
    page = (await call(session, "read_page", {"source_id": "329319", "page": 4}))["evidence"][0]
    assert page["applicable"] and "full-time coordinator" in " ".join(page["text"].split())
    assert len(page["citation"]["sha256"]) == 64
    denied = await call(session, "read_page", {"source_id": "283153", "page": 15, "compare_version": True})
    assert denied.get("error")
    return {"query": arguments, "search": [row["citation"] for row in evidence],
            "read_page": page["citation"], "outside_opportunity": denied}


async def staff(session, *, contradictory):
    packet = await call(session, "get_dossier", {"keys": ["full_time_site_coordinators"]})
    fact = packet["facts"][0]
    assert fact["key"] == "full_time_site_coordinators"
    expected = ("contradictorio", [2, 3]) if contradictory else ("confirmado", [3])
    assert (fact["status"], [row["value"] for row in fact["observations"]]) == expected
    assert all(row["citation"]["available_on"] <= packet["as_of"] for row in fact["observations"])
    return {"as_of": packet["as_of"], "staffing": fact}


async def rounding(session):
    base = {"minimum_usd": 50_000, "ceiling_usd": 100_000, "match_basis_points": 2500}
    results = {basis: await call(session, "verify_budget", {**base, "match_basis": basis})
               for basis in ("federal", "total")}
    assert results["federal"]["status"] == "cumple" and results["federal"]["required_match_usd"] == 25_000
    assert results["total"]["status"] == "pendiente" and results["total"]["required_match_usd"] == 33_334
    return results


async def verify(directory: Path):
    async def contradictory(session):
        return {**await schools(session), **await staff(session, contradictory=True)}

    async def as_of(session):
        return await staff(session, contradictory=False)

    info, first = await inspect(directory, "blind5-02", contradictory)
    _, second = await inspect(directory, "blind5-26", as_of)
    _, amount = await inspect(directory, "blind5-43", rounding)
    return {
        "transport": "stdio",
        "server": info["serverInfo"],
        "tools_read_only": sorted(TOOLS),
        "cases": {"blind5-02": first, "blind5-26": second, "blind5-43": amount},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=ROOT / "benchmark/blind_followup")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = asyncio.run(verify(args.directory.resolve()))
    if args.out:
        with args.out.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(f'{len(result["tools_read_only"])} herramientas de solo lectura y {len(result["cases"])} expedientes comprobados.')
