"""Fetch a Jira story and persist it to data/stories/."""

from __future__ import annotations

import argparse
import html
import os
import re
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from schema import (  # noqa: E402
    ARTIFACT_USER_STORY,
    LinkedIssue,
    StoryAttachment,
    StoryComment,
    StorySubtask,
    UserStory,
    save_story_artifact,
)

load_dotenv(PROJECT_ROOT / ".env")

ACCEPTANCE_CRITERIA_FIELD_ID = (os.getenv("ACCEPTANCE_CRITERIA_FIELD_ID") or "").strip()
OUTPUT_DIR = PROJECT_ROOT / "data" / "stories"


def _adf_to_text(node: Any) -> str:
    """Extract plain text from Jira Atlassian Document Format (ADF)."""
    if node is None:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, list):
        return "".join(_adf_to_text(item) for item in node)
    if not isinstance(node, dict):
        return str(node)

    node_type = node.get("type")
    if node_type == "text":
        return node.get("text", "")
    if node_type == "hardBreak":
        return "\n"

    parts = [_adf_to_text(child) for child in node.get("content", [])]
    text = "".join(parts)
    if node_type in {"paragraph", "heading", "listItem"}:
        text += "\n"
    return text


def _strip_html(value: str) -> str:
    text = re.sub(r"<[^>]+>", " ", value)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _field_text(raw_value: Any, rendered_value: Any | None = None) -> str:
    if rendered_value:
        if isinstance(rendered_value, str):
            return _strip_html(rendered_value)
        return _adf_to_text(rendered_value).strip()
    if raw_value is None:
        return ""
    if isinstance(raw_value, str):
        return raw_value.strip()
    return _adf_to_text(raw_value).strip()


def _display_name(user: dict[str, Any] | None, default: str = "Unassigned") -> str:
    if not user:
        return default
    return user.get("displayName") or user.get("name") or default


def _map_comments(comments_payload: dict[str, Any]) -> list[StoryComment]:
    comments: list[StoryComment] = []
    for comment in comments_payload.get("comments", []) or []:
        comments.append(
            StoryComment(
                author=_display_name(comment.get("author"), default="Unknown"),
                body=_field_text(comment.get("body")).strip(),
                created=comment.get("created") or "",
            )
        )
    return comments


def _map_subtasks(fields: dict[str, Any], warnings: list[str]) -> list[StorySubtask]:
    if "subtasks" not in fields:
        warnings.append("Subtasks field not available")
        return []

    subtasks: list[StorySubtask] = []
    for subtask in fields.get("subtasks") or []:
        subtask_fields = subtask.get("fields") or {}
        status = subtask_fields.get("status") or {}
        subtasks.append(
            StorySubtask(
                key=subtask.get("key") or "",
                summary=subtask_fields.get("summary") or "",
                status=status.get("name") or "Unknown",
            )
        )
    return subtasks


def _map_linked_issues(fields: dict[str, Any], warnings: list[str]) -> list[LinkedIssue]:
    if "issuelinks" not in fields:
        warnings.append("Linked issues field not available")
        return []

    linked: list[LinkedIssue] = []
    for link in fields.get("issuelinks") or []:
        link_type = (link.get("type") or {}).get("name") or "Related"
        for direction in ("inwardIssue", "outwardIssue"):
            issue = link.get(direction)
            if not issue:
                continue
            issue_fields = issue.get("fields") or {}
            linked.append(
                LinkedIssue(
                    key=issue.get("key") or "",
                    type=link_type,
                    summary=issue_fields.get("summary") or "",
                )
            )
    return linked


def _map_labels(fields: dict[str, Any], warnings: list[str]) -> list[str]:
    if "labels" not in fields:
        warnings.append("Labels field not available")
        return []
    return list(fields.get("labels") or [])


def _map_components(fields: dict[str, Any], warnings: list[str]) -> list[str]:
    if "components" not in fields:
        warnings.append("Components field not available")
        return []
    return [
        component.get("name", "")
        for component in (fields.get("components") or [])
        if component.get("name")
    ]


