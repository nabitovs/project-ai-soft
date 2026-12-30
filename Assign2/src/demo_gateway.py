"""Live demonstration script for Practical Assignment 2 Individual Defense.

Run: python -m src.demo_gateway
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from src.audit_logger import AuditLogger
from src.gateway import ZeroTrustGateway
from src.policy_resolver import PolicyResolver
from src.request_validator import RequestValidator


def main() -> None:
    policy_path = Path(__file__).resolve().parent.parent / "data" / "gateway_policies.json"
    with tempfile.TemporaryDirectory() as tmp:
        log_path = Path(tmp) / "demo_audit.jsonl"
        gateway = ZeroTrustGateway(
            validator=RequestValidator(),
            policy_resolver=PolicyResolver.from_json(policy_path),
            audit_logger=AuditLogger(log_path),
        )

        scenarios = [
            (
                "AC-01: Valid support_agent read on low-sensitivity crm_customers",
                {
                    "agent_id": "agent-support-01",
                    "agent_role": "support_agent",
                    "resource_id": "crm_customers",
                    "identity_score": 90.0,
                    "scope_match": 1.0,
                    "anomaly_score": 0.1,
                    "resource_sensitivity": "low",
                    "requested_action": "read",
                },
            ),
            (
                "AC-02: Sensitivity cap violation (critical > max_sensitivity medium)",
                {
                    "agent_id": "agent-support-02",
                    "agent_role": "support_agent",
                    "resource_id": "crm_customers",
                    "identity_score": 95.0,
                    "scope_match": 1.0,
                    "anomaly_score": 0.0,
                    "resource_sensitivity": "critical",
                    "requested_action": "read",
                },
            ),
            (
                "AC-03: Multi-policy intersection (POL-A + POL-B deny 'write')",
                {
                    "agent_id": "agent-devops-01",
                    "agent_role": "devops_agent",
                    "resource_id": "ci_pipeline",
                    "identity_score": 95.0,
                    "scope_match": 1.0,
                    "anomaly_score": 0.0,
                    "resource_sensitivity": "medium",
                    "requested_action": "write",
                },
            ),
            (
                "AC-06: Type-confused untrusted payload (identity_score=True)",
                {
                    "agent_id": "agent-attacker",
                    "agent_role": "support_agent",
                    "resource_id": "crm_customers",
                    "identity_score": True,
                    "scope_match": 1.0,
                    "anomaly_score": 0.0,
                    "resource_sensitivity": "low",
                    "requested_action": "read",
                },
            ),
        ]

        print("=== ZeroTrustPolicyGateway Live Demo ===")
        for label, payload in scenarios:
            resp = gateway.handle_request(payload)
            print(f"\n[{label}]")
            print(f"  Decision: {resp.decision} | Score: {resp.trust_score} | TTL: {resp.token_ttl_seconds}s")
            print(f"  Matched Policies: {resp.matched_policy_ids} | Reasons: {resp.reasons}")

        print(f"\nTotal JSONL audit entries recorded: {len(gateway.audit_logger.read_logs())}")


if __name__ == "__main__":
    main()
