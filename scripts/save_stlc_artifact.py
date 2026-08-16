"""Validate and save an STLC phase artifact to its canonical path."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from schema import STLC_ARTIFACTS, save_story_artifact  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate JSON against an STLC pydantic model and save to data/stories/<KEY>/."
    )
    parser.add_argument("issue_key", help="Jira issue key, e.g. PROJ-123")
    parser.add_argument(
        "artifact",
        choices=sorted(STLC_ARTIFACTS),
        help="Canonical artifact filename",
    )
    parser.add_argument(
        "input_json",
        help="Path to input JSON file to validate and save",
    )
    args = parser.parse_args(argv)

    model_cls = STLC_ARTIFACTS[args.artifact]
    input_path = Path(args.input_json)
    if not input_path.is_file():
        print(f"Input file not found: {input_path}", file=sys.stderr)
        return 1

    try:
        data = json.loads(input_path.read_text(encoding="utf-8"))
        model_instance = model_cls.model_validate(data)
        output_path = save_story_artifact(
            args.issue_key,
            args.artifact,
            model_instance,
            base_dir=PROJECT_ROOT / "data" / "stories",
        )
    except (json.JSONDecodeError, ValueError, TypeError) as exc:
        print(f"Validation error: {exc}", file=sys.stderr)
        return 1

    print(f"Saved {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
