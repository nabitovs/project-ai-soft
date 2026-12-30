# Zero Trust Policy Decision & Continuous Trust Evaluation Engine for AI Agents

Research prototype developed for **Practical Assignment 1: Context Engineering & AI-Assisted Development**, aligned with the Master's thesis topic:
**"Zero Trust Architecture for Secure Interaction of AI Agents with Enterprise Systems"** (*NIST SP 800-207*, *NIST AI RMF*, *OWASP Top 10 for LLM Applications*).

## Architecture (4 Interconnected Components)

1. **`src/models.py`** — Domain models for AI agent requests (`AccessRequest`), least-privilege policies (`PolicyRule`), and PDP outputs (`AccessDecision`).
2. **`src/policy_store.py`** — Loads declarative JSON Zero Trust policies (`data/sample_policies.json`) and resolves rules by `(agent_role, resource_id)`.
3. **`src/audit_logger.py`** — Appends structured JSONL audit records for every access evaluation.
4. **`src/trust_engine.py`** — Policy Decision Point (`ZeroTrustPDP` + `evaluate_access`).
   - **Week 1 (Baseline):** `evaluate_access` is stubbed (`NotImplementedError`); `PolicyStore`, `AuditLogger`, and `ZeroTrustPDP` wiring are implemented and tested.
   - **Week 2 (Experimental Functionality):** Implements continuous context-aware trust scoring, hard-deny security overrides, and dynamic token TTL assignment.

## Trust Scoring Specification (Week 2)

- **Hard-Deny Overrides** (`decision="DENY"`, `trust_score=0.0`, `token_ttl_seconds=0`):
  - `policy is None` -> `"POLICY_NOT_FOUND"`
  - `request.token_expired is True` -> `"EXPIRED_TOKEN"`
  - `request.prompt_injection_detected is True` -> `"PROMPT_INJECTION_DETECTED"`
  - `request.requested_action not in policy.allowed_actions` -> `"PRIVILEGE_ESCALATION"`
- **Continuous Trust Score:**
  $$T = \text{clamp}(0.5 \cdot \text{identity\_score} + 50.0 \cdot \text{scope\_match} - 30.0 \cdot \text{anomaly\_score} - W_{\text{sensitivity}},\; 0.0,\; 100.0)$$
  where $W_{\text{sensitivity}} \in \{\text{low}: 0,\; \text{medium}: 10,\; \text{high}: 20,\; \text{critical}: 35\}$, rounded to 2 decimal places.
- **Thresholds & Dynamic TTL:**
  - $T \ge 75.0$ -> `ALLOW` (`300s`)
  - $50.0 \le T < 75.0$ -> `RESTRICT` (`60s`)
  - $T < 50.0$ -> `DENY` (`0s`)

## Running Tests

```powershell
pytest tests/test_dev.py
```
