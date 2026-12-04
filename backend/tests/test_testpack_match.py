from scripts.run_testpack import match_expected


def result(*positive_ids: str) -> dict:
    return {
        "findings": [{"id": finding_id, "positive": True} for finding_id in positive_ids],
    }


def test_any_ich_match_and_mismatch():
    assert match_expected("any_ich=1", result("ct_ich_any")) == "MATCH"
    assert match_expected("any_ich=0", result("ct_ich_any")) == "MISMATCH"


def test_subtype_keys_are_checked_independently():
    body = result("ct_ich_subdural", "ct_ich_intraparenchymal")
    assert match_expected("subdural=1,intraparenchymal=1", body) == "MATCH"
    assert match_expected("subdural=1,epidural=1", body) == "MISMATCH"


def test_unknown_is_not_match_or_mismatch():
    assert match_expected("UNKNOWN", result("ct_ich_any")) == "UNKNOWN"


def test_expected_error_matches_only_error_actual():
    assert match_expected("ERROR", None, actual="ERROR: PipelineError: bad input") == "MATCH"
    assert match_expected("single-slice", None, actual="ERROR: PipelineError: too few slices") == "MATCH"
    assert match_expected("non-DICOM", None, actual="positive=none; urgency=UNKNOWN") == "MISMATCH"


def test_unrecognised_expected_key_mismatches():
    assert match_expected("tumor=1", result("ct_ich_any")) == "MISMATCH"
