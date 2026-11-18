"""MCP server for the Orca + Roblox learning corpus.

Read-only tools over the curated index, cheat sheets and deep research notes.
No credentials, no network calls, no writes. Runs locally over stdio.
"""

import os
import re
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field

from fastmcp import FastMCP

DOCS = Path(
    os.getenv("LEARNING_DOCS_DIR", os.path.expanduser("~/docs/orca-roblox"))
)
INDEX = DOCS / "index.md"
GUIDES = DOCS / "orca-guides"

mcp = FastMCP("orca-roblox-learning")


def _read_only(title: str) -> dict:
    """Shared annotations: all tools are local, side-effect-free reads."""
    return {
        "title": title,
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    }


def _entries():
    if not INDEX.is_file():
        raise RuntimeError(
            "Learning index not found. Set LEARNING_DOCS_DIR to a directory "
            "containing index.md."
        )
    text = INDEX.read_text(encoding="utf-8")
    topic = level = category = "unknown"
    results = []
    for line in text.splitlines():
        if line.startswith("## "):
            topic = "orca" if line.startswith("## A.") else (
                "roblox" if line.startswith("## B.") else "unknown"
            )
            level = category = "unknown"
        elif line.startswith("### "):
            heading = line[4:].strip()
            level = "beginner" if "Principiante" in heading else "advanced"
            category = heading.split("—")[-1].strip() if "—" in heading else heading
        elif line.startswith("|") and "http" in line:
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) < 4:
                continue
            num, title, url, desc = cells[:4]
            if not num.isdigit():
                continue
            results.append(
                {
                    "id": int(num),
                    "topic": topic,
                    "level": level,
                    "category": category,
                    "title": re.sub(r"\[|\]", "", title),
                    "url": url,
                    "description": desc,
                }
            )
    return results


def _doc(name: str) -> str:
    """Read a corpus .md file by basename from the root or orca-guides/."""
    if Path(name).name != name or not name.endswith(".md"):
        raise ValueError(
            f"Invalid document name {name!r}; use a plain .md filename "
            "from list_deep_research."
        )
    for base in (DOCS, GUIDES):
        path = (base / name).resolve()
        if path.is_file() and path.parent == base.resolve():
            return path.read_text(encoding="utf-8")
    raise RuntimeError(
        f"Document {name!r} not found in the learning corpus. "
        "Call list_deep_research for available filenames."
    )


@mcp.tool(annotations=_read_only("List Learning Topics"))
def list_topics() -> dict:
    """List available learning topics and their tutorial counts.

    Returns:
        dict: topics (orca/roblox), per-topic counts and the index path.
        Use search_tutorials to inspect individual entries.
    """
    entries = _entries()
    return {
        "topics": ["orca", "roblox"],
        "counts": {
            t: sum(1 for e in entries if e["topic"] == t) for t in ("orca", "roblox")
        },
        "index_path": str(INDEX),
    }


@mcp.tool(annotations=_read_only("Search Tutorials"))
def search_tutorials(
    query: Annotated[
        str,
        Field(
            description="Case-insensitive words matching title, description or category"
        ),
    ] = "",
    topic: Literal["all", "orca", "roblox"] = "all",
    level: Literal["all", "beginner", "advanced"] = "all",
    limit: Annotated[
        int, Field(description="Maximum results per page (1-40)", ge=1, le=40)
    ] = 10,
    offset: Annotated[int, Field(description="Matches to skip", ge=0)] = 0,
) -> dict:
    """Search the curated tutorial index with filtering and pagination.

    Args:
        query: case-insensitive words; all must appear in title, description or category.
        topic: "all", "orca" or "roblox".
        level: "all", "beginner" or "advanced".
        limit: max results per page (1-40, default 10).
        offset: matches to skip (default 0); use next_offset for the next page.

    Returns:
        dict: total, count, offset, results, has_more and next_offset
        (null when there is no next page).

    Examples:
        - search_tutorials(query="material", topic="orca")
        - search_tutorials(topic="roblox", level="beginner", limit=20)
        - search_tutorials(query="camera", offset=20) for the next page.
    """
    entries = _entries()
    terms = [w.lower() for w in query.split() if w]
    hits = []
    for e in entries:
        if topic != "all" and e["topic"] != topic:
            continue
        if level != "all" and e["level"] != level:
            continue
        hay = f"{e['title']} {e['description']} {e['category']}".lower()
        if terms and not all(t in hay for t in terms):
            continue
        hits.append(e)
    page = hits[offset : offset + limit]
    has_more = offset + len(page) < len(hits)
    return {
        "total": len(hits),
        "count": len(page),
        "offset": offset,
        "results": page,
        "has_more": has_more,
        "next_offset": offset + len(page) if has_more else None,
    }


@mcp.tool(annotations=_read_only("Get Learning Path"))
def get_learning_path(topic: Literal["orca", "roblox"] = "orca") -> dict:
    """Return the short 'express route' (Ruta exprés) for a topic.

    Args:
        topic: "orca" or "roblox".

    Returns:
        dict: topic and an ordered list of step strings.
    """
    text = _doc("index.md")
    key = "**Ruta exprés Orca:**" if topic == "orca" else "**Ruta exprés Roblox:**"
    line = next((ln for ln in text.splitlines() if key in ln), "")
    steps = line.split(":", 1)[-1].strip().strip(".").split(" → ")
    return {"topic": topic, "steps": [s.strip().strip("*").strip() for s in steps]}


@mcp.tool(annotations=_read_only("Get Cheat Sheet"))
def get_cheatsheet(
    topic: Literal["orca", "roblox"] = "orca",
    max_chars: Annotated[
        int,
        Field(description="Maximum characters to return (1-60000)", ge=1, le=60000),
    ] = 12000,
) -> dict:
    """Return the Orca or Roblox cheat sheet, truncated to max_chars.

    Args:
        topic: "orca" or "roblox".
        max_chars: max characters returned (1-60000, default 12000).

    Returns:
        dict: topic, total chars available and the content prefix.
    """
    text = _doc(f"{topic}-cheatsheet.md")
    return {"topic": topic, "chars": len(text), "content": text[:max_chars]}


@mcp.tool(annotations=_read_only("List Deep Research Notes"))
def list_deep_research() -> dict:
    """List deep research notes and bundled Orca guides available to read.

    Returns:
        dict: files (plain .md basenames, safe to pass to get_deep_research)
        and the configured docs directory.
    """
    files = sorted(p.name for p in DOCS.glob("*research*.md")) + sorted(
        p.name for p in GUIDES.glob("*.md")
    )
    return {"files": files, "docs_dir": str(DOCS)}


@mcp.tool(annotations=_read_only("Get Deep Research Note"))
def get_deep_research(
    name: Annotated[str, Field(description="Plain .md filename from list_deep_research")],
    max_chars: Annotated[
        int,
        Field(description="Maximum characters to return (1-60000)", ge=1, le=60000),
    ] = 16000,
) -> dict:
    """Read one deep research note or bundled Orca guide by filename.

    Args:
        name: plain .md basename from list_deep_research (no paths or "..");
            root notes and orca-guides/ entries are both accepted.
        max_chars: max characters returned (1-60000, default 16000).

    Returns:
        dict: name, total chars available and the content prefix.

    Examples:
        - get_deep_research(name="research-orca-deep.md")
        - get_deep_research(name="orca-cli.md")
    """
    text = _doc(name)
    return {"name": name, "chars": len(text), "content": text[:max_chars]}


if __name__ == "__main__":
    mcp.run()
