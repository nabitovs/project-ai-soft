"""Request Validator component (Trust Boundary 1: Untrusted AI Agent Input).

Sanitizes raw external request dictionaries into validated AccessRequest objects
before they enter the trusted Zero Trust core.
"""

from __future__ import annotations

import math
from typing import Any

from src.models import AccessRequest


VALID_ACTIONS = {"read", "write", "admin"}
VALID_SENSITIVITIES = {"low", "medium", "high", "critical"}
REQUIRED_FIELDS = (
    "agent_id",
    "resource_id",
    "identity_score",
    "scope_match",
    "anomaly_score",
    "resource_sensitivity",
    "requested_action",
)


class RequestValidationError(ValueError):
    """Raised when an untrusted external AI agent request fails schema validation."""


class RequestValidator:
    """Enforces strict schema, type, finite-number, range, and enum checks at TB-1."""

    def validate(self, raw_request: Any) -> AccessRequest:
        """Validate a raw dictionary payload and return a sanitized AccessRequest."""
        if not isinstance(raw_request, dict):
            raise RequestValidationError("Request payload must be a JSON object (dict)")

        missing = [field for field in REQUIRED_FIELDS if field not in raw_request]
        if missing:
            raise RequestValidationError(f"Missing required fields: {', '.join(missing)}")

        agent_id = raw_request["agent_id"]
        if not isinstance(agent_id, str) or not agent_id.strip():
            raise RequestValidationError("agent_id must be a non-empty string")

        resource_id = raw_request["resource_id"]
        if not isinstance(resource_id, str) or not resource_id.strip():
            raise RequestValidationError("resource_id must be a non-empty string")

        agent_role = raw_request.get("agent_role", "default")
        if not isinstance(agent_role, str) or not agent_role.strip():
            raise RequestValidationError("agent_role must be a non-empty string")

        identity_score = self._validate_number(
            raw_request["identity_score"], "identity_score", 0.0, 100.0
        )
        scope_match = self._validate_number(
            raw_request["scope_match"], "scope_match", 0.0, 1.0
        )
        anomaly_score = self._validate_number(
            raw_request["anomaly_score"], "anomaly_score", 0.0, 1.0
        )

        resource_sensitivity = raw_request["resource_sensitivity"]
        if not isinstance(resource_sensitivity, str) or resource_sensitivity not in VALID_SENSITIVITIES:
            raise RequestValidationError(
                f"resource_sensitivity must be one of {sorted(VALID_SENSITIVITIES)}"
            )

        requested_action = raw_request["requested_action"]
        if not isinstance(requested_action, str) or requested_action not in VALID_ACTIONS:
            raise RequestValidationError(
                f"requested_action must be one of {sorted(VALID_ACTIONS)}"
            )

        token_expired = raw_request.get("token_expired", False)
        if not isinstance(token_expired, bool):
            raise RequestValidationError("token_expired must be a boolean")

        prompt_injection_detected = raw_request.get("prompt_injection_detected", False)
        if not isinstance(prompt_injection_detected, bool):
            raise RequestValidationError("prompt_injection_detected must be a boolean")

        return AccessRequest(
            agent_id=agent_id.strip(),
            resource_id=resource_id.strip(),
            identity_score=identity_score,
            scope_match=scope_match,
            anomaly_score=anomaly_score,
            resource_sensitivity=resource_sensitivity,
            requested_action=requested_action,
            token_expired=token_expired,
            prompt_injection_detected=prompt_injection_detected,
            agent_role=agent_role.strip(),
        )

    @staticmethod
    def _validate_number(value: Any, name: str, low: float, high: float) -> float:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not low <= float(value) <= high
        ):
            raise RequestValidationError(
                f"{name} must be a finite number between {low} and {high}"
            )
        return float(value)
