from app.pipeline.aspects import estimate_aspects


def test_aspects_is_explicitly_unvalidated():
    result = estimate_aspects(None)
    assert result.score is None
    assert result.label == "estimate - not validated"
