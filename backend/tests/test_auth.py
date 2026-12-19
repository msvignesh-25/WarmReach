from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from backend.app import main


COGNITO_ISSUER = "https://cognito-idp.us-east-1.amazonaws.com/us-east-1_example"
COGNITO_CLIENT_ID = "warmreach-test-client"
COGNITO_JWKS_URL = COGNITO_ISSUER + "/.well-known/jwks.json"


@pytest.fixture
def api_client(authentication_settings):
    with TestClient(main.app) as client:
        yield client


@pytest.fixture(autouse=True)
def reset_auth_stores():
    main.requests_store.clear()
    main.events_store.clear()
    yield
    main.requests_store.clear()
    main.events_store.clear()


@pytest.fixture
def cognito_verifier(monkeypatch, authentication_settings):
    signing_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    verification_key = signing_key.public_key()

    monkeypatch.setenv("AUTH_JWT_ISSUER", COGNITO_ISSUER)
    monkeypatch.setenv("AUTH_JWT_AUDIENCE", COGNITO_CLIENT_ID)
    monkeypatch.setenv("AUTH_JWT_JWKS_URL", COGNITO_JWKS_URL)
    monkeypatch.delenv("AUTH_JWT_SECRET", raising=False)

    class MockJwksClient:
        def __init__(self, url):
            assert url == COGNITO_JWKS_URL

        def get_signing_key_from_jwt(self, token):
            assert jwt.get_unverified_header(token)["kid"] == "cognito-test-key"
            return SimpleNamespace(key=verification_key)

    monkeypatch.setattr(main, "_jwks_client", MockJwksClient)

    def make_token(_omit=(), **overrides):
        now = datetime.now(timezone.utc)
        claims = {
            "iss": COGNITO_ISSUER,
            "client_id": COGNITO_CLIENT_ID,
            "token_use": "access",
            "sub": "cognito-test-user",
            "cognito:groups": ["coordinator"],
            "iat": now,
            "exp": now + timedelta(minutes=5),
        }
        claims.update(overrides)
        for claim in _omit:
            claims.pop(claim, None)
        return jwt.encode(
            claims,
            signing_key,
            algorithm="RS256",
            headers={"kid": "cognito-test-key"},
        )

    return make_token, signing_key


@pytest.fixture
def cognito_api_client(cognito_verifier):
    with TestClient(main.app) as client:
        yield client


@pytest.mark.parametrize("audience,expected", [
    (None, 401),
    ("another-api", 401),
    (["another-api", "warmreach-api"], 200),
])
def test_local_audience_is_independent_of_client_id(api_client, auth_headers, audience, expected):
    headers = auth_headers(aud=audience, client_id="warmreach-api")
    assert api_client.get("/assistance-requests", headers=headers).status_code == expected


@pytest.mark.parametrize("role,expected", [("volunteer", 403), (None, 403), ("coordinator", 200)])
def test_local_authorization_uses_only_role(api_client, auth_headers, role, expected):
    groups = ["volunteer"] if role == "coordinator" else ["coordinator"]
    headers = auth_headers(role, **{"cognito:groups": groups})
    assert api_client.get("/assistance-requests", headers=headers).status_code == expected


@pytest.mark.parametrize("groups,expected", [
    (["volunteer"], 403),
    ([], 403),
    ("coordinator", 403),
    (["coordinator", None], 403),
    (["coordinator"], 200),
])
def test_cognito_authorization_uses_only_groups(
    cognito_api_client, cognito_verifier, groups, expected
):
    make_token, _ = cognito_verifier
    role = "volunteer" if expected == 200 else "coordinator"
    token = make_token(role=role, **{"cognito:groups": groups})
    headers = {"Authorization": f"Bearer {token}"}
    assert cognito_api_client.get("/assistance-requests", headers=headers).status_code == expected


