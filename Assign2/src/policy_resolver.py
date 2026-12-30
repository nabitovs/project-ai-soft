"""Policy Resolver component (Trust Boundary 2: External Policy Configuration).

Validates external policy definitions and resolves overlapping policies
deterministically using Least-Privilege Intersection (Deny-Overrides).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from src.models import PolicyRule
from src.request_validator import VALID_ACTIONS, VALID_SENSITIVITIES


SENSITIVITY_RANK: dict[str, int] = {
    "low": 0,
    "medium": 1,
    "high": 2,
    "critical": 3,
}

REQUIRED_POLICY_FIELDS = (
    "policy_id",
    "agent_role",
    "resource_id",
    "allowed_actions",
    "max_sensitivity",
)


class PolicyValidationError(ValueError):
    """Raised when an external policy file or rule fails strict schema validation."""


@dataclass(frozen=True)
class ResolvedPolicy:
    """Deterministic least-privilege policy computed from one or more matching rules."""

    effective_policy: PolicyRule
    matched_policy_ids: list[str]


class PolicyResolver:
    """Validates policies at TB-2 and resolves multi-policy conflicts deterministically."""

    def __init__(self, rules: list[PolicyRule]) -> None:
        self._rules: list[PolicyRule] = []
        for rule in rules:
            self._validate_rule_object(rule)
            self._rules.append(rule)

    @classmethod
    def from_json(cls, path: str | Path) -> "PolicyResolver":
        """Load and strictly validate all policy rules from an external JSON file."""
        file_path = Path(path)
        if not file_path.exists():
            raise PolicyValidationError(f"Policy file not found: {file_path}")

        try:
            raw_data = json.loads(file_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise PolicyValidationError(f"Invalid JSON in policy file: {exc}") from exc

        if not isinstance(raw_data, list):
            raise PolicyValidationError("Policy JSON root must be a list of policy objects")

        rules: list[PolicyRule] = []
        for idx, entry in enumerate(raw_data):
            rules.append(cls._parse_entry(entry, idx))
        return cls(rules)

    @classmethod
    def _parse_entry(cls, entry: Any, idx: int) -> PolicyRule:
        if not isinstance(entry, dict):
            raise PolicyValidationError(f"Policy entry #{idx} must be a JSON object")

        missing = [f for f in REQUIRED_POLICY_FIELDS if f not in entry]
        if missing:
            raise PolicyValidationError(
                f"Policy entry #{idx} missing required fields: {', '.join(missing)}"
            )

        for str_field in ("policy_id", "agent_role", "resource_id"):
            val = entry[str_field]
            if not isinstance(val, str) or not val.strip():
                raise PolicyValidationError(
                    f"Policy entry #{idx} field '{str_field}' must be a non-empty string"
                )

        allowed_actions = entry["allowed_actions"]
        if not isinstance(allowed_actions, list) or not all(
            isinstance(a, str) and a in VALID_ACTIONS for a in allowed_actions
        ):
            raise PolicyValidationError(
                f"Policy entry #{idx} field 'allowed_actions' must be a list of valid actions {sorted(VALID_ACTIONS)}"
            )

        max_sensitivity = entry["max_sensitivity"]
        if not isinstance(max_sensitivity, str) or max_sensitivity not in VALID_SENSITIVITIES:
            raise PolicyValidationError(
                f"Policy entry #{idx} field 'max_sensitivity' must be one of {sorted(VALID_SENSITIVITIES)}"
            )

        return PolicyRule(
            policy_id=entry["policy_id"].strip(),
            agent_role=entry["agent_role"].strip(),
            resource_id=entry["resource_id"].strip(),
            allowed_actions=sorted(set(allowed_actions)),
            max_sensitivity=max_sensitivity,
        )

    @staticmethod
    def _validate_rule_object(rule: PolicyRule) -> None:
        if not isinstance(rule, PolicyRule):
            raise PolicyValidationError("Rule must be a PolicyRule instance")
        if not rule.policy_id.strip() or not rule.agent_role.strip() or not rule.resource_id.strip():
            raise PolicyValidationError("PolicyRule identifiers must be non-empty strings")
        if rule.max_sensitivity not in VALID_SENSITIVITIES:
            raise PolicyValidationError(f"Invalid max_sensitivity: {rule.max_sensitivity}")
        if not isinstance(rule.allowed_actions, list) or not all(
            a in VALID_ACTIONS for a in rule.allowed_actions
        ):
            raise PolicyValidationError("Invalid allowed_actions in PolicyRule")

    def resolve(self, agent_role: str, resource_id: str) -> Optional[ResolvedPolicy]:
        """Resolve all matching policies using deterministic Least-Privilege Intersection."""
        matches = [
            rule
            for rule in self._rules
            if rule.agent_role == agent_role and rule.resource_id == resource_id
        ]
        if not matches:
            return None

        # Deterministic, order-independent intersection of allowed actions
        intersected_actions = set(matches[0].allowed_actions)
        for rule in matches[1:]:
            intersected_actions &= set(rule.allowed_actions)

        # Deterministic minimum sensitivity cap across all matching rules
        min_sensitivity = min(
            (rule.max_sensitivity for rule in matches),
            key=lambda s: SENSITIVITY_RANK[s],
        )

        matched_ids = sorted({rule.policy_id for rule in matches})
        effective_policy = PolicyRule(
            policy_id="+".join(matched_ids),
            agent_role=agent_role,
            resource_id=resource_id,
            allowed_actions=sorted(intersected_actions),
            max_sensitivity=min_sensitivity,
        )
        return ResolvedPolicy(
            effective_policy=effective_policy,
            matched_policy_ids=matched_ids,
        )

    @staticmethod
    def exceeds_sensitivity(resource_sensitivity: str, max_sensitivity: str) -> bool:
        """Return True if requested resource sensitivity exceeds the policy cap."""
        return SENSITIVITY_RANK[resource_sensitivity] > SENSITIVITY_RANK[max_sensitivity]
