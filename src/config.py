import os


def require_env(name: str) -> str:
    """Return a non-empty environment variable or raise ValueError."""
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"{name} environment variable is required")
    return value


def get_server_bind() -> tuple[str, int]:
    """Return (host, port) for the MCP HTTP server from environment variables."""
    host = os.getenv("MCP_HOST", "0.0.0.0").strip() or "0.0.0.0"
    raw_port = os.getenv("MCP_PORT", "").strip() or os.getenv("PORT", "").strip()
    if not raw_port:
        raise ValueError("MCP_PORT (or PORT) environment variable is required")
    try:
        port = int(raw_port)
    except ValueError as exc:
        raise ValueError(f"MCP_PORT must be an integer, got: {raw_port}") from exc
    return host, port
