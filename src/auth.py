import asyncio
import contextvars
import os
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import jwt
from jwt import InvalidTokenError, PyJWKClient, PyJWKClientError
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

SCOPES_SUPPORTED = ["diagram:list", "diagram:read"]
PROTECTED_RESOURCE_METADATA_PATH = "/.well-known/oauth-protected-resource/mcp"

current_oauth_claims: contextvars.ContextVar[dict[str, Any] | None] = (
    contextvars.ContextVar("current_oauth_claims", default=None)
)


@dataclass(frozen=True)
class OAuthSettings:
    auth_server_url: str
    mcp_resource_url: str
    jwks_uri: str
    resource_metadata_url: str


def get_oauth_settings() -> OAuthSettings:
    """Load OAuth 2.1 / JWKS configuration from environment variables."""
    auth_server_url = os.getenv("AUTH_SERVER_URL", "").strip().rstrip("/")
    mcp_resource_url = os.getenv("MCP_RESOURCE_URL", "").strip().rstrip("/")
    if not auth_server_url:
        raise ValueError("AUTH_SERVER_URL environment variable is required")
    if not mcp_resource_url:
        raise ValueError("MCP_RESOURCE_URL environment variable is required")

    jwks_uri = (
        os.getenv("JWKS_URI", "").strip()
        or f"{auth_server_url}/.well-known/jwks.json"
    )

    parts = urlsplit(mcp_resource_url)
    resource_origin = f"{parts.scheme}://{parts.netloc}"
    resource_metadata_url = f"{resource_origin}{PROTECTED_RESOURCE_METADATA_PATH}"

    return OAuthSettings(
        auth_server_url=auth_server_url,
        mcp_resource_url=mcp_resource_url,
        jwks_uri=jwks_uri,
        resource_metadata_url=resource_metadata_url,
    )


def build_protected_resource_metadata() -> dict[str, Any]:
    """Build RFC 9728 OAuth Protected Resource Metadata response."""
    settings = get_oauth_settings()
    return {
        "resource": settings.mcp_resource_url,
        "authorization_servers": [settings.auth_server_url],
        "scopes_supported": SCOPES_SUPPORTED,
        "bearer_methods_supported": ["header"],
    }


class JwksVerifier:
    """Caches JWKS keys and verifies RS256 JWT access tokens."""

    def __init__(self) -> None:
        self._jwks_uri: str | None = None
        self._jwk_client: PyJWKClient | None = None

    def _get_client(self, jwks_uri: str) -> PyJWKClient:
        if self._jwk_client is None or self._jwks_uri != jwks_uri:
            self._jwks_uri = jwks_uri
            self._jwk_client = PyJWKClient(jwks_uri, cache_keys=True)
        return self._jwk_client

    def verify(self, token: str) -> dict[str, Any]:
        """Validate JWT signature, issuer, audience, and expiry."""
        settings = get_oauth_settings()
        client = self._get_client(settings.jwks_uri)
        signing_key = client.get_signing_key_from_jwt(token)

        return jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=settings.mcp_resource_url,
            issuer=settings.auth_server_url,
            options={"require": ["exp", "sub"]},
        )


_verifier = JwksVerifier()


def has_scope(claims: dict[str, Any], required_scope: str) -> bool:
    """Return True if the validated JWT claims grant the required scope."""
    raw_scope = claims.get("scope", "")
    if isinstance(raw_scope, str):
        scopes = raw_scope.split()
    elif isinstance(raw_scope, list):
        scopes = [str(s) for s in raw_scope]
    else:
        scopes = []
    return required_scope in scopes


class OAuthBearerMiddleware:
    """ASGI middleware serving Protected Resource Metadata and enforcing JWT auth on /mcp."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        method = scope.get("method", "GET").upper()

        if path == PROTECTED_RESOURCE_METADATA_PATH and method == "GET":
            try:
                metadata = build_protected_resource_metadata()
            except ValueError as exc:
                response = JSONResponse(
                    {"error": "server_error", "error_description": str(exc)},
                    status_code=500,
                )
                await response(scope, receive, send)
                return

            response = JSONResponse(metadata, status_code=200)
            await response(scope, receive, send)
            return

        if path == "/mcp":
            token = self._extract_bearer_token(scope)
            if not token:
                await self._send_unauthorized(
                    scope, receive, send, "Missing Bearer access token"
                )
                return

            try:
                claims = await asyncio.to_thread(_verifier.verify, token)
            except ValueError as exc:
                response = JSONResponse(
                    {"error": "server_error", "error_description": str(exc)},
                    status_code=500,
                )
                await response(scope, receive, send)
                return
            except (InvalidTokenError, PyJWKClientError) as exc:
                await self._send_unauthorized(
                    scope, receive, send, f"Invalid or expired token: {exc}"
                )
                return

            ctx_token = current_oauth_claims.set(claims)
            try:
                await self.app(scope, receive, send)
            finally:
                current_oauth_claims.reset(ctx_token)
            return

        await self.app(scope, receive, send)

    @staticmethod
    def _extract_bearer_token(scope: Scope) -> str | None:
        for name, value in scope.get("headers", []):
            if name.lower() == b"authorization":
                header = value.decode("latin-1")
                if header.lower().startswith("bearer "):
                    token = header[7:].strip()
                    return token or None
        return None

    @staticmethod
    async def _send_unauthorized(
        scope: Scope,
        receive: Receive,
        send: Send,
        description: str,
    ) -> None:
        try:
            resource_metadata_url = get_oauth_settings().resource_metadata_url
            www_auth = f'Bearer resource_metadata="{resource_metadata_url}"'
        except ValueError:
            www_auth = "Bearer"

        response = JSONResponse(
            {
                "error": "unauthorized",
                "error_description": description,
            },
            status_code=401,
            headers={"WWW-Authenticate": www_auth},
        )
        await response(scope, receive, send)
