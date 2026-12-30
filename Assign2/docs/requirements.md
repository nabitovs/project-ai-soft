# Requirements & Acceptance Criteria

## 1. Research Problem & Objective
Autonomous AI agents interacting with enterprise APIs and data cannot rely on static perimeter-based trust. This prototype implements a modular **Zero Trust Policy Decision Point (PDP)** aligned with NIST SP 800-207 to continuously evaluate agent requests using identity assurance, least-privilege scope match, behavioral anomaly signals, and resource sensitivity.

## 2. Acceptance Criteria (Edit/Verify Independently — Minimum 8 Required)
- **AC-1:** `PolicyStore.from_json()` loads valid JSON policy files and resolves policies by `(agent_role, resource_id)`.
- **AC-2:** `AuditLogger.log_decision()` persists every evaluated request and decision to a JSONL file with UTC timestamp.
- **AC-3:** `evaluate_access()` rejects invalid inputs (`agent_id`/`resource_id` blank, out-of-range scores, invalid sensitivity or action) by raising `ValueError`.
- **AC-4:** `evaluate_access()` returns `DENY` (`trust_score=0.0`, `token_ttl_seconds=0`) with `"POLICY_NOT_FOUND"` when `policy is None`.
- **AC-5:** `evaluate_access()` returns `DENY` (`trust_score=0.0`, `token_ttl_seconds=0`) with `"EXPIRED_TOKEN"` or `"PROMPT_INJECTION_DETECTED"` when the corresponding security flag is `True`.
- **AC-6:** `evaluate_access()` returns `DENY` with `"PRIVILEGE_ESCALATION"` when `requested_action` is not in `policy.allowed_actions`.
- **AC-7:** `evaluate_access()` computes the clamped, 2-decimal trust score $T \in [0, 100]$ accurately according to the weighted formula.
- **AC-8:** `evaluate_access()` maps $T \ge 75.0$ to `ALLOW` (`300s`), $50.0 \le T < 75.0$ to `RESTRICT` (`60s`), and $T < 50.0$ to `DENY` (`0s`).

## 3. Private Evaluation Test Cases
Store your 6+ independent evaluation tests **outside this repository** (e.g., `Desktop/eval_private/test_eval.py`) so they are never accessible to the AI assistant during development.
