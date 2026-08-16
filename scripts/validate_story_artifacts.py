"""Validate all STLC artifacts for an issue key against pydantic models."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from schema import STLC_ARTIFACT_SEQUENCE, load_and_validate_artifact  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate STLC JSON artifacts for an issue.")
    parser.add_argument("issue_key", help="Jira issue key, e.g. PROJ-123")
    parser.add_argument(
        "--require-all",
        action="store_true",
        help="Fail if any canonical artifact file is missing",
    )
    args = parser.parse_args(argv)

    story_dir = PROJECT_ROOT / "data" / "stories" / args.issue_key
    if not story_dir.is_dir():
        print(f"Story directory not found: {story_dir}", file=sys.stderr)
        return 1

    exit_code = 0
    for artifact_name in STLC_ARTIFACT_SEQUENCE:
        artifact_path = story_dir / artifact_name
        if not artifact_path.exists():
            msg = f"MISSING {artifact_name}"
            if args.require_all:
                print(msg, file=sys.stderr)
                exit_code = 1
            else:
                print(msg)
            continue
        try:
            load_and_validate_artifact(artifact_path)
            print(f"OK {artifact_name}")
        except ValueError as exc:
            print(f"FAIL {artifact_name}: {exc}", file=sys.stderr)
            exit_code = 1

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
