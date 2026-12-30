# Architecture Diagram & Threat Model (Practical Assignment 2)

## 1. Architecture Diagram (Components, Data Flows & Trust Boundaries)

```mermaid
flowchart LR
    Agent["External AI Agent Runtime\n(Untrusted Input Source)"]
    PolicyFile["External Policy JSON\n(data/gateway_policies.json)"]

    subgraph TB1["Trust Boundary 1: Untrusted Request Intake"]
        Validator["RequestValidator\n(src/request_validator.py)\nSchema, Type & Range Checks"]
    end

    subgraph TB2["Trust Boundary 2: External Policy Config"]
        Resolver["PolicyResolver\n(src/policy_resolver.py)\nPolicy Validation & Intersection"]
    end

    subgraph Core["Trusted Zero Trust Core (src/gateway.py + src/trust_engine.py)"]
        Gateway["ZeroTrustGateway\n(src/gateway.py)\nPipeline Orchestrator"]
        PDP["TrustEngine PDP\n(src/trust_engine.py)\nHard-Deny & Continuous Score"]
        Audit["AuditLogger\n(src/audit_logger.py)\nJSONL Telemetry Writer"]
    end

    Caller["Enterprise API / PEP Caller\n(Output Recipient)"]
    SIEM["Audit Log / SIEM\n(JSONL Output Recipient)"]

    Agent -->|"raw_request (untrusted dict)"| Validator
    Validator -->|"AccessRequest (sanitized)\nor RequestValidationError"| Gateway
    PolicyFile -->|"JSON policy rules"| Resolver
    Resolver -->|"ResolvedPolicy (least-privilege)\nor PolicyValidationError"| Gateway
    Gateway -->|"AccessRequest + PolicyRule"| PDP
    PDP -->|"AccessDecision (ALLOW/RESTRICT/DENY)"| Gateway
    Gateway -->|"Audit Event (valid or INVALID_REQUEST)"| Audit
    Gateway -->|"GatewayResponse (decision, TTL, reasons)"| Caller
    Audit -->|"Structured JSONL record"| SIEM
```

### Code-to-Diagram Component Mapping
| Diagram Component | Source File | Primary Class / Function |
| :--- | :--- | :--- |
| RequestValidator | `src/request_validator.py` | `RequestValidator.validate()` |
| PolicyResolver | `src/policy_resolver.py` | `PolicyResolver.from_json()`, `PolicyResolver.resolve()` |
| TrustEngine PDP | `src/trust_engine.py` | `evaluate_access()` (from Assignment 1) |
| AuditLogger | `src/audit_logger.py` | `AuditLogger.log_decision()`, `AuditLogger.log_invalid_request()` |
| ZeroTrustGateway | `src/gateway.py` | `ZeroTrustGateway.handle_request()` |

---

## 2. Threat Model (Linked to Components & Verifiable Security Controls)

*(Note: Security control **SC-1** / **SC-3** is preserved for reuse in Practical Assignment 5.)*

| ID | Threat | Trust Boundary / Affected Component | Possible Consequence | Security Control & Verification Method |
| :--- | :--- | :--- | :--- | :--- |
| **T-1** | **Type-Confusion & Malformed Request Injection** — Untrusted AI agent sends `identity_score=True` (bool), `NaN`/`inf`, missing required fields, or unknown action/sensitivity strings. | **TB-1** → `RequestValidator` (`src/request_validator.py`) | Bypasses naive range checks (as observed in Assignment 1 Exp. A), causes unhandled runtime crashes, or produces an erroneous `ALLOW` decision. | **SC-1:** Enforce strict type (`not isinstance(v, bool)`), finite float (`math.isfinite`), range, and enum whitelist checks at TB-1; catch `RequestValidationError` fail-closed (`DENY`). **Verify:** `test_ac06_malformed_and_type_confused_requests` supplies `identity_score=True`, `NaN`, and missing `agent_id` and verifies fail-closed `DENY` + `INVALID_REQUEST`. |
| **T-2** | **Corrupted or Incomplete External Policy File** — External policy JSON is tampered with or omits required fields (`allowed_actions`, `max_sensitivity`) or uses invalid sensitivity strings. | **TB-2** → `PolicyResolver` (`src/policy_resolver.py`) | Malformed policy rules are silently skipped or misparsed, causing unintended privilege grants or silent denial of service. | **SC-2:** Validate every policy record schema strictly during `PolicyResolver.from_json()`; reject invalid files immediately with `PolicyValidationError` before any request is evaluated. **Verify:** `test_ac07_corrupted_policy_file_rejected` supplies a JSON file with missing `allowed_actions` and invalid `max_sensitivity` and confirms `PolicyValidationError` is raised. |
| **T-3** | **Privilege Escalation via Conflicting Policies or Sensitivity Bypass** — Multiple policies match `(agent_role, resource_id)` with different permissions, or an agent accesses a `critical` resource under a `medium` `max_sensitivity` policy. | Core → `PolicyResolver` (`src/policy_resolver.py`) & `ZeroTrustGateway` (`src/gateway.py`) | Order-dependent first-match lookup (from Assignment 1) allows a broader policy to shadow a restrictive security policy, or allows unauthorized access to high-sensitivity data. | **SC-3:** Resolve all matching policies via deterministic **Least-Privilege Intersection** (action set intersection + minimum `max_sensitivity` rank) and enforce `resource_sensitivity <= max_sensitivity` (`SENSITIVITY_EXCEEDED`). **Verify:** `test_ac02_sensitivity_cap_violation`, `test_ac03_multi_policy_intersection`, and `test_ac04_order_independent_reproducibility`. |
| **T-4** | **Audit Log Evasion via Malformed Probing** — Attacker repeatedly sends malformed payloads to trigger validation exceptions and probe gateway behavior without leaving forensic audit records. | Core → `ZeroTrustGateway` (`src/gateway.py`) & `AuditLogger` (`src/audit_logger.py`) | Security monitoring (SIEM) has zero visibility into reconnaissance or fuzzing attacks against the AI agent gateway. | **SC-4:** Catch `RequestValidationError` inside `ZeroTrustGateway.handle_request()` and invoke `AuditLogger.log_invalid_request()` before returning `DENY`. **Verify:** `test_ac06_malformed_and_type_confused_requests` asserts `audit_logged is True` and checks the JSONL file contains the `INVALID_REQUEST` record. |
