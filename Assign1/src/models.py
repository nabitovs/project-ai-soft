"""Core domain models for Zero Trust AI agent access control (NIST SP 800-207)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class AccessRequest:
    """Represents a runtime access request made by an AI agent to an enterprise resource."""

    agent_id: str
    resource_id: str
    identity_score: float
    scope_match: float
    anomaly_score: float
    resource_sensitivity: str
    requested_action: str
    token_expired: bool = False
    prompt_injection_detected: bool = False
    agent_role: str = "default"


@dataclass
class PolicyRule:
    """Declarative Zero Trust least-privilege policy for an agent role and resource."""

    policy_id: str
    agent_role: str
    resource_id: str
    allowed_actions: list[str]
    max_sensitivity: str = "critical"


@dataclass
class AccessDecision:
    """Policy Decision Point (PDP) output for an AI agent access request."""

    decision: str
    trust_score: float
    token_ttl_seconds: int
    reasons: list[str] = field(default_factory=list)
