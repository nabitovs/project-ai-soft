"""
Trust Engine
============

Evaluates access requests using identity, scope, anomaly,
and resource sensitivity scores.

Implements:
- Input validation
- Hard-deny security overrides
- Continuous trust scoring
- Dynamic access decisions and token TTL
"""

import math

try:
    from .models import AccessRequest, PolicyRule, AccessDecision
except ImportError:
    from models import AccessRequest, PolicyRule, AccessDecision


# Sensitivity penalties
SENSITIVITY_WEIGHTS = {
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

    # Validate identifiers
    if not isinstance(request.agent_id, str) or not request.agent_id.strip():
        raise ValueError("agent_id must not be empty or whitespace")

    if not isinstance(request.resource_id, str) or not request.resource_id.strip():
        raise ValueError("resource_id must not be empty or whitespace")

    # Validate identity score
    identity_score = request.identity_score

    if (
        isinstance(identity_score, bool)
        or not isinstance(identity_score, (int, float))
        or not math.isfinite(identity_score)
        or not 0 <= identity_score <= 100
    ):
        raise ValueError("identity_score must be between 0 and 100")

    # Validate scope match
    scope_match = request.scope_match

    if (
        isinstance(scope_match, bool)
        or not isinstance(scope_match, (int, float))
        or not math.isfinite(scope_match)
        or not 0.0 <= scope_match <= 1.0
    ):
        raise ValueError("scope_match must be between 0.0 and 1.0")

    # Validate anomaly score
    anomaly_score = request.anomaly_score

    if (
        isinstance(anomaly_score, bool)
        or not isinstance(anomaly_score, (int, float))
        or not math.isfinite(anomaly_score)
        or not 0.0 <= anomaly_score <= 1.0
    ):
        raise ValueError("anomaly_score must be between 0.0 and 1.0")

    # Validate resource sensitivity
    if request.resource_sensitivity not in VALID_SENSITIVITIES:
        raise ValueError(
            f"resource_sensitivity must be one of "
            f"{sorted(VALID_SENSITIVITIES)}"
        )

    # Validate requested action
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
    policy: PolicyRule | None,
) -> AccessDecision:
    """
    Evaluate an access request against a policy.

    Args:
        request: Access request containing identity and risk attributes.
        policy: Applicable policy rule, or None if no policy exists.

    Returns:
        AccessDecision containing:
            decision: ALLOW, RESTRICT, or DENY
            trust_score: Calculated trust score (0-100)
            token_ttl_seconds: Token lifetime in seconds
            reasons: List of decision reason codes

    Raises:
        ValueError: If request fields contain invalid values.
    """

    # 1. Validate request before making an access decision.
    _validate_request(request)

    # 2. Hard-deny security overrides.
    if policy is None:
        return _deny("POLICY_NOT_FOUND")

    if request.token_expired is True:
        return _deny("EXPIRED_TOKEN")

    if request.prompt_injection_detected is True:
        return _deny("PROMPT_INJECTION_DETECTED")

    if request.requested_action not in policy.allowed_actions:
        return _deny("PRIVILEGE_ESCALATION")

    # 3. Calculate continuous trust score.
    sensitivity_weight = SENSITIVITY_WEIGHTS[
        request.resource_sensitivity
    ]

    trust_score = (
        0.5 * request.identity_score
        + 50.0 * request.scope_match
        - 30.0 * request.anomaly_score
        - sensitivity_weight
    )

    # Clamp score to [0, 100].
    trust_score = max(0.0, min(100.0, trust_score))

    # Round to two decimal places.
    trust_score = round(trust_score, 2)

    # 4. Determine access decision and token lifetime.
    if trust_score >= 75.0:
        decision = "ALLOW"
        token_ttl_seconds = 300

    elif trust_score >= 50.0:
        decision = "RESTRICT"
        token_ttl_seconds = 60

    else:
        decision = "DENY"
        token_ttl_seconds = 0

    # 5. Return the completed decision.
    return AccessDecision(
        decision=decision,
        trust_score=trust_score,
        token_ttl_seconds=token_ttl_seconds,
        reasons=[],
    )
