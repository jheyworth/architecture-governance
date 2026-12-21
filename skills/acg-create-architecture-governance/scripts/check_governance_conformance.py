#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""
check_governance_conformance.py

Audits a produced architecture.md against an Architecture Governance contract.
Runtime-neutral: dispatches each clause to the enforcement runtime it declares
(ArchUnitTS / dependency-cruiser / Rego / Archgate / manual-evidence), and falls
back to a pluggable LLM judge — or NEEDS-REVIEW — for soft, unenforced clauses.

Design principles
  - Reads the MACHINE SIDECAR (architecture-governance.clauses.json), never the .md.
    The .md is the human/auditor artifact; the .json is the source of truth here.
  - Honest verdicts: a clause we cannot mechanically verify is NEEDS-EVIDENCE /
    NEEDS-REVIEW / NEEDS-TOOLING — never a silent PASS.
  - Staleness is a first-class failure: if a clause's upstream source artifact is
    newer than the contract, the contract is steering on a lie.
  - Exit code is the CI contract: 0 = no blocking violations, 1 = blocking.
    A MUST clause that FAILs (or, with --strict, WARNs) blocks. SHOULD warns. MAY informs.
  - Exemptions are explicit, reasoned, and expiring — with an audit trail.

No third-party imports required (stdlib only). External runtimes are shelled out to
and treated as optional: missing tooling => NEEDS-TOOLING, not a crash, not a pass.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import datetime as dt
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional


# --------------------------------------------------------------------------- #
# Verdict model
# --------------------------------------------------------------------------- #

