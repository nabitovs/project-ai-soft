"""Trust evaluation engine for policy-based access control."""

from __future__ import annotations

from typing import Optional

from models import AccessRequest, PolicyRule, AccessDecision


SENSITIVITY_WEIGHTS: dict[str, float] = {
    "low": 0.0,
    "medium": 10.0,
    "high": 20.0,
    "critical": 35.0,
}

VALID_ACTIONS = {"read", "write", "admin"}
VALID_SENSITIVITIES = set(SENSITIVITY_WEIGHTS)


def _validate_request(request: AccessRequest) -> None:
    """Validate access request fields."""

    if request is None:
        raise ValueError("request must not be None")

    if not isinstance(request.agent_id, str) or not request.agent_id.strip():
        raise ValueError("agent_id must not be empty")

    if not isinstance(request.resource_id, str) or not request.resource_id.strip():
        raise ValueError("resource_id must not be empty")

    if not 0 <= request.identity_score <= 100:
        raise ValueError("identity_score must be between 0 and 100")

    if not 0.0 <= request.scope_match <= 1.0:
        raise ValueError("scope_match must be between 0.0 and 1.0")

    if not 0.0 <= request.anomaly_score <= 1.0:
        raise ValueError("anomaly_score must be between 0.0 and 1.0")

    if request.resource_sensitivity not in VALID_SENSITIVITIES:
        raise ValueError(
            f"resource_sensitivity must be one of "
            f"{sorted(VALID_SENSITIVITIES)}"
        )

    if request.requested_action not in VALID_ACTIONS:
        raise ValueError(
            f"requested_action must be one of {sorted(VALID_ACTIONS)}"
        )


def _deny(reason: str) -> AccessDecision:
    """Create a hard-deny access decision."""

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
    """
    Evaluate an access request using policy enforcement and trust scoring.

    Hard-deny conditions override the continuous trust score.

    Trust formula:
        T = clamp(
            0.5 * identity_score
            + 50.0 * scope_match
            - 30.0 * anomaly_score
            - sensitivity_weight,
            0.0,
            100.0
        )

    Decisions:
        T >= 75.0: ALLOW  (300 seconds)
        T >= 50.0: RESTRICT (60 seconds)
        T < 50.0: DENY (0 seconds)

    Args:
        request: Access request containing identity and risk attributes.
        policy: Applicable policy rule, or None if unavailable.

    Returns:
        AccessDecision containing the decision, trust score,
        token TTL, and reason codes.

    Raises:
        ValueError: If request fields contain invalid values.
    """

    # Validate inputs before evaluating access.
    _validate_request(request)

    # Hard-deny overrides.
    if policy is None:
        return _deny("POLICY_NOT_FOUND")

    if request.token_expired is True:
        return _deny("EXPIRED_TOKEN")

    if request.prompt_injection_detected is True:
        return _deny("PROMPT_INJECTION_DETECTED")

    if request.requested_action not in policy.allowed_actions:
        return _deny("PRIVILEGE_ESCALATION")

    # Calculate continuous trust score.
    sensitivity_weight = SENSITIVITY_WEIGHTS[
        request.resource_sensitivity
    ]

    raw_trust_score = (
        0.5 * request.identity_score
        + 50.0 * request.scope_match
        - 30.0 * request.anomaly_score
        - sensitivity_weight
    )

    trust_score = round(
        max(0.0, min(100.0, raw_trust_score)),
        2,
    )

    # Determine access decision and token lifetime.
    if trust_score >= 75.0:
        decision = "ALLOW"
        token_ttl_seconds = 300
        reasons = ["TRUST_SCORE_SUFFICIENT"]

    elif trust_score >= 50.0:
        decision = "RESTRICT"
        token_ttl_seconds = 60
        reasons = ["TRUST_SCORE_MODERATE"]

    else:
        decision = "DENY"
        token_ttl_seconds = 0
        reasons = ["TRUST_SCORE_INSUFFICIENT"]

    return AccessDecision(
        decision=decision,
        trust_score=trust_score,
        token_ttl_seconds=token_ttl_seconds,
        reasons=reasons,
    )
