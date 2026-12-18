English | [Español](README.es.md)

# orca-roblox-learning-mcp

A read-only [Model Context Protocol](https://modelcontextprotocol.io) server that exposes a local learning corpus about Orca and Roblox Studio to any MCP client (Claude, OpenCode, Orca and others). Agents can search tutorials, read cheat sheets and open research notes without any network access or write permissions.

> **Documentation repo.** This publishes the server code and its configuration. The learning corpus itself (tutorial Markdown, cheat sheets, research notes) is my own material and stays private, so the server reads it from a directory you point it at.

## Why

I keep a set of Markdown notes about two tools I use daily. Agents work better when they can look things up in those notes instead of guessing or reading whole files into context. This server gives them a narrow, safe read interface:

- Small tool surface: six read-only tools.
- Results are capped by `max_chars` and `limit`, so one lookup never floods the context window.
- Error messages say how to fix the problem (for example, which environment variable to set).

## Architecture

```mermaid
flowchart LR
  subgraph Clients
    C1[Claude]
    C2[OpenCode]
    C3[Orca]
  end
  subgraph Server["server.py (FastMCP, stdio)"]
    T1[list_topics]
    T2[search_tutorials]
    T3[get_learning_path]
    T4[get_cheatsheet]
    T5[list_deep_research]
    T6[get_deep_research]
    R[Read-only file access]
  end
  IDX[(index.md)]
  CS[(Cheat sheets)]
  DR[(Research notes and guides)]
  C1 -- stdio --> Server
  C2 -- stdio --> Server
  C3 -- stdio --> Server
  T1 --> R
  T2 --> R
  T3 --> R
  T4 --> R
  T5 --> R
  T6 --> R
  R --> IDX
  R --> CS
  R --> DR
```

Data is read from disk on every call, so updating the corpus is reflected immediately with no server restart.

## Tools

| Tool | What it does |
|---|---|
| `list_topics` | Lists the topics and their counts (Orca and Roblox). |
| `search_tutorials(query, topic, level, limit)` | Searches the tutorial index. |
| `get_learning_path(topic)` | Returns the short learning path for Orca or Roblox. |
| `get_cheatsheet(topic, max_chars)` | Returns the cheat sheet for a topic. |
| `list_deep_research` | Lists research notes and official guides. |
| `get_deep_research(name, max_chars)` | Reads one note or guide by filename. |

Every tool is annotated as read-only for MCP clients that honour the hint.

## Security and design decisions

- **No credentials, no network, no writes.** The server only opens files under `LEARNING_DOCS_DIR`.
- **Read-only annotations on every tool**, so clients can auto-approve them without weakening the write boundary.
- **Basename lookups for documents.** `get_deep_research` takes a filename and resolves it only within the corpus folders, which blocks path traversal through the tool arguments.
- **Configuration through one environment variable** (`LEARNING_DOCS_DIR`) with a default under the user's home directory, so nothing private is hard-coded in the source.
- **Self-check with an evaluation file.** `evaluation.xml` holds ten read-only questions an agent should be able to answer with this server. I use it as a regression test when I change tool descriptions.

## Requirements

- Python 3.11 or newer.
- [`uv`](https://docs.astral.sh/uv/), which installs `fastmcp` (2.x) automatically.

## Running it

```bash
export LEARNING_DOCS_DIR=~/docs/orca-roblox   # folder with index.md, cheat sheets and notes
uv run --project /path/to/orca-roblox-learning-mcp python server.py
```

If the index is missing, the server returns a message that names the variable to set.

## Registering it with a client

Add a `stdio` server entry that runs the command above. For example, in a Claude Code MCP configuration:

```json
{
  "mcpServers": {
    "learning-index": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "--project", "/path/to/orca-roblox-learning-mcp", "python", "server.py"],
      "env": { "LEARNING_DOCS_DIR": "/path/to/your/corpus" }
    }
  }
}
```

Replace both paths with your own. Other clients use the same command with their own configuration format.

## Repository layout

```
server.py          the MCP server (six tools)
evaluation.xml     ten read-only evaluation questions
pyproject.toml     project metadata and dependencies
uv.lock            pinned dependency lock
```

## License

AGPL-3.0. See [LICENSE](LICENSE). `fastmcp` is a third-party dependency under its own license, installed from PyPI and not vendored here.
