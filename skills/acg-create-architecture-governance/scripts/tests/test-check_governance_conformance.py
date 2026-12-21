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

def test_manual_evidence_word_boundaries_and_all_tokens():
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        # Skip-dir file must be ignored; substring file 'address.md' must not match ADR
        (root / ".git").mkdir()
        (root / ".git" / "ADR-999.md").write_text("ignored")
        (root / "address.md").write_text("not an ADR")

        adr_clause = {
            "id": "AGC-STRUCT-002",
            "enforcement": {
                "kind": "manual-evidence",
                "evidence": "ADR exists and is referenced in architecture.md",
                "evidence_tokens": ["ADR"],
            },
        }
        ai_clause = {
            "id": "AGC-AI-001",
            "enforcement": {
                "kind": "manual-evidence",
                "evidence": "model factsheet + validation ADR",
                "evidence_tokens": ["factsheet", "ADR"],
            },
        }

        def make_ctx(text: str):
            return c.Context(root, root / "arch.md", text, False, None)

        # 'address' must NOT satisfy ADR
        v, _ = c.check_manual_evidence(adr_clause, make_ctx("We will address residency later."))
        assert v == c.Verdict.NEEDS_EVIDENCE

        # Empty doc must give NEEDS-EVIDENCE
        v, _ = c.check_manual_evidence(adr_clause, make_ctx(""))
        assert v == c.Verdict.NEEDS_EVIDENCE

        # 'ADR-001' must satisfy ADR
        v, _ = c.check_manual_evidence(adr_clause, make_ctx("Decision recorded in ADR-001."))
        assert v == c.Verdict.PASS

        # AGC-AI-001 with only ADR must give NEEDS-EVIDENCE naming factsheet
        v, detail = c.check_manual_evidence(ai_clause, make_ctx("Validated in ADR-002."))
        assert v == c.Verdict.NEEDS_EVIDENCE
        assert "factsheet" in detail

        # AGC-AI-001 with both tokens gives PASS
        v, _ = c.check_manual_evidence(ai_clause, make_ctx("Model factsheet linked in ADR-002."))
        assert v == c.Verdict.PASS

        # Fallback without evidence_tokens also respects word boundaries
        legacy_clause = {
            "id": "AGC-LEGACY-001",
            "enforcement": {"kind": "manual-evidence", "evidence": "ADR exists"},
        }
        v, _ = c.check_manual_evidence(legacy_clause, make_ctx("We will address this later."))
        assert v == c.Verdict.NEEDS_EVIDENCE

        # File-name match works on real whole-word file
        (root / "ADR-001-residency.md").write_text("decision")
        v, _ = c.check_manual_evidence(adr_clause, make_ctx("No mention here."))
        assert v == c.Verdict.PASS

if __name__ == "__main__":
    test_blocking_rules()
    test_parse_judge_verdict()
    test_load_exemptions_timezone()
    test_manual_evidence_word_boundaries_and_all_tokens()
    print("checker tests passed")
