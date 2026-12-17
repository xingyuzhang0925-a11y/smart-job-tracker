"""Statistics: the funnel and the interview rate per channel."""


def add(client, headers, source, *statuses):
    """Creates one application and moves it through the given statuses in order."""
    first, *rest = statuses
    job = {"company": "Acme", "position": "Developer", "source": source, "status": first}
    app_id = client.post("/api/applications", json=job, headers=headers).json()["id"]
    for status in rest:
        client.put(f"/api/applications/{app_id}", json={"status": status}, headers=headers)


def test_funnel_counts_only_applications_that_really_had_an_interview(client, new_user):
    _, _, headers = new_user()
    add(client, headers, "LinkedIn", "applied", "interview_1", "rejected")  # rejected after an interview
    add(client, headers, "LinkedIn", "applied", "rejected")  # rejected with no interview
    add(client, headers, "LinkedIn", "applied")

    funnel = client.get("/api/analytics", headers=headers).json()["funnel"]
    values = {stage["key"]: stage["value"] for stage in funnel}
    assert values["applied"] == 3
    assert values["interview"] == 1


def test_interview_rate_leaves_out_jobs_not_applied_for_yet(client, new_user):
    _, _, headers = new_user()
    add(client, headers, "LinkedIn", "applied", "interview_1")
    add(client, headers, "LinkedIn", "applied")
    add(client, headers, "LinkedIn", "wishlist")  # saved, but not applied for yet

    by_source = client.get("/api/analytics", headers=headers).json()["by_source"]
    linkedin = next(row for row in by_source if row["name"] == "LinkedIn")
    assert linkedin["count"] == 2
    assert linkedin["interview"] == 1
    assert linkedin["rate"] == 50.0