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
            data={
                "use_case_medium": "paper cup",
                "use_case_size_mm": "80x80",
                "use_case_format": "print",
                "category": "logo",
            },
            files=[("files", ("draft.png", f, "image/png"))],
        )
    assert response.status_code == 200
    draft_id = response.json()[0]["id"]

    response = client.post(f"/drafts/{draft_id}/analyze")
    assert response.status_code == 200
    body = response.json()
    flags = body["flags"]
    assert len(flags) > 0
    assert 0 <= body["overall_score"] <= 100
    assert "ai_generated" in body["dimension_scores"]

    response = client.post(f"/drafts/{draft_id}/brief")
    assert response.status_code == 200
    assert response.json()["brief_text"]

    response = client.get(f"/drafts/{draft_id}/matches")
    assert response.status_code == 200
    matches = response.json()
    assert len(matches) > 0
    top_designer_id = matches[0]["designer"]["id"]
    assert matches[0]["designer"]["role"]
    assert matches[0]["designer"]["rating"] > 0

    response = client.get(f"/drafts/{draft_id}/message-draft")
    assert response.status_code == 200
    message_text = response.json()["message_text"]
    assert "paper cup" in message_text

    response = client.post(
        f"/drafts/{draft_id}/select",
        data={
            "designer_id": top_designer_id,
            "message_text": message_text,
            "additional_comments": "Please keep the color scheme.",
        },
    )
    assert response.status_code == 200
    assert response.json()["message_text"] == message_text

    response = client.get(f"/drafts/{draft_id}")
    assert response.json()["message_text"] == message_text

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
            files=[("files", ("draft.png", f, "image/png"))],
        )
    draft_id = response.json()[0]["id"]
    client.post(f"/drafts/{draft_id}/analyze")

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


def test_upload_rejects_malformed_size_with_clear_error(client, low_res_rgb_image):
    """Regression test: a malformed size_mm field used to crash the /analyze
    call later with an unhandled 500 (ValueError) instead of failing fast
    with a clear message at upload time."""
    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            "/drafts",
            data={"use_case_medium": "paper cup", "use_case_size_mm": "80", "use_case_format": "print"},
            files=[("files", ("draft.png", f, "image/png"))],
        )
    assert response.status_code == 400
    assert "WIDTHxHEIGHT" in response.json()["detail"]


def test_upload_rejects_unknown_category(client, low_res_rgb_image):
    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            "/drafts",
            data={
                "use_case_medium": "paper cup",
                "use_case_size_mm": "80x80",
                "category": "poster",
            },
            files=[("files", ("draft.png", f, "image/png"))],
        )
    assert response.status_code == 400


def test_multi_file_upload_creates_one_draft_per_file(client, low_res_rgb_image, high_res_rgb_image):
    with open(low_res_rgb_image, "rb") as f1, open(high_res_rgb_image, "rb") as f2:
        response = client.post(
            "/drafts",
            data={"use_case_medium": "paper cup", "use_case_size_mm": "80x80"},
            files=[
                ("files", ("draft1.png", f1, "image/png")),
                ("files", ("draft2.png", f2, "image/png")),
            ],
        )
    assert response.status_code == 200
    created = response.json()
    assert len(created) == 2
    assert created[0]["id"] != created[1]["id"]


def test_draft_file_is_servable_for_previews(client, low_res_rgb_image):
    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            "/drafts",
            data={"use_case_medium": "paper cup", "use_case_size_mm": "80x80"},
            files=[("files", ("draft.png", f, "image/png"))],
        )
    draft_id = response.json()[0]["id"]

    response = client.get(f"/drafts/{draft_id}/file")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/")


def test_matches_require_diagnosis_first(client, low_res_rgb_image):
    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            "/drafts",
            data={"use_case_medium": "paper cup", "use_case_size_mm": "80x80"},
            files=[("files", ("draft.png", f, "image/png"))],
        )
    draft_id = response.json()[0]["id"]

    response = client.get(f"/drafts/{draft_id}/matches")
    assert response.status_code == 400


def test_human_made_preference_verifies_with_matching_evidence(client, monkeypatch, low_res_rgb_image):
    """Buyer asked for human-made work; freelancer submits matching evidence
    and a revision that doesn't look AI-generated -> auto-verified, paid."""
    from app.services import ai_slop_detector

    monkeypatch.setattr(ai_slop_detector, "_default_classifier", lambda path: {"label": "human", "score": 0.9})

    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            "/drafts",
            data={
                "use_case_medium": "paper cup",
                "use_case_size_mm": "80x80",
                "authenticity_preference": "human_made",
            },
            files=[("files", ("draft.png", f, "image/png"))],
        )
    draft_id = response.json()[0]["id"]
    assert client.get(f"/drafts/{draft_id}").json()["authenticity_preference"] == "human_made"

    designers = client.get("/designers").json()
    designer_id = designers[0]["id"]

    with open(low_res_rgb_image, "rb") as revision_file, open(low_res_rgb_image, "rb") as sketch_file:
        response = client.post(
            f"/drafts/{draft_id}/revisions",
            params={"designer_id": designer_id},
            files=[
                ("file", ("revision.png", revision_file, "image/png")),
                ("evidence", ("sketch.png", sketch_file, "image/png")),
            ],
        )
    assert response.status_code == 200
    revision_id = response.json()["id"]
    assert response.json()["evidence_match_score"] is None  # not computed until /check

    response = client.post(f"/revisions/{revision_id}/check")
    assert response.status_code == 200
    body = response.json()
    assert body["review_status"] == "verified"
    assert body["draft_status"] == "delivered"
    assert body["evidence_match_score"] == 100.0

    response = client.get(f"/drafts/{draft_id}/deliverable")
    assert response.status_code == 200
    assert response.json()["verified_badge"] is True


