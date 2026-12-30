"""Trust Evaluation Engine (PDP) — Final integrated version (based on Experiment B).

Implements:
- Input validation (including boolean & non-finite numeric guards)
- Hard-deny security overrides (NIST SP 800-207 / OWASP LLM01)
- Continuous trust scoring
- Dynamic access decisions and token TTL
- ZeroTrustPDP orchestration with PolicyStore and AuditLogger
"""

from __future__ import annotations

import math
from typing import Optional

from src.audit_logger import AuditLogger
from src.models import AccessDecision, AccessRequest, PolicyRule
from src.policy_store import PolicyStore


# Sensitivity penalties
SENSITIVITY_WEIGHTS: dict[str, float] = {
    "low": 0.0,
    "medium": 10.0,
    "high": 20.0,
    "critical": 35.0,
}

VALID_ACTIONS = {"read", "write", "admin"}
VALID_SENSITIVITIES = set(SENSITIVITY_WEIGHTS)


def _validate_request(request: AccessRequest) -> None:
    """Validate all required access request fields."""
    if request is None:
        raise ValueError("Request cannot be None")

    if not isinstance(request.agent_id, str) or not request.agent_id.strip():
        raise ValueError("agent_id must not be empty or whitespace")

    if not isinstance(request.resource_id, str) or not request.resource_id.strip():
        raise ValueError("resource_id must not be empty or whitespace")

    identity_score = request.identity_score
    if (
        isinstance(identity_score, bool)
        or not isinstance(identity_score, (int, float))
        or not math.isfinite(identity_score)
        or not 0 <= identity_score <= 100
    ):
        raise ValueError("identity_score must be between 0 and 100")

    scope_match = request.scope_match
    if (
        isinstance(scope_match, bool)
        or not isinstance(scope_match, (int, float))
        or not math.isfinite(scope_match)
        or not 0.0 <= scope_match <= 1.0
    ):
        raise ValueError("scope_match must be between 0.0 and 1.0")

    anomaly_score = request.anomaly_score
    if (
        isinstance(anomaly_score, bool)
        or not isinstance(anomaly_score, (int, float))
        or not math.isfinite(anomaly_score)
        or not 0.0 <= anomaly_score <= 1.0
    ):
        raise ValueError("anomaly_score must be between 0.0 and 1.0")

    if request.resource_sensitivity not in VALID_SENSITIVITIES:
        raise ValueError(
            f"resource_sensitivity must be one of {sorted(VALID_SENSITIVITIES)}"
        )

    if request.requested_action not in VALID_ACTIONS:
        raise ValueError(
            f"requested_action must be one of {sorted(VALID_ACTIONS)}"
        )


def _deny(reason: str) -> AccessDecision:
    """Create a hard-deny decision."""
    return AccessDecision(
        decision="DENY",
        trust_score=0.0,
        token_ttl_seconds=0,
        reasons=[reason],
    )


def evaluate_access(
    request: AccessRequest,
    policy: Optional[PolicyRule],
) -> AccessDecision:
    """Evaluate an AI agent access request against a Zero Trust policy."""
    _validate_request(request)

    if policy is None:
        return _deny("POLICY_NOT_FOUND")

    if request.token_expired is True:
        return _deny("EXPIRED_TOKEN")

    if request.prompt_injection_detected is True:
        return _deny("PROMPT_INJECTION_DETECTED")

    if request.requested_action not in policy.allowed_actions:
        return _deny("PRIVILEGE_ESCALATION")

    sensitivity_weight = SENSITIVITY_WEIGHTS[request.resource_sensitivity]
    trust_score = (
        0.5 * request.identity_score
        + 50.0 * request.scope_match
        - 30.0 * request.anomaly_score
        - sensitivity_weight
    )
    trust_score = round(max(0.0, min(100.0, trust_score)), 2)

    if trust_score >= 75.0:
        decision = "ALLOW"
        token_ttl_seconds = 300
    elif trust_score >= 50.0:
        decision = "RESTRICT"
        token_ttl_seconds = 60
    else:
        decision = "DENY"
        token_ttl_seconds = 0

    return AccessDecision(
        decision=decision,
        trust_score=trust_score,
        token_ttl_seconds=token_ttl_seconds,
        reasons=[],
    )


class ZeroTrustPDP:
    """Coordinates PolicyStore, trust evaluation, and AuditLogger."""

    def __init__(
        self,
        policy_store: PolicyStore,
        audit_logger: AuditLogger,
    ) -> None:
        self.policy_store = policy_store
        self.audit_logger = audit_logger

    def process_request(self, request: AccessRequest) -> AccessDecision:
        """Look up policy, evaluate trust, log the decision, and return it."""
        policy = self.policy_store.find_policy(
            agent_role=request.agent_role,
            resource_id=request.resource_id,
        )
        decision = evaluate_access(request, policy)
        self.audit_logger.log_decision(request, decision)
        return decision
