import unittest

import httpx
from fastapi import FastAPI

from app.api.v1.endpoints.security import router as security_router
from app.security.api_access import LocalApiAccessMiddleware


class ApiAccessTests(unittest.IsolatedAsyncioTestCase):
    def make_app(self, token=""):
        app = FastAPI()
        app.include_router(security_router, prefix="/api/v1/security")
        app.add_middleware(LocalApiAccessMiddleware, api_auth_token=token)
        return app

    async def request(self, app, client_host, headers=None):
        transport = httpx.ASGITransport(app=app, client=(client_host, 54321))
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            return await client.get("/api/v1/security/kill-switch", headers=headers or {})

    async def test_loopback_api_access_works_without_token(self):
        response = await self.request(self.make_app(), "127.0.0.1")
        self.assertEqual(response.status_code, 200)

    async def test_remote_api_access_requires_configured_token(self):
        response = await self.request(self.make_app(), "192.168.1.30")
        self.assertEqual(response.status_code, 403)

    async def test_valid_bearer_token_allows_remote_api_access(self):
        response = await self.request(
            self.make_app("test-secret"),
            "192.168.1.30",
            {"Authorization": "Bearer test-secret"},
        )
        self.assertEqual(response.status_code, 200)

    async def test_forwarded_loopback_request_requires_token(self):
        transport = httpx.ASGITransport(app=self.make_app("test-secret"), client=("127.0.0.1", 54321))
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            response = await client.get(
                "/api/v1/security/kill-switch",
                headers={"X-Forwarded-For": "192.168.1.30"},
            )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
