FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY design_forge ./design_forge
RUN pip install --no-cache-dir .

# MCP over stdin/stdout; attach a client to the container's stdio.
CMD ["python", "-m", "design_forge.server"]
