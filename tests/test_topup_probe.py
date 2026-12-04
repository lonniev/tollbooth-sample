"""PROBE: the /topup custom route answers 402 with our headers."""

from starlette.testclient import TestClient

from tollbooth_sample.server import mcp


def _client() -> TestClient:
    return TestClient(mcp.http_app())


def test_get_topup_probe_returns_402_with_l402_challenge():
    r = _client().get("/topup?probe=1", follow_redirects=False)
    assert r.status_code == 402
    assert r.headers["www-authenticate"] == 'L402 macaroon="probe", invoice="probe"'
    assert r.headers["x-tollbooth-probe"] == "1"
    assert r.headers["cache-control"] == "no-store"
    assert "probe" in r.text


def test_head_topup_probe_returns_402_headers():
    r = _client().head("/topup")
    assert r.status_code == 402
    assert r.headers["x-tollbooth-probe"] == "1"
