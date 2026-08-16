"""Zephyr Scale Cloud REST API v2 client for STLC automation."""

from __future__ import annotations

import os
import time
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

_REQUIRED_ENV_VARS = ("ZEPHYR_API_TOKEN", "ZEPHYR_BASE_URL")

_missing_env_vars = [
    name for name in _REQUIRED_ENV_VARS if not (os.getenv(name) or "").strip()
]
if _missing_env_vars:
    raise RuntimeError(
        "Missing required environment variables: "
        + ", ".join(_missing_env_vars)
    )

ZEPHYR_BASE_URL = os.environ["ZEPHYR_BASE_URL"].strip().rstrip("/")
ZEPHYR_API_TOKEN = os.environ["ZEPHYR_API_TOKEN"].strip()


class ZephyrClientError(Exception):
    """Base exception for Zephyr client failures."""


class ZephyrAuthError(ZephyrClientError):
    """Raised when Zephyr rejects credentials (HTTP 401 or 403)."""


class ZephyrAPIError(ZephyrClientError):
    """Raised for other Zephyr API or connectivity failures."""


class ZephyrClient:
    """Thin wrapper around the Zephyr Scale Cloud REST API v2."""

    _MAX_RETRIES = 3
    _BACKOFF_BASE_SECONDS = 1.0
    _REQUEST_TIMEOUT_SECONDS = 30

    def __init__(
        self,
        base_url: str | None = None,
        api_token: str | None = None,
    ) -> None:
        self._base_url = (base_url or ZEPHYR_BASE_URL).rstrip("/")
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_token or ZEPHYR_API_TOKEN}",
            }
        )

    def create_test_case(
        self,
        project_key: str,
        name: str,
        objective: str | None = None,
        precondition: str | None = None,
        steps: list[dict[str, Any]] | None = None,
        issue_links: list[dict[str, Any]] | None = None,
    ) -> str:
        """Create a test case and return its key (e.g. PROJ-T123)."""
        payload: dict[str, Any] = {
            "projectKey": project_key,
            "name": name,
        }
        if objective:
            payload["objective"] = objective
        if precondition:
            payload["precondition"] = precondition

        normalized_steps = self._normalize_steps(steps)
        if normalized_steps:
            payload["testScript"] = {
                "type": "STEP_BY_STEP",
                "steps": normalized_steps,
            }

        if issue_links:
            payload["links"] = {"issues": issue_links}

        response = self._request("POST", "/testcases", json=payload)
        return self._extract_key(response, "test case")

    def create_test_cycle(
        self,
        project_key: str,
        name: str,
        description: str | None = None,
    ) -> str:
        """Create a test cycle and return its key (e.g. PROJ-R123)."""
        payload: dict[str, Any] = {
            "projectKey": project_key,
            "name": name,
        }
        if description:
            payload["description"] = description

        response = self._request("POST", "/testcycles", json=payload)
        return self._extract_key(response, "test cycle")

    def create_test_execution(
        self,
        project_key: str,
        test_case_key: str,
        test_cycle_key: str,
        status_name: str,
    ) -> str:
        """Create a test execution and return its key."""
        payload = {
            "projectKey": project_key,
            "testCaseKey": test_case_key,
            "testCycleKey": test_cycle_key,
            "statusName": status_name,
        }
        response = self._request("POST", "/testexecutions", json=payload)
        return self._extract_key(response, "test execution")

    def update_test_execution(self, execution_key: str, status_name: str) -> str:
        """Update an existing test execution status (for re-runs)."""
        payload = {"statusName": status_name}
        response = self._request(
            "PUT",
            f"/testexecutions/{execution_key}",
            json=payload,
        )
        return self._extract_key(response, "test execution")

    def _normalize_steps(
        self,
        steps: list[dict[str, Any]] | None,
    ) -> list[dict[str, str]]:
        if not steps:
            return []

        normalized: list[dict[str, str]] = []
        for step in steps:
            if isinstance(step, str):
                normalized.append(
                    {
                        "description": step,
                        "testData": "",
                        "expectedResult": "",
                    }
                )
                continue

            normalized.append(
                {
                    "description": str(
                        step.get("description", step.get("step", ""))
                    ),
                    "testData": str(step.get("testData", step.get("test_data", ""))),
                    "expectedResult": str(
                        step.get("expectedResult", step.get("expected_result", ""))
                    ),
                }
            )
        return normalized

    def _extract_key(self, response: dict[str, Any], resource: str) -> str:
        key = response.get("key")
        if not key:
            raise ZephyrAPIError(
                f"Zephyr API response for {resource} did not include a key."
            )
        return str(key)

    def _request(
        self,
        method: str,
        path: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        server_error: ZephyrAPIError | None = None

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
                raise ZephyrAPIError(
                    "Unable to reach Zephyr after multiple attempts. "
                    "Check ZEPHYR_BASE_URL and network connectivity."
                ) from exc

            if response.status_code in (401, 403):
                raise ZephyrAuthError(
                    "Zephyr authentication failed. "
                    "Verify ZEPHYR_API_TOKEN is correct."
                )

            if response.status_code >= 500:
                server_error = ZephyrAPIError(
                    f"Zephyr server error (HTTP {response.status_code})."
                )
                if attempt < self._MAX_RETRIES - 1:
                    self._sleep_before_retry(attempt)
                    continue
                raise server_error

            if not response.ok:
                raise ZephyrAPIError(
                    f"Zephyr API request failed (HTTP {response.status_code})."
                )

            if not response.content:
                return {}

            data = response.json()
            if not isinstance(data, dict):
                raise ZephyrAPIError("Zephyr API returned a non-object JSON response.")
            return data

        if server_error is not None:
            raise server_error
        raise ZephyrAPIError("Zephyr API request failed after multiple attempts.")

    def _sleep_before_retry(self, attempt: int) -> None:
        time.sleep(self._BACKOFF_BASE_SECONDS * (2**attempt))
