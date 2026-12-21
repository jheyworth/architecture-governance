# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Unit test for the OSCAL exporter."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import oscal_export as o

def test_parse_control():
    assert o.parse_oscal_control("NIST-800-53 SC-13") == ("NIST-800-53", "sc-13")
    assert o.parse_oscal_control("ISO-27001 A.5.31") == ("ISO-27001", "A.5.31")

def test_component_definition_shape():
    sidecar = {"profile": "p", "catalogVersion": "0.1.0",
               "clauses": [{"id": "AGC-SEC-003", "title": "Enc", "severity": "must",
                            "oscal_control": "NIST-800-53 SC-13",
                            "enforcement": {"kind": "rego"}}]}
    doc = o.build_component_definition(sidecar)["component-definition"]
    assert doc["components"][0]["control-implementations"][0]["implemented-requirements"][0]["control-id"] == "sc-13"

def test_assessment_results_verdicts_and_waivers():
    sidecar = {
        "profile": "regulated-fs",
        "catalogVersion": "0.2.0",
        "clauses": [
            {"id": "AGC-P", "title": "Pass", "severity": "must", "enforcement": {"kind": "rego"}},
            {"id": "AGC-E", "title": "Exempt", "severity": "must", "enforcement": {"kind": "archunit-ts"}},
            {"id": "AGC-F", "title": "Fail", "severity": "must", "enforcement": {"kind": "rego"}},
            {"id": "AGC-N", "title": "Needs", "severity": "should", "enforcement": {"kind": "manual-evidence"}},
        ],
    }
    report = {
        "profile": "regulated-fs",
        "blocking": 1,
        "staleness": [],
        "results": [
            {"clause_id": "AGC-P", "title": "Pass", "severity": "must", "kind": "rego", "verdict": "PASS", "detail": "ok"},
            {
                "clause_id": "AGC-E", "title": "Exempt", "severity": "must", "kind": "archunit-ts",
                "verdict": "EXEMPT", "detail": "waived", "approver": "jane.doe@example.com", "expires": "2028-06-01",
            },
            {"clause_id": "AGC-F", "title": "Fail", "severity": "must", "kind": "rego", "verdict": "FAIL", "detail": "bad"},
            {"clause_id": "AGC-N", "title": "Needs", "severity": "should", "kind": "manual-evidence", "verdict": "NEEDS-EVIDENCE", "detail": "missing"},
        ],
    }
    sar = o.build_assessment_results(report, sidecar, "")["assessment-results"]
    assert sar["import-ap"]["href"] == "#assessment-plan-not-provided"
    assert "remarks" in sar["metadata"]

    findings = {f["target"]["target-id"]: f for f in sar["results"][0]["findings"]}
    assert findings["AGC-P"]["target"]["status"]["state"] == "satisfied"
    assert findings["AGC-E"]["target"]["status"]["state"] == "not-satisfied"
    assert findings["AGC-E"]["target"]["status"]["reason"] == "waived"
    assert findings["AGC-F"]["target"]["status"]["state"] == "not-satisfied"
    assert findings["AGC-N"]["target"]["status"]["state"] == "not-satisfied"

    obs_by_clause = {}
    for obs in sar["results"][0]["observations"]:
        props = {p["name"]: p["value"] for p in obs["props"]}
        obs_by_clause[props["governance-clause"]] = props
    assert obs_by_clause["AGC-E"]["waived"] == "true"
    assert obs_by_clause["AGC-E"]["waiver-approver"] == "jane.doe@example.com"
    assert obs_by_clause["AGC-E"]["waiver-expires"] == "2028-06-01"


def test_trestle_schema_validation_optional():
    try:
        from trestle.oscal.component import ComponentDefinition
        from trestle.oscal.assessment_results import AssessmentResults
    except ImportError:
        try:
            import pytest
            pytest.skip("compliance-trestle not installed")
        except ImportError:
            return
    sidecar = {
        "profile": "regulated-fs",
        "catalogVersion": "0.2.0",
        "clauses": [
            {"id": "AGC-SEC-003", "title": "Enc", "severity": "must",
             "statement": "Encrypt at rest.", "oscal_control": "NIST-800-53 SC-13",
             "enforcement": {"kind": "rego"}},
            {"id": "AGC-STRUCT-001", "title": "Deps", "severity": "must",
             "statement": "No cycles.", "enforcement": {"kind": "archunit-ts"}},
        ],
    }
    report = {
        "profile": "regulated-fs",
        "blocking": 0,
        "staleness": [],
        "results": [
            {"clause_id": "AGC-SEC-003", "title": "Enc", "severity": "must", "kind": "rego", "verdict": "PASS", "detail": "ok"},
            {"clause_id": "AGC-STRUCT-001", "title": "Deps", "severity": "must", "kind": "archunit-ts",
             "verdict": "EXEMPT", "detail": "waived", "approver": "jane.doe@example.com", "expires": "2028-06-01"},
        ],
    }
    cd = o.build_component_definition(sidecar)["component-definition"]
    sar = o.build_assessment_results(report, sidecar, "")["assessment-results"]
    ComponentDefinition.parse_obj(cd)
    AssessmentResults.parse_obj(sar)


if __name__ == "__main__":
    test_parse_control()
    test_component_definition_shape()
    test_assessment_results_verdicts_and_waivers()
    test_trestle_schema_validation_optional()
    print("oscal tests passed")
