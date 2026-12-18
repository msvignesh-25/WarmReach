"""Run from a clean Linux directory containing the unpacked Lambda archive."""
import asyncio
import os
import sys
from pathlib import Path
from secrets import token_hex

sys.path.insert(0, str(Path.cwd()))
os.environ.update(AUTH_JWT_ISSUER="package-test", AUTH_JWT_AUDIENCE="test",
                  AUTH_JWT_SECRET=token_hex(32))
for name in ("AUTH_JWT_JWKS_URL", "WARMREACH_TABLE", "WARMREACH_DB"):
    os.environ.pop(name, None)
from lambda_handler import handler


def invoke(path, expected, method="GET"):
    response = handler({
        "version": "2.0", "rawQueryString": "", "headers": {"host": "example.invalid"},
        "requestContext": {"http": {"method": method, "path": path,
                                    "sourceIp": "127.0.0.1", "protocol": "HTTP/1.1"}},
        "rawPath": path, "isBase64Encoded": False,
    }, {})
    if response["statusCode"] != expected:
        raise AssertionError((path, response["statusCode"], expected))
    print(method, path, expected)
    return response


if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        if Path("demo.py").exists():
            raise AssertionError("Local role issuer present")
        invoke("/", 200)
        invoke("/sw.js", 200)
        invoke("/manifest.webmanifest", 200)
        for asset in Path("public/assets").iterdir():
            invoke("/assets/" + asset.name, 200)
        invoke("/api/health", 200)
        invoke("/health", 200)
        invoke("/api/assistance-requests", 401)
        invoke("/assistance-requests", 401)
        invoke("/demo-session/coordinator", 404, "POST")
    finally:
        loop.close()
