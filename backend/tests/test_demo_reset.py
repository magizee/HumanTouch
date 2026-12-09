from pathlib import Path


def test_reset_clears_work_and_uploads_but_preserves_designers(client, monkeypatch, low_res_rgb_image, production_ready_image):
    from app import models
    from app.database import SessionLocal
    from app.services import ai_slop_detector

    monkeypatch.setattr(ai_slop_detector, "_default_classifier", lambda path: {"label": "artificial", "score": 0.9})
    designers = client.get("/designers").json()
    with open(low_res_rgb_image, "rb") as image:
        draft_id = client.post("/drafts", data={"use_case_medium": "cup", "use_case_size_mm": "80x80"},
            files=[("files", ("draft.png", image, "image/png"))]).json()[0]["id"]
    client.post(f"/drafts/{draft_id}/analyze")
    with open(low_res_rgb_image, "rb") as sketch:
        client.post(f"/drafts/{draft_id}/select", data={"designer_id": designers[0]["id"]},
            files=[("sketches", ("sketch.png", sketch, "image/png"))])
    with open(production_ready_image, "rb") as image, open(production_ready_image, "rb") as evidence:
        revision_id = client.post(f"/drafts/{draft_id}/revisions", params={"designer_id": designers[0]["id"]},
            files=[("file", ("final.png", image, "image/png")), ("evidence", ("evidence.png", evidence, "image/png"))]).json()["id"]
    assert client.post(f"/revisions/{revision_id}/check").json()["draft_status"] == "pending_review"
    assert client.post(f"/revisions/{revision_id}/review", json={"approve": True}).json()["draft_status"] == "delivered"
    with SessionLocal() as db:
        paths = [db.get(models.Draft, draft_id).file_path, db.get(models.Revision, revision_id).file_path]
        paths += db.get(models.Revision, revision_id).evidence_paths
        paths += db.query(models.Match).first().sketch_paths
    assert client.post("/demo/reset").json() == {"status": "reset"}
    assert client.get("/drafts").json() == []
    assert client.get("/revisions").json() == []
    assert client.get("/designers").json() == designers
    assert all(not Path(path).exists() for path in paths)
    assert low_res_rgb_image.exists()
    with SessionLocal() as db:
        for model in [models.Draft, models.Revision, models.Match, models.Flag, models.Deliverable, models.Brief]:
            assert db.query(model).count() == 0
    assert client.post("/demo/reset").status_code == 200
