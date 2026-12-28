import base64
import uuid

from fastapi.testclient import TestClient

from app.services import generation as generation_service


def test_health_and_generators_metadata(client: TestClient) -> None:
    assert client.get("/helloworld").json() == "Hello, World!"
    assert client.get("/health").json() == {"status": "ok", "database": "ok"}

    resp = client.get("/generators")
    assert resp.status_code == 200
    body = resp.json()
    ids = [item["id"] for item in body["generators"]]
    assert ids == ["lcg", "xorshift32", "xorshift64", "bbs", "baserandom", "randomorg"]
    assert body["limits"]["max_count"] == 10_000


def test_dedicated_and_unified_generation_endpoints(client: TestClient) -> None:
    session_id = str(uuid.uuid4())
    for endpoint, gen_name in [
        ("/lcg", "lcg"),
        ("/bbs", "bbs"),
        ("/baserandom", "baserandom"),
        ("/xorshift32", "xorshift32"),
        ("/xorshift64", "xorshift64"),
    ]:
        res = client.post(
            endpoint,
            json={"seed": 1234, "count": 20, "max_value": 100, "session_id": session_id},
        )
        assert res.status_code == 200
        payload = res.json()
        assert payload["generator"] == gen_name
        assert payload["seed"] == 1234
        assert payload["seed_source"] == "manual"
        assert payload["draw_id"] is not None
        assert len(payload["numbers"]) == 20
        assert all(0 <= n <= 100 for n in payload["numbers"])

    unified = client.post(
        "/generate",
        json={
            "generator": "xorshift64",
            "noise": [0.11, 0.22, -0.33, 0.44],
            "count": 15,
            "max_value": 50,
            "session_id": session_id,
        },
    )
    assert unified.status_code == 200
    unified_body = unified.json()
    assert unified_body["seed_source"] == "hardware"
    assert unified_body["seed"] is not None
    assert len(unified_body["numbers"]) == 15


def test_randomorg_success_and_unavailable(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(generation_service, "random_org_gen", lambda lo, hi, n: [7] * n)
    ok_resp = client.post("/randomorg", json={"count": 5, "max_value": 10})
    assert ok_resp.status_code == 200
    ok_data = ok_resp.json()
    assert ok_data["seed"] is None
    assert ok_data["seed_source"] == "external"
    assert ok_data["numbers"] == [7, 7, 7, 7, 7]

    def _fail(*_args, **_kwargs):
        raise RuntimeError("brak klucza API")

    monkeypatch.setattr(generation_service, "random_org_gen", _fail)
    err_resp = client.post("/randomorg", json={"count": 5, "max_value": 10})
    assert err_resp.status_code == 503


def test_entropy_seed_endpoint(client: TestClient) -> None:
    res = client.post("/entropy/seed", json={"samples": [0.1, -0.2, 0.3, -0.4]})
    assert res.status_code == 200
    data = res.json()
    assert data["source"] == "hardware"
    assert data["samples_count"] == 4
    assert data["seed"] > 0

    b64 = base64.b64encode(b"mikrofon-szum-sprzetowy").decode("ascii")
    res_b64 = client.post("/entropy/seed", json={"data_base64": b64})
    assert res_b64.status_code == 200
    assert res_b64.json()["seed"] > 0

    empty_res = client.post("/entropy/seed", json={})
    assert empty_res.status_code == 422


def test_global_and_session_stats_and_cleanup(client: TestClient) -> None:
    empty_global = client.get("/stats/global").json()
    assert empty_global["draws_count"] == 0
    assert empty_global["total_numbers"] == 0
    assert empty_global["mean"] is None
    assert empty_global["histogram"] == []

    session_a = str(uuid.uuid4())
    session_b = str(uuid.uuid4())

    client.post("/lcg", json={"seed": 100, "count": 40, "max_value": 100, "session_id": session_a})
    client.post("/bbs", json={"seed": 200, "count": 60, "max_value": 200, "session_id": session_b})

    global_stats = client.get("/stats/global?bins=10").json()
    assert global_stats["scope"] == "global"
    assert global_stats["draws_count"] == 2
    assert global_stats["total_numbers"] == 100
    assert len(global_stats["histogram"]) == 10
    assert len(global_stats["normalized_histogram"]) == 10
    assert sum(b["count"] for b in global_stats["histogram"]) == 100
    assert sum(b["count"] for b in global_stats["normalized_histogram"]) == 100
    assert len(global_stats["by_generator"]) == 2
    assert len(global_stats["recent_draws"]) == 2

    filtered = client.get("/stats/global?generator=lcg").json()
    assert filtered["draws_count"] == 1
    assert filtered["total_numbers"] == 40

    session_a_query = client.get(f"/stats/session?session_id={session_a}").json()
    session_a_path = client.get(f"/stats/session/{session_a}").json()
    assert session_a_query == session_a_path
    assert session_a_query["scope"] == "session"
    assert session_a_query["session_id"] == session_a
    assert session_a_query["draws_count"] == 1
    assert session_a_query["total_numbers"] == 40

    del_res = client.delete(f"/stats/session/{session_a}")
    assert del_res.status_code == 200
    assert del_res.json()["deleted_draws"] == 1

    after_delete_a = client.get(f"/stats/session/{session_a}").json()
    after_delete_global = client.get("/stats/global").json()
    assert after_delete_a["draws_count"] == 0
    assert after_delete_global["draws_count"] == 1
    assert after_delete_global["total_numbers"] == 60


def test_comparison_and_validation_errors(client: TestClient) -> None:
    client.post("/lcg", json={"seed": 11, "count": 50, "max_value": 100})
    client.post("/baserandom", json={"seed": 11, "count": 50, "max_value": 100})

    comp = client.get("/stats/comparison")
    assert comp.status_code == 200
    body = comp.json()
    assert body["reference_generator"] == "baserandom"
    assert len(body["algorithms"]) == 6
    by_id = {item["id"]: item for item in body["algorithms"]}
    assert by_id["lcg"]["observed_total_numbers"] == 50
    assert by_id["lcg"]["benchmark_ms_10k"] is not None
    assert by_id["randomorg"]["benchmark_ms_10k"] is None

    assert client.post("/lcg", json={"count": 0, "max_value": 100}).status_code == 422
    assert client.post("/lcg", json={"count": 10_001, "max_value": 100}).status_code == 422
    assert client.post("/generate", json={"generator": "unknown", "count": 5}).status_code == 422
    assert client.get("/stats/session?session_id=not-a-uuid").status_code == 422