class Verdict(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    WARN = "WARN"
    NEEDS_EVIDENCE = "NEEDS-EVIDENCE"   # manual clause, evidence not found/linked
    NEEDS_REVIEW = "NEEDS-REVIEW"       # soft clause, no rule, no judge configured
    NEEDS_TOOLING = "NEEDS-TOOLING"     # declared runtime not installed
    EXEMPT = "EXEMPT"                   # waived via exemptions file (with expiry)
    ERROR = "ERROR"                     # checker failed to run the rule


# Which verdicts count as "not satisfied" for blocking purposes.
_UNSATISFIED = {Verdict.FAIL, Verdict.NEEDS_EVIDENCE, Verdict.NEEDS_REVIEW,
                Verdict.NEEDS_TOOLING, Verdict.ERROR}


@dataclass
class ClauseResult:
    clause_id: str
    title: str
    severity: str            # must | should | may
    kind: str                # enforcement kind or "none"
    verdict: Verdict
    detail: str = ""
    blocking: bool = False
    approver: Optional[str] = None
    expires: Optional[str] = None


@dataclass
class Context:
    project_root: Path
    architecture_path: Path
    architecture_text: str
    strict: bool
    judge_cmd: Optional[str]
    now: dt.datetime = field(default_factory=lambda: dt.datetime.now(dt.timezone.utc))


# --------------------------------------------------------------------------- #
# Enforcement runtime adapters. Each returns (Verdict, detail).
# They are intentionally thin: detect tool, run, interpret exit/JSON.
# --------------------------------------------------------------------------- #

def _tool_available(name: str) -> bool:
    return shutil.which(name) is not None


def _run(cmd: list[str], cwd: Path, timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout)


def check_archunit_ts(clause: dict, ctx: Context) -> tuple[Verdict, str]:
    ref = clause.get("enforcement", {}).get("check_ref", "")
    if not _tool_available("npx"):
        return Verdict.NEEDS_TOOLING, "npx not found; cannot run ArchUnitTS test"
    rule_path = ctx.project_root / ref
    if ref and not rule_path.exists():
        return Verdict.NEEDS_TOOLING, f"rule file missing: {ref}"
    try:
        # Convention: the rule is a vitest/jest test; non-zero => violation.
        proc = _run(["npx", "vitest", "run", str(rule_path)], ctx.project_root)
    except Exception as e:  # noqa: BLE001
        return Verdict.ERROR, f"ArchUnitTS run error: {e}"
    return (Verdict.PASS, "no violations") if proc.returncode == 0 \
        else (Verdict.FAIL, _tail(proc.stdout + proc.stderr))


def check_dependency_cruiser(clause: dict, ctx: Context) -> tuple[Verdict, str]:
    if not _tool_available("depcruise"):
        return Verdict.NEEDS_TOOLING, "depcruise not found"
    ref = clause.get("enforcement", {}).get("check_ref", ".dependency-cruiser.js")
    try:
        proc = _run(["depcruise", "--config", ref, "--output-type", "err", "src"], ctx.project_root)
    except Exception as e:  # noqa: BLE001
        return Verdict.ERROR, f"dependency-cruiser error: {e}"
    return (Verdict.PASS, "no forbidden dependencies") if proc.returncode == 0 \
        else (Verdict.FAIL, _tail(proc.stdout + proc.stderr))


def _build_rego_cmd(
    runner: str,
    policy: Path,
    inputs: str,
    params_file: Optional[Path] = None,
) -> list[str]:
    """Build conftest or opa eval command, passing tailored params as data.params."""
    if runner == "conftest":
        cmd = ["conftest", "test", "--policy", str(policy)]
        if params_file is not None:
            cmd += ["--data", str(params_file)]
        cmd.append(inputs)
        return cmd
    cmd = ["opa", "eval", "--fail-defined", "-d", str(policy)]
    if params_file is not None:
        cmd += ["-d", str(params_file)]
    cmd += ["-i", inputs, "data.deny[_]"]
    return cmd


def check_rego(clause: dict, ctx: Context) -> tuple[Verdict, str]:
    enf = clause.get("enforcement") or {}
    ref = enf.get("check_ref", "")
    runner = "conftest" if _tool_available("conftest") else ("opa" if _tool_available("opa") else None)
    if runner is None:
        return Verdict.NEEDS_TOOLING, "neither conftest nor opa found"
    policy = ctx.project_root / ref
    if ref and not policy.exists():
        return Verdict.NEEDS_TOOLING, f"policy missing: {ref}"
    # We test the policy against the build/plan inputs the team points it at.
    inputs = enf.get("inputs", "plan.json")
    params = enf.get("params")
    params_file: Optional[Path] = None
    try:
        if isinstance(params, dict) and params:
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
                json.dump({"params": params}, tf)
                params_file = Path(tf.name)
        cmd = _build_rego_cmd(runner, policy, inputs, params_file)
        proc = _run(cmd, ctx.project_root)
    except Exception as e:  # noqa: BLE001
        return Verdict.ERROR, f"rego run error: {e}"
    finally:
        if params_file is not None:
            params_file.unlink(missing_ok=True)
    if runner == "conftest":
        return (Verdict.PASS, "policy satisfied") if proc.returncode == 0 \
            else (Verdict.FAIL, _tail(proc.stdout + proc.stderr))
    if proc.returncode == 0:
        return Verdict.PASS, "policy satisfied"
    if proc.returncode == 1:
        return Verdict.FAIL, _tail(proc.stdout + proc.stderr)
    return Verdict.ERROR, _tail(proc.stdout + proc.stderr)


def check_archgate(clause: dict, ctx: Context) -> tuple[Verdict, str]:
    if not _tool_available("archgate"):
        return Verdict.NEEDS_TOOLING, "archgate CLI not found"
    try:
        proc = _run(["archgate", "check"], ctx.project_root)
    except Exception as e:  # noqa: BLE001
        return Verdict.ERROR, f"archgate error: {e}"
    return (Verdict.PASS, "archgate clean") if proc.returncode == 0 \
        else (Verdict.FAIL, _tail(proc.stdout))


_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv"}


def _token_matches(token: str, text: str) -> bool:
    """Whole-word, case-insensitive match: 'ADR' matches 'ADR-001', never 'address'."""
    if not token or not text:
        return False
    return re.search(rf"(?<![A-Za-z0-9]){re.escape(token)}(?![A-Za-z0-9])", text, re.I) is not None


def _iter_project_files(project_root: Path):
    """Walk project_root while skipping VCS, dependency, and cache directories."""
    if not project_root.exists():
        return
    for dirpath, dirnames, filenames in os.walk(project_root):
        dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS]
        base = Path(dirpath)
        for fname in filenames:
            yield base / fname


