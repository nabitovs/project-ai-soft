"""Policy Store component for loading and querying Zero Trust access policies."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from src.models import PolicyRule


class PolicyStore:
    """Loads declarative JSON policies and resolves matching rules by role and resource."""

    def __init__(self, rules: Optional[list[PolicyRule]] = None) -> None:
        self._rules: list[PolicyRule] = list(rules) if rules else []

    @classmethod
    def from_json(cls, path: str | Path) -> "PolicyStore":
        """Load policy rules from a JSON file."""
        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"Policy file not found: {file_path}")

        raw_data = json.loads(file_path.read_text(encoding="utf-8"))
        if not isinstance(raw_data, list):
            raise ValueError("Policy JSON must be a list of policy rule objects")

        rules: list[PolicyRule] = []
        for entry in raw_data:
            rules.append(
                PolicyRule(
                    policy_id=str(entry["policy_id"]),
                    agent_role=str(entry["agent_role"]),
                    resource_id=str(entry["resource_id"]),
                    allowed_actions=list(entry["allowed_actions"]),
                    max_sensitivity=str(entry.get("max_sensitivity", "critical")),
                )
            )
        return cls(rules)

    def find_policy(self, agent_role: str, resource_id: str) -> Optional[PolicyRule]:
        """Find the first matching policy rule for the given agent role and resource."""
        for rule in self._rules:
            if rule.agent_role == agent_role and rule.resource_id == resource_id:
                return rule
        return None

    def list_policies(self) -> list[PolicyRule]:
        """Return a copy of all loaded policy rules."""
        return list(self._rules)
