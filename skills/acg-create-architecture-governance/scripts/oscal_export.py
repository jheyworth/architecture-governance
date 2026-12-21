#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""
oscal_export.py — emit NIST OSCAL 1.1.x artifacts from the governance chain.

Two subcommands:

  component-definition
      sidecar (architecture-governance.clauses.json)  ->  OSCAL component-definition.
      The "Architecture Governance" component declares, per clause, an
      implemented-requirement mapping the clause + its enforcement method to a
      control. Clauses with `oscal_control` are grouped under that framework's
      source; unmapped clauses go under the local Architecture-Governance-Catalog
      source so the component is complete.

  assessment-results
      checker JSON report (--results) + sidecar  ->  OSCAL assessment-results (SAR).
      Each clause becomes an observation (method TEST for automated runtimes,
      EXAMINE for manual-evidence) and a finding with status satisfied/not-satisfied,
      so the conformance run is auditor-ingestible.

OSCAL notes
  - JSON form, oscal-version 1.1.2. Validate downstream with oscal-cli or
    compliance-trestle before relying on it for an audit.
  - NIST control ids are normalised to lowercase dotted (SC-13 -> sc-13).
  - Non-NIST frameworks (ISO 27001, EU AI Act) keep their ref as the control-id
    against their own source — OSCAL permits any control-id matching the source.

