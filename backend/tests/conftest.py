from datetime import datetime, timedelta, timezone

import jwt
import pytest


TEST_SECRET = "test-only-signing-key-with-sufficient-length"


@pytest.fixture(autouse=True)
def authentication_settings(monkeypatch):
    monkeypatch.delenv("WARMREACH_TABLE", raising=False)
    monkeypatch.delenv("WARMREACH_DB", raising=False)
    monkeypatch.setenv("AUTH_JWT_SECRET", TEST_SECRET)
    monkeypatch.setenv("AUTH_JWT_ISSUER", "warmreach-tests")
    monkeypatch.setenv("AUTH_JWT_AUDIENCE", "warmreach-api")
    monkeypatch.delenv("AUTH_JWT_JWKS_URL", raising=False)


@pytest.fixture
def auth_headers(authentication_settings):
    def make_headers(role="coordinator", **claims):
        now = datetime.now(timezone.utc)
        token_claims = {
            "sub": "test-user",
            "role": role,
            "iss": "warmreach-tests",
            "aud": "warmreach-api",
            "iat": now,
            "exp": now + timedelta(minutes=5),
        }
        token_claims.update(claims)
        if token_claims["aud"] is None:
            del token_claims["aud"]
        token = jwt.encode(token_claims, TEST_SECRET, algorithm="HS256")
        return {"Authorization": f"Bearer {token}"}

    return make_headers


@pytest.fixture(autouse=True)
def authorize_existing_test_clients(request, auth_headers):
    # Existing API behavior tests use module-level TestClient instances.
    client = getattr(request.module, "client", None)
    if client is not None:
        client.headers.update(auth_headers())

@pytest.fixture(autouse=True)
def reset_fulfilment_store():
    from backend.app.main import fulfillment_store
    fulfillment_store.clear()
    yield
    fulfillment_store.clear()
