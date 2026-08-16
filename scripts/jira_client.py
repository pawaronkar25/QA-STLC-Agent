"""Jira API client wrapper for STLC automation."""

from __future__ import annotations

import os
import time
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

_REQUIRED_ENV_VARS = ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN")

_missing_env_vars = [
    name for name in _REQUIRED_ENV_VARS if not (os.getenv(name) or "").strip()
]
if _missing_env_vars:
    raise RuntimeError(
        "Missing required environment variables: "
        + ", ".join(_missing_env_vars)
    )

JIRA_BASE_URL = os.environ["JIRA_BASE_URL"].strip().rstrip("/")
JIRA_EMAIL = os.environ["JIRA_EMAIL"].strip()
JIRA_API_TOKEN = os.environ["JIRA_API_TOKEN"].strip()


class JiraClientError(Exception):
    """Base exception for Jira client failures."""


class JiraAuthError(JiraClientError):
    """Raised when Jira rejects credentials (HTTP 401 or 403)."""


class JiraNotFoundError(JiraClientError):
    """Raised when a Jira issue or resource is not found (HTTP 404)."""


class JiraAPIError(JiraClientError):
    """Raised for other Jira API or connectivity failures."""


class JiraClient:
    """Thin wrapper around the Jira Cloud REST API v3."""

    _MAX_RETRIES = 3
    _BACKOFF_BASE_SECONDS = 1.0
    _REQUEST_TIMEOUT_SECONDS = 30

    def __init__(
        self,
        base_url: str | None = None,
        email: str | None = None,
        api_token: str | None = None,
    ) -> None:
        self._base_url = (base_url or JIRA_BASE_URL).rstrip("/")
        self._session = requests.Session()
        self._session.auth = (email or JIRA_EMAIL, api_token or JIRA_API_TOKEN)
        self._session.headers["Accept"] = "application/json"

    def get_issue(self, issue_key: str) -> dict[str, Any]:
        """Fetch a Jira issue with rendered fields and field names."""
        return self._request(
            "GET",
            f"/rest/api/3/issue/{issue_key}",
            params={"expand": "renderedFields,names"},
        )

    def get_comments(self, issue_key: str) -> dict[str, Any]:
        """Fetch all comments for a Jira issue."""
        return self._request("GET", f"/rest/api/3/issue/{issue_key}/comment")

    def _request(
        self,
        method: str,
        path: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        server_error: JiraAPIError | None = None

        for attempt in range(self._MAX_RETRIES):
            try:
                response = self._session.request(
                    method,
                    url,
                    timeout=self._REQUEST_TIMEOUT_SECONDS,
                    **kwargs,
                )
            except (requests.ConnectionError, requests.Timeout) as exc:
                if attempt < self._MAX_RETRIES - 1:
                    self._sleep_before_retry(attempt)
                    continue
                raise JiraAPIError(
                    "Unable to reach Jira after multiple attempts. "
                    "Check JIRA_BASE_URL and network connectivity."
                ) from exc

            if response.status_code in (401, 403):
                raise JiraAuthError(
                    "Jira authentication failed. "
                    "Verify JIRA_EMAIL and JIRA_API_TOKEN are correct."
                )

            if response.status_code == 404:
                raise JiraNotFoundError(
                    f"Jira resource not found for request path '{path}' (HTTP 404)."
                )

            if response.status_code >= 500:
                server_error = JiraAPIError(
                    f"Jira server error (HTTP {response.status_code})."
                )
                if attempt < self._MAX_RETRIES - 1:
                    self._sleep_before_retry(attempt)
                    continue
                raise server_error

            if not response.ok:
                raise JiraAPIError(
                    f"Jira API request failed (HTTP {response.status_code})."
                )

            return response.json()

        if server_error is not None:
            raise server_error
        raise JiraAPIError("Jira API request failed after multiple attempts.")

    def _sleep_before_retry(self, attempt: int) -> None:
        time.sleep(self._BACKOFF_BASE_SECONDS * (2**attempt))