def test_human_made_preference_without_evidence_goes_to_review(client, low_res_rgb_image):
    """No evidence submitted -> can't verify -> held for a human reviewer,
    never silently approved or silently rejected."""
    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            "/drafts",
            data={
                "use_case_medium": "paper cup",
                "use_case_size_mm": "80x80",
                "authenticity_preference": "human_made",
            },
            files=[("files", ("draft.png", f, "image/png"))],
        )
    draft_id = response.json()[0]["id"]
    designer_id = client.get("/designers").json()[0]["id"]

    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            f"/drafts/{draft_id}/revisions",
            params={"designer_id": designer_id},
            files=[("file", ("revision.png", f, "image/png"))],
        )
    revision_id = response.json()["id"]

    response = client.post(f"/revisions/{revision_id}/check")
    body = response.json()
    assert body["review_status"] == "pending_review"
    assert body["draft_status"] == "pending_review"

    # Deliverable doesn't exist yet — nobody gets paid until a human decides.
    assert client.get(f"/drafts/{draft_id}/deliverable").status_code == 404


def test_staff_can_approve_a_pending_review(client, low_res_rgb_image):
    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            "/drafts",
            data={
                "use_case_medium": "paper cup",
                "use_case_size_mm": "80x80",
                "authenticity_preference": "human_made",
            },
            files=[("files", ("draft.png", f, "image/png"))],
        )
    draft_id = response.json()[0]["id"]
    designer_id = client.get("/designers").json()[0]["id"]

    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            f"/drafts/{draft_id}/revisions",
            params={"designer_id": designer_id},
            files=[("file", ("revision.png", f, "image/png"))],
        )
    revision_id = response.json()["id"]
    client.post(f"/revisions/{revision_id}/check")  # -> pending_review, no evidence submitted

    response = client.post(f"/revisions/{revision_id}/review", json={"approve": True, "notes": "Checked manually."})
    assert response.status_code == 200
    body = response.json()
    assert body["review_status"] == "approved"
    assert body["draft_status"] == "delivered"

    deliverable = client.get(f"/drafts/{draft_id}/deliverable").json()
    assert deliverable["verified_badge"] is False  # human-approved, not auto-verified — distinct badge semantics


def test_staff_can_reject_a_pending_review(client, low_res_rgb_image):
    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            "/drafts",
            data={
                "use_case_medium": "paper cup",
                "use_case_size_mm": "80x80",
                "authenticity_preference": "human_made",
            },
            files=[("files", ("draft.png", f, "image/png"))],
        )
    draft_id = response.json()[0]["id"]
    designer_id = client.get("/designers").json()[0]["id"]

    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            f"/drafts/{draft_id}/revisions",
            params={"designer_id": designer_id},
            files=[("file", ("revision.png", f, "image/png"))],
        )
    revision_id = response.json()["id"]
    client.post(f"/revisions/{revision_id}/check")

    response = client.post(f"/revisions/{revision_id}/review", json={"approve": False, "notes": "Looks AI-made."})
    body = response.json()
    assert body["review_status"] == "rejected"
    assert body["draft_status"] == "needs_revision"


def test_review_endpoint_rejects_when_not_pending(client, monkeypatch, low_res_rgb_image):
    from app.services import ai_slop_detector

    monkeypatch.setattr(ai_slop_detector, "_default_classifier", lambda path: {"label": "human", "score": 0.9})

    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            "/drafts",
            data={"use_case_medium": "paper cup", "use_case_size_mm": "80x80"},
            files=[("files", ("draft.png", f, "image/png"))],
        )
    draft_id = response.json()[0]["id"]
    designer_id = client.get("/designers").json()[0]["id"]

    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            f"/drafts/{draft_id}/revisions",
            params={"designer_id": designer_id},
            files=[("file", ("revision.png", f, "image/png"))],
        )
    revision_id = response.json()["id"]
    client.post(f"/revisions/{revision_id}/check")  # ordinary (non-human_made) flow, no review_status set

    response = client.post(f"/revisions/{revision_id}/review", json={"approve": True})
    assert response.status_code == 400


def test_deliverable_file_is_servable_once_delivered(client, monkeypatch, low_res_rgb_image):
    from app.services import ai_slop_detector

    monkeypatch.setattr(ai_slop_detector, "_default_classifier", lambda path: {"label": "human", "score": 0.9})

    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            "/drafts",
            data={"use_case_medium": "paper cup", "use_case_size_mm": "80x80"},
            files=[("files", ("draft.png", f, "image/png"))],
        )
    draft_id = response.json()[0]["id"]

    assert client.get(f"/drafts/{draft_id}/deliverable/file").status_code == 404

    designer_id = client.get("/designers").json()[0]["id"]
    with open(low_res_rgb_image, "rb") as f:
        response = client.post(
            f"/drafts/{draft_id}/revisions",
            params={"designer_id": designer_id},
            files=[("file", ("revision.png", f, "image/png"))],
        )
    revision_id = response.json()["id"]
    client.post(f"/revisions/{revision_id}/check")

    response = client.get(f"/drafts/{draft_id}/deliverable/file")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/")
