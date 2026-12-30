# Practical Assignment 2 — Module Specification & Acceptance Criteria

**Module:** `ZeroTrustPolicyGateway` (Zero Trust Request Enforcement & Multi-Policy Conflict Resolution Module)  
**Parent Project:** Zero Trust Policy Decision & Continuous Trust Evaluation Engine for AI Agents  
**Thesis Alignment:** *Zero Trust Architecture for Secure Interaction of AI Agents with Enterprise Systems* (NIST SP 800-207, NIST AI RMF, OWASP Top 10 for LLM Applications)

---

## Stage 1. Prototype Observation from Practical Assignment 1

### Concrete Observation
In Practical Assignment 1 (`v2.0-final`, commit `b6bfec5`), the prototype implemented `PolicyStore`, `AuditLogger`, and `evaluate_access()` (PDP). Testing the prototype revealed three critical gaps between the Assignment 1 prototype and real enterprise Zero Trust enforcement:

1. **Unused `max_sensitivity` constraint:** `PolicyRule` and `data/sample_policies.json` define `max_sensitivity` (e.g., `POL-001` restricts `support_agent` on `crm_customers` to `max_sensitivity="medium"`). However, when `support_agent` requested `"read"` on a `"critical"` sensitivity resource with high trust scores (`identity_score=95`, `scope_match=1.0`, `anomaly_score=0.0`), the Assignment 1 prototype computed $T = 62.5$ and returned `RESTRICT` instead of denying the sensitivity violation.
2. **Order-dependent first-match policy lookup:** `PolicyStore.find_policy()` returns only the *first* policy matching `(agent_role, resource_id)`. If two policies exist for the same `(agent_role, resource_id)` — e.g., a team policy allowing `["read", "write"]` (`max_sensitivity="high"`) and a corporate security override restricting it to `["read"]` (`max_sensitivity="medium"`) — reversing the order in JSON changes the access decision.
3. **Unlogged malformed external requests:** When an external caller supplies an untrusted payload (e.g., `identity_score=True` observed in Assignment 1 Experiment A, or missing required fields), `evaluate_access()` raises `ValueError` without writing an audit event, creating an observability blind spot.

### Decision Required
A dedicated **Policy Enforcement & Conflict Resolution Gateway (`ZeroTrustPolicyGateway`)** must sit in front of the Assignment 1 PDP to sanitize untrusted payloads, resolve multiple overlapping policies deterministically, enforce `max_sensitivity`, and guarantee audit logging for every request (including rejected payloads).

---

## Module Purpose, Inputs, and Outputs

- **Purpose:** Act as the Policy Enforcement Point (PEP) intake and multi-policy resolver for AI agent requests before delegating continuous trust scoring to the Assignment 1 PDP (`evaluate_access`).
- **Inputs:**
  1. `raw_request: dict[str, Any]` — Untrusted JSON-deserialized request payload from an AI agent runtime.
  2. `policies: list[dict[str, Any]]` (or JSON policy file) — External declarative Zero Trust policy rules.
- **Outputs:**
  1. `GatewayResponse` dataclass containing: `decision` (`"ALLOW" | "RESTRICT" | "DENY"`), `trust_score` (`float`), `token_ttl_seconds` (`int`), `matched_policy_ids` (`list[str]`, sorted), `reasons` (`list[str]`), and `audit_logged` (`bool`).
  2. Structured JSONL audit record persisted via `AuditLogger`.

