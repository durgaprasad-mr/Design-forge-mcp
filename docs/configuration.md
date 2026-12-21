# Configuration

There is very little to configure today, and this page only lists settings the code actually reads.

## Python MCP server

The server takes no environment variables and no config file. It is configured entirely by how your MCP client launches it:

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

## Not yet configurable

FreeCAD paths, auth tokens, and database URLs appeared in earlier drafts of these docs but are not read by any code in this repository. They will be documented here when a CAD bridge or persistence layer actually lands.