def _map_attachments(fields: dict[str, Any], warnings: list[str]) -> list[StoryAttachment]:
    if "attachment" not in fields:
        warnings.append("Attachments field not available")
        return []

    attachments: list[StoryAttachment] = []
    for attachment in fields.get("attachment") or []:
        filename = attachment.get("filename") or ""
        url = attachment.get("content") or ""
        if filename and url:
            attachments.append(StoryAttachment(filename=filename, url=url))
    return attachments


def _map_acceptance_criteria(
    fields: dict[str, Any],
    rendered_fields: dict[str, Any],
    warnings: list[str],
) -> str | None:
    if not ACCEPTANCE_CRITERIA_FIELD_ID:
        warnings.append("Acceptance Criteria missing")
        return None

    raw_value = fields.get(ACCEPTANCE_CRITERIA_FIELD_ID)
    rendered_value = rendered_fields.get(ACCEPTANCE_CRITERIA_FIELD_ID)
    text = _field_text(raw_value, rendered_value).strip()
    if not text:
        warnings.append("Acceptance Criteria missing")
        return None
    return text


def map_issue_to_user_story(
    issue_payload: dict[str, Any],
    comments_payload: dict[str, Any],
) -> UserStory:
    """Map raw Jira issue and comment payloads to a UserStory model."""
    warnings: list[str] = []
    fields = issue_payload.get("fields") or {}
    rendered_fields = issue_payload.get("renderedFields") or {}
    issue_key = issue_payload.get("key") or ""

    description = _field_text(
        fields.get("description"),
        rendered_fields.get("description"),
    ).strip()
    if not description:
        warnings.append("Description missing")

    assignee = _display_name(fields.get("assignee"))
    if assignee == "Unassigned":
        warnings.append("Assignee not set")

    priority = (fields.get("priority") or {}).get("name") or "Unset"
    if priority == "Unset":
        warnings.append("Priority not set")

    status = (fields.get("status") or {}).get("name") or "Unknown"
    if status == "Unknown":
        warnings.append("Status not available")

    return UserStory(
        issue_key=issue_key,
        summary=fields.get("summary") or "",
        description=description,
        acceptance_criteria=_map_acceptance_criteria(fields, rendered_fields, warnings),
        priority=priority,
        status=status,
        assignee=assignee,
        reporter=_display_name(fields.get("reporter"), default="Unknown"),
        labels=_map_labels(fields, warnings),
        components=_map_components(fields, warnings),
        comments=_map_comments(comments_payload),
        subtasks=_map_subtasks(fields, warnings),
        linked_issues=_map_linked_issues(fields, warnings),
        attachments=_map_attachments(fields, warnings),
        warnings=warnings,
    )


def fetch_and_save(issue_key: str) -> UserStory:
    from jira_client import JiraClient  # noqa: E402

    client = JiraClient()
    issue_payload = client.get_issue(issue_key)
    comments_payload = client.get_comments(issue_key)
    user_story = map_issue_to_user_story(issue_payload, comments_payload)

    save_story_artifact(issue_key, ARTIFACT_USER_STORY, user_story, base_dir=OUTPUT_DIR)
    return user_story


def _print_error(message: str) -> None:
    print(message, file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fetch a Jira issue and save it as a UserStory JSON artifact.",
    )
    parser.add_argument("issue_key", help="Jira issue key, e.g. PROJ-123")
    args = parser.parse_args(argv)

    try:
        from jira_client import (  # noqa: E402
            JiraAPIError,
            JiraAuthError,
            JiraNotFoundError,
        )

        user_story = fetch_and_save(args.issue_key)
    except JiraAuthError as exc:
        _print_error(f"Authentication error: {exc}")
        return 1
    except JiraNotFoundError as exc:
        _print_error(f"Not found: {exc}")
        return 1
    except JiraAPIError as exc:
        _print_error(f"Jira API error: {exc}")
        return 1
    except RuntimeError as exc:
        _print_error(f"Configuration error: {exc}")
        return 1

    print(
        f"Saved {user_story.issue_key}: {user_story.summary} "
        f"({len(user_story.warnings)} warning(s))"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
