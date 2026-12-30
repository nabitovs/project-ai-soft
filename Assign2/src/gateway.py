"""ZeroTrustGateway orchestrator (Practical Assignment 2 — Option B Layered Pipeline).

Coordinates:
1. RequestValidator (TB-1: untrusted agent payload sanitization)
2. PolicyResolver (TB-2: deterministic multi-policy intersection & sensitivity cap)
3. TrustEngine PDP (Assignment 1 evaluate_access)
4. AuditLogger (guaranteed JSONL logging for valid and invalid requests)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.audit_logger import AuditLogger
from src.models import AccessDecision
from src.policy_resolver import PolicyResolver
from src.request_validator import RequestValidationError, RequestValidator
from src.trust_engine import evaluate_access


@dataclass(frozen=True)
class GatewayResponse:
    """Structured enforcement decision returned to the Enterprise API / PEP caller."""

    decision: str
    trust_score: float
    token_ttl_seconds: int
    matched_policy_ids: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    audit_logged: bool = True


class ZeroTrustGateway:
    """Layered Policy Enforcement & Multi-Policy Conflict Resolution Gateway."""

    def __init__(
        self,
        validator: RequestValidator,
        policy_resolver: PolicyResolver,
        audit_logger: AuditLogger,
    ) -> None:
        self.validator = validator
        self.policy_resolver = policy_resolver
        self.audit_logger = audit_logger

    def handle_request(self, raw_request: Any) -> GatewayResponse:
        """Validate, resolve policies, enforce sensitivity & trust score, and audit log."""
        # Stage 1: Trust Boundary 1 — Validate untrusted external request payload
        try:
            request = self.validator.validate(raw_request)
        except RequestValidationError as exc:
            reasons = ["INVALID_REQUEST", str(exc)]
            self.audit_logger.log_invalid_request(raw_request, reasons)
            return GatewayResponse(
                decision="DENY",
                trust_score=0.0,
                token_ttl_seconds=0,
                matched_policy_ids=[],
                reasons=reasons,
                audit_logged=True,
            )

        # Stage 2: Trust Boundary 2 — Deterministic multi-policy resolution
        resolved = self.policy_resolver.resolve(
            agent_role=request.agent_role,
            resource_id=request.resource_id,
        )
        if resolved is None:
            decision = evaluate_access(request, None)
            self.audit_logger.log_decision(request, decision)
            return GatewayResponse(
                decision=decision.decision,
                trust_score=decision.trust_score,
                token_ttl_seconds=decision.token_ttl_seconds,
                matched_policy_ids=[],
                reasons=list(decision.reasons),
                audit_logged=True,
            )

        # Stage 3: Deterministic hard-deny precedence
        # EXPIRED_TOKEN / PROMPT_INJECTION_DETECTED -> SENSITIVITY_EXCEEDED -> PDP
        if request.token_expired or request.prompt_injection_detected:
            decision = evaluate_access(request, resolved.effective_policy)
        elif PolicyResolver.exceeds_sensitivity(
            request.resource_sensitivity,
            resolved.effective_policy.max_sensitivity,
        ):
            decision = AccessDecision(
                decision="DENY",
                trust_score=0.0,
                token_ttl_seconds=0,
                reasons=["SENSITIVITY_EXCEEDED"],
            )
        else:
            decision = evaluate_access(request, resolved.effective_policy)

        # Stage 4: Guaranteed audit telemetry
        self.audit_logger.log_decision(request, decision)
        return GatewayResponse(
            decision=decision.decision,
            trust_score=decision.trust_score,
            token_ttl_seconds=decision.token_ttl_seconds,
            matched_policy_ids=list(resolved.matched_policy_ids),
            reasons=list(decision.reasons),
            audit_logged=True,
        )