### Functional Requirements (Draft → Clarified)
- **FR-1 (Payload Intake & Validation):** Validate all required fields and types of incoming raw request dicts; reject missing fields, blank strings, boolean values masquerading as numbers, `NaN`/`inf`, and invalid enum values with fail-closed `DENY` (`reasons=["INVALID_REQUEST", ...]`).
- **FR-2 (Policy Schema Validation):** Validate every policy record loaded from external JSON before evaluation; reject corrupted/incomplete policy records with `PolicyValidationError` (fail-closed, never silently skip broken policies).
- **FR-3 (Multi-Policy Conflict Resolution):** When multiple policies match `(agent_role, resource_id)`, compute the effective policy using **Least-Privilege Intersection (Deny-Overrides)**: `allowed_actions` = sorted intersection of all matching policies' `allowed_actions`; `max_sensitivity` = minimum sensitivity rank across all matching policies; `matched_policy_ids` = sorted unique IDs of all matching policies.
- **FR-4 (Sensitivity Cap Enforcement):** If `request.resource_sensitivity` exceeds the effective policy's `max_sensitivity` (rank order: `low < medium < high < critical`), return hard `DENY` (`trust_score=0.0`, `token_ttl_seconds=0`, `reasons=["SENSITIVITY_EXCEEDED"]`).
- **FR-5 (PDP Delegation):** For valid requests passing policy resolution and sensitivity cap checks, delegate trust scoring and hard-deny checks (`EXPIRED_TOKEN`, `PROMPT_INJECTION_DETECTED`, `PRIVILEGE_ESCALATION`) to Assignment 1's `evaluate_access()`.
- **FR-6 (Guaranteed Audit Logging):** Persist an audit event to JSONL for **every** processed request, including `ALLOW`, `RESTRICT`, `DENY`, `SENSITIVITY_EXCEEDED`, and `INVALID_REQUEST`.

### Non-Functional Requirements
- **NFR-1 (Deterministic Reproducibility):** Reordering policy rules in the input JSON file must produce the exact same `GatewayResponse` (`decision`, `trust_score`, `token_ttl_seconds`, `matched_policy_ids`, `reasons`).
- **NFR-2 (Fail-Closed Security):** Any validation failure, missing policy, or conflicting policy ambiguity must default to `DENY` (`token_ttl_seconds=0`) or raise a strict load-time validation error (`PolicyValidationError`), never `ALLOW`.
- **NFR-3 (Backward Compatibility):** All 14 existing Assignment 1 tests (`tests/test_dev.py` + `tests/test_eval.py`) must continue to pass without breaking existing interfaces.

---

## Stage 2. AI-Assisted Requirement Clarification

### Significant AI Prompt Used
> *"The ZeroTrustPolicyGateway module receives an untrusted AI agent request dictionary and a list of Zero Trust policy rules. Draft requirements state: (1) 'Resolve matching policies for the agent and resource', (2) 'Enforce max_sensitivity', and (3) 'Reject invalid requests and log all access attempts'. Give concrete examples of input data where these requirements could be interpreted in different ways. What questions must be resolved before implementation?"*

### Key Ambiguities Identified & Decisions Made

| Original Draft Statement | Question / Concrete Example Identified During AI Review | Clarified Requirement |
| :--- | :--- | :--- |
| *"Resolve matching policies for the agent and resource."* | Two policies match `(devops_agent, ci_pipeline)`: `POL-A` allows `["read", "write"]` with `max_sensitivity="high"`, while `POL-B` allows `["read"]` with `max_sensitivity="medium"`. Should the module take the first match, the union, or the intersection? | **Least-Privilege Intersection (Deny-Overrides):** Effective `allowed_actions` is the intersection (`["read"]`), effective `max_sensitivity` is the lowest rank (`"medium"`), and `matched_policy_ids` is sorted (`["POL-A", "POL-B"]`) so policy file order never changes the result. |
| *"Enforce max_sensitivity."* | What if a request has BOTH `prompt_injection_detected=True` AND `resource_sensitivity="critical"` exceeding `max_sensitivity="medium"`? Which reason code takes precedence, or should both appear? | Hard-deny security checks execute in deterministic precedence: `INVALID_REQUEST` → `POLICY_NOT_FOUND` → `EXPIRED_TOKEN` → `PROMPT_INJECTION_DETECTED` → `SENSITIVITY_EXCEEDED` → `PRIVILEGE_ESCALATION`. |
| *"Reject invalid requests and log all access attempts."* | If `raw_request` is missing `agent_id` or has `identity_score=True`, should `ZeroTrustGateway.handle_request()` raise an unhandled exception (skipping the audit log) or return a `DENY` response and write an audit entry? | `handle_request()` catches `RequestValidationError`, logs an `INVALID_REQUEST` audit event (substituting `"unknown"` for missing identifiers), and returns `GatewayResponse(decision="DENY", trust_score=0.0, token_ttl_seconds=0, reasons=["INVALID_REQUEST", ...], audit_logged=True)`. |

