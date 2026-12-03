import os
from typing import Any

import httpx

REQUEST_TIMEOUT_SECONDS = 30.0


def get_base_url() -> str:
    """Return the configured dbNexus Node.js internal API base URL from env."""
    base_url = os.getenv("DBNEXUS_API_BASE_URL", "").strip().rstrip("/")
    if not base_url:
        raise ValueError("DBNEXUS_API_BASE_URL environment variable is required")
    return base_url


def get_internal_secret() -> str:
    """Return the shared internal secret for X-Internal-MCP-Key."""
    secret = os.getenv("INTERNAL_SECRET", "").strip()
    if not secret:
        raise ValueError("INTERNAL_SECRET environment variable is required")
    return secret


async def _request(
    method: str,
    path: str,
    user_id: str,
    *,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute an authenticated internal HTTP request against the Node.js MCP API."""
    try:
        base_url = get_base_url()
        internal_secret = get_internal_secret()
    except ValueError as exc:
        return {
            "success": False,
            "statusCode": 500,
            "error": "Configuration Error",
            "message": str(exc),
        }

    headers = {
        "X-Internal-MCP-Key": internal_secret,
        "X-DbNexus-User": str(user_id),
        "Accept": "application/json",
    }

    try:
        async with httpx.AsyncClient(
            base_url=base_url,
            timeout=REQUEST_TIMEOUT_SECONDS,
        ) as client:
            response = await client.request(
                method=method,
                url=path,
                headers=headers,
                params=params,
            )
    except httpx.RequestError as exc:
        return {
            "success": False,
            "statusCode": 502,
            "error": "Bad Gateway",
            "message": f"Failed to reach dbNexus backend at {base_url}: {exc}",
        }

    try:
        data = response.json()
    except ValueError:
        return {
            "success": False,
            "statusCode": response.status_code,
            "message": response.text or response.reason_phrase,
        }

    if isinstance(data, dict):
        return data

    return {"success": not response.is_error, "statusCode": response.status_code, "data": data}


async def list_diagrams(
    user_id: str,
    search: str = "",
    page: int = 1,
    limit: int = 20,
) -> dict[str, Any]:
    """List diagrams belonging to the authenticated user."""
    params: dict[str, Any] = {
        "page": page,
        "limit": limit,
    }
    if search:
        params["search"] = search
    return await _request("GET", "/api/mcp/diagrams", user_id, params=params)


async def get_diagram(
    user_id: str,
    diagram_id: str,
) -> dict[str, Any]:
    """Retrieve a single diagram including its DBML for the authenticated user."""
    return await _request("GET", f"/api/mcp/diagrams/{diagram_id}", user_id)
