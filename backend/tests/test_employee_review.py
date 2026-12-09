import pytest


def upload_order(client, image, designer_id, preference="no_preference"):
    with open(image, "rb") as file:
        draft_id = client.post("/drafts", data={
            "use_case_medium": "paper cup", "use_case_size_mm": "80x80",
            "authenticity_preference": preference,
        }, files=[("files", ("draft.png", file, "image/png"))]).json()[0]["id"]
    client.post(f"/drafts/{draft_id}/analyze")
    client.post(f"/drafts/{draft_id}/select", data={"designer_id": designer_id})
    with open(image, "rb") as file:
        revision_id = client.post(f"/drafts/{draft_id}/revisions", params={"designer_id": designer_id},
            files={"file": ("final.png", file, "image/png")}).json()["id"]
    return draft_id, revision_id


@pytest.mark.parametrize("preference", ["no_preference", "ai_assisted_ok", "human_made"])
@pytest.mark.parametrize("probability,flagged", [(0.2, False), (0.2001, True), (0.4, True)])
def test_threshold_applies_to_every_order(client, monkeypatch, production_ready_image, preference, probability, flagged):
    from app.services import ai_slop_detector
    monkeypatch.setattr(ai_slop_detector, "_default_classifier", lambda path: {"label": "human", "score": 1 - probability})
    designer = client.get("/designers").json()[0]
    draft_id, revision_id = upload_order(client, production_ready_image, designer["id"], preference)
    result = client.post(f"/revisions/{revision_id}/check")
    assert result.status_code == 200
    assert result.json()["draft_status"] == ("pending_review" if flagged else "delivered")
    assert client.get(f"/drafts/{draft_id}/deliverable").status_code == (404 if flagged else 200)
    records = client.get("/revisions").json()
    assert records[0]["ai_likelihood"] == round(probability * 100, 2)
    if flagged:
        assert records[0]["review_status"] == "pending_review"
        assert client.post(f"/revisions/{revision_id}/check").json()["draft_status"] == "pending_review"
        approved = client.post(f"/revisions/{revision_id}/review", json={"approve": True})
        assert approved.json()["draft_status"] == "delivered"
        assert client.get(f"/drafts/{draft_id}/deliverable/file").content == production_ready_image.read_bytes()
        assert client.post(f"/revisions/{revision_id}/review", json={"approve": False}).status_code == 400


def test_rejection_warning_and_designer_isolation(client, monkeypatch, low_res_rgb_image):
    from app.services import ai_slop_detector
    monkeypatch.setattr(ai_slop_detector, "_default_classifier", lambda path: {"label": "artificial", "score": 0.9})
    designers = client.get("/designers").json()
    assert len(designers) == 4
    orders = [upload_order(client, low_res_rgb_image, designer["id"]) for designer in designers]
    for designer, (draft_id, revision_id) in zip(designers, orders):
        client.post(f"/revisions/{revision_id}/check")
        inbox = client.get("/revisions", params={"designer_id": designer["id"]}).json()
        assert len(inbox) == 1
        assert inbox[0]["designer_id"] == designer["id"]
        assert inbox[0]["review_status"] == "pending_review"
        assert client.get(f"/revisions/{revision_id}/file").content == low_res_rgb_image.read_bytes()
        with open(low_res_rgb_image, "rb") as file:
            assert client.post(f"/drafts/{draft_id}/revisions", params={"designer_id": designer["id"]},
                files={"file": ("final.png", file, "image/png")}).status_code == 409
        assert client.post(f"/revisions/{revision_id}/review", json={"approve": False}).json()["draft_status"] == "needs_revision"
        assert client.get("/revisions", params={"designer_id": designer["id"]}).json()[0]["review_status"] == "rejected"
        assert client.get(f"/drafts/{draft_id}/deliverable").status_code == 404
        with open(low_res_rgb_image, "rb") as file:
            assert client.post(f"/drafts/{draft_id}/revisions", params={"designer_id": designers[(designer["id"] % 4)]["id"]},
                files={"file": ("final.png", file, "image/png")}).status_code == 403


def test_same_filename_preserves_revision_images(client, monkeypatch, low_res_rgb_image, high_res_rgb_image):
    from app.services import ai_slop_detector
    monkeypatch.setattr(ai_slop_detector, "_default_classifier", lambda path: {"label": "human", "score": 0.9})
    designer_id = client.get("/designers").json()[0]["id"]
    first_draft, first = upload_order(client, low_res_rgb_image, designer_id)
    second_draft, second = upload_order(client, high_res_rgb_image, designer_id)
    assert client.get(f"/drafts/{first_draft}/file").content == low_res_rgb_image.read_bytes()
    assert client.get(f"/drafts/{second_draft}/file").content == high_res_rgb_image.read_bytes()
    assert client.get(f"/revisions/{first}/file").content == low_res_rgb_image.read_bytes()
    assert client.get(f"/revisions/{second}/file").content == high_res_rgb_image.read_bytes()
