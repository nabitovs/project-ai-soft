"""Development test suite (6+ test cases: 2 typical, 2 boundary, 2 invalid)
plus Week 1 baseline component tests for PolicyStore and AuditLogger.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.audit_logger import AuditLogger
from src.models import AccessDecision, AccessRequest, PolicyRule
from src.policy_store import PolicyStore
from src.trust_engine import evaluate_access


# ---------------------------------------------------------------------------
# Week 1 Baseline Component Tests
# ---------------------------------------------------------------------------

def test_policy_store_loads_sample_policies() -> None:
    policy_file = Path(__file__).resolve().parent.parent / "data" / "sample_policies.json"
    store = PolicyStore.from_json(policy_file)
    policy = store.find_policy("support_agent", "crm_customers")
    assert policy is not None
    assert policy.policy_id == "POL-001"
    assert policy.allowed_actions == ["read"]


def test_audit_logger_writes_and_reads_jsonl(tmp_path: Path) -> None:
    log_file = tmp_path / "audit.jsonl"
    logger = AuditLogger(log_file)
    req = AccessRequest(
        agent_id="agent-01",
        resource_id="crm_customers",
        identity_score=90.0,
        scope_match=1.0,
        anomaly_score=0.1,
        resource_sensitivity="low",
        requested_action="read",
        agent_role="support_agent",
    )
    dec = AccessDecision(
        decision="ALLOW",
        trust_score=92.0,
        token_ttl_seconds=300,
        reasons=[],
    )
    logger.log_decision(req, dec)
    records = logger.read_logs()
    assert len(records) == 1
    assert records[0]["agent_id"] == "agent-01"
    assert records[0]["decision"] == "ALLOW"


# ---------------------------------------------------------------------------
# Week 2 Development Tests for evaluate_access (2 typical, 2 boundary, 2 invalid)
# ---------------------------------------------------------------------------

@pytest.fixture
def read_policy() -> PolicyRule:
    return PolicyRule(
        policy_id="POL-DEV",
        agent_role="support_agent",
        resource_id="crm_customers",
        allowed_actions=["read"],
        max_sensitivity="high",
    )


def test_dev_1_typical_allow(read_policy: PolicyRule) -> None:
    """DEV-1 (Typical): High trust request should be ALLOW with TTL 300."""
    req = AccessRequest(
        agent_id="agent-01",
        resource_id="crm_customers",
        identity_score=90.0,
        scope_match=1.0,
        anomaly_score=0.1,
        resource_sensitivity="low",
        requested_action="read",
    )
    result = evaluate_access(req, read_policy)
    assert result.decision == "ALLOW"
    assert result.trust_score == 92.0
    assert result.token_ttl_seconds == 300


def test_dev_2_typical_prompt_injection_hard_deny(read_policy: PolicyRule) -> None:
    """DEV-2 (Typical): Prompt injection flag triggers hard DENY."""
    req = AccessRequest(
        agent_id="agent-02",
        resource_id="crm_customers",
        identity_score=95.0,
        scope_match=1.0,
        anomaly_score=0.0,
        resource_sensitivity="low",
        requested_action="read",
        prompt_injection_detected=True,
    )
    result = evaluate_access(req, read_policy)
    assert result.decision == "DENY"
    assert result.trust_score == 0.0
    assert result.token_ttl_seconds == 0
    assert "PROMPT_INJECTION_DETECTED" in result.reasons


def test_dev_3_boundary_exact_allow_threshold(read_policy: PolicyRule) -> None:
    """DEV-3 (Boundary): Exact T=75.0 should be ALLOW with TTL 300."""
    req = AccessRequest(
        agent_id="agent-03",
        resource_id="crm_customers",
        identity_score=80.0,
        scope_match=0.9,
        anomaly_score=0.0,
        resource_sensitivity="medium",
        requested_action="read",
    )
    result = evaluate_access(req, read_policy)
    assert result.decision == "ALLOW"
    assert result.trust_score == 75.0
    assert result.token_ttl_seconds == 300


def test_dev_4_boundary_exact_restrict_threshold(read_policy: PolicyRule) -> None:
    """DEV-4 (Boundary): Exact T=50.0 should be RESTRICT with TTL 60."""
    req = AccessRequest(
        agent_id="agent-04",
        resource_id="crm_customers",
        identity_score=70.0,
        scope_match=0.7,
        anomaly_score=0.0,
        resource_sensitivity="high",
        requested_action="read",
    )
    result = evaluate_access(req, read_policy)
    assert result.decision == "RESTRICT"
    assert result.trust_score == 50.0
    assert result.token_ttl_seconds == 60


def test_dev_5_invalid_identity_score_out_of_range(read_policy: PolicyRule) -> None:
    """DEV-5 (Invalid): identity_score > 100 raises ValueError."""
    req = AccessRequest(
        agent_id="agent-05",
        resource_id="crm_customers",
        identity_score=120.0,
        scope_match=1.0,
        anomaly_score=0.0,
        resource_sensitivity="low",
        requested_action="read",
    )
    with pytest.raises(ValueError):
        evaluate_access(req, read_policy)


def test_dev_6_invalid_blank_agent_id(read_policy: PolicyRule) -> None:
    """DEV-6 (Invalid): Whitespace-only agent_id raises ValueError."""
    req = AccessRequest(
        agent_id="   ",
        resource_id="crm_customers",
        identity_score=80.0,
        scope_match=1.0,
        anomaly_score=0.0,
        resource_sensitivity="low",
        requested_action="read",
    )
    with pytest.raises(ValueError):
        evaluate_access(req, read_policy)
