def test_analyze_401_uses_api_guide(client):
    response = client.post(
        "/api/analyze-text",
        json={"problem": "401 unauthorized when calling the api"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["guide_id"] == "API-001"
    assert data["status"] == "in_progress"


def test_analyze_empty_problem_returns_400(client):
    response = client.post("/api/analyze-text", json={"problem": "   "})

    assert response.status_code == 400


def test_analyze_out_of_scope_problem_escalates(client):
    response = client.post(
        "/api/analyze-text",
        json={"problem": "my printer is offline"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "escalated"
    assert data["escalation_required"] is True
