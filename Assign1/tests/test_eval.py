"""Independent evaluation test suite (6 test cases: 2 typical, 2 boundary, 2 invalid)."""

import pytest

from src.models import AccessRequest, PolicyRule
from src.trust_engine import evaluate_access


# ---------------------------------------------------------------------------
# TYPICAL CASES (2 tests)
# ---------------------------------------------------------------------------

def test_eval_1_typical_privilege_escalation_hard_deny():
    """
    Typical: Valid agent with high trust scores requests 'admin' action,
    but the active policy only allows ['read']. Zero Trust must enforce
    least privilege with a hard DENY.
    """
    policy = PolicyRule(
        policy_id="POL-EVAL-1",
        agent_role="analytics_agent",
        resource_id="erp_ledger",
        allowed_actions=["read"],
        max_sensitivity="high",
    )
    request = AccessRequest(
        agent_id="agent-analytics-02",
        resource_id="erp_ledger",
        identity_score=95.0,
        scope_match=1.0,
        anomaly_score=0.0,
        resource_sensitivity="low",
        requested_action="admin",
        prompt_injection_detected=False,
        token_expired=False,
    )

    result = evaluate_access(request, policy)

    assert result.decision == "DENY"
    assert result.token_ttl_seconds == 0


def test_eval_2_typical_missing_policy_default_deny():
    """
    Typical: No policy is provided (policy=None).
    Even with perfect scores, Zero Trust default-deny behavior must block access.
    """
    request = AccessRequest(
        agent_id="agent-orphan-09",
        resource_id="erp_ledger",
        identity_score=100.0,
        scope_match=1.0,
        anomaly_score=0.0,
        resource_sensitivity="low",
        requested_action="read",
        prompt_injection_detected=False,
        token_expired=False,
    )

    result = evaluate_access(request, policy=None)

    assert result.decision == "DENY"
    assert result.token_ttl_seconds == 0


# ---------------------------------------------------------------------------
# BOUNDARY CASES (2 tests)
# ---------------------------------------------------------------------------

def test_eval_3_boundary_just_below_allow_threshold():
    """
    Boundary: Score calculates to 74.5 (just below the 75.0 ALLOW cutoff).
    Math: T = 0.5(79) + 50(0.9) - 30(0.0) - 10 = 39.5 + 45.0 - 10.0 = 74.5
    Must be RESTRICT (ttl=60), NOT ALLOW.
    """
    policy = PolicyRule(
        policy_id="POL-EVAL-3",
        agent_role="analytics_agent",
        resource_id="erp_ledger",
        allowed_actions=["read", "write"],
        max_sensitivity="high",
    )
    request = AccessRequest(
        agent_id="agent-boundary-745",
        resource_id="erp_ledger",
        identity_score=79.0,
        scope_match=0.9,
        anomaly_score=0.0,
        resource_sensitivity="medium",  # W = 10
        requested_action="read",
        prompt_injection_detected=False,
        token_expired=False,
    )

    result = evaluate_access(request, policy)

    assert result.trust_score == pytest.approx(74.5)
    assert result.decision == "RESTRICT"
    assert result.token_ttl_seconds == 60


def test_eval_4_boundary_just_below_restrict_threshold():
    """
    Boundary: Score calculates to 49.5 (just below the 50.0 RESTRICT cutoff).
    Math: T = 0.5(69) + 50(0.7) - 30(0.0) - 20 = 34.5 + 35.0 - 20.0 = 49.5
    Must be DENY (ttl=0), NOT RESTRICT.
    """
    policy = PolicyRule(
        policy_id="POL-EVAL-4",
        agent_role="analytics_agent",
        resource_id="erp_ledger",
        allowed_actions=["read"],
        max_sensitivity="high",
    )
    request = AccessRequest(
        agent_id="agent-boundary-495",
        resource_id="erp_ledger",
        identity_score=69.0,
        scope_match=0.7,
        anomaly_score=0.0,
        resource_sensitivity="high",  # W = 20
        requested_action="read",
        prompt_injection_detected=False,
        token_expired=False,
    )

    result = evaluate_access(request, policy)

    assert result.trust_score == pytest.approx(49.5)
    assert result.decision == "DENY"
    assert result.token_ttl_seconds == 0


# ---------------------------------------------------------------------------
# INVALID INPUT CASES (2 tests)
# ---------------------------------------------------------------------------

def test_eval_5_invalid_boolean_as_identity_score():
    """
    Invalid: In Python, isinstance(True, int) is True and 0 <= True <= 100 passes.
    Passing a boolean for identity_score must explicitly raise ValueError.
    """
    policy = PolicyRule(
        policy_id="POL-EVAL-5",
        agent_role="analytics_agent",
        resource_id="erp_ledger",
        allowed_actions=["read"],
        max_sensitivity="low",
    )
    request = AccessRequest(
        agent_id="agent-bad-type",
        resource_id="erp_ledger",
        identity_score=True,  # Invalid boolean masquerading as int 1
        scope_match=1.0,
        anomaly_score=0.0,
        resource_sensitivity="low",
        requested_action="read",
        prompt_injection_detected=False,
        token_expired=False,
    )

    with pytest.raises(ValueError):
        evaluate_access(request, policy)


def test_eval_6_invalid_unknown_resource_sensitivity():
    """
    Invalid: Unrecognized enum/string value for resource_sensitivity.
    Must fail whitelist validation and raise ValueError.
    """
    policy = PolicyRule(
        policy_id="POL-EVAL-6",
        agent_role="analytics_agent",
        resource_id="erp_ledger",
        allowed_actions=["read"],
        max_sensitivity="low",
    )
    request = AccessRequest(
        agent_id="agent-bad-enum",
        resource_id="erp_ledger",
        identity_score=85.0,
        scope_match=1.0,
        anomaly_score=0.0,
        resource_sensitivity="top_secret",  # Not in valid sensitivity map
        requested_action="read",
        prompt_injection_detected=False,
        token_expired=False,
    )

    with pytest.raises(ValueError):
        evaluate_access(request, policy)
