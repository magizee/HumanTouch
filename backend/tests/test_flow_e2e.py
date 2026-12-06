"""End-to-end happy-path test through the full API flow, with the heavy
model-backed services (brief_writer's LLM call, ai_slop_detector's classifier)
monkeypatched to deterministic stubs — no network, no API cost, no GPU.

NOTE: `ai_slop_detector`/`brief_writer` are imported *inside* each test, after
the `client` fixture has run. The `client` fixture reloads every `app.*`
module (to pick up a fresh, per-test DATABASE_URL), which mints new module
objects — a module-level import above would patch a stale object the live
app code no longer references.
"""


def test_happy_path_upload_to_deliverable(client, monkeypatch, low_res_rgb_image):
    from app.services import ai_slop_detector, brief_writer

    monkeypatch.setattr(brief_writer, "_default_llm_call", lambda prompt: "Fix the resolution.")
    monkeypatch.setattr(
        ai_slop_detector,
        "_default_classifier",
        lambda path: {"label": "human", "score": 0.95},
    )

    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            "/drafts",
            data={"use_case_medium": "paper cup", "use_case_size_mm": "80x80", "use_case_format": "print"},
            files={"file": ("draft.png", f, "image/png")},
        )
    assert response.status_code == 200
    draft_id = response.json()["id"]

    response = client.post(f"/drafts/{draft_id}/analyze")
    assert response.status_code == 200
    flags = response.json()["flags"]
    assert len(flags) > 0

    response = client.post(f"/drafts/{draft_id}/brief")
    assert response.status_code == 200
    assert response.json()["brief_text"]

    response = client.get(f"/drafts/{draft_id}/matches")
    assert response.status_code == 200
    matches = response.json()
    assert len(matches) > 0
    top_designer_id = matches[0]["designer"]["id"]

    response = client.post(f"/drafts/{draft_id}/select", json={"designer_id": top_designer_id})
    assert response.status_code == 200

    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            f"/drafts/{draft_id}/revisions",
            params={"designer_id": top_designer_id},
            files={"file": ("revision.png", f, "image/png")},
        )
    assert response.status_code == 200
    revision_id = response.json()["id"]

    response = client.post(f"/revisions/{revision_id}/check")
    assert response.status_code == 200
    body = response.json()
    assert body["result"] == "pass"
    assert body["draft_status"] == "delivered"

    response = client.get(f"/drafts/{draft_id}/deliverable")
    assert response.status_code == 200
    assert response.json()["final_file_path"]

    response = client.get(f"/drafts/{draft_id}")
    assert response.status_code == 200
    assert response.json()["status"] == "delivered"

    response = client.get("/drafts")
    assert response.status_code == 200
    assert any(d["id"] == draft_id for d in response.json())


def test_failed_check_loops_back_to_needs_revision(client, monkeypatch, low_res_rgb_image):
    from app.services import ai_slop_detector

    monkeypatch.setattr(
        ai_slop_detector,
        "_default_classifier",
        lambda path: {"label": "artificial", "score": 0.9},
    )

    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            "/drafts",
            data={"use_case_medium": "paper cup", "use_case_size_mm": "80x80", "use_case_format": "print"},
            files={"file": ("draft.png", f, "image/png")},
        )
    draft_id = response.json()["id"]

    designers = client.get("/designers").json()
    designer_id = designers[0]["id"]

    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            f"/drafts/{draft_id}/revisions",
            params={"designer_id": designer_id},
            files={"file": ("revision.png", f, "image/png")},
        )
    revision_id = response.json()["id"]

    response = client.post(f"/revisions/{revision_id}/check")
    body = response.json()
    assert body["result"] == "fail"
    assert body["draft_status"] == "needs_revision"

    response = client.get(f"/drafts/{draft_id}/deliverable")
    assert response.status_code == 404
