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

if __name__ == "__main__":
    test_parse_control(); test_component_definition_shape(); print("oscal tests passed")
