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
        "EXPIRED_TZ": {"reason": "old", "approver": "a@example.com", "expires": "2026-06-01T13:00:00+02:00"},
        "ACTIVE_TZ": {"reason": "ok", "approver": "b@example.com", "expires": "2026-06-01T11:00:00-02:00"},
        "ACTIVE_DATE": {"reason": "ok", "approver": "c@example.com", "expires": "2026-06-02"},
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        json.dump(payload, tf)
        p = pathlib.Path(tf.name)
    try:
        active, warnings = c.load_exemptions(p, now)
        assert "EXPIRED_TZ" not in active
        assert "ACTIVE_TZ" in active
        assert "ACTIVE_DATE" in active
        assert any("EXPIRED_TZ" in w and "expired" in w for w in warnings)
    finally:
        p.unlink(missing_ok=True)


def test_exemptions_validation_and_missing_file():
    now = dt.datetime(2026, 6, 1, 12, 0, tzinfo=dt.timezone.utc)
    payload = {
        "AGC-NO-EXPIRY": {"reason": "permanent attempt", "approver": "a@example.com"},
        "AGC-BAD-EXPIRY": {"reason": "typo", "approver": "a@example.com", "expires": "not-a-date"},
        "AGC-NO-APPROVER": {"reason": "missing approver", "expires": "2028-01-01"},
        "AGC-NO-REASON": {"approver": "a@example.com", "expires": "2028-01-01"},
        "AGC-UNKNOWN": {"reason": "wrong id", "approver": "a@example.com", "expires": "2028-01-01"},
        "AGC-VALID": {"reason": "ok", "approver": "a@example.com", "expires": "2028-01-01"},
    }
    known = {"AGC-NO-EXPIRY", "AGC-BAD-EXPIRY", "AGC-NO-APPROVER", "AGC-NO-REASON", "AGC-VALID"}
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        ex_path = root / "ex.json"
        ex_path.write_text(json.dumps(payload))
        active, warnings = c.load_exemptions(ex_path, now, known_ids=known)
        assert list(active.keys()) == ["AGC-VALID"]
        assert len(warnings) == 5
        assert any("AGC-NO-EXPIRY" in w and "missing required expires" in w for w in warnings)
        assert any("AGC-BAD-EXPIRY" in w and "malformed expires" in w for w in warnings)
        assert any("AGC-NO-APPROVER" in w and "approver" in w for w in warnings)
        assert any("AGC-NO-REASON" in w and "reason" in w for w in warnings)
        assert any("AGC-UNKNOWN" in w and "unknown clause" in w for w in warnings)

        # Missing --exemptions path must exit with code 2
        sidecar = root / "clauses.json"
        sidecar.write_text(json.dumps({"profile": "p", "generatedAt": "2026-06-01T00:00:00+00:00", "clauses": []}))
        arch = root / "arch.md"
        arch.write_text("# Arch")
        rc = c.main([
            "--clauses", str(sidecar),
            "--architecture", str(arch),
            "--project-root", str(root),
            "--exemptions", str(root / "does-not-exist.json"),
            "--no-staleness",
        ])
        assert rc == 2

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

def test_rego_params_injection():
    pol = pathlib.Path("/tmp/policy.rego")
    pf = pathlib.Path("/tmp/params.json")
    assert c._build_rego_cmd("conftest", pol, "plan.json", None) == [
        "conftest", "test", "--policy", str(pol), "plan.json"
    ]
    assert c._build_rego_cmd("conftest", pol, "plan.json", pf) == [
        "conftest", "test", "--policy", str(pol), "--data", str(pf), "plan.json"
    ]
    assert c._build_rego_cmd("opa", pol, "plan.json", pf) == [
        "opa", "eval", "--fail-defined", "-d", str(pol), "-d", str(pf), "-i", "plan.json", "data.deny[_]"
    ]

    # Verify check_rego writes {"params": ...} to a temp file and cleans it up
    captured = {}
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        (root / "policy").mkdir()
        (root / "policy" / "data-residency.rego").write_text("package main\n")
        clause = {
            "id": "AGC-DATA-001",
            "enforcement": {
                "kind": "rego",
                "check_ref": "policy/data-residency.rego",
                "params": {"approved_regions": ["eu-west-2", "eu-west-1"]},
            },
        }
        orig_avail, orig_run = c._tool_available, c._run
        try:
            c._tool_available = lambda name: name == "opa"
            def fake_run(cmd, cwd, timeout=300):
                captured["cmd"] = cmd
                d_idxs = [i for i, tok in enumerate(cmd) if tok == "-d"]
                assert len(d_idxs) == 2
                pfile = pathlib.Path(cmd[d_idxs[1] + 1])
                captured["params_file"] = pfile
                captured["params_payload"] = json.loads(pfile.read_text())
                class P:
                    returncode = 0
                    stdout = ""
                    stderr = ""
                return P()
            c._run = fake_run
            verdict, _ = c.check_rego(clause, c.Context(root, root / "arch.md", "", False, None))
            assert verdict == c.Verdict.PASS
            assert captured["params_payload"] == {"params": {"approved_regions": ["eu-west-2", "eu-west-1"]}}
            assert not captured["params_file"].exists()
        finally:
            c._tool_available, c._run = orig_avail, orig_run


def test_staleness_sha256_and_mtime_fallback():
    import hashlib, os
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        art = root / "ARC-001-REQ.md"
        content = b"# Requirements v1\n"
        art.write_bytes(content)
        good_sha = hashlib.sha256(content).hexdigest()
        # Set mtime AFTER generatedAt to prove sha256 match ignores checkout mtime
        future_ts = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc).timestamp()
        os.utime(art, (future_ts, future_ts))

        ctx = c.Context(root, root / "arch.md", "", False, None)
        base_manifest = {"generatedAt": "2026-06-01T00:00:00+00:00"}

        # 1. sha256 match -> no staleness failure despite newer mtime
        m_match = base_manifest | {
            "clauses": [{"id": "C1", "derived_from": [{"artifact": "ARC-001-REQ", "field": "NFR-1", "sha256": good_sha}]}]
        }
        assert c.staleness_failures(m_match, ctx) == []

        # 2. sha256 mismatch -> flags staleness
        m_bad = base_manifest | {
            "clauses": [{"id": "C1", "derived_from": [{"artifact": "ARC-001-REQ", "field": "NFR-1", "sha256": "0" * 64}]}]
        }
        probs = c.staleness_failures(m_bad, ctx)
        assert len(probs) == 1 and "sha256 changed" in probs[0]

        # 3. mtime fallback when sha256 is absent -> flags newer file
        m_mtime = base_manifest | {
            "clauses": [{"id": "C1", "derived_from": [{"artifact": "ARC-001-REQ", "field": "NFR-1"}]}]
        }
        probs_m = c.staleness_failures(m_mtime, ctx)
        assert len(probs_m) == 1 and "modified" in probs_m[0]

        # 4. mtime fallback passes when file is older than generatedAt
        past_ts = dt.datetime(2026, 5, 1, tzinfo=dt.timezone.utc).timestamp()
        os.utime(art, (past_ts, past_ts))
        assert c.staleness_failures(m_mtime, ctx) == []


if __name__ == "__main__":
    test_blocking_rules()
    test_parse_judge_verdict()
    test_load_exemptions_timezone()
    test_exemptions_validation_and_missing_file()
    test_manual_evidence_word_boundaries_and_all_tokens()
    test_rego_params_injection()
    test_staleness_sha256_and_mtime_fallback()
    print("checker tests passed")
