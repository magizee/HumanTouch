from io import BytesIO


def submit_sample(client, draft_id, designer_id, kind):
    image = client.get(f"/demo/samples/{kind}/file")
    assert image.status_code == 200
    return client.post(f"/drafts/{draft_id}/revisions", params={"designer_id": designer_id},
        files={"file": (f"{kind}.jpg" if kind == 'final' else f"{kind}.png", BytesIO(image.content), image.headers['content-type'])}).json()["id"]


def test_sample_comparison_and_issue_resolution(client, monkeypatch):
    from app.services import ai_slop_detector
    monkeypatch.setattr(ai_slop_detector, '_default_classifier', lambda path: {"label": "human", "score": 0.95})
    loaded = client.post('/demo/sample')
    assert loaded.status_code == 200
    draft_id = loaded.json()['draft_id']
    assert client.post('/demo/sample').json()['draft_id'] == draft_id
    assert len(client.get('/drafts').json()) == 1
    draft = client.get(f'/drafts/{draft_id}').json()
    assert draft['overall_score'] == 42
    assert draft['dimension_scores']['ai_generated'] == 83
    matches = client.get(f'/drafts/{draft_id}/matches').json()
    assert 'print' in matches[0]['explanation']
    assert matches[0]['score'] > 0
    designer_id = matches[0]['designer']['id']
    client.post(f'/drafts/{draft_id}/select', data={'designer_id': designer_id})

    unfinished = submit_sample(client, draft_id, designer_id, 'needs-revision')
    checked = client.post(f'/revisions/{unfinished}/check').json()
    assert checked['draft_status'] == 'needs_revision'
    assert checked['review_status'] == 'changes_requested'
    assert checked['result'] == 'pass'  # AI passed; production did not.
    assert client.get(f'/drafts/{draft_id}/deliverable').status_code == 404
    assessment = client.get(f'/drafts/{draft_id}').json()['latest_assessment']
    assert assessment['production_ready'] is False
    assert any(issue['status'] == 'still_needs_attention' for issue in assessment['issues'])

    final = submit_sample(client, draft_id, designer_id, 'final')
    assert client.post(f'/revisions/{final}/check').json()['draft_status'] == 'delivered'
    delivered = client.get(f'/drafts/{draft_id}').json()
    assert delivered['latest_assessment']['production_ready'] is True
    assert all(issue['status'] == 'fixed' for issue in delivered['latest_assessment']['issues'])
    assert delivered['dimension_scores']['final_overall_score'] == 100
    assert client.get(f'/drafts/{draft_id}/deliverable/file').content == client.get('/demo/samples/final/file').content
    history = client.get('/revisions').json()
    assert history[0]['assessment']['production_ready'] is True
    assert history[1]['assessment']['production_ready'] is False
    assert history[1]['final_score'] < 100
    assert client.get('/demo/samples/missing/file').status_code == 404


def test_employee_feedback_persists(client, monkeypatch):
    from app.services import ai_slop_detector
    monkeypatch.setattr(ai_slop_detector, '_default_classifier', lambda path: {"label": "artificial", "score": 0.9})
    draft_id = client.post('/demo/sample').json()['draft_id']
    designer_id = client.get('/designers').json()[0]['id']
    client.post(f'/drafts/{draft_id}/select', data={'designer_id': designer_id})
    unfinished = submit_sample(client, draft_id, designer_id, 'needs-revision')
    assert client.post(f'/revisions/{unfinished}/check').json()['draft_status'] == 'pending_review'
    feedback = {'approve': False, 'reason': 'Production issues remain', 'notes': 'Increase resolution, correct the colors and leave safe margins.'}
    assert client.post(f'/revisions/{unfinished}/review', json=feedback).json()['draft_status'] == 'needs_revision'
    inbox = client.get('/revisions', params={'designer_id': designer_id}).json()[0]
    assert inbox['assessment']['review_notes'] == feedback['notes']
    assert inbox['assessment']['review_reason'] == feedback['reason']

    final = submit_sample(client, draft_id, designer_id, 'final')
    assert client.post(f'/revisions/{final}/check').json()['draft_status'] == 'pending_review'
    approved = client.post(f'/revisions/{final}/review', json={'approve': True, 'notes': 'Reviewed the process and confirmed the corrections.', 'reason': 'Reviewed and approved'})
    assert approved.json()['draft_status'] == 'delivered'
    customer = client.get(f'/drafts/{draft_id}').json()
    assert customer['latest_assessment']['review_notes'] == 'Reviewed the process and confirmed the corrections.'
    assert client.get('/revisions').json()[1]['assessment']['review_notes'] == feedback['notes']


def test_existing_database_gets_assessment_column(client, monkeypatch):
    from sqlalchemy import create_engine, inspect, text
    from app import database
    engine = create_engine('sqlite://')
    with engine.begin() as connection:
        connection.execute(text('CREATE TABLE revisions (id INTEGER PRIMARY KEY)'))
    monkeypatch.setattr(database, 'engine', engine)
    database.migrate_demo_schema()
    database.migrate_demo_schema()
    assert 'assessment_json' in {column['name'] for column in inspect(engine).get_columns('revisions')}


def test_employee_can_explicitly_approve_with_production_warnings(client, monkeypatch):
    from app.services import ai_slop_detector
    monkeypatch.setattr(ai_slop_detector, '_default_classifier', lambda path: {"label": "artificial", "score": 0.9})
    draft_id = client.post('/demo/sample').json()['draft_id']
    designer_id = client.get('/designers').json()[0]['id']
    client.post(f'/drafts/{draft_id}/select', data={'designer_id': designer_id})
    revision_id = submit_sample(client, draft_id, designer_id, 'needs-revision')
    assert client.post(f'/revisions/{revision_id}/check').json()['draft_status'] == 'pending_review'
    approved = client.post(f'/revisions/{revision_id}/review', json={'approve': True, 'notes': 'Accepted for the presentation.'})
    assert approved.status_code == 200
    assert approved.json()['draft_status'] == 'delivered'
    assessment = client.get(f'/drafts/{draft_id}').json()['latest_assessment']
    assert assessment['production_ready'] is False
    assert assessment['employee_override'] is True
    assert assessment['flags']
    assert client.get(f'/drafts/{draft_id}/deliverable/file').status_code == 200