def check_manual_evidence(clause: dict, ctx: Context) -> tuple[Verdict, str]:
    """
    Cannot mechanically verify the control, but CAN verify required evidence tokens
    exist and are linked. Prefers explicit enforcement.evidence_tokens; falls back
    to derived_from artifact ids and uppercase tokens in enforcement.evidence.
    All tokens must match as whole words in architecture text or project file names.
    """
    enf = clause.get("enforcement") or {}
    raw_tokens = enf.get("evidence_tokens")
    tokens: list[str] = []
    if isinstance(raw_tokens, list) and raw_tokens:
        tokens = [str(t).strip() for t in raw_tokens if str(t).strip()]
    else:
        for d in clause.get("derived_from", []):
            if d.get("artifact"):
                tokens.append(str(d["artifact"]).strip())
        ev = enf.get("evidence", "")
        for word in re.findall(r"[A-Za-z0-9-]+", ev):
            if word.isupper() and len(word) >= 3 and any(ch.isalpha() for ch in word):
                tokens.append(word)
    # Deduplicate preserving order (case-insensitive)
    deduped: list[str] = []
    seen_lower: set[str] = set()
    for tok in tokens:
        key = tok.lower()
        if key not in seen_lower:
            seen_lower.add(key)
            deduped.append(tok)
    if not deduped:
        return Verdict.NEEDS_REVIEW, "no evidence anchor declared; manual review required"

    project_files: Optional[list[Path]] = None
    found: list[str] = []
    missing: list[str] = []
    for tok in deduped:
        if _token_matches(tok, ctx.architecture_text):
            found.append(tok)
            continue
        if project_files is None:
            project_files = list(_iter_project_files(ctx.project_root))
        if any(_token_matches(tok, f.name) for f in project_files):
            found.append(f"{tok} (file)")
        else:
            missing.append(tok)

    if not missing:
        return Verdict.PASS, f"evidence references found: {', '.join(found)}"
    detail = f"missing required evidence: {', '.join(missing)}"
    if found:
        detail += f" (found: {', '.join(found)})"
    return Verdict.NEEDS_EVIDENCE, detail


def _parse_judge_verdict(raw: str) -> Optional[Verdict]:
    """Parse PASS/WARN/FAIL from JSON ({'verdict': ...}) or a standalone leading/trailing token."""
    text = (raw or "").strip()
    if not text:
        return None
    if text.startswith("{"):
        try:
            v = str(json.loads(text).get("verdict", "")).strip().upper()
            if v in {"PASS", "WARN", "FAIL"}:
                return Verdict(v)
        except (ValueError, AttributeError):
            pass
    lines = [ln.strip().upper() for ln in text.splitlines() if ln.strip()]
    for candidate in (lines[0], lines[-1]):
        m = re.match(r"^(?:VERDICT\s*:\s*)?(FAIL|WARN|PASS)\b", candidate)
        if m:
            return Verdict(m.group(1))
    return None


def check_soft(clause: dict, ctx: Context) -> tuple[Verdict, str]:
    """
    Soft clause with no enforcement rule. If a judge command is configured, delegate
    to it (the clause statement + architecture text on stdin, expects PASS/WARN/FAIL on
    stdout). Otherwise be honest: NEEDS-REVIEW. We never auto-PASS a soft clause.
    """
    if not ctx.judge_cmd:
        return Verdict.NEEDS_REVIEW, "soft clause; no judge configured"
    payload = json.dumps({"statement": clause.get("statement", ""),
                          "architecture": ctx.architecture_text[:120_000]})
    try:
        argv = shlex.split(ctx.judge_cmd)
        proc = subprocess.run(argv, input=payload, capture_output=True, text=True, timeout=300)
    except Exception as e:  # noqa: BLE001
        return Verdict.ERROR, f"judge error: {e}"
    verdict = _parse_judge_verdict(proc.stdout)
    if verdict == Verdict.PASS:
        return Verdict.PASS, "judge: pass"
    if verdict in (Verdict.WARN, Verdict.FAIL):
        return verdict, _tail(proc.stdout)
    return Verdict.NEEDS_REVIEW, f"judge returned unparseable verdict: {_tail(proc.stdout)}"