def test_cognito_access_token_is_accepted(cognito_api_client, cognito_verifier):
    make_token, _ = cognito_verifier
    response = cognito_api_client.get(
        "/assistance-requests",
        headers={"Authorization": f"Bearer {make_token()}"},
    )
    assert response.status_code == 200


def test_cognito_volunteer_assignment_uses_verified_subject(
    cognito_api_client, cognito_verifier
):
    make_token, _ = cognito_verifier
    coordinator = {"Authorization": f"Bearer {make_token(**{'cognito:groups': ['coordinator']})}"}
    point = cognito_api_client.post("/resource-points", headers=coordinator, json={
        "name": "Synthetic test point", "area": "DEMO_AREA_01", "provider": "Test partner",
    })
    assert point.status_code == 201
    stock = cognito_api_client.post(
        f"/resource-points/{point.json()['point_id']}/inventory",
        headers=coordinator,
        json={"resource_type": "blanket", "available_quantity": 1, "reason": "Test stock"},
    )
    assert stock.status_code == 201
    created = cognito_api_client.post("/assistance-requests", headers=coordinator, json={
        "description": "Synthetic request for one blanket.", "need_category": "blanket",
        "items_requested": ["blanket"], "location_text": "DEMO_AREA_01", "language": "en",
    })
    assert created.status_code == 201
    request_id = created.json()["request_id"]
    reviewed = cognito_api_client.patch(
        f"/assistance-requests/{request_id}/status", headers=coordinator,
        json={"status": "REVIEWED", "expected_version": 1},
    )
    assert reviewed.status_code == 200
    volunteer_token = make_token(
        sub="verified-cognito-volunteer", **{"cognito:groups": ["volunteer"]}
    )
    assigned = cognito_api_client.post(
        f"/assistance-requests/{request_id}/assignments", headers=coordinator,
        json={
            "expected_version": 2,
            "volunteer_sub": "conflicting-body-subject",
            "volunteer_access_token": volunteer_token,
            "allocations": [{"resource_id": stock.json()["resource_id"], "quantity": 1}],
        },
    )
    assert assigned.status_code == 201
    assert assigned.json()["volunteer_sub"] == "verified-cognito-volunteer"


@pytest.mark.parametrize("claims", [
    {"token_use": "id", "aud": COGNITO_CLIENT_ID},
    {"client_id": "another-app-client"},
    {"iss": COGNITO_ISSUER + "/wrong"},
    {"sub": None},
    {"sub": ""},
    {"sub": "   "},
    {"exp": 1},
])
def test_invalid_cognito_access_claims_are_rejected(
    cognito_api_client, cognito_verifier, claims
):
    make_token, _ = cognito_verifier
    response = cognito_api_client.get(
        "/assistance-requests",
        headers={"Authorization": f"Bearer {make_token(**claims)}"},
    )
    assert response.status_code == 401


