"""Audit Logger component for recording Zero Trust access decisions in JSONL format."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.models import AccessDecision, AccessRequest


class AuditLogger:
    """Persists structured telemetry for every AI agent access evaluation."""

    def __init__(self, log_path: str | Path) -> None:
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log_decision(
        self,
        request: AccessRequest,
        decision: AccessDecision,
    ) -> dict[str, Any]:
        """Append a single evaluation event as a JSON line and return the record."""
        record: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agent_id": request.agent_id,
            "agent_role": request.agent_role,
            "resource_id": request.resource_id,
            "requested_action": request.requested_action,
            "resource_sensitivity": request.resource_sensitivity,
            "decision": decision.decision,
            "trust_score": decision.trust_score,
            "token_ttl_seconds": decision.token_ttl_seconds,
            "reasons": list(decision.reasons),
        }
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record

    def log_invalid_request(
        self,
        raw_request: Any,
        reasons: list[str],
    ) -> dict[str, Any]:
        """Append a fail-closed audit record for a malformed or rejected request payload."""
        safe_dict = raw_request if isinstance(raw_request, dict) else {}
        record: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agent_id": str(safe_dict.get("agent_id", "unknown")),
            "agent_role": str(safe_dict.get("agent_role", "unknown")),
            "resource_id": str(safe_dict.get("resource_id", "unknown")),
            "requested_action": str(safe_dict.get("requested_action", "unknown")),
            "resource_sensitivity": str(safe_dict.get("resource_sensitivity", "unknown")),
            "decision": "DENY",
            "trust_score": 0.0,
            "token_ttl_seconds": 0,
            "reasons": list(reasons),
        }
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record

    def read_logs(self) -> list[dict[str, Any]]:
        """Read all recorded audit events."""
        if not self.log_path.exists():
            return []
        lines = self.log_path.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.strip()]