_DISPATCH = {
    "archunit-ts": check_archunit_ts,
    "dependency-cruiser": check_dependency_cruiser,
    "rego": check_rego,
    "archgate": check_archgate,
    "manual-evidence": check_manual_evidence,
}


def _tail(text: str, n: int = 280) -> str:
    text = (text or "").strip().replace("\n", " ⏎ ")
    return text[-n:]


# --------------------------------------------------------------------------- #
# Staleness
# --------------------------------------------------------------------------- #

def staleness_failures(manifest: dict, ctx: Context) -> list[str]:
    """Return human-readable staleness problems for clauses declaring derived_from.

    When a derived_from entry provides a sha256 digest, compare content hashes
    (safe across fresh CI checkouts). Fall back to file mtime vs generatedAt
    only when no sha256 is recorded.
    """
    problems: list[str] = []
    gen = manifest.get("generatedAt")
    gen_dt: Optional[dt.datetime] = None
    if gen:
        try:
            gen_dt = dt.datetime.fromisoformat(gen)
            if gen_dt.tzinfo is None:
                gen_dt = gen_dt.replace(tzinfo=dt.timezone.utc)
        except ValueError:
            return [f"unparseable generatedAt: {gen}"]
    else:
        return ["contract has no generatedAt; cannot assess staleness"]

    project_files: Optional[list[Path]] = None
    seen: set[tuple[str, str]] = set()
    for clause in manifest.get("clauses", []):
        for d in clause.get("derived_from", []):
            art = str(d.get("artifact") or "").strip()
            expected_sha = str(d.get("sha256") or "").strip().lower()
            if not art or (art, expected_sha) in seen:
                continue
            seen.add((art, expected_sha))

            direct = ctx.project_root / art
            if direct.is_file():
                matches = [direct]
            else:
                if project_files is None:
                    project_files = list(_iter_project_files(ctx.project_root))
                matches = [f for f in project_files if _token_matches(art, f.name)]

            for f in matches:
                if expected_sha:
                    actual_sha = hashlib.sha256(f.read_bytes()).hexdigest()
                    if actual_sha != expected_sha:
                        problems.append(
                            f"{art} ({f.name}) sha256 changed ({actual_sha[:12]} != {expected_sha[:12]})"
                        )
                else:
                    mtime = dt.datetime.fromtimestamp(f.stat().st_mtime, dt.timezone.utc)
                    if mtime > gen_dt:
                        problems.append(
                            f"{art} ({f.name}) modified {mtime.date()} > contract {gen_dt.date()}"
                        )
    return problems


# --------------------------------------------------------------------------- #
# Exemptions
# --------------------------------------------------------------------------- #