---

## Stage 3. Testable Acceptance Criteria (AC-01 to AC-08)

| Criterion | Category | Input / Condition | Expected Observable Result |
| :--- | :--- | :--- | :--- |
| **AC-01. Valid Single-Policy Allow** | Normal | Valid raw request dict (`support_agent`, `crm_customers`, `read`, `low`, `identity=90`, `scope=1.0`, `anomaly=0.1`) with single matching policy (`POL-001`, `allowed=["read"]`, `max_sensitivity="medium"`) | `decision="ALLOW"`, `trust_score=92.0`, `token_ttl_seconds=300`, `matched_policy_ids=["POL-001"]`, `audit_logged=True`, 1 JSONL audit entry written. |
| **AC-02. Sensitivity Cap Violation** | Normal (A1 Gap Fix) | Valid request (`support_agent`, `crm_customers`, `read`, `resource_sensitivity="critical"`, `identity=95`, `scope=1.0`, `anomaly=0.0`) against `POL-001` (`max_sensitivity="medium"`) | `decision="DENY"`, `trust_score=0.0`, `token_ttl_seconds=0`, `"SENSITIVITY_EXCEEDED"` in `reasons`, audit record written. |
| **AC-03. Multi-Policy Least-Privilege Intersection** | Conflict Resolution | Two policies match `(devops_agent, ci_pipeline)`: `POL-A` (`["read", "write"]`, `"high"`) and `POL-B` (`["read"]`, `"medium"`). Request asks for `"write"` on `"medium"` | Effective allowed actions = `["read"]`; request is `DENY` with `"PRIVILEGE_ESCALATION"`, `matched_policy_ids=["POL-A", "POL-B"]`. |
| **AC-04. Order-Independent Reproducibility** | Non-Functional (NFR-1) | Same request and same 2 conflicting policies supplied in order `[POL-A, POL-B]` vs. `[POL-B, POL-A]` | Both runs return identical `GatewayResponse` (same decision, score, TTL, sorted `matched_policy_ids`, and reasons). |
| **AC-05. Boundary Sensitivity Match** | Boundary | Request has `resource_sensitivity="medium"` and effective policy has `max_sensitivity="medium"`, with `T=75.0` | Sensitivity check passes (`medium <= medium`); `decision="ALLOW"`, `trust_score=75.0`, `token_ttl_seconds=300`. |
| **AC-06. Malformed / Type-Confused Request** | Invalid (TB-1 Security) | Raw request dict has `identity_score=True` (boolean) or missing `agent_id` | Fail-closed `GatewayResponse`: `decision="DENY"`, `trust_score=0.0`, `token_ttl_seconds=0`, `"INVALID_REQUEST"` in `reasons`, `audit_logged=True`, audit entry contains `"INVALID_REQUEST"`. |
| **AC-07. Corrupted Policy Record Rejection** | Invalid (TB-2 Security) | Policy JSON contains a rule missing `allowed_actions` or having an unknown `max_sensitivity="secret"` | `PolicyResolver.from_json()` raises `PolicyValidationError` immediately before processing any request. |
| **AC-08. Missing Policy Default-Deny** | Normal / Fail-Closed | Valid request for `(unknown_agent, erp_ledger)` with no matching policy | `decision="DENY"`, `trust_score=0.0`, `token_ttl_seconds=0`, `matched_policy_ids=[]`, `"POLICY_NOT_FOUND"` in `reasons`, audit record written. |
