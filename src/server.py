from typing import Any

import uvicorn
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

from auth import (
    TOOL_SCOPES,
    OAuthBearerMiddleware,
    current_bearer_token,
    current_oauth_claims,
    has_scope,
)
from config import get_server_bind
from integrations import dbnexus

load_dotenv()

_host, _port = get_server_bind()

mcp = FastMCP(
    "dbNexus MCP",
    host=_host,
    port=_port,
    stateless_http=True,
    json_response=True,
)


def _authorize_tool(tool_name: str) -> tuple[str | None, dict[str, Any] | None]:
    """Verify the validated token claims grant the tool's required scope."""
    required_scope = TOOL_SCOPES[tool_name]
    claims = current_oauth_claims.get()
    if not claims:
        return None, {
            "statusCode": 401,
            "error": "unauthorized",
            "message": "Missing validated OAuth token context",
        }

    if not has_scope(claims, required_scope):
        return None, {
            "statusCode": 403,
            "error": "insufficient_scope",
            "message": f"Missing required scope: {required_scope}",
        }

    return current_bearer_token.get(), None


@mcp.tool()
async def list_diagrams(
    workspace_id: int | None = None,
) -> dict[str, Any]:
    """List diagrams created by the authenticated user, optionally filtered by workspace."""
    token, error = _authorize_tool("list_diagrams")
    if error:
        return error

    return await dbnexus.list_diagrams(
        token=token,
        workspace_id=workspace_id,
    )


@mcp.tool()
async def get_diagram(
    diagram_id: int,
) -> dict[str, Any]:
    """Retrieve a single diagram and its DBML by diagram ID."""
    token, error = _authorize_tool("get_diagram")
    if error:
        return error

    return await dbnexus.get_diagram(
        token=token,
        diagram_id=diagram_id,
    )


@mcp.tool()
async def create_diagram(
    name: str,
    workspace_id: int | None = None,
    diagram_dbml: str | None = None,
    layout: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a new diagram in dbNexus using DBML and/or structured layout."""
    token, error = _authorize_tool("create_diagram")
    if error:
        return error

    payload: dict[str, Any] = {"name": name}
    if workspace_id is not None:
        payload["workspaceId"] = workspace_id
    if diagram_dbml is not None:
        payload["diagramDbml"] = diagram_dbml
    if layout is not None:
        payload["layout"] = layout

    return await dbnexus.create_diagram(token=token, payload=payload)


@mcp.tool()
async def update_diagram(
    diagram_id: int,
    name: str | None = None,
    diagram_dbml: str | None = None,
    layout: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Update an existing diagram created by the authenticated user."""
    token, error = _authorize_tool("update_diagram")
    if error:
        return error

    payload: dict[str, Any] = {}
    if name is not None:
        payload["name"] = name
    if diagram_dbml is not None:
        payload["diagramDbml"] = diagram_dbml
    if layout is not None:
        payload["layout"] = layout

    return await dbnexus.update_diagram(
        token=token,
        diagram_id=diagram_id,
        payload=payload,
    )


@mcp.tool()
async def delete_diagram(
    diagram_id: int,
) -> dict[str, Any]:
    """Delete an existing diagram created by the authenticated user."""
    token, error = _authorize_tool("delete_diagram")
    if error:
        return error

    return await dbnexus.delete_diagram(token=token, diagram_id=diagram_id)


app = OAuthBearerMiddleware(mcp.streamable_http_app())

if __name__ == "__main__":
    uvicorn.run(app, host=_host, port=_port)