@pytest.mark.parametrize("missing_claim", ["exp", "sub", "token_use", "client_id"])
def test_cognito_required_claims_are_rejected(
    cognito_api_client, cognito_verifier, missing_claim
):
    make_token, _ = cognito_verifier
    token = make_token(_omit=(missing_claim,))
    response = cognito_api_client.get(
        "/assistance-requests",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401


def test_malformed_cognito_token_is_rejected(cognito_api_client):
    response = cognito_api_client.get(
        "/assistance-requests",
        headers={"Authorization": "Bearer not.a.valid-jwt"},
    )
    assert response.status_code == 401


def test_cognito_invalid_signature_is_rejected(cognito_api_client, cognito_verifier):
    wrong_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "iss": COGNITO_ISSUER,
            "client_id": COGNITO_CLIENT_ID,
            "token_use": "access",
            "sub": "cognito-test-user",
            "cognito:groups": ["coordinator"],
            "iat": now,
            "exp": now + timedelta(minutes=5),
        },
        wrong_key,
        algorithm="RS256",
        headers={"kid": "cognito-test-key"},
    )
    response = cognito_api_client.get(
        "/assistance-requests",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401


def test_cognito_jwks_lookup_failure_is_rejected(
    cognito_api_client, cognito_verifier, monkeypatch
):
    class UnavailableJwks:
        def get_signing_key_from_jwt(self, token):
            raise RuntimeError("JWKS service unavailable")

    monkeypatch.setattr(main, "_jwks_client", lambda _url: UnavailableJwks())
    make_token, _ = cognito_verifier
    response = cognito_api_client.get(
        "/assistance-requests",
        headers={"Authorization": f"Bearer {make_token()}"},
    )
    assert response.status_code == 401


@pytest.mark.parametrize("claims", [
    {"role": None},
    {"role": ["coordinator"]},
    {"role": None, "cognito:groups": "coordinator"},
])
def test_missing_or_malformed_role_claims_are_denied(api_client, auth_headers, claims):
    response = api_client.get(
        "/assistance-requests",
        headers=auth_headers(**claims),
    )
    assert response.status_code == 403


def test_volunteer_can_submit_but_cannot_list_retrieve_or_update(
    api_client, auth_headers
):
    volunteer_headers = auth_headers("volunteer")
    created = api_client.post(
        "/assistance-requests",
        json={
            "description": "Synthetic report: a person needs a warm blanket.",
            "need_category": "blanket",
            "items_requested": ["blanket"],
            "location_text": "DEMO_AREA_01",
            "language": "en",
        },
        headers=volunteer_headers,
    )
    assert created.status_code == 201
    request_id = created.json()["request_id"]

    assert api_client.get("/assistance-requests", headers=volunteer_headers).status_code == 403
    assert api_client.get(
        f"/assistance-requests/{request_id}", headers=volunteer_headers
    ).status_code == 403
    assert api_client.patch(
        f"/assistance-requests/{request_id}/status",
        json={"status": "REVIEWED", "expected_version": 1},
        headers={**volunteer_headers, "X-Role": "coordinator"},
    ).status_code == 403
    assert main.requests_store[request_id]["status"] == "PENDING_REVIEW"


def test_coordinator_can_list_retrieve_and_update(api_client, auth_headers):
    coordinator_headers = auth_headers("coordinator")
    created = api_client.post(
        "/assistance-requests",
        json={
            "description": "Synthetic report: a person needs a warm blanket.",
            "need_category": "blanket",
            "items_requested": ["blanket"],
            "location_text": "DEMO_AREA_01",
            "language": "en",
        },
        headers=coordinator_headers,
    )
    assert created.status_code == 201
    request_id = created.json()["request_id"]

    assert api_client.get("/assistance-requests", headers=coordinator_headers).status_code == 200
    assert api_client.get(
        f"/assistance-requests/{request_id}", headers=coordinator_headers
    ).status_code == 200
    updated = api_client.patch(
        f"/assistance-requests/{request_id}/status",
        json={"status": "REVIEWED", "expected_version": 1},
        headers=coordinator_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["version"] == 2


@pytest.mark.parametrize("configuration", ["missing", "conflicting", "weak_secret"])
def test_invalid_auth_configuration_fails_startup(monkeypatch, configuration):
    monkeypatch.setenv("AUTH_JWT_ISSUER", "warmreach-tests")
    monkeypatch.setenv("AUTH_JWT_AUDIENCE", "warmreach-api")
    if configuration == "missing":
        monkeypatch.delenv("AUTH_JWT_SECRET", raising=False)
        monkeypatch.delenv("AUTH_JWT_JWKS_URL", raising=False)
    elif configuration == "conflicting":
        monkeypatch.setenv("AUTH_JWT_SECRET", "test-only-signing-key-with-sufficient-length")
        monkeypatch.setenv("AUTH_JWT_JWKS_URL", COGNITO_JWKS_URL)
    else:
        monkeypatch.setenv("AUTH_JWT_SECRET", "weak")
        monkeypatch.delenv("AUTH_JWT_JWKS_URL", raising=False)

    with pytest.raises(RuntimeError):
        with TestClient(main.app):
            pass
