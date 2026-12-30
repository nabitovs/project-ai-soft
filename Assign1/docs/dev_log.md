# Development Log (Task 5)

**Two AI-Assisted Development Approaches Compared:**
1. **Code Generation** — AI generates module source code from requirements/context.
2. **Code Review** — AI reviews existing code/tests for defects and edge cases.

| # | Task | Acceptance Criteria | AI Tool & Model | Approach | Context Provided | Impl. Time (min) | Verif. Time (min) | Corr. Time (min) | Defects Found | Decision & Verification |
| :- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | Week 1 initial prototype scaffolding (`models`, `policy_store`, `audit_logger`, `trust_engine` stub) | AC-1, AC-2 | Antigravity / Gemini | Code Generation | Thesis topic + Zero Trust architecture spec | — | — | — | — | Verified with `pytest` baseline tests |
| 2 | Week 2 — **Experiment A** (`trust_engine.py`, Minimal Context) | AC-3 to AC-8 | GPT-6 (Low) | Code Generation | Textual requirements, formula, and signature only (no project files) | 0.20 (11.78s) | *(fill)* | *(fill)* | 2 (import error, bool validation) | Raw TPR: 0.0% (83.3% post-import); 2 distinct defects |
| 3 | Week 2 — **Experiment B** (`trust_engine.py`, Extended Context) | AC-3 to AC-8 | GPT-6 (Low) | Code Generation | Requirements + full Week 1 source code, interfaces, and `test_dev.py` | 0.22 (13.00s) | *(fill)* | 0.00 | 0 | Raw TPR: 100.0% (6/6 passed); selected for final integration |
