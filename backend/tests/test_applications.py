"""Applications: data isolation between users, the event log and automatic reminders."""
from datetime import datetime, timedelta

JOB = {"company": "Acme", "position": "Backend Developer"}


def test_a_user_cannot_see_or_change_another_users_application(client, new_user):
    _, _, alice = new_user()
    _, _, bob = new_user()
    app_id = client.post("/api/applications", json=JOB, headers=alice).json()["id"]

    # Bob gets 404 for Alice's record, so he cannot even tell that it exists.
    assert client.get(f"/api/applications/{app_id}", headers=bob).status_code == 404
    assert client.put(f"/api/applications/{app_id}", json={"notes": "changed"}, headers=bob).status_code == 404
    assert client.delete(f"/api/applications/{app_id}", headers=bob).status_code == 404
    assert client.get("/api/applications", headers=bob).json() == []

    # Alice still has her record, unchanged.
    mine = client.get(f"/api/applications/{app_id}", headers=alice)
    assert mine.status_code == 200
    assert mine.json()["notes"] == ""


def test_changing_the_status_adds_an_event_to_the_timeline(client, new_user):
    _, _, headers = new_user()
    created = client.post("/api/applications", json=JOB, headers=headers).json()
    assert created["status"] == "wishlist"
    assert len(created["events"]) == 1  # the "created" event

    updated = client.put(
        f"/api/applications/{created['id']}", json={"status": "applied"}, headers=headers
    ).json()
    assert updated["status"] == "applied"
    assert len(updated["events"]) == 2
    moves = [(e["from_status"], e["to_status"]) for e in updated["events"]]
    assert ("wishlist", "applied") in moves


def test_saving_without_a_status_change_adds_no_event(client, new_user):
    _, _, headers = new_user()
    created = client.post("/api/applications", json=JOB, headers=headers).json()
    updated = client.put(
        f"/api/applications/{created['id']}", json={"notes": "called the recruiter"}, headers=headers
    ).json()
    assert updated["notes"] == "called the recruiter"
    assert len(updated["events"]) == 1


def test_applying_creates_a_follow_up_reminder_seven_days_later(client, new_user):
    _, _, headers = new_user()
    app = client.post("/api/applications", json={**JOB, "status": "applied"}, headers=headers).json()

    reminders = client.get("/api/reminders", headers=headers).json()
    assert len(reminders) == 1
    applied_at = datetime.fromisoformat(app["applied_at"])
    remind_at = datetime.fromisoformat(reminders[0]["remind_at"])
    assert remind_at - applied_at == timedelta(days=7)
