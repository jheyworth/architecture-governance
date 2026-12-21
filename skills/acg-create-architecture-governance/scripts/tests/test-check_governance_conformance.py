# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Unit test for the conformance checker."""
import datetime as dt
import json
import pathlib
import sys
import tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import check_governance_conformance as c

def test_blocking_rules():
    assert c._is_blocking("must", c.Verdict.FAIL, strict=False) is True
    assert c._is_blocking("must", c.Verdict.NEEDS_TOOLING, strict=False) is True
    assert c._is_blocking("should", c.Verdict.FAIL, strict=False) is False
    assert c._is_blocking("should", c.Verdict.FAIL, strict=True) is True
    assert c._is_blocking("may", c.Verdict.FAIL, strict=True) is False
    assert c._is_blocking("must", c.Verdict.PASS, strict=False) is False

def test_parse_judge_verdict():
    assert c._parse_judge_verdict('{"verdict": "PASS"}') == c.Verdict.PASS
    assert c._parse_judge_verdict("PASS: does not fail any clause") == c.Verdict.PASS
    assert c._parse_judge_verdict("Verdict: WARN\nMinor gap") == c.Verdict.WARN
    assert c._parse_judge_verdict("Reasoning...\nFAIL") == c.Verdict.FAIL
    assert c._parse_judge_verdict("ambiguous prose only") is None

def test_load_exemptions_timezone():
    now = dt.datetime(2026, 6, 1, 12, 0, tzinfo=dt.timezone.utc)
    payload = {
        "EXPIRED_TZ": {"reason": "old", "approver": "a", "expires": "2026-06-01T13:00:00+02:00"},
        "ACTIVE_TZ": {"reason": "ok", "approver": "b", "expires": "2026-06-01T11:00:00-02:00"},
        "ACTIVE_DATE": {"reason": "ok", "approver": "c", "expires": "2026-06-02"},
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        json.dump(payload, tf)
        p = pathlib.Path(tf.name)
    try:
        active = c.load_exemptions(p, now)
        assert "EXPIRED_TZ" not in active
        assert "ACTIVE_TZ" in active
        assert "ACTIVE_DATE" in active
    finally:
        p.unlink(missing_ok=True)

if __name__ == "__main__":
    test_blocking_rules()
    test_parse_judge_verdict()
    test_load_exemptions_timezone()
    print("checker tests passed")
