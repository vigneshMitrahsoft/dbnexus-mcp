from typing import Any

import uvicorn
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

from auth import OAuthBearerMiddleware, current_oauth_claims, has_scope
from integrations import dbnexus

load_dotenv()

mcp = FastMCP(
    "dbNexus MCP",
    host="0.0.0.0",
    port=8082,
    stateless_http=True,
    json_response=True,
)


def _authorize_tool(required_scope: str) -> tuple[str | None, dict[str, Any] | None]:
    """Verify the validated JWT claims grant the required scope and contain sub."""
    claims = current_oauth_claims.get()
    if not claims:
        return None, {
            "success": False,
            "statusCode": 401,
            "error": "unauthorized",
            "message": "Missing validated OAuth token context",
        }

    if not has_scope(claims, required_scope):
        return None, {
            "success": False,
            "statusCode": 403,
            "error": "insufficient_scope",
            "message": f"Missing required scope: {required_scope}",
        }

    user_id = str(claims.get("sub", "")).strip()
    if not user_id:
        return None, {
            "success": False,
            "statusCode": 401,
            "error": "invalid_token",
            "message": "Token subject (sub) is missing",
        }

    return user_id, None


@mcp.tool()
async def list_diagrams(
    search: str = "",
    page: int = 1,
    limit: int = 20,
) -> dict[str, Any]:
    """Search and list database diagrams for the authenticated user."""
    user_id, error = _authorize_tool("diagram:list")
    if error:
        return error

    return await dbnexus.list_diagrams(
        user_id=user_id,
        search=search,
        page=page,
        limit=limit,
    )


@mcp.tool()
async def get_diagram(
    diagram_id: str,
) -> dict[str, Any]:
    """Retrieve a single diagram and its DBML by diagram ID."""
    user_id, error = _authorize_tool("diagram:read")
    if error:
        return error

    return await dbnexus.get_diagram(
        user_id=user_id,
        diagram_id=diagram_id,
    )


app = OAuthBearerMiddleware(mcp.streamable_http_app())

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8082)
