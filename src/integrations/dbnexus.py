from typing import Any

import httpx

from config import require_env

REQUEST_TIMEOUT_SECONDS = 30.0


async def _request(
    method: str,
    path: str,
    token: str | None,
    *,
    params: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute an HTTP request against the dbNexus Public API forwarding the Bearer token."""
    try:
        base_url = require_env("DBNEXUS_API_BASE_URL").rstrip("/")
    except ValueError as exc:
        return {
            "statusCode": 500,
            "error": "Configuration Error",
            "message": str(exc),
        }

    headers: dict[str, str] = {
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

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
                json=json_body,
            )
    except httpx.RequestError as exc:
        return {
            "statusCode": 502,
            "error": "Bad Gateway",
            "message": f"Failed to reach dbNexus backend at {base_url}: {exc}",
        }

    try:
        data = response.json()
    except ValueError:
        return {
            "statusCode": response.status_code,
            "message": response.text or response.reason_phrase,
        }

    if isinstance(data, dict):
        return data

    return {"statusCode": response.status_code, "data": data}


async def list_diagrams(
    token: str | None,
    workspace_id: int | None = None,
    user_id: int | None = None,
) -> dict[str, Any]:
    """List diagrams created by the authenticated user, optionally filtered by workspace."""
    params: dict[str, Any] = {}
    if workspace_id is not None:
        params["workspaceId"] = workspace_id
    if user_id is not None:
        params["userId"] = user_id
    return await _request("GET", "/public/v1/diagrams", token, params=params or None)


async def get_diagram(
    token: str | None,
    diagram_id: int,
    user_id: int | None = None,
) -> dict[str, Any]:
    """Retrieve a single diagram by ID for the authenticated user."""
    params: dict[str, Any] = {}
    if user_id is not None:
        params["userId"] = user_id
    return await _request(
        "GET",
        f"/public/v1/diagrams/{diagram_id}",
        token,
        params=params or None,
    )


async def create_diagram(
    token: str | None,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Create a new diagram in dbNexus."""
    return await _request("POST", "/public/v1/diagrams", token, json_body=payload)


async def update_diagram(
    token: str | None,
    diagram_id: int,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Update an existing diagram in dbNexus."""
    return await _request(
        "PUT",
        f"/public/v1/diagrams/{diagram_id}",
        token,
        json_body=payload,
    )


async def delete_diagram(
    token: str | None,
    diagram_id: int,
) -> dict[str, Any]:
    """Delete an existing diagram in dbNexus."""
    return await _request("DELETE", f"/public/v1/diagrams/{diagram_id}", token)
