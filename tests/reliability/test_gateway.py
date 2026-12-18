"""Exercise the HTTP API v2 adapter locally without AWS credentials."""
import json

from mangum import Mangum

from backend.app.main import app


def test_gateway_event_and_authentication(auth_headers, lambda_loop):
    handler = Mangum(app)
    event = {
        "version": "2.0", "rawQueryString": "", "headers": {"host": "example.invalid"},
        "requestContext": {"http": {"method": "GET", "path": "/assistance-requests",
                                    "sourceIp": "127.0.0.1", "protocol": "HTTP/1.1"}},
        "rawPath": "/assistance-requests", "isBase64Encoded": False,
    }
    assert handler(event, {})["statusCode"] == 401
    event["headers"].update(auth_headers("volunteer"))
    assert handler(event, {})["statusCode"] == 403
    event["headers"].update(auth_headers("coordinator"))
    response = handler(event, {})
    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {"items": [], "count": 0}
