from app.services import matcher


def test_score_designer_full_match():
    score = matcher.score_designer(["resolution", "color_mode"], ["print prep"])
    assert score == 1.0


def test_score_designer_partial_match():
    score = matcher.score_designer(["resolution", "contrast"], ["print prep"])
    assert score == 0.5


def test_score_designer_no_match():
    score = matcher.score_designer(["contrast"], ["print prep"])
    assert score == 0.0


def test_score_designer_no_flags():
    assert matcher.score_designer([], ["print prep"]) == 0.0


def test_rank_designers_orders_best_match_first():
    designers = [
        (1, ["accessibility"]),
        (2, ["print prep", "packaging design"]),
        (3, ["typography"]),
    ]
    ranked = matcher.rank_designers(["resolution", "bleed"], designers)

    assert ranked[0][0] == 2
    assert ranked[0][1] == 1.0
    assert ranked[-1][1] <= ranked[0][1]
