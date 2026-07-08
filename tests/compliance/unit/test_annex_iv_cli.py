"""Unit tests for the Annex IV CLI entry point."""

from pathlib import Path

import pytest

from sap_cloud_sdk.compliance.annex_iv.__main__ import main


FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def _seed_repo(tmp_path: Path) -> Path:
    policies = tmp_path / "policies"
    policies.mkdir()
    (policies / "sample.yaml").write_text(
        (FIXTURES / "sample.yaml").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (policies / "profile-sample.yaml").write_text(
        (FIXTURES / "profile-sample.yaml").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    return tmp_path


def test_main_success(tmp_path: Path) -> None:
    repo = _seed_repo(tmp_path)
    output = repo / "docs" / "annex-iv.generated.md"
    rc = main(
        [
            str(repo),
            "--system-name",
            "test-system",
            "--provider",
            "example.com",
            "--description",
            "test",
            "--output",
            str(output),
        ]
    )
    assert rc == 0
    assert output.exists()
    body = output.read_text(encoding="utf-8")
    assert "AUTO-GENERATED" in body


def test_main_failure_returns_nonzero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Force the generator to raise → rc=1.
    from sap_cloud_sdk.compliance.exceptions import AnnexIVGenerationError

    def boom(*_a: object, **_k: object) -> None:
        raise AnnexIVGenerationError("boom")

    monkeypatch.setattr("sap_cloud_sdk.compliance.annex_iv.__main__.regenerate", boom)
    rc = main(
        [
            str(tmp_path),
            "--system-name",
            "x",
            "--provider",
            "example.com",
            "--description",
            "x",
        ]
    )
    assert rc == 1
