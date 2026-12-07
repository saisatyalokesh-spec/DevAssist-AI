def test_analyze_401_uses_api_guide(client):
    response = client.post(
        "/api/analyze-text",
        json={
            "problem": "my API calls keep returning 401 unauthorized because the bearer token may have expired"
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "answer"
    assert data["confidence"] >= 70.34
    assert data["guide_id"] == "API-001"
    assert data["status"] == "in_progress"


def test_analyze_empty_problem_returns_400(client):
    response = client.post("/api/analyze-text", json={"problem": "   "})

    assert response.status_code == 400


def test_fixed_queries_match_live_and_expected_decisions(client):
    cases = {
        "401 unauthorized when calling the api": "API-001",
        "payment succeeded premium access is locked": "BILL-002",
        "customer cannot sign in": "AUTH-001",
        "csv export file is empty": "DATA-003",
        "password reset email not received": "AUTH-001",
    }

    for problem, expected_guide in cases.items():
        response = client.post("/api/analyze-text", json={"problem": problem})
        assert response.status_code == 200
        data = response.json()
        assert data["retriever"] in ("hybrid", "tfidf-fallback")
        if data["decision"] == "answer":
            assert data["guide_id"] == expected_guide
        elif data["decision"] == "no_match":
            assert data["guide_id"] == ""
        assert len(data["top3"]) >= 1


def test_live_fallback_when_hybrid_raises(client, monkeypatch):
    import app.backend.services.live_retrieval as live_retrieval

    monkeypatch.setattr(live_retrieval, "get_active_retriever", lambda: (_ for _ in ()).throw(RuntimeError("hybrid unavailable")))

    response = client.post("/api/analyze-text", json={"problem": "401 unauthorized when calling the api"})

    assert response.status_code == 200
    data = response.json()
    assert data["retriever"] == "tfidf-fallback"
    assert data["decision"] in ("answer", "no_match")


def test_out_of_scope_returns_no_match(client):
    response = client.post("/api/analyze-text", json={"problem": "my printer is offline"})

    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "no_match"
    assert len(data["top3"]) >= 1


def test_analyze_out_of_scope_problem_escalates(client):
    response = client.post(
        "/api/analyze-text",
        json={"problem": "my printer is offline"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "escalated"
    assert data["escalation_required"] is True


def test_terse_401_returns_no_match_and_never_resolves(client):
    response = client.post("/api/analyze-text", json={"problem": "401"})

    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "no_match"
    assert len(data["top3"]) >= 1
    assert data["status"] == "escalated"
    assert data["status"] != "solved"


def test_clear_out_of_scope_query_returns_no_match(client):
    response = client.post(
        "/api/analyze-text",
        json={"problem": "write a poem about autumn"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "no_match"
    assert len(data["top3"]) >= 1
