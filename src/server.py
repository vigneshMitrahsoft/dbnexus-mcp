import logging
from collections.abc import Awaitable, Callable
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

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("dbnexus_mcp")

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


async def _execute_tool(
    tool_name: str,
    query: dict[str, Any],
    action: Callable[[str | None, str | int | None], Awaitable[dict[str, Any]]],
) -> dict[str, Any]:
    """Log the incoming MCP tool query, authorize it, run it, and log the response."""
    claims = current_oauth_claims.get() or {}
    user_id = claims.get("sub") or claims.get("userId")
    user_label = user_id or "anonymous"
    logger.info(
        "MCP tool query | tool=%s user=%s args=%s",
        tool_name,
        user_label,
        dbnexus._format_log_payload(query),
    )

    token, error = _authorize_tool(tool_name)
    if error:
        logger.warning(
            "MCP tool rejected | tool=%s user=%s response=%s",
            tool_name,
            user_label,
            dbnexus._format_log_payload(error),
        )
        return error

    result = await action(token, user_id)
    logger.info(
        "MCP tool response | tool=%s user=%s status=%s response=%s",
        tool_name,
        user_label,
        result.get("statusCode"),
        dbnexus._format_log_payload(result),
    )
    return result


@mcp.tool()
async def list_diagrams(
    workspace_id: int | None = None,
) -> dict[str, Any]:
    """List diagrams created by the authenticated user, optionally filtered by workspace."""
    return await _execute_tool(
        "list_diagrams",
        {"workspace_id": workspace_id},
        lambda token, user_id: dbnexus.list_diagrams(
            token=token,
            workspace_id=workspace_id,
            user_id=user_id,
        ),
    )


@mcp.tool()
async def get_diagram(
    diagram_id: int | str,
) -> dict[str, Any]:
    """Retrieve a single diagram and its DBML by diagram ID."""
    return await _execute_tool(
        "get_diagram",
        {"diagram_id": diagram_id},
        lambda token, user_id: dbnexus.get_diagram(
            token=token,
            diagram_id=diagram_id,
            user_id=user_id,
        ),
    )


@mcp.tool()
async def create_diagram(
    name: str,
    workspace_id: int | None = None,
    diagram_dbml: str | None = None,
    layout: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a new diagram in dbNexus using DBML and/or structured layout."""
    payload: dict[str, Any] = {"name": name}
    if workspace_id is not None:
        payload["workspaceId"] = workspace_id
    if diagram_dbml is not None:
        payload["diagramDbml"] = diagram_dbml
    if layout is not None:
        payload["layout"] = layout

    return await _execute_tool(
        "create_diagram",
        {"name": name, "workspace_id": workspace_id, "has_dbml": diagram_dbml is not None, "has_layout": layout is not None},
        lambda token, user_id: dbnexus.create_diagram(
            token=token,
            payload=payload,
            user_id=user_id,
        ),
    )


@mcp.tool()
async def update_diagram(
    diagram_id: int | str,
    name: str | None = None,
    diagram_dbml: str | None = None,
    layout: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Update an existing diagram created by the authenticated user."""
    payload: dict[str, Any] = {}
    if name is not None:
        payload["name"] = name
    if diagram_dbml is not None:
        payload["diagramDbml"] = diagram_dbml
    if layout is not None:
        payload["layout"] = layout

    return await _execute_tool(
        "update_diagram",
        {"diagram_id": diagram_id, "name": name, "has_dbml": diagram_dbml is not None, "has_layout": layout is not None},
        lambda token, user_id: dbnexus.update_diagram(
            token=token,
            diagram_id=diagram_id,
            payload=payload,
            user_id=user_id,
        ),
    )


@mcp.tool()
async def delete_diagram(
    diagram_id: int | str,
) -> dict[str, Any]:
    """Delete an existing diagram created by the authenticated user."""
    return await _execute_tool(
        "delete_diagram",
        {"diagram_id": diagram_id},
        lambda token, user_id: dbnexus.delete_diagram(
            token=token,
            diagram_id=diagram_id,
            user_id=user_id,
        ),
    )


app = OAuthBearerMiddleware(mcp.streamable_http_app())

if __name__ == "__main__":
    uvicorn.run(app, host=_host, port=_port)