def load_exemptions(
    path: Optional[Path],
    now: dt.datetime,
    *,
    known_ids: Optional[set[str]] = None,
) -> tuple[dict[str, dict], list[str]]:
    """Load exemptions JSON: { "AGC-SEC-004": {"reason": "...", "approver": "...", "expires": "2028-06-01"} }.

    Returns (active, warnings). Missing file raises FileNotFoundError so callers can exit 2.
    Every exemption requires reason, approver, and a valid future expires date.
    """
    if path is None:
        return {}, []
    if not path.exists():
        raise FileNotFoundError(f"exemptions file not found: {path}")
    data = json.loads(path.read_text())
    if not isinstance(data, dict):
        raise ValueError(f"exemptions file must contain a JSON object: {path}")

    active: dict[str, dict] = {}
    warnings: list[str] = []
    for cid, ex in data.items():
        if known_ids is not None and cid not in known_ids:
            warnings.append(f"exemption for unknown clause {cid} (not in contract)")
            continue
        if not isinstance(ex, dict):
            warnings.append(f"exemption for {cid} is not a JSON object and was ignored")
            continue
        missing_meta = [k for k in ("reason", "approver") if not str(ex.get(k) or "").strip()]
        if missing_meta:
            warnings.append(
                f"exemption for {cid} missing required {', '.join(missing_meta)} and was ignored"
            )
            continue
        exp = ex.get("expires")
        if not exp or not isinstance(exp, str) or not exp.strip():
            warnings.append(f"exemption for {cid} missing required expires date and was ignored")
            continue
        try:
            exp_dt = dt.datetime.fromisoformat(exp.strip())
        except ValueError:
            warnings.append(f"exemption for {cid} has malformed expires '{exp}' and was ignored")
            continue
        if exp_dt.tzinfo is None:
            exp_dt = exp_dt.replace(tzinfo=dt.timezone.utc)
        if exp_dt < now:
            warnings.append(f"exemption for {cid} expired on {exp.strip()} and was ignored")
            continue
        active[cid] = ex
    return active, warnings


# --------------------------------------------------------------------------- #
# Core
# --------------------------------------------------------------------------- #

def evaluate(manifest: dict, ctx: Context, exemptions: dict[str, dict]) -> list[ClauseResult]:
    results: list[ClauseResult] = []
    for clause in manifest.get("clauses", []):
        cid = clause["id"]
        sev = clause.get("severity", "should")
        enf = clause.get("enforcement") or {}
        kind = enf.get("kind", "none")

        if cid in exemptions:
            ex = exemptions[cid]
            approver = str(ex.get("approver", "")).strip() or None
            expires = str(ex.get("expires", "")).strip() or None
            results.append(ClauseResult(cid, clause.get("title", ""), sev, kind,
                                        Verdict.EXEMPT,
                                        f"waived: {ex.get('reason','')} "
                                        f"(approver {approver or '?'}, "
                                        f"expires {expires or 'n/a'})",
                                        approver=approver,
                                        expires=expires))
            continue

        checker = _DISPATCH.get(kind, check_soft)
        try:
            verdict, detail = checker(clause, ctx)
        except Exception as e:  # noqa: BLE001
            verdict, detail = Verdict.ERROR, f"checker crashed: {e}"

        blocking = _is_blocking(sev, verdict, ctx.strict)
        results.append(ClauseResult(cid, clause.get("title", ""), sev, kind, verdict, detail, blocking))
    return results


def _is_blocking(severity: str, verdict: Verdict, strict: bool) -> bool:
    if verdict not in _UNSATISFIED:
        return False
    if severity == "must":
        # NEEDS-TOOLING on a MUST is blocking: you declared a hard gate you can't run.
        return True
    if severity == "should":
        return strict  # only blocks in --strict mode
    return False  # may => never blocks


# --------------------------------------------------------------------------- #
# Reporting
# --------------------------------------------------------------------------- #

_BADGE = {
    Verdict.PASS: "✅", Verdict.FAIL: "❌", Verdict.WARN: "⚠️",
    Verdict.NEEDS_EVIDENCE: "📄", Verdict.NEEDS_REVIEW: "🔍",
    Verdict.NEEDS_TOOLING: "🔧", Verdict.EXEMPT: "🟡", Verdict.ERROR: "💥",
}


