# Development Log (Task 5)

**Two AI-Assisted Development Approaches Compared:**
1. **Code Generation** — AI generates module source code from requirements/context.
2. **Code Review** — AI reviews existing code/tests for defects and edge cases.

| # | Task | Acceptance Criteria | AI Tool & Model | Approach | Context Provided | Impl. Time (min) | Verif. Time (min) | Corr. Time (min) | Defects Found | Decision & Verification |
| :- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | Week 1 initial prototype scaffolding (`models`, `policy_store`, `audit_logger`, `trust_engine` stub) | AC-1, AC-2 | Antigravity / Gemini | Code Generation | Thesis topic + Zero Trust architecture spec | — | — | — | — | Verified with `pytest` baseline tests |
| 2 | Week 2 — **Experiment A** (`trust_engine.py`, Minimal Context) | AC-3 to AC-8 | GPT-6 (Low) | Code Generation | Textual requirements, formula, and signature only (no project files) | 0.20 (11.78s) | *(fill)* | *(fill)* | 2 (import error, bool validation) | Raw TPR: 0.0% (83.3% post-import); 2 distinct defects |
| 3 | Week 2 — **Experiment B** (`trust_engine.py`, Extended Context) | AC-3 to AC-8 | GPT-6 (Low) | Code Generation | Requirements + full Week 1 source code, interfaces, and `test_dev.py` | 0.22 (13.00s) | *(fill)* | 0.00 | 0 | Raw TPR: 100.0% (6/6 passed); selected for final integration |
| 4 | Week 3 (A2 Stage 1–3) — Draft specification, AI requirement clarification & acceptance criteria (`docs/a2_specification.md`) | AC-01 to AC-08 | Antigravity / Gemini | Requirement Review & Clarification | Assignment 1 test results + draft `ZeroTrustPolicyGateway` requirements | 10.0 | 5.0 | 0.0 | 0 (3 ambiguities resolved before coding) | Clarified multi-policy intersection, hard-deny precedence, and invalid-request audit logging |
| 5 | Week 4 (A2 Stage 4–5) — ADR (`docs/a2_adr.md`), Architecture Diagram & Threat Model (`docs/a2_threat_model.md`) | ADR + 2 Trust Boundaries + 4 Threats | Antigravity / Gemini | Architecture & Threat Review | Clarified specification + Assignment 1 `src/` structure | 12.0 | 5.0 | 0.0 | 0 | Selected Option B (Layered Pipeline) for TB-1/TB-2 isolation and independent policy conflict testing |
| 6 | Week 4 (A2 Stage 6) — Implement Option B (`request_validator`, `policy_resolver`, `gateway`, `audit_logger` extension) & verify | AC-01 to AC-08 + SC-1 to SC-4 | Antigravity / Gemini | Code Generation | `a2_specification.md`, `a2_adr.md`, `a2_threat_model.md`, Assignment 1 codebase | 15.0 | 3.0 | 0.0 | 0 | Verified via `pytest tests/ -v`: 23/23 passed (14 A1 + 9 A2) in 0.38s |
