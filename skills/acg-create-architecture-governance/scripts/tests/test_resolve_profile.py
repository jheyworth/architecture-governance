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

import subprocess
import tempfile
import yaml


def test_canonical_module_files_in_sync():
    repo_root = pathlib.Path(__file__).resolve().parents[4]
    skills = repo_root / "skills"
    assert (skills / "module.yaml").read_bytes() == (skills / "acg-setup" / "assets" / "module.yaml").read_bytes()
    assert (skills / "module-help.csv").read_bytes() == (skills / "acg-setup" / "assets" / "module-help.csv").read_bytes()


def test_acg_setup_commands_idempotent():
    repo_root = pathlib.Path(__file__).resolve().parents[4]
    setup_dir = repo_root / "skills" / "acg-setup"
    with tempfile.TemporaryDirectory() as td:
        proj = pathlib.Path(td)
        answers = proj / "answers.json"
        answers.write_text(json.dumps({
            "core": {
                "user_name": "Alex",
                "communication_language": "English",
                "document_output_language": "English",
                "output_folder": "{project-root}/_bmad-output",
            },
            "module": {
                "governance_output_folder": "{project-root}/_bmad-output/governance",
                "enforcement_runtime": "none",
            },
        }))
        bmad = proj / "_bmad"
        for _ in range(2):
            r1 = subprocess.run(
                [
                    sys.executable, "scripts/merge-config.py",
                    "--config-path", str(bmad / "config.yaml"),
                    "--user-config-path", str(bmad / "config.user.yaml"),
                    "--module-yaml", "assets/module.yaml",
                    "--answers", str(answers),
                ],
                cwd=str(setup_dir), capture_output=True, text=True, check=True,
            )
            assert json.loads(r1.stdout)["status"] == "success"
            r2 = subprocess.run(
                [
                    sys.executable, "scripts/merge-help-csv.py",
                    "--source", "assets/module-help.csv",
                    "--target", str(bmad / "module-help.csv"),
                ],
                cwd=str(setup_dir), capture_output=True, text=True, check=True,
            )
            assert json.loads(r2.stdout)["status"] == "success"

        cfg = yaml.safe_load((bmad / "config.yaml").read_text())
        ucfg = yaml.safe_load((bmad / "config.user.yaml").read_text())
        assert cfg["acg"]["version"] == "0.2.0"
        assert cfg["acg"]["governance_output_folder"] == "{project-root}/_bmad-output/governance"
        assert cfg["acg"]["enforcement_runtime"] == "none"
        assert ucfg["user_name"] == "Alex"
        assert ucfg["communication_language"] == "English"
        csv_lines = [ln for ln in (bmad / "module-help.csv").read_text().splitlines() if ln.strip()]
        assert len(csv_lines) == 4  # header + _meta + acg-setup + acg-create-architecture-governance


def test_catalog_pin_warning_and_strict_mode():
    cat = {"catalog_version": "0.2.0", "clauses": [{"id": "C1", "severity": "must"}]}
    prof_mismatch = {"profile": {"id": "p", "catalog_version": "0.1.0", "include": ["C1"]}}
    # Without strict_pin: succeeds (warns on stderr)
    res = rp.resolve(cat, prof_mismatch, None, strict_pin=False)
    assert len(res["clauses"]) == 1

    # With strict_pin: raises ValueError
    raised = False
    try:
        rp.resolve(cat, prof_mismatch, None, strict_pin=True)
    except ValueError as exc:
        raised = True
        assert "0.1.0" in str(exc) and "0.2.0" in str(exc)
    assert raised

    # CLI check with --strict-pin exits non-zero
    script = pathlib.Path(__file__).resolve().parents[1] / "resolve_profile.py"
    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td)
        (p / "cat.yaml").write_text(yaml.safe_dump(cat))
        (p / "prof.yaml").write_text(yaml.safe_dump(prof_mismatch))
        proc = subprocess.run(
            [sys.executable, str(script), "--catalog", str(p / "cat.yaml"),
             "--profile", str(p / "prof.yaml"), "--out", str(p / "out.json"), "--strict-pin"],
            capture_output=True, text=True,
        )
        assert proc.returncode == 1
        assert "0.1.0" in proc.stderr


if __name__ == "__main__":
    test_applicable_ai_gate()
    test_use_case_filter()
    test_canonical_module_files_in_sync()
    test_acg_setup_commands_idempotent()
    test_catalog_pin_warning_and_strict_mode()
    print("resolve_profile tests passed")
