# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml", "pytest"]
# ///
"""End-to-end CLI test across resolve -> check -> OSCAL export."""
import json
import pathlib
import subprocess
import sys


SKILL_ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPTS = SKILL_ROOT / "scripts"
CATALOG = SKILL_ROOT / "assets" / "catalog" / "architecture-governance-catalog.yaml"
PROFILE = SKILL_ROOT / "assets" / "profiles" / "regulated-fs-customer-app.profile.yaml"


def test_e2e_regulated_fs_pipeline(tmp_path: pathlib.Path):
    clauses_path = tmp_path / "clauses.json"
    proj_dir = tmp_path / "proj"
    proj_dir.mkdir()
    arch_path = proj_dir / "architecture.md"
    arch_path.write_text("# Architecture\n\nWe will address residency later.\n")

    # 1. Resolve profile
    r_res = subprocess.run(
        [
            sys.executable, str(SCRIPTS / "resolve_profile.py"),
            "--catalog", str(CATALOG),
            "--profile", str(PROFILE),
            "--generated-at", "2026-06-01T00:00:00+00:00",
            "--strict-pin",
            "--out", str(clauses_path),
        ],
        capture_output=True, text=True, check=True,
    )
    assert "16 clauses" in r_res.stdout
    sidecar = json.loads(clauses_path.read_text())
    assert sidecar["catalogVersion"] == "0.2.0"

    # 2. Check conformance without exemptions -> blocked (exit 1)
    report_blocked = tmp_path / "blocked.json"
    r_chk1 = subprocess.run(
        [
            sys.executable, str(SCRIPTS / "check_governance_conformance.py"),
            "--clauses", str(clauses_path),
            "--architecture", str(arch_path),
            "--project-root", str(proj_dir),
            "--no-staleness",
            "--json-report", str(report_blocked),
        ],
        capture_output=True, text=True,
    )
    assert r_chk1.returncode == 1
    data1 = json.loads(report_blocked.read_text())
    by_id = {x["clause_id"]: x for x in data1["results"]}
    assert by_id["AGC-STRUCT-002"]["verdict"] == "NEEDS-EVIDENCE"
    assert by_id["AGC-AI-001"]["verdict"] == "NEEDS-EVIDENCE"
    assert any(x["verdict"] == "NEEDS-REVIEW" for x in data1["results"])

    # 3. Exempt all blocking MUST clauses -> unblocked (exit 0)
    exemptions = {
        x["clause_id"]: {
            "reason": "e2e test waiver",
            "approver": "jane.doe@example.com",
            "expires": "2028-06-01",
        }
        for x in data1["results"]
        if x["blocking"]
    }
    ex_path = tmp_path / "exemptions.json"
    ex_path.write_text(json.dumps(exemptions))

    report_ok = tmp_path / "unblocked.json"
    r_chk2 = subprocess.run(
        [
            sys.executable, str(SCRIPTS / "check_governance_conformance.py"),
            "--clauses", str(clauses_path),
            "--architecture", str(arch_path),
            "--project-root", str(proj_dir),
            "--exemptions", str(ex_path),
            "--no-staleness",
            "--json-report", str(report_ok),
        ],
        capture_output=True, text=True,
    )
    assert r_chk2.returncode == 0
    data2 = json.loads(report_ok.read_text())
    assert data2["blocking"] == 0
    assert data2["exemption_warnings"] == []
    exempt_ids = {x["clause_id"] for x in data2["results"] if x["verdict"] == "EXEMPT"}
    assert len(exempt_ids) > 0

    # 4. Export both OSCAL documents
    cd_path = tmp_path / "cd.json"
    sar_path = tmp_path / "sar.json"
    subprocess.run(
        [
            sys.executable, str(SCRIPTS / "oscal_export.py"), "component-definition",
            "--clauses", str(clauses_path),
            "--out", str(cd_path),
        ],
        capture_output=True, text=True, check=True,
    )
    subprocess.run(
        [
            sys.executable, str(SCRIPTS / "oscal_export.py"), "assessment-results",
            "--results", str(report_ok),
            "--clauses", str(clauses_path),
            "--out", str(sar_path),
        ],
        capture_output=True, text=True, check=True,
    )

    cd = json.loads(cd_path.read_text())
    sar = json.loads(sar_path.read_text())
    assert "component-definition" in cd
    assert "assessment-results" in sar

    # Verify no EXEMPT clause is marked 'satisfied' in the SAR
    obs_by_uuid = {
        obs["uuid"]: {p["name"]: p["value"] for p in obs.get("props", [])}
        for obs in sar["assessment-results"]["results"][0]["observations"]
    }
    for finding in sar["assessment-results"]["results"][0]["findings"]:
        obs_uuid = finding["related-observations"][0]["observation-uuid"]
        props = obs_by_uuid[obs_uuid]
        if props.get("verdict") == "EXEMPT":
            assert finding["target"]["status"]["state"] == "not-satisfied"
            assert finding["target"]["status"]["reason"] == "waived"
            assert props.get("waiver-approver") == "jane.doe@example.com"
            assert props.get("waiver-expires") == "2028-06-01"
