#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""
resolve_profile.py — reference implementation of the generator skill's resolution
(steps 03-04). Resolves catalog (base) -> profile (team) -> enterprise overlay (user)
into the machine sidecar `architecture-governance.clauses.json` that the conformance
checker and the OSCAL exporter both consume.

Merge semantics match BMAD's customize.toml: profile.tailor overrides win; overlay
clause ids append (new) or override (matching). Applicability filters drop clauses
that don't fit the profile context (e.g. AI clauses when ai_in_scope is false).

Usage:
  resolve_profile.py --catalog catalog.yaml --profile fs.profile.yaml \
                     [--overlay enterprise.yaml] --out architecture-governance.clauses.json
"""
from __future__ import annotations
import sys
import argparse, json, datetime as dt
from pathlib import Path
import yaml


def load_yaml(p: Path) -> dict:
    return yaml.safe_load(p.read_text())


def applicable(clause: dict, ctx: dict) -> bool:
    app = clause.get("applicability") or {}
    ucs = app.get("use_cases")
    if ucs and ctx.get("use_case") not in ucs:
        return False
    # AI clauses gated by ai_in_scope
    if clause.get("domain") == "ai" and not ctx.get("ai_in_scope", True):
        return False
    return True


def resolve(
    catalog: dict,
    profile: dict,
    overlay: dict | None,
    *,
    generated_at: str | None = None,
    strict_pin: bool = False,
) -> dict:
    by_id = {c["id"]: c for c in catalog.get("clauses", [])}
    prof = profile["profile"]
    prof_pin = str(prof.get("catalog_version") or "").strip()
    cat_ver = str(catalog.get("catalog_version") or "").strip()
    if prof_pin and cat_ver and prof_pin != cat_ver:
        msg = (
            f"profile '{prof.get('id', '?')}' pins catalog_version '{prof_pin}', "
            f"but catalog is '{cat_ver}'"
        )
        print(f"WARNING: {msg}", file=sys.stderr)
        if strict_pin:
            raise ValueError(msg)
    ctx = prof.get("context", {})
    tailor = prof.get("tailor", {}) or {}
    selected: list[dict] = []

    for cid in prof.get("include", []):
        base = by_id.get(cid)
        if not base:
            print(f"WARN: profile selects unknown clause {cid}")
            continue
        if not applicable(base, ctx):
            print(f"skip (applicability): {cid}")
            continue
        clause = json.loads(json.dumps(base))  # deep copy
        # apply tailor: severity override + params into enforcement
        t = tailor.get(cid, {})
        if "severity" in t:
            clause["severity"] = t["severity"]
        if "params" in t:
            clause.setdefault("enforcement", {})["params"] = t["params"]
        selected.append(clause)

    # enterprise overlay: append new, override matching
    if overlay:
        for c in overlay.get("clauses", []):
            existing = next((x for x in selected if x["id"] == c["id"]), None)
            if existing:
                existing.update(c)
            else:
                selected.append(c)

    return {
        "profile": prof["id"],
        "generatedAt": generated_at or dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "catalogVersion": catalog.get("catalog_version"),
        "frameworks": prof.get("frameworks", []),
        "context": ctx,
        "clauses": selected,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--overlay")
    ap.add_argument("--generated-at", help="Fixed ISO-8601 timestamp for reproducible output")
    ap.add_argument("--strict-pin", action="store_true", help="Exit non-zero if profile.catalog_version != catalog.catalog_version")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    try:
        sidecar = resolve(
            load_yaml(Path(a.catalog)),
            load_yaml(Path(a.profile)),
            load_yaml(Path(a.overlay)) if a.overlay else None,
            generated_at=a.generated_at,
            strict_pin=a.strict_pin,
        )
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    Path(a.out).write_text(json.dumps(sidecar, indent=2))
    print(f"wrote {a.out}: {len(sidecar['clauses'])} clauses "
          f"({sum(1 for c in sidecar['clauses'] if c['severity']=='must')} MUST)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
