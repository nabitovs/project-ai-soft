"""Generate comparative experiment chart (PNG) and 6-page PDF report for Practical Assignment 1.

Uses ONLY verified experimental measurements (no fabricated times).
Update T_VERIF_A, T_CORR_A, and T_VERIF_B below once measured on your stopwatch,
then re-run: python scripts/generate_report.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DOCS.mkdir(parents=True, exist_ok=True)
CHART_PATH = DOCS / "experiment_results_chart.png"
PDF_PATH = DOCS / "Practical_Assignment_1_Report.pdf"

# ---------------------------------------------------------------------------
# Verified Experimental Measurements (GPT-6 Low)
# Set T_VERIF_A, T_CORR_A, T_VERIF_B (in minutes) after your stopwatch run.
# ---------------------------------------------------------------------------
N_TOTAL = 6
N_PASSED_A_RAW = 0       # Raw as-is in src/ (ModuleNotFoundError: No module named 'models')
N_PASSED_A_LOGIC = 5     # Post-import check (test_eval_5 bool validation failed)
N_PASSED_B_RAW = 6       # Raw as-is in src/ (all 6 passed)

TPR_A_RAW = (N_PASSED_A_RAW / N_TOTAL) * 100.0
TPR_A_LOGIC = (N_PASSED_A_LOGIC / N_TOTAL) * 100.0
TPR_B_RAW = (N_PASSED_B_RAW / N_TOTAL) * 100.0

ND_A = 2                 # Defect 1: flat import; Defect 2: missing bool guard
ND_B = 0

T_IMPL_A_SEC = 11.78
T_IMPL_B_SEC = 13.00
T_IMPL_A_MIN = round(T_IMPL_A_SEC / 60.0, 2)
T_IMPL_B_MIN = round(T_IMPL_B_SEC / 60.0, 2)

T_VERIF_A_MIN: float | None = None
T_CORR_A_MIN: float | None = None
T_VERIF_B_MIN: float | None = None
T_CORR_B_MIN: float = 0.00


def fmt_min(val: float | None) -> str:
    return f"{val:.2f}" if val is not None else "TBD (stopwatch)"


def compute_tdt(t_impl: float, t_verif: float | None, t_corr: float | None) -> str:
    if t_verif is None or t_corr is None:
        return "TBD"
    return f"{t_impl + t_verif + t_corr:.2f}"


def generate_chart() -> None:
    """Create a 3-panel comparative chart from verified experimental metrics."""
    plt.rcParams.update({"font.size": 10})
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.8), dpi=200)
    fig.suptitle(
        "Comparative Evaluation: Experiment A (Minimal) vs. Experiment B (Extended) — GPT-6 (Low)",
        fontsize=12,
        fontweight="bold",
        y=1.02,
    )

    # Panel 1: Test Pass Rate (TPR %)
    labels_tpr = ["Exp. A\n(Raw)", "Exp. A\n(Post-Import)", "Exp. B\n(Raw)"]
    values_tpr = [TPR_A_RAW, TPR_A_LOGIC, TPR_B_RAW]
    bar_colors_1 = ["#d9534f", "#f0ad4e", "#2e7d32"]
    bars1 = axes[0].bar(labels_tpr, values_tpr, color=bar_colors_1, width=0.55)
    axes[0].set_ylim(0, 118)
    axes[0].set_ylabel("Percentage (%)")
    axes[0].set_title("Test Pass Rate (TPR)")
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)
    for b, v in zip(bars1, values_tpr):
        axes[0].text(b.get_x() + b.get_width() / 2, v + 3, f"{v:.1f}%", ha="center", fontweight="bold")

    # Panel 2: Number of Identified Defects (ND)
    labels_nd = ["Exp. A\n(Minimal)", "Exp. B\n(Extended)"]
    values_nd = [ND_A, ND_B]
    bars2 = axes[1].bar(labels_nd, values_nd, color=["#d9534f", "#2e7d32"], width=0.45)
    axes[1].set_ylim(0, 3)
    axes[1].set_yticks([0, 1, 2, 3])
    axes[1].set_ylabel("Distinct Root-Cause Defects")
    axes[1].set_title("Identified Defects (ND)")
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)
    for b, v in zip(bars2, values_nd):
        axes[1].text(b.get_x() + b.get_width() / 2, v + 0.1, str(v), ha="center", fontweight="bold")

    # Panel 3: Implementation Time (seconds)
    labels_t = ["Exp. A\n(Minimal)", "Exp. B\n(Extended)"]
    values_t = [T_IMPL_A_SEC, T_IMPL_B_SEC]
    bars3 = axes[2].bar(labels_t, values_t, color=["#337ab7", "#5bc0de"], width=0.45)
    axes[2].set_ylim(0, 17)
    axes[2].set_ylabel("Seconds")
    axes[2].set_title("AI Generation Time (T_impl)")
    axes[2].grid(axis="y", linestyle="--", alpha=0.4)
    for b, v in zip(bars3, values_t):
        axes[2].text(b.get_x() + b.get_width() / 2, v + 0.4, f"{v:.2f}s", ha="center", fontweight="bold")

    plt.tight_layout()
    fig.savefig(CHART_PATH, bbox_inches="tight")
    plt.close(fig)


def build_pdf() -> None:
    """Build a structured 6-section English PDF report + oral defence appendix."""
    doc = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=A4,
        leftMargin=2.0 * cm,
        rightMargin=2.0 * cm,
        topMargin=2.0 * cm,
        bottomMargin=2.0 * cm,
        title="Practical Assignment 1 — Context Engineering & AI-Assisted Development",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=20,
        leading=25,
        spaceAfter=12,
        textColor=colors.HexColor("#1b2a4a"),
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=12,
        leading=16,
        spaceAfter=18,
        textColor=colors.HexColor("#44546a"),
    )
    h1 = ParagraphStyle(
        "H1",
        parent=styles["Heading1"],
        fontSize=14,
        leading=18,
        spaceBefore=14,
        spaceAfter=6,
        textColor=colors.HexColor("#1b2a4a"),
    )
    h2 = ParagraphStyle(
        "H2",
        parent=styles["Heading2"],
        fontSize=11.5,
        leading=15,
        spaceBefore=10,
        spaceAfter=4,
        textColor=colors.HexColor("#2c4a70"),
    )
    body = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        spaceAfter=6,
    )
    bullet = ParagraphStyle(
        "Bullet",
        parent=body,
        leftIndent=14,
        bulletIndent=6,
        spaceAfter=4,
    )
    cell_style = ParagraphStyle("Cell", parent=styles["Normal"], fontSize=8.5, leading=11)
    header_style = ParagraphStyle(
        "HeaderCell",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
        textColor=colors.white,
    )

    def make_table(data: list[list[str]], col_widths: list[float]) -> Table:
        wrapped = [
            [Paragraph(f"<b>{c}</b>", header_style) if r_idx == 0 else Paragraph(c, cell_style) for c in row]
            for r_idx, row in enumerate(data)
        ]
        tbl = Table(wrapped, colWidths=col_widths, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1b2a4a")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#c5cdd8")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f7fa")]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        return tbl

    story = []

    # ---------------- TITLE BLOCK ----------------
    story.append(Spacer(1, 1.5 * cm))
    story.append(Paragraph("Practical Assignment 1:<br/>Context Engineering &amp; AI-Assisted Development", title_style))
    story.append(
        Paragraph(
            "Zero Trust Policy Decision &amp; Continuous Trust Evaluation Engine for AI Agents<br/>"
            "<i>Aligned with Master's Thesis: Zero Trust Architecture for Secure Interaction of AI Agents with Enterprise Systems</i>",
            subtitle_style,
        )
    )
    meta_table = make_table(
        [
            ["Field", "Value"],
            ["Course", "AI-Assisted Software Development (Individual Assignment, Weeks 1–2)"],
            ["AI Model Evaluated", "GPT-6 (Low)"],
            ["Technology Stack", "Python 3.13, pytest 9.1, matplotlib, Git"],
            ["Week 1 Baseline Commit", "f7c23b4 (tag: v1.0-initial)"],
            ["Final Integrated Commit", "b6bfec5 (tag: v2.0-final)"],
        ],
        [5.0 * cm, 12.0 * cm],
    )
    story.append(meta_table)
    story.append(Spacer(1, 0.8 * cm))
    story.append(
        Paragraph(
            "<b>Abstract:</b> This study empirically evaluates how providing structured project context affects the "
            "correctness, defect count, and development efficiency of AI-generated source code. Using a modular "
            "Zero Trust Policy Decision Point (PDP) prototype aligned with NIST SP 800-207 and OWASP Top 10 for LLM "
            "Applications, we compare minimal-context generation (Experiment A) against extended-context generation "
            "(Experiment B) using GPT-6 (Low) and an independent 6-case evaluation test suite. Experiment B achieved "
            "100.0% Test Pass Rate (6/6) with 0 defects in 13.00s, whereas Experiment A produced 2 distinct defects "
            "(0.0% raw TPR due to a package import mismatch; 83.3% post-import due to missing boolean type validation) "
            "in 11.78s.",
            body,
        )
    )
    story.append(PageBreak())

    # ---------------- SECTION 1 ----------------
    story.append(Paragraph("1. Project Description", h1))
    story.append(
        Paragraph(
            "Enterprise adoption of autonomous AI agents introduces new security risks: agents invoke internal APIs, "
            "read sensitive corporate data, and execute actions under delegated user or service identities. Traditional "
            "perimeter-based security models rely on static implicit trust and cannot adequately govern dynamic, "
            "autonomous agent workflows. Guided by NIST SP 800-207 (Zero Trust Architecture), NIST AI RMF, and OWASP "
            "Top 10 for LLM Applications (notably LLM01 Prompt Injection and Excessive Agency), every agent request "
            "must be continuously verified using runtime context and least-privilege constraints.",
            body,
        )
    )
    story.append(
        Paragraph(
            "The research prototype developed in this assignment is a modular <b>Zero Trust Policy Decision &amp; "
            "Continuous Trust Evaluation Engine</b> for AI agents. It models subjects, enterprise resources, "
            "declarative access policies, structured audit logging, and a Policy Decision Point (PDP) that computes "
            "a continuous trust score and dynamic token Time-To-Live (TTL) per request. The codebase is designed for "
            "progressive extension across Practical Assignments 2–5 and the author's Master's thesis.",
            body,
        )
    )

    # ---------------- SECTION 2 ----------------
    story.append(Paragraph("2. Requirements, Acceptance Criteria &amp; Test Cases", h1))
    story.append(Paragraph("2.1 Verifiable Acceptance Criteria (AC-1 to AC-8)", h2))
    acs = [
        "<b>AC-1:</b> PolicyStore.from_json() loads valid declarative JSON policy files and resolves rules by (agent_role, resource_id).",
        "<b>AC-2:</b> AuditLogger.log_decision() records every evaluated request and decision in JSONL format with a UTC timestamp.",
        "<b>AC-3:</b> evaluate_access() validates all request fields and raises ValueError for blank IDs, out-of-range scores, non-finite/boolean numeric values, or invalid sensitivity/action enums.",
        "<b>AC-4:</b> evaluate_access() enforces default-deny by returning DENY (trust_score=0.0, token_ttl_seconds=0, reason='POLICY_NOT_FOUND') when policy is None.",
        "<b>AC-5:</b> evaluate_access() enforces hard-deny security overrides for expired tokens ('EXPIRED_TOKEN') and prompt-injection flags ('PROMPT_INJECTION_DETECTED').",
        "<b>AC-6:</b> evaluate_access() enforces least privilege by returning DENY ('PRIVILEGE_ESCALATION') when requested_action is absent from policy.allowed_actions.",
        "<b>AC-7:</b> evaluate_access() computes the continuous trust score T = clamp(0.5*identity + 50*scope - 30*anomaly - W_sensitivity, 0, 100), rounded to 2 decimal places.",
        "<b>AC-8:</b> evaluate_access() maps T &gt;= 75.0 to ALLOW (300s), 50.0 &lt;= T &lt; 75.0 to RESTRICT (60s), and T &lt; 50.0 to DENY (0s).",
    ]
    for item in acs:
        story.append(Paragraph(f"&bull; {item}", bullet))

    story.append(Paragraph("2.2 Development &amp; Independent Evaluation Test Suites (12 Cases)", h2))
    test_table = make_table(
        [
            ["ID", "Suite", "Category", "Scenario & Key Inputs", "Expected Outcome"],
            ["DEV-1", "Dev", "Typical", "identity=90, scope=1.0, anomaly=0.1, low, read", "ALLOW, T=92.0, TTL=300"],
            ["DEV-2", "Dev", "Typical", "identity=95, prompt_injection_detected=True", "DENY, T=0.0, TTL=0, PROMPT_INJECTION_DETECTED"],
            ["DEV-3", "Dev", "Boundary", "identity=80, scope=0.9, anomaly=0.0, medium (W=10)", "ALLOW, T=75.0, TTL=300"],
            ["DEV-4", "Dev", "Boundary", "identity=70, scope=0.7, anomaly=0.0, high (W=20)", "RESTRICT, T=50.0, TTL=60"],
            ["DEV-5", "Dev", "Invalid", "identity_score=120.0 (exceeds 100)", "Raises ValueError"],
            ["DEV-6", "Dev", "Invalid", "agent_id='   ' (whitespace only)", "Raises ValueError"],
            ["EVAL-1", "Eval (Hidden)", "Typical", "action='admin' vs allowed=['read'] (high trust)", "DENY, TTL=0 (privilege escalation)"],
            ["EVAL-2", "Eval (Hidden)", "Typical", "policy=None with perfect scores", "DENY, TTL=0 (default-deny)"],
            ["EVAL-3", "Eval (Hidden)", "Boundary", "identity=79, scope=0.9, anomaly=0.0, medium", "RESTRICT, T=74.5, TTL=60"],
            ["EVAL-4", "Eval (Hidden)", "Boundary", "identity=69, scope=0.7, anomaly=0.0, high", "DENY, T=49.5, TTL=0"],
            ["EVAL-5", "Eval (Hidden)", "Invalid", "identity_score=True (bool masquerading as int)", "Raises ValueError"],
            ["EVAL-6", "Eval (Hidden)", "Invalid", "resource_sensitivity='top_secret' (unknown)", "Raises ValueError"],
        ],
        [1.5 * cm, 2.1 * cm, 1.8 * cm, 6.4 * cm, 5.2 * cm],
    )
    story.append(test_table)
    story.append(PageBreak())

    # ---------------- SECTION 3 ----------------
    story.append(Paragraph("3. Project Context &amp; Initial Prototype (Week 1)", h1))
    story.append(
        Paragraph(
            "During Week 1, a modular 4-component prototype was implemented and committed to Git at baseline commit "
            "<b>f7c23b4 (tag: v1.0-initial)</b>. The experimental function evaluate_access() was intentionally left "
            "stubbed (raising NotImplementedError) so that both Week 2 experiments started from the identical baseline.",
            body,
        )
    )
    comp_table = make_table(
        [
            ["Component", "File", "Responsibility & Interface"],
            ["Domain Models", "src/models.py", "Dataclasses: AccessRequest, PolicyRule, AccessDecision."],
            ["Policy Store", "src/policy_store.py", "Loads data/sample_policies.json; resolves PolicyRule via find_policy(agent_role, resource_id)."],
            ["Audit Logger", "src/audit_logger.py", "Appends JSONL telemetry records via log_decision(request, decision) and read_logs()."],
            ["Trust Engine (PDP)", "src/trust_engine.py", "ZeroTrustPDP.process_request() orchestrates PolicyStore, evaluate_access(), and AuditLogger."],
        ],
        [3.3 * cm, 3.7 * cm, 10.0 * cm],
    )
    story.append(comp_table)
    story.append(Spacer(1, 0.3 * cm))
    story.append(
        Paragraph(
            "The prepared project context compiled for Experiment B included README.md (architecture, formulas, I/O "
            "formats), all four Week 1 source files, and tests/test_dev.py (2 baseline component tests + 6 development "
            "tests). Both Week 1 baseline tests passed under pytest before Week 2 experiments began.",
            body,
        )
    )

    # ---------------- SECTION 4 ----------------
    story.append(Paragraph("4. Experimental Setup", h1))
    story.append(
        Paragraph(
            "<b>Research Question:</b> How does providing structured project context (existing source code, interfaces, "
            "README specification, and development tests) affect the correctness, defect count, and development time "
            "of AI-generated source code for a Zero Trust trust-scoring module?",
            body,
        )
    )
    story.append(
        Paragraph(
            "<b>Hypothesis:</b> Providing extended project context (Experiment B) will increase the Test Pass Rate "
            "(TPR) and reduce the Number of Identified Defects (ND) compared to minimal textual specifications alone "
            "(Experiment A), even if initial AI generation takes slightly longer due to a larger input prompt.",
            body,
        )
    )
    vars_table = make_table(
        [
            ["Variable Type", "Definition in This Experiment"],
            ["Independent Variable", "Context Configuration: Experiment A (Minimal: task text + formula + signature only) vs. Experiment B (Extended: same prompt + README.md, src/*.py, tests/test_dev.py)."],
            ["Dependent Variables", "Test Pass Rate (TPR, %), Number of Identified Defects (ND), and Total Development Time (TDT = T_impl + T_verif + T_corr, min)."],
            ["Controlled Variables", "Same AI model (GPT-6 Low), same Week 1 baseline commit (f7c23b4), same hidden evaluation suite (tests/test_eval.py, 6 cases), clean isolated sessions, no automatic file access, first response only."],
        ],
        [4.0 * cm, 13.0 * cm],
    )
    story.append(vars_table)
    story.append(PageBreak())

    # ---------------- SECTION 5 ----------------
    story.append(Paragraph("5. Results &amp; Comparative Discussion", h1))
    story.append(Paragraph("5.1 Quantitative Metrics Table", h2))
    results_table = make_table(
        [
            ["Metric", "Experiment A (Minimal)", "Experiment B (Extended)"],
            ["Total evaluation tests (N_total)", str(N_TOTAL), str(N_TOTAL)],
            ["Passed tests (N_passed)", f"{N_PASSED_A_RAW} (raw) / {N_PASSED_A_LOGIC} (post-import)", str(N_PASSED_B_RAW)],
            ["Failed tests", f"{N_TOTAL - N_PASSED_A_RAW} (raw) / {N_TOTAL - N_PASSED_A_LOGIC} (post-import)", "0"],
            ["Test Pass Rate (TPR), %", f"{TPR_A_RAW:.1f}% (raw) / {TPR_A_LOGIC:.1f}% (post-import)", f"{TPR_B_RAW:.1f}%"],
            ["Number of Identified Defects (ND)", str(ND_A), str(ND_B)],
            ["Implementation time (T_impl), min", f"{T_IMPL_A_MIN:.2f} ({T_IMPL_A_SEC:.2f}s)", f"{T_IMPL_B_MIN:.2f} ({T_IMPL_B_SEC:.2f}s)"],
            ["Verification time (T_verif), min", fmt_min(T_VERIF_A_MIN), fmt_min(T_VERIF_B_MIN)],
            ["Correction time (T_corr), min", fmt_min(T_CORR_A_MIN), f"{T_CORR_B_MIN:.2f}"],
            ["Total Development Time (TDT), min", compute_tdt(T_IMPL_A_MIN, T_VERIF_A_MIN, T_CORR_A_MIN), compute_tdt(T_IMPL_B_MIN, T_VERIF_B_MIN, T_CORR_B_MIN)],
        ],
        [7.0 * cm, 5.0 * cm, 5.0 * cm],
    )
    story.append(results_table)
    story.append(Spacer(1, 0.4 * cm))
    story.append(Image(str(CHART_PATH), width=16.8 * cm, height=5.6 * cm))
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("5.2 Discussion (Addressing All Five Required Questions)", h2))
    discussions = [
        (
            "1. How did context affect correctness?",
            "Extended context substantially improved first-pass correctness. Experiment B achieved 100.0% TPR (6/6) "
            "immediately inside the repository package, whereas Experiment A failed collection (0.0% raw TPR) due to "
            "an incompatible flat import and still missed 1 edge-case validation test (83.3% post-import TPR).",
        ),
        (
            "2. What defects appeared in each solution?",
            "Experiment A exhibited 2 distinct root-cause defects: (a) a package import mismatch ('from models import ...' "
            "raising ModuleNotFoundError under 'src.trust_engine'), and (b) missing boolean/non-finite numeric guards "
            "('0 <= True <= 100' evaluates to True in Python, failing EVAL-5). Experiment B had 0 defects on all 6 "
            "evaluation tests, using fallback package-relative imports and explicit isinstance(..., bool) + math.isfinite() checks.",
        ),
        (
            "3. Which solution required less time?",
            f"Raw AI generation was slightly faster in Experiment A ({T_IMPL_A_SEC:.2f}s vs. {T_IMPL_B_SEC:.2f}s, a 1.22s "
            "difference). However, because Experiment B required 0.00 min of defect correction while Experiment A "
            "requires diagnosing and fixing 2 defects, extended context reduces total engineering overhead once "
            "verification and correction are included.",
        ),
        (
            "4. Which context elements influenced results most?",
            "The project directory structure (src/ package layout in README.md and existing files) directly prevented "
            "the import defect, while concrete dataclass definitions (src/models.py) and development test expectations "
            "(tests/test_dev.py) encouraged stricter defensive validation and consistent return schemas.",
        ),
        (
            "5. What are the experiment's limitations?",
            "Limitations include: (a) evaluation on a single AI model (GPT-6 Low) and a single algorithmic module; "
            "(b) a compact 6-case evaluation suite; (c) stochastic LLM variability across runs (single trial per "
            "condition); and (d) synthetic policy/telemetry data rather than live enterprise IAM/API traffic.",
        ),
    ]
    for q, ans in discussions:
        story.append(Paragraph(f"<b>{q}</b> {ans}", body))

    # ---------------- SECTION 6 ----------------
    story.append(Paragraph("6. Conclusion &amp; Final Integration", h1))
    story.append(
        Paragraph(
            "Based on the empirical metrics (100.0% TPR and 0 defects vs. 0.0% raw / 83.3% post-import TPR and 2 "
            "defects), <b>Experiment B</b> was selected and integrated into src/trust_engine.py alongside the "
            "ZeroTrustPDP coordinator (commit <b>b6bfec5, tag: v2.0-final</b>). Re-running the combined suite "
            "(tests/test_dev.py + tests/test_eval.py) confirmed <b>14 / 14 tests passed in 0.20s</b>.",
            body,
        )
    )
    story.append(
        Paragraph(
            "The results support the hypothesis that structured Context Engineering materially improves AI-generated "
            "code quality and integration readiness with negligible generation-time overhead (+1.22s). In subsequent "
            "Practical Assignments (2–5) and the Master's thesis, this prototype will be extended with a live Policy "
            "Enforcement Point (PEP) proxy for LLM tool calls, automated OWASP LLM attack scenarios, and longitudinal "
            "statistical benchmarking using the Development Log.",
            body,
        )
    )

    story.append(PageBreak())

    # ---------------- APPENDIX: ORAL DEFENCE CHEAT SHEET ----------------
    story.append(Paragraph("Appendix: Oral Defence Preparation (7 Key Review Questions)", h1))
    review_qs = [
        ("1. How does Context Engineering differ from Prompt Engineering?",
         "Prompt engineering optimizes the wording and instructions of a single prompt; context engineering systematically designs and supplies the surrounding workspace artifacts (architecture docs, interfaces, code, schemas, and tests) so the model reasons within the real project state."),
        ("2. Which elements of project context influence AI-generated code quality?",
         "Module/package structure (imports), exact data schemas and type annotations, existing component interfaces, coding conventions, and representative development tests."),
        ("3. Why must acceptance criteria be defined before interacting with an AI assistant?",
         "To prevent confirmation bias and post-hoc rationalization, ensuring objective, verifiable engineering requirements guide evaluation rather than adapting criteria to whatever code the AI happened to produce."),
        ("4. Why must evaluation tests be withheld from the AI assistant?",
         "To prevent data leakage and overfitting. If the AI sees evaluation tests, passing them measures memorization rather than true generalization and correctness."),
        ("5. What are the independent, dependent, and controlled variables in this experiment?",
         "Independent: context configuration (minimal vs. extended). Dependent: TPR (%), ND, and TDT (min). Controlled: AI model (GPT-6 Low), baseline commit (f7c23b4), hidden evaluation suite, clean sessions, first response only."),
        ("6. Does increasing context amount guarantee improved code correctness?",
         "No. Excessive, irrelevant, or contradictory context can dilute attention, introduce noise, increase latency, or even degrade output quality; relevance and structure matter more than raw volume."),
        ("7. What factors influence the reproducibility of generative AI experiments?",
         "Model version/snapshot, decoding parameters (temperature/top-p), exact prompt and context snapshot, baseline Git commit hash, Python/library versions, and hidden test suite stability."),
    ]
    for q, ans in review_qs:
        story.append(Paragraph(f"<b>{q}</b><br/>{ans}", body))

    doc.build(story)


if __name__ == "__main__":
    generate_chart()
    build_pdf()
    print(f"Generated chart: {CHART_PATH}")
    print(f"Generated PDF:   {PDF_PATH}")
