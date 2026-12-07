

def test_resolved(client, confident_analysis):
    analysis = confident_analysis

    response = client.post(
        f"/api/troubleshooting/{analysis['session_id']}/result",
        json={"result": "resolved", "note": "The token is now valid"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "solved"
    assert response.json()["escalation_required"] is False


def test_still_failing_five_times_escalates(client, confident_analysis):
    analysis = confident_analysis

    response = None
    for _ in range(5):
        response = client.post(
            f"/api/troubleshooting/{analysis['session_id']}/result",
            json={"result": "still_failing", "note": "Still failing"},
        )
        assert response.status_code == 200

    assert response.json()["status"] == "escalated"
    assert response.json()["escalation_required"] is True


def test_need_info_does_not_advance(client, confident_analysis):
    analysis = confident_analysis

    before = client.get(f"/api/sessions/{analysis['session_id']}").json()
    before_count = len(before["steps"])
    before_step = before["steps"][-1]["instruction"]

    response = client.post(
        f"/api/troubleshooting/{analysis['session_id']}/result",
        json={"result": "need_info", "note": "Which header format is required?"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"

    after = client.get(f"/api/sessions/{analysis['session_id']}").json()
    assert len(after["steps"]) == before_count
    assert after["steps"][-1]["instruction"] == before_step


def test_different_error_switches_to_billing_guide(client, confident_analysis):
    analysis = confident_analysis

    response = client.post(
        f"/api/troubleshooting/{analysis['session_id']}/result",
        json={
            "result": "different_error",
            "note": "money left the customer card but premium features remain locked",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "answer"
    assert data["status"] == "in_progress"
    assert data["guide_id"].startswith("BILL-")


def test_nonsense_different_error_does_not_switch_and_preserves_saved_solution(client, confident_analysis):
    analysis = confident_analysis
    original_guide_id = analysis["guide_id"]

    response = client.post(
        f"/api/troubleshooting/{analysis['session_id']}/result",
        json={"result": "different_error", "note": "zzzxq nonsense banana spaceship"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "no_match"
    assert data["status"] == "in_progress"
    assert data["guide_id"] == original_guide_id

    saved = client.get("/api/saved-solutions").json()
    matching = [item for item in saved if item["session_id"] == analysis["session_id"]]
    assert len(matching) == 1
    assert matching[0]["guide_id"] == original_guide_id
    assert matching[0]["guide_title"]
    assert matching[0]["steps"]
