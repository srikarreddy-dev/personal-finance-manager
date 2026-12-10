"""Bounded process-local admission and request buffering for the small staging API."""
import asyncio

from starlette.responses import JSONResponse


class AdmissionMiddleware:
    MAX_BODY = 65536
    MAX_IN_FLIGHT = 16
    MAX_AUTH_IN_FLIGHT = 2

    def __init__(self, app):
        self.app = app
        self.in_flight = 0
        self.auth_in_flight = 0

    async def reject(self, scope, receive, send, code, detail):
        headers = {"Retry-After": "2"} if code == 503 else {}
        await JSONResponse({"detail": detail}, status_code=code, headers=headers)(
            scope, receive, send,
        )

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path, method = scope["path"], scope["method"]
        if method == "GET" and path in {"/health/live", "/health/ready"}:
            await self.app(scope, receive, send)
            return
        auth = method == "POST" and path.rstrip("/") in {
            "/auth/register", "/auth/token", "/auth/password",
        }
        if self.in_flight >= self.MAX_IN_FLIGHT or (
            auth and self.auth_in_flight >= self.MAX_AUTH_IN_FLIGHT
        ):
            await self.reject(scope, receive, send, 503, "Server busy. Please retry.")
            return
        self.in_flight += 1
        if auth:
            self.auth_in_flight += 1
        try:
            if method in {"POST", "PUT", "PATCH"}:
                body = bytearray()
                try:
                    async with asyncio.timeout(10):
                        while True:
                            message = await receive()
                            if message["type"] == "http.disconnect":
                                return
                            body.extend(message.get("body", b""))
                            if len(body) > self.MAX_BODY:
                                await self.reject(scope, receive, send, 413, "Request too large.")
                                return
                            if not message.get("more_body", False):
                                break
                except TimeoutError:
                    await self.reject(scope, receive, send, 408, "Request timed out.")
                    return
                delivered = False

                async def buffered_receive():
                    nonlocal delivered
                    if not delivered:
                        delivered = True
                        return {"type": "http.request", "body": bytes(body), "more_body": False}
                    return await receive()

                await self.app(scope, buffered_receive, send)
            else:
                await self.app(scope, receive, send)
        finally:
            self.in_flight -= 1
            if auth:
                self.auth_in_flight -= 1
