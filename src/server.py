
from mcp.server.fastmcp import FastMCP

from data_store import fetch_diagrams, fetch_diagram


mcp = FastMCP(
    "dbNexus Sample MCP",
    host="0.0.0.0",
    port=8080,
    stateless_http=True,
    json_response=True
)


@mcp.tool()
async def list_diagrams(
    search: str = "",
    page: int = 1,
    limit: int = 20
) -> dict:
    """Search and list database diagrams."""

    return fetch_diagrams(
        search=search,
        page=page,
        limit=limit
    )


@mcp.tool()
async def get_diagram(
    diagram_id: str
) -> dict:
    """Retrieve diagram details and DBML."""

    diagram = fetch_diagram(diagram_id)

    if not diagram:
        return {
            "error": "Diagram not found",
            "diagram_id": diagram_id
        }

    return diagram


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
