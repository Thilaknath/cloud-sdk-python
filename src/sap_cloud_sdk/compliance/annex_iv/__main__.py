"""CLI entry point for the Annex IV generator.

Usage::

    python -m sap_cloud_sdk.compliance.annex_iv <repo-root> \
        [--system-name NAME] [--provider PROVIDER] [--description TEXT] \
        [--policies-dir PATH] [--output PATH]

Exits 0 on success, 1 on any error so CI drift gates fail loudly.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sap_cloud_sdk.compliance.annex_iv.generator import (
    AnnexIVOptions,
    regenerate,
)
from sap_cloud_sdk.compliance.exceptions import ComplianceError


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m sap_cloud_sdk.compliance.annex_iv",
        description="Generate the Annex IV technical documentation Markdown.",
    )
    parser.add_argument(
        "repo_root", type=Path, help="Path to the agent repository root."
    )
    parser.add_argument("--system-name", default=None)
    parser.add_argument("--provider", default="")
    parser.add_argument("--description", default="")
    parser.add_argument("--policies-dir", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv if argv is not None else sys.argv[1:])

    options = AnnexIVOptions(
        system_name=args.system_name or args.repo_root.resolve().name,
        provider=args.provider,
        system_description=args.description,
    )

    try:
        output = regenerate(
            args.repo_root,
            options=options,
            policies_dir=args.policies_dir,
            output_path=args.output,
        )
    except ComplianceError as exc:
        print(f"[annex_iv] FATAL {exc}", file=sys.stderr)
        return 1

    print(f"[annex_iv] wrote {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
