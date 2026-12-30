"""Verification suite for Practical Assignment 2 (ZeroTrustPolicyGateway).

Verifies all Week 3 Acceptance Criteria (AC-01 to AC-08), Stage 2 precedence
clarification, and Threat Model security controls (SC-1 to SC-4).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.audit_logger import AuditLogger
from src.gateway import ZeroTrustGateway
from src.policy_resolver import PolicyResolver, PolicyValidationError
from src.request_validator import RequestValidator


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
GATEWAY_POLICIES = DATA_DIR / "gateway_policies.json"


@pytest.fixture
def gateway(tmp_path: Path) -> ZeroTrustGateway:
    resolver = PolicyResolver.from_json(GATEWAY_POLICIES)
    logger = AuditLogger(tmp_path / "gateway_audit.jsonl")
    return ZeroTrustGateway(RequestValidator(), resolver, logger)


def test_ac01_valid_single_policy_allow(gateway: ZeroTrustGateway) -> None:
    """AC-01 (Normal): Valid single-policy request is ALLOW with TTL 300 and audit log."""
    payload = {
        "agent_id": "agent-support-01",
        "agent_role": "support_agent",
        "resource_id": "crm_customers",
        "identity_score": 90.0,
        "scope_match": 1.0,
        "anomaly_score": 0.1,
        "resource_sensitivity": "low",
        "requested_action": "read",
    }
    resp = gateway.handle_request(payload)
    assert resp.decision == "ALLOW"
    assert resp.trust_score == 92.0
    assert resp.token_ttl_seconds == 300
    assert resp.matched_policy_ids == ["POL-001"]
    assert resp.audit_logged is True
    logs = gateway.audit_logger.read_logs()
    assert len(logs) == 1
    assert logs[0]["decision"] == "ALLOW"


def test_ac02_sensitivity_cap_violation(gateway: ZeroTrustGateway) -> None:
    """AC-02 (A1 Gap Fix / SC-3): Request exceeding policy max_sensitivity is hard DENY."""
    payload = {
        "agent_id": "agent-support-02",
        "agent_role": "support_agent",
        "resource_id": "crm_customers",
        "identity_score": 95.0,
        "scope_match": 1.0,
        "anomaly_score": 0.0,
        "resource_sensitivity": "critical",  # Exceeds POL-001 max_sensitivity="medium"
        "requested_action": "read",
    }
    resp = gateway.handle_request(payload)
    assert resp.decision == "DENY"
    assert resp.trust_score == 0.0
    assert resp.token_ttl_seconds == 0
    assert "SENSITIVITY_EXCEEDED" in resp.reasons
    assert resp.matched_policy_ids == ["POL-001"]
    assert len(gateway.audit_logger.read_logs()) == 1


def test_ac03_multi_policy_intersection(gateway: ZeroTrustGateway) -> None:
    """AC-03 (Conflict Resolution / SC-3): Overlapping POL-A & POL-B intersect to ['read']."""
    payload = {
        "agent_id": "agent-devops-01",
        "agent_role": "devops_agent",
        "resource_id": "ci_pipeline",
        "identity_score": 95.0,
        "scope_match": 1.0,
        "anomaly_score": 0.0,
        "resource_sensitivity": "medium",
        "requested_action": "write",  # Allowed in POL-A, NOT in POL-B -> denied by intersection
    }
    resp = gateway.handle_request(payload)
    assert resp.decision == "DENY"
    assert resp.trust_score == 0.0
    assert resp.token_ttl_seconds == 0
    assert "PRIVILEGE_ESCALATION" in resp.reasons
    assert resp.matched_policy_ids == ["POL-A", "POL-B"]


def test_ac04_order_independent_reproducibility(tmp_path: Path) -> None:
    """AC-04 (NFR-1 / SC-3): Reversing policy JSON order yields identical GatewayResponse."""
    raw_policies = json.loads(GATEWAY_POLICIES.read_text(encoding="utf-8"))
    reversed_file = tmp_path / "reversed_policies.json"
    reversed_file.write_text(json.dumps(list(reversed(raw_policies))), encoding="utf-8")

    gw_normal = ZeroTrustGateway(
        RequestValidator(),
        PolicyResolver.from_json(GATEWAY_POLICIES),
        AuditLogger(tmp_path / "audit_normal.jsonl"),
    )
    gw_reversed = ZeroTrustGateway(
        RequestValidator(),
        PolicyResolver.from_json(reversed_file),
        AuditLogger(tmp_path / "audit_reversed.jsonl"),
    )

    payload = {
        "agent_id": "agent-devops-02",
        "agent_role": "devops_agent",
        "resource_id": "ci_pipeline",
        "identity_score": 90.0,
        "scope_match": 1.0,
        "anomaly_score": 0.0,
        "resource_sensitivity": "medium",
        "requested_action": "read",
    }
    resp_normal = gw_normal.handle_request(payload)
    resp_reversed = gw_reversed.handle_request(payload)
    assert resp_normal == resp_reversed
    assert resp_normal.decision == "ALLOW"
    assert resp_normal.matched_policy_ids == ["POL-A", "POL-B"]


def test_ac05_boundary_sensitivity_match(gateway: ZeroTrustGateway) -> None:
    """AC-05 (Boundary): resource_sensitivity == max_sensitivity ('medium') with T=75.0 -> ALLOW."""
    payload = {
        "agent_id": "agent-support-03",
        "agent_role": "support_agent",
        "resource_id": "crm_customers",
        "identity_score": 80.0,
        "scope_match": 0.9,
        "anomaly_score": 0.0,
        "resource_sensitivity": "medium",
        "requested_action": "read",
    }
    resp = gateway.handle_request(payload)
    assert resp.decision == "ALLOW"
    assert resp.trust_score == 75.0
    assert resp.token_ttl_seconds == 300


def test_ac06_malformed_and_type_confused_requests(gateway: ZeroTrustGateway) -> None:
    """AC-06 (TB-1 / SC-1 & SC-4): Boolean score, NaN, and missing fields -> fail-closed DENY + audit."""
    bad_payloads = [
        {
            "agent_id": "agent-bad-bool",
            "agent_role": "support_agent",
            "resource_id": "crm_customers",
            "identity_score": True,  # Type confusion: bool masquerading as int
            "scope_match": 1.0,
            "anomaly_score": 0.0,
            "resource_sensitivity": "low",
            "requested_action": "read",
        },
        {
            "agent_id": "agent-bad-nan",
            "agent_role": "support_agent",
            "resource_id": "crm_customers",
            "identity_score": float("nan"),
            "scope_match": 1.0,
            "anomaly_score": 0.0,
            "resource_sensitivity": "low",
            "requested_action": "read",
        },
        {
            # Missing agent_id
            "resource_id": "crm_customers",
            "identity_score": 80.0,
            "scope_match": 1.0,
            "anomaly_score": 0.0,
            "resource_sensitivity": "low",
            "requested_action": "read",
        },
    ]

    for payload in bad_payloads:
        resp = gateway.handle_request(payload)
        assert resp.decision == "DENY"
        assert resp.trust_score == 0.0
        assert resp.token_ttl_seconds == 0
        assert resp.reasons[0] == "INVALID_REQUEST"
        assert resp.audit_logged is True

    logs = gateway.audit_logger.read_logs()
    assert len(logs) == 3
    assert all("INVALID_REQUEST" in entry["reasons"] for entry in logs)


def test_ac07_corrupted_policy_file_rejected(tmp_path: Path) -> None:
    """AC-07 (TB-2 / SC-2): Corrupted policy JSON raises PolicyValidationError on load."""
    missing_field_file = tmp_path / "bad_missing.json"
    missing_field_file.write_text(
        json.dumps([{"policy_id": "POL-BAD", "agent_role": "x", "resource_id": "y"}]),
        encoding="utf-8",
    )
    with pytest.raises(PolicyValidationError):
        PolicyResolver.from_json(missing_field_file)

    bad_enum_file = tmp_path / "bad_enum.json"
    bad_enum_file.write_text(
        json.dumps(
            [
                {
                    "policy_id": "POL-BAD2",
                    "agent_role": "support_agent",
                    "resource_id": "crm_customers",
                    "allowed_actions": ["read"],
                    "max_sensitivity": "top_secret",
                }
            ]
        ),
        encoding="utf-8",
    )
    with pytest.raises(PolicyValidationError):
        PolicyResolver.from_json(bad_enum_file)


def test_ac08_missing_policy_default_deny(gateway: ZeroTrustGateway) -> None:
    """AC-08 (Fail-Closed): Unmatched (agent_role, resource_id) returns POLICY_NOT_FOUND."""
    payload = {
        "agent_id": "agent-unknown",
        "agent_role": "guest_agent",
        "resource_id": "erp_ledger",
        "identity_score": 100.0,
        "scope_match": 1.0,
        "anomaly_score": 0.0,
        "resource_sensitivity": "low",
        "requested_action": "read",
    }
    resp = gateway.handle_request(payload)
    assert resp.decision == "DENY"
    assert resp.trust_score == 0.0
    assert resp.token_ttl_seconds == 0
    assert resp.matched_policy_ids == []
    assert "POLICY_NOT_FOUND" in resp.reasons
    assert len(gateway.audit_logger.read_logs()) == 1


def test_precedence_prompt_injection_before_sensitivity(gateway: ZeroTrustGateway) -> None:
    """Stage 2 Clarification: PROMPT_INJECTION_DETECTED takes precedence over SENSITIVITY_EXCEEDED."""
    payload = {
        "agent_id": "agent-support-inj",
        "agent_role": "support_agent",
        "resource_id": "crm_customers",
        "identity_score": 95.0,
        "scope_match": 1.0,
        "anomaly_score": 0.0,
        "resource_sensitivity": "critical",
        "requested_action": "read",
        "prompt_injection_detected": True,
    }
    resp = gateway.handle_request(payload)
    assert resp.decision == "DENY"
    assert "PROMPT_INJECTION_DETECTED" in resp.reasons
