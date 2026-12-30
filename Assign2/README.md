# Zero Trust Policy Decision & Enforcement Gateway for AI Agents

Research prototype developed across **Practical Assignment 1** and **Practical Assignment 2**, aligned with the Master's thesis topic:
**"Zero Trust Architecture for Secure Interaction of AI Agents with Enterprise Systems"** (*NIST SP 800-207*, *NIST AI RMF*, *OWASP Top 10 for LLM Applications*).

## Environment & Versions (Reproducibility)
- **Python:** 3.13.1 (compatible with Python 3.11+)
- **Testing:** `pytest >= 8.0.0` (verified with `pytest 9.1.1`)
- **Visualization / Reporting:** `matplotlib >= 3.8.0`, `reportlab`

```powershell
pip install -r requirements.txt
```

## Architecture Overview (Practical Assignment 1 + 2)

| Component | Source File | Responsibility |
| :--- | :--- | :--- |
| **Domain Models** | `src/models.py` | Dataclasses: `AccessRequest`, `PolicyRule`, `AccessDecision` |
| **Request Validator (TB-1)** | `src/request_validator.py` | Strict schema, type (`not bool`), finite-float, range, and enum validation at Trust Boundary 1 |
| **Policy Resolver (TB-2)** | `src/policy_resolver.py` | Strict JSON policy validation at Trust Boundary 2 + deterministic Least-Privilege Intersection & `max_sensitivity` checks |
| **Trust Engine (PDP)** | `src/trust_engine.py` | Assignment 1 continuous trust scoring ($T \in [0, 100]$), hard-deny overrides, and dynamic TTL |
| **Audit Logger** | `src/audit_logger.py` | Structured JSONL telemetry for valid evaluations and rejected `INVALID_REQUEST` payloads |
| **ZeroTrustGateway** | `src/gateway.py` | Layered PEP/Resolver/PDP/Audit orchestrator (`Option B` from `docs/a2_adr.md`) |

## Running the Module & Verification Checks

Run the complete verification suite (**23 tests**: 14 Assignment 1 tests + 9 Assignment 2 acceptance & security-control tests):
```powershell
python -m pytest tests/ -v
```

Run only Practical Assignment 2 verification checks (`AC-01` to `AC-08` + precedence):
```powershell
python -m pytest tests/test_gateway_a2.py -v
```

Run the interactive live demo for Individual Defense:
```powershell
python -m src.demo_gateway
```

## Working Materials & Documentation
- **Assignment 1:** `docs/requirements.md`, `experiments/exp_a/`, `experiments/exp_b/`, `docs/Practical_Assignment_1_Report.pdf`
- **Assignment 2:**
  - Specification, AI Clarification & Acceptance Criteria: `docs/a2_specification.md`
  - Architecture Decision Record (ADR-001): `docs/a2_adr.md`
  - Architecture Diagram & Threat Model: `docs/a2_threat_model.md`, `docs/a2_architecture_diagram.png`
  - Final Report (PDF): `docs/Practical_Assignment_2_Report.pdf`
- **Continuous Development Log:** `docs/dev_log.md`
