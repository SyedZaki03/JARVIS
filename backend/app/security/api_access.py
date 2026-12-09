import hmac
import ipaddress
from starlette.responses import JSONResponse

from app.core.config import settings


def _is_loopback(host: str) -> bool:
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host.split("%", 1)[0].strip("[]")).is_loopback
    except ValueError:
        return False


class LocalApiAccessMiddleware:
    """Keep API access local by default; require a bearer token off-device."""

    def __init__(self, app, api_auth_token: str = ""):
        self.app = app
        self.api_auth_token = api_auth_token.strip()

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket") or not scope.get("path", "").startswith("/api/"):
            await self.app(scope, receive, send)
            return

        headers = {key.lower(): value for key, value in scope.get("headers", [])}
        if scope["type"] == "http" and scope.get("method") == "OPTIONS":
            await self.app(scope, receive, send)
            return

        peer = (scope.get("client") or ("", 0))[0]
        # A proxy can make a remote connection appear local. Require auth when a
        # forwarding header is present so a configured reverse proxy cannot bypass it.
        forwarded = headers.get(b"x-forwarded-for") or headers.get(b"forwarded")
        requires_auth = not _is_loopback(peer) or bool(forwarded)
        if not requires_auth:
            await self.app(scope, receive, send)
            return

        auth_header = headers.get(b"authorization", b"").decode("latin-1")
        supplied_token = auth_header[7:].strip() if auth_header.lower().startswith("bearer ") else ""
        authorized = bool(self.api_auth_token and supplied_token) and hmac.compare_digest(
            supplied_token.encode("utf-8"), self.api_auth_token.encode("utf-8")
        )
        if authorized:
            await self.app(scope, receive, send)
            return

        if scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008, "reason": "Remote API access requires a valid bearer token."})
            return

        response = JSONResponse(
            status_code=403,
            content={"detail": "Remote API access is disabled or unauthorized. Configure API_AUTH_TOKEN and send it as a Bearer token."},
        )
        await response(scope, receive, send)


def api_access_middleware_factory(app):
    return LocalApiAccessMiddleware(app, api_auth_token=settings.API_AUTH_TOKEN or "")
