# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Unit test for the conformance checker."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import check_governance_conformance as c

def test_blocking_rules():
    assert c._is_blocking("must", c.Verdict.FAIL, strict=False) is True
    assert c._is_blocking("must", c.Verdict.NEEDS_TOOLING, strict=False) is True
    assert c._is_blocking("should", c.Verdict.FAIL, strict=False) is False
    assert c._is_blocking("should", c.Verdict.FAIL, strict=True) is True
    assert c._is_blocking("may", c.Verdict.FAIL, strict=True) is False
    assert c._is_blocking("must", c.Verdict.PASS, strict=False) is False

if __name__ == "__main__":
    test_blocking_rules(); print("checker tests passed")