def render_markdown(results: list[ClauseResult], staleness: list[str],
                    manifest: dict, blocking_count: int,
                    exemption_warnings: Optional[list[str]] = None) -> str:
    counts: dict[str, int] = {}
    for r in results:
        counts[r.verdict.value] = counts.get(r.verdict.value, 0) + 1
    lines = [
        f"# Governance Conformance Report",
        "",
        f"- **Profile:** {manifest.get('profile','?')}",
        f"- **Contract generated:** {manifest.get('generatedAt','?')} "
        f"(catalog {manifest.get('catalogVersion','?')})",
        f"- **Result:** {'❌ BLOCKED' if blocking_count else '✅ PASS'} "
        f"({blocking_count} blocking)",
        f"- **Tally:** " + " · ".join(f"{k} {v}" for k, v in sorted(counts.items())),
        "",
    ]
    if staleness:
        lines += ["## ⚠️ Staleness", "",
                  "Contract may not reflect its sources — regenerate:", ""]
        lines += [f"- {p}" for p in staleness] + [""]
    if exemption_warnings:
        lines += ["## Exemption warnings", "",
                  "The following exemption entries were ignored or flagged:", ""]
        lines += [f"- {w}" for w in exemption_warnings] + [""]
    lines += ["## Clauses", "",
              "| | Clause | Sev | Runtime | Verdict | Detail |",
              "|--|--------|-----|---------|---------|--------|"]
    for r in results:
        block = " **(blocks)**" if r.blocking else ""
        lines.append(f"| {_BADGE[r.verdict]} | {r.clause_id} {r.title} | "
                     f"{r.severity.upper()} | {r.kind} | {r.verdict.value}{block} | {r.detail} |")
    lines += ["", "_Steering ≠ enforcement: NEEDS-* verdicts mark clauses the checker "
              "could not mechanically satisfy — they require evidence or review, not assumption._"]
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Audit architecture.md against a governance contract.")
    ap.add_argument("--clauses", required=True, help="machine sidecar architecture-governance.clauses.json")
    ap.add_argument("--architecture", required=True, help="the produced architecture.md")
    ap.add_argument("--contract", help="the human contract .md (for the report link only)")
    ap.add_argument("--project-root", default=".", help="project root for rule/evidence resolution")
    ap.add_argument("--report", help="write Markdown report here")
    ap.add_argument("--json-report", help="write machine JSON report here")
    ap.add_argument("--exemptions", help="JSON exemptions file (id -> reason/approver/expires)")
    ap.add_argument("--judge-cmd", help="shell command acting as LLM judge for soft clauses")
    ap.add_argument("--strict", action="store_true", help="SHOULD violations also block")
    ap.add_argument("--no-staleness", action="store_true", help="skip staleness check")
    args = ap.parse_args(argv)

    manifest = json.loads(Path(args.clauses).read_text())
    arch_path = Path(args.architecture)
    arch_text = arch_path.read_text() if arch_path.exists() else ""
    if not arch_text:
        print(f"WARNING: architecture file empty/missing: {arch_path}", file=sys.stderr)

    ctx = Context(
        project_root=Path(args.project_root).resolve(),
        architecture_path=arch_path,
        architecture_text=arch_text,
        strict=args.strict,
        judge_cmd=args.judge_cmd,
    )

    known_ids = {c["id"] for c in manifest.get("clauses", []) if "id" in c}
    try:
        exemptions, exemption_warnings = load_exemptions(
            Path(args.exemptions) if args.exemptions else None,
            ctx.now,
            known_ids=known_ids,
        )
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    staleness = [] if args.no_staleness else staleness_failures(manifest, ctx)
    results = evaluate(manifest, ctx, exemptions)

    blocking_count = sum(1 for r in results if r.blocking) + (len(staleness) if staleness else 0)
    report_md = render_markdown(results, staleness, manifest, blocking_count, exemption_warnings)

    if args.report:
        Path(args.report).write_text(report_md)
    if args.json_report:
        def _serialize_result(r: ClauseResult) -> dict:
            row = {k: v for k, v in r.__dict__.items() if v is not None}
            row["verdict"] = r.verdict.value
            return row

        Path(args.json_report).write_text(json.dumps({
            "profile": manifest.get("profile"),
            "blocking": blocking_count,
            "staleness": staleness,
            "exemption_warnings": exemption_warnings,
            "results": [_serialize_result(r) for r in results],
        }, indent=2, default=str))

    print(report_md)
    # CI contract: staleness on a real run is blocking unless suppressed.
    return 1 if blocking_count else 0


if __name__ == "__main__":
    sys.exit(main())
