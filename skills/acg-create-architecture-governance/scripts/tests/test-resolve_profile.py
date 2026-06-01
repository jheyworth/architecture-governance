# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Unit test for resolve_profile."""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import resolve_profile as rp

def test_applicable_ai_gate():
    clause = {"domain": "ai", "applicability": {"use_cases": ["regulated-fs"]}}
    assert rp.applicable(clause, {"use_case": "regulated-fs", "ai_in_scope": True}) is True
    assert rp.applicable(clause, {"use_case": "regulated-fs", "ai_in_scope": False}) is False

def test_use_case_filter():
    clause = {"applicability": {"use_cases": ["uk-public-sector"]}}
    assert rp.applicable(clause, {"use_case": "regulated-fs"}) is False

if __name__ == "__main__":
    test_applicable_ai_gate(); test_use_case_filter(); print("resolve_profile tests passed")
