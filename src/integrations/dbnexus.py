import json
import logging
import os
from typing import Any

import httpx

from config import require_env

REQUEST_TIMEOUT_SECONDS = 30.0



def _is_api_token(token: str | None) -> bool:
    """Return True if token is a Public API token (mcp_... or dbn_...)."""
    return bool(token and (token.startswith("mcp_") or token.startswith("dbn_")))


def _format_dbnexus_user(user_id: str | int | None) -> str:
    """Format user_id as X-DbNexus-User header value (user_<id>)."""
    raw = str(user_id or "").strip()
    if raw.startswith("user_"):
        return raw
    return f"user_{raw}"


async def _request(
    method: str,
    path: str,
    token: str | None,
    *,
    user_id: str | int | None = None,
    params: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute an HTTP request against the dbNexus API using Public API or Internal OAuth mode."""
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

    if _is_api_token(token):
        headers["Authorization"] = f"Bearer {token}"
        target_path = f"/public/v1{path}"
    else:
        internal_secret = os.getenv("INTERNAL_SECRET", "").strip()
        if not internal_secret:
            return {
                "statusCode": 500,
                "error": "Configuration Error",
                "message": "Missing required environment variable: INTERNAL_SECRET (needed for OAuth RS256 JWT mode)",
            }
        if not user_id:
            return {
                "statusCode": 401,
                "error": "unauthorized",
                "message": "Missing user identity in OAuth token claims",
            }
        headers["X-Internal-MCP-Key"] = internal_secret
        headers["X-DbNexus-User"] = _format_dbnexus_user(user_id)
        target_path = f"/api/mcp{path}"

    logger.info(
        "Node.js request | %s %s%s params=%s body=%s",
        method,
        base_url,
        target_path,
        _format_log_payload(params),
        _format_log_payload(json_body),
    )

    try:
        async with httpx.AsyncClient(
            base_url=base_url,
            timeout=REQUEST_TIMEOUT_SECONDS,
        ) as client:
            response = await client.request(
                method=method,
                url=target_path,
                headers=headers,
                params=params,
                json=json_body,
            )
    except httpx.RequestError as exc:
        logger.error(
            "Node.js request failed | %s %s%s error=%s",
            method,
            base_url,
            target_path,
            exc,
        )
        return {
            "statusCode": 502,
            "error": "Bad Gateway",
            "message": f"Failed to reach dbNexus backend at {base_url}: {exc}",
        }

    try:
        data = response.json()
    except ValueError:
        text = response.text or response.reason_phrase
        logger.info(
            "Node.js response | %s %s status=%s body=%s",
            method,
            target_path,
            response.status_code,
            _format_log_payload(text),
        )
        return {
            "statusCode": response.status_code,
            "message": text,
        }

    logger.info(
        "Node.js response | %s %s status=%s body=%s",
        method,
        target_path,
        response.status_code,
        _format_log_payload(data),
    )

    if isinstance(data, dict):
        result = dict(data)
        result.setdefault("statusCode", response.status_code)
        if response.status_code >= 400 and response.reason_phrase:
            result.setdefault("error", response.reason_phrase)
        if response.headers.get("X-User-Deactivated"):
            result.setdefault("userDeactivated", True)
        if response.headers.get("X-Subscription-Expired"):
            result.setdefault("subscriptionExpired", True)
        return result

    return {"statusCode": response.status_code, "data": data}


async def list_diagrams(
    token: str | None,
    workspace_id: int | None = None,
    user_id: str | int | None = None,
) -> dict[str, Any]:
    """List diagrams created by the authenticated user, optionally filtered by workspace."""
    params: dict[str, Any] = {}
    if _is_api_token(token) and workspace_id is not None:
        params["workspaceId"] = workspace_id
    return await _request(
        "GET",
        "/diagrams",
        token,
        user_id=user_id,
        params=params or None,
    )


async def get_diagram(
    token: str | None,
    diagram_id: int | str,
    user_id: str | int | None = None,
) -> dict[str, Any]:
    """Retrieve a single diagram by ID for the authenticated user."""
    return await _request(
        "GET",
        f"/diagrams/{diagram_id}",
        token,
        user_id=user_id,
    )


async def create_diagram(
    token: str | None,
    payload: dict[str, Any],
    user_id: str | int | None = None,
) -> dict[str, Any]:
    """Create a new diagram in dbNexus."""
    return await _request(
        "POST",
        "/diagrams",
        token,
        user_id=user_id,
        json_body=payload,
    )


async def update_diagram(
    token: str | None,
    diagram_id: int | str,
    payload: dict[str, Any],
    user_id: str | int | None = None,
) -> dict[str, Any]:
    """Update an existing diagram in dbNexus."""
    return await _request(
        "PUT",
        f"/diagrams/{diagram_id}",
        token,
        user_id=user_id,
        json_body=payload,
    )


async def delete_diagram(
    token: str | None,
    diagram_id: int | str,
    user_id: str | int | None = None,
) -> dict[str, Any]:
    """Delete an existing diagram in dbNexus."""
    return await _request(
        "DELETE",
        f"/diagrams/{diagram_id}",
        token,
        user_id=user_id,
    )
