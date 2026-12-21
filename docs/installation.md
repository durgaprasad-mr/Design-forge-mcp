# Installation

DesignForge MCP has two independent parts: the Python MCP server and the optional Java task API. Install either or both.

## Requirements

- Python 3.10+ for the MCP server
- JDK 21 and Maven 3.6.3+ for the Java API (there is no Maven wrapper in this repo; use your installed `mvn`)

## Python MCP server

From the repository root:

```bash
cd python
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -U pip
pip install -e .
python -m design_forge.server
```

The server speaks MCP over stdin/stdout and waits silently for a client; Ctrl+C stops it. The installed `designforge` command is equivalent. See the README for the MCP client configuration snippet.

The package pins `mcp>=1.0.0,<2.0.0` because mcp 2.x renamed `FastMCP` to `MCPServer`; an uncapped install fails on import.

## Java task API

From the repository root:

```bash
cd java
mvn clean package
java -jar target/designforge-java-0.1.0.jar
```

The API listens on http://localhost:8080 (`GET`/`POST /api/design`, `GET /api/design/{id}`). Tasks are stored in memory only.

## Docker (optional)

`docker compose up --build` builds both services. Note the Python service is a stdio MCP server with no network port; in a container it only does something with a client attached to its stdin/stdout. The Java API is reachable on port 8080.

## Troubleshooting

- `ModuleNotFoundError: No module named 'mcp.server.fastmcp'` — you installed mcp 2.x outside the package pins. Reinstall with `pip install -e .` inside the virtual environment.
- MCP client cannot find the server — the client config `command` must be the virtual environment's Python (absolute path), not a bare `python`, unless that Python has the package installed.
- Java build failures — check `java -version` reports 21 and `mvn -version` works.
