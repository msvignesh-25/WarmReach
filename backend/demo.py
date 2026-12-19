"""Local synthetic demo only. Never include this launcher in a cloud handler."""
import os
import secrets
import time
from pathlib import Path

import jwt
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware


def build_demo():
    if os.getenv("WARMREACH_TABLE") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
        raise RuntimeError("The demo cannot run against cloud storage")
    secret = secrets.token_hex(32)
    os.environ.pop("AUTH_JWT_JWKS_URL", None)
    os.environ.update(AUTH_JWT_SECRET=secret, AUTH_JWT_ISSUER="warmreach-local",
                      AUTH_JWT_AUDIENCE="warmreach-demo", WARMREACH_LOCAL_DEMO="true")
    os.environ.setdefault("WARMREACH_DB", "warmreach-demo.sqlite3")
    from backend.app.main import app, validate_auth_configuration
    validate_auth_configuration()
    site = FastAPI(docs_url=None, openapi_url=None, redoc_url=None)
    site.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @site.post("/demo-session/{role}")
    def session(role: str, request: Request):
        if role not in ("volunteer", "coordinator") or request.headers.get("x-demo") != "local":
            raise HTTPException(403)
        token = jwt.encode({"sub": "demo-" + role, "role": role, "iss": "warmreach-local",
                            "aud": "warmreach-demo", "exp": int(time.time()) + 1800},
                           secret, algorithm="HS256")
        return JSONResponse({"token": token}, headers={"Cache-Control": "no-store"})

    site.mount("/api", app)
    site.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[1] / "frontend/dist",
                                html=True))
    return site


if __name__ == "__main__":
    uvicorn.run(build_demo(), host="127.0.0.1", port=int(os.getenv("DEMO_PORT", "8765")),
                access_log=False)
