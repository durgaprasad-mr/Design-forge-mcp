# Configuration

There is very little to configure today, and this page only lists settings the code actually reads.

## Python MCP server

The server takes no config file and is configured by how your MCP client launches it. It reads one optional environment variable, `DESIGNFORGE_FREECAD_CMD` (below).

```json
{
  "mcpServers": {
    "designforge": {
      "command": "/absolute/path/to/Design-forge-mcp/python/.venv/bin/python",
      "args": ["-m", "design_forge.server"]
    }
  }
}
```

Transport is stdio only; there is no port, token, or HTTP mode.

## Java task API

Spring Boot defaults apply, with `java/src/main/resources/application.properties` setting the application name and port:

```properties
spring.application.name=designforge
server.port=8080
```

Override the port without editing files, for example `java -jar target/designforge-java-0.1.0.jar --server.port=9090`. There is no database or authentication configuration because the service has neither.

## FreeCAD bridge

`build_with_freecad` looks for a FreeCAD command-line binary in this order: the `DESIGNFORGE_FREECAD_CMD` environment variable (full path to `freecadcmd` / `FreeCADCmd.exe`), then `freecadcmd`, `FreeCADCmd`, `freecad`, `FreeCAD` on `PATH`. Set it in the MCP client's server `env` block when FreeCAD is installed outside `PATH`. Generated macros also honour `DESIGNFORGE_OUTPUT` as an output-path override. Install steps are in [freecad-bridge.md](freecad-bridge.md).

## Not yet configurable

Auth tokens and database URLs appeared in earlier drafts of these docs but are not read by any code in this repository.
