"""Exercise the deployment verifier with the real API, local keys and no AWS calls."""
from fastapi.testclient import TestClient

from infrastructure.verify_cloud import verify_api


def test_release_smoke_sequence(auth_headers, tmp_path, monkeypatch, lambda_loop):
    from backend.app import main
    from backend.app.storage import store
    import backend.app
    import sys

    # Lambda imports app as a top-level package from the root of its ZIP.
    monkeypatch.setitem(sys.modules, "app", backend.app)
    monkeypatch.setitem(sys.modules, "app.main", main)
    from backend.lambda_handler import site

    monkeypatch.setenv("WARMREACH_DB", str(tmp_path / "reports.sqlite3"))
    public = tmp_path / "public"
    public.mkdir()
    (public / "index.html").write_text("<title>WarmReach</title>", encoding="utf-8")
    (public / "sw.js").write_text("// synthetic shell", encoding="utf-8")
    with TestClient(site(public)) as session:
        key = verify_api(session, auth_headers("volunteer")["Authorization"].split()[1],
                         auth_headers("coordinator")["Authorization"].split()[1])
        assert store().get(f"audit:{key}:2")["status"] == "REVIEWED"
        assert len(store().reports()) == 1