stdlib only.
"""
from __future__ import annotations
import sys
import argparse, json, uuid, re, datetime as dt
from pathlib import Path

OSCAL_VERSION = "1.1.2"

# Map our framework tokens -> OSCAL control-implementation source.
SOURCE = {
    "NIST-800-53": "https://raw.githubusercontent.com/usnistgov/oscal-content/main/"
                   "nist.gov/SP800-53/rev5/json/NIST_SP-800-53_rev5_catalog.json",
    "ISO-27001": "urn:iso:std:iso-iec:27001:ed-3:2022",
    "EU-AI-Act": "urn:eu:reg:2024:1689",            # EU AI Act
    "_LOCAL": "architecture-governance-catalog.yaml",
}


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def u() -> str:
    return str(uuid.uuid4())


def parse_oscal_control(raw: str) -> tuple[str, str]:
    """'NIST-800-53 SC-13' -> ('NIST-800-53', 'sc-13'). 'ISO-27001 A.5.31' -> ('ISO-27001','A.5.31')."""
    parts = raw.split(None, 1)
    if len(parts) != 2:
        return "_LOCAL", raw
    fw, ctrl = parts[0], parts[1].strip()
    if fw == "NIST-800-53":
        ctrl = ctrl.lower().replace(" ", "")
    return fw, ctrl


def _metadata(title: str, remarks: str = "") -> dict:
    meta = {
        "title": title,
        "last-modified": now(),
        "version": "1.0.0",
        "oscal-version": OSCAL_VERSION,
        "roles": [{"id": "architect", "title": "Architecture Governance Owner"}],
    }
    if remarks:
        meta["remarks"] = remarks
    return meta


# --------------------------------------------------------------------------- #
# component-definition
# --------------------------------------------------------------------------- #

def build_component_definition(sidecar: dict) -> dict:
    # group implemented-requirements by source framework
    groups: dict[str, list[dict]] = {}
    for c in sidecar.get("clauses", []):
        oc = c.get("oscal_control")
        if oc:
            fw, ctrl = parse_oscal_control(oc)
        else:
            fw, ctrl = "_LOCAL", c["id"]
        enf = c.get("enforcement") or {}
        method = "automated" if enf.get("kind") in {"archunit-ts", "dependency-cruiser", "rego", "archgate"} \
            else "manual"
        ir = {
            "uuid": u(),
            "control-id": ctrl,
            "description": (f"Satisfied by governance clause {c['id']} ({c.get('title','')}). "
                            f"{c.get('statement','').strip()}"),
            "props": [
                {"name": "governance-clause", "value": c["id"], "ns": "https://forgemedialab.dev/arch-governance"},
                {"name": "severity", "value": c.get("severity", "should")},
                {"name": "enforcement", "value": enf.get("kind", "none")},
                {"name": "verification-method", "value": method},
            ],
        }
        if enf.get("check_ref"):
            ir["props"].append({"name": "check-ref", "value": enf["check_ref"]})
        groups.setdefault(fw, []).append(ir)

    control_impls = []
    for fw, irs in groups.items():
        control_impls.append({
            "uuid": u(),
            "source": SOURCE.get(fw, SOURCE["_LOCAL"]),
            "description": f"Architecture governance clauses mapped to {fw} controls.",
            "implemented-requirements": irs,
        })

    return {
        "component-definition": {
            "uuid": u(),
            "metadata": _metadata(f"Architecture Governance — {sidecar.get('profile','profile')}"),
            "components": [{
                "uuid": u(),
                "type": "policy",
                "title": "Architecture Governance Contract",
                "description": (f"Governance contract for profile '{sidecar.get('profile')}', "
                                f"derived from catalog {sidecar.get('catalogVersion')}. "
                                f"{len(sidecar.get('clauses', []))} clauses."),
                "props": [{"name": "profile", "value": sidecar.get("profile", "")},
                          {"name": "catalog-version", "value": str(sidecar.get("catalogVersion", ""))}],
                "control-implementations": control_impls,
            }],
        }
    }


# --------------------------------------------------------------------------- #
# assessment-results (SAR)
# --------------------------------------------------------------------------- #

_SATISFIED = {"PASS"}


def build_assessment_results(report: dict, sidecar: dict, comp_def_href: str) -> dict:
    by_id = {c["id"]: c for c in sidecar.get("clauses", [])}
    observations, findings, reviewed = [], [], []
    seen_controls = set()

    for r in report.get("results", []):
        cid = r["clause_id"]
        clause = by_id.get(cid, {})
        oc = clause.get("oscal_control")
        fw, ctrl = parse_oscal_control(oc) if oc else ("_LOCAL", cid)
        enf_kind = r.get("kind", "none")
        method = "TEST" if enf_kind in {"archunit-ts", "dependency-cruiser", "rego", "archgate"} else "EXAMINE"
        verdict = r.get("verdict", "")

        obs_props = [
            {"name": "verdict", "value": verdict},
            {"name": "governance-clause", "value": cid},
        ]
        if verdict == "EXEMPT":
            obs_props.append({"name": "waived", "value": "true"})
            if r.get("approver"):
                obs_props.append({"name": "waiver-approver", "value": str(r["approver"])})
            if r.get("expires"):
                obs_props.append({"name": "waiver-expires", "value": str(r["expires"])})

        obs_uuid = u()
        observations.append({
            "uuid": obs_uuid,
            "title": f"{cid} — {r.get('title','')}",
            "description": r.get("detail", ""),
            "methods": [method],
            "props": obs_props,
            "collected": now(),
        })

        state = "satisfied" if verdict in _SATISFIED else "not-satisfied"
        reason = "waived" if verdict == "EXEMPT" else verdict
        findings.append({
            "uuid": u(),
            "title": f"{cid} {state}",
            "description": f"Clause {cid} ({r.get('severity','').upper()}) verdict {verdict}.",
            "target": {
                "type": "objective-id",
                "target-id": ctrl,
                "status": {"state": state, "reason": reason},
            },
            "related-observations": [{"observation-uuid": obs_uuid}],
        })
        if ctrl not in seen_controls:
            reviewed.append({"control-id": ctrl})
            seen_controls.add(ctrl)

    href = comp_def_href or "#assessment-plan-not-provided"
    remarks = "" if comp_def_href else (
        "No OSCAL assessment plan was supplied; import-ap.href is a placeholder."
    )
    return {
        "assessment-results": {
            "uuid": u(),
            "metadata": _metadata(f"Governance Conformance — {report.get('profile','profile')}", remarks=remarks),
            "import-ap": {"href": href},
            "results": [{
                "uuid": u(),
                "title": "Architecture governance conformance run",
                "description": (f"{report.get('blocking', 0)} blocking finding(s). "
                                f"Staleness: {report.get('staleness') or 'none'}."),
                "start": now(),
                "reviewed-controls": {"control-selections": [{"include-controls": reviewed}]},
                "observations": observations,
                "findings": findings,
            }],
        }
    }


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def main() -> int:
    ap = argparse.ArgumentParser(description="Emit OSCAL from the governance chain.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    cd = sub.add_parser("component-definition")
    cd.add_argument("--clauses", required=True)
    cd.add_argument("--out", required=True)

    sar = sub.add_parser("assessment-results")
    sar.add_argument("--results", required=True, help="checker --json-report output")
    sar.add_argument("--clauses", required=True)
    sar.add_argument("--component-def-href", default="")
    sar.add_argument("--out", required=True)

    a = ap.parse_args()
    if a.cmd == "component-definition":
        doc = build_component_definition(json.loads(Path(a.clauses).read_text()))
    else:
        doc = build_assessment_results(
            json.loads(Path(a.results).read_text()),
            json.loads(Path(a.clauses).read_text()),
            a.component_def_href,
        )
    Path(a.out).write_text(json.dumps(doc, indent=2))
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
