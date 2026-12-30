# Architecture Decision Record (ADR-001): Structure of ZeroTrustPolicyGateway

**Date:** 2026-12-30  
**Status:** Accepted  
**Module:** `ZeroTrustPolicyGateway` (Practical Assignment 2)

---

## 1. Context & Problem Statement
Practical Assignment 1 revealed that the baseline PDP (`src/trust_engine.py`) lacked external payload sanitization, multi-policy conflict resolution, `max_sensitivity` enforcement, and audit logging of malformed requests. We must structure the new `ZeroTrustPolicyGateway` module to satisfy functional requirements (`FR-1` to `FR-6`), deterministic reproducibility (`NFR-1`), fail-closed security (`NFR-2`), and backward compatibility with Assignment 1 (`NFR-3`).

---

## 2. Architecture Options Considered

### Option A: Monolithic Gateway Component (`Single-Class Design`)
All responsibilities — raw payload validation, policy JSON loading, multi-policy conflict resolution, sensitivity cap checking, trust scoring, and audit logging — are implemented inside a single `PolicyGateway` class in one file (`src/gateway.py`).

### Option B: Layered Pipeline Architecture (`PEP / Resolver / PDP / Audit`)
Responsibilities are separated into four cohesive components orchestrated by `ZeroTrustGateway`:
1. **`RequestValidator` (`src/request_validator.py`):** Enforces Trust Boundary 1 (validates untrusted raw request dicts into sanitized `AccessRequest` objects).
2. **`PolicyResolver` (`src/policy_resolver.py`):** Enforces Trust Boundary 2 (validates external policy JSON, resolves overlapping policies via Least-Privilege Intersection, and checks `max_sensitivity`).
3. **`TrustEngine` (`src/trust_engine.py` — reused from Assignment 1):** Pure PDP executing hard-deny overrides and continuous trust scoring (`evaluate_access`).
4. **`AuditLogger` (`src/audit_logger.py`):** Persists structured JSONL telemetry for all valid and invalid requests.
5. **`ZeroTrustGateway` (`src/gateway.py`):** Thin orchestrator chaining Validator → Resolver → PDP → AuditLogger and returning `GatewayResponse`.

---

## 3. Comparison Against Project Criteria

| Criterion | Option A: Monolithic Gateway | Option B: Layered Pipeline Architecture |
| :--- | :--- | :--- |
| **Independent verification of policy conflict rules (FR-3, NFR-1)** | Testing conflict resolution requires constructing full gateway state, audit files, and request payloads. | `PolicyResolver` can be unit-tested directly with small in-memory policy lists independent of I/O and trust scoring. |
| **Threat isolation at Trust Boundaries (TB-1 & TB-2)** | Untrusted request parsing and policy parsing share internal state with scoring logic, increasing blast radius of bugs. | Dedicated boundary validators (`RequestValidator` at TB-1, `PolicyResolver` at TB-2) isolate untrusted inputs before they reach the PDP. |
| **Extensibility for future thesis/assignments (e.g., HTTP/gRPC PEP, YAML/OPA policies)** | Adding a new input format or external policy store requires modifying the core scoring class. | New adapters can feed `RequestValidator` or `PolicyResolver` without touching `src/trust_engine.py`. |
| **Backward compatibility with Assignment 1 (NFR-3)** | Risk of duplicating or diverging from `evaluate_access()` in `src/trust_engine.py`. | Directly reuses `src/trust_engine.py` and `src/models.py` unchanged; all 14 Assignment 1 tests remain intact. |
| **Implementation effort & complexity** | Lower initial effort (1 file, no inter-component contracts). | Moderate effort: requires explicit inter-component data contracts (`ResolvedPolicy`, `GatewayResponse`, custom exceptions). |

---

## 4. Decision
**Selected Option: Option B — Layered Pipeline Architecture.**

### Justification
Because this module operates directly on **two distinct untrusted boundaries** (external AI agent payloads and external policy files) and will be extended across Practical Assignments 3–5 and the Master's thesis, isolating validation (`RequestValidator`), policy conflict resolution (`PolicyResolver`), and scoring (`TrustEngine`) directly supports testability, threat containment, and Assignment 1 reuse.

### Consequences
- **Benefit:** Clean 1-to-1 mapping between architecture diagram components, threat controls, and Python modules; independent unit verification of every security control; zero regression on Assignment 1 tests.
- **Accepted Limitation:** Slightly higher structural overhead (5 focused files and explicit intermediate dataclasses `ResolvedPolicy` and `GatewayResponse`), and all components currently run in-process (synchronous Python calls rather than separate network microservices).

### Condition Under Which Option A Would Become Preferable
If the module were a throwaway single-purpose CLI script with a single fixed policy format, no plans for extension in Assignments 3–5, and no requirement to independently verify or swap out trust-boundary validators, Option A's lower boilerplate would be preferable.
