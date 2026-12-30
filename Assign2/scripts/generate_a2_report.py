"""Generate Practical Assignment 2 Architecture Diagram (PNG) and PDF Report.

Run: python scripts/generate_a2_report.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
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
DIAGRAM_PATH = DOCS / "a2_architecture_diagram.png"
PDF_PATH = DOCS / "Practical_Assignment_2_Report.pdf"


def generate_architecture_diagram() -> None:
    """Draw a clean architecture diagram with components, data flows, and trust boundaries."""
    fig, ax = plt.subplots(figsize=(12.0, 6.2), dpi=220)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6.4)
    ax.axis("off")

    ax.text(
        6.0,
        6.12,
        "ZeroTrustPolicyGateway — Option B Layered Architecture & Trust Boundaries",
        ha="center",
        va="center",
        fontsize=12.5,
        fontweight="bold",
        color="#1b2a4a",
    )

    def draw_box(x, y, w, h, title, subtitle, fc, ec, title_color="#1b2a4a"):
        box = mpatches.FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.06,rounding_size=0.12",
            facecolor=fc,
            edgecolor=ec,
            linewidth=1.5,
        )
        ax.add_patch(box)
        ax.text(
            x + w / 2,
            y + h * 0.64,
            title,
            ha="center",
            va="center",
            fontsize=9.2,
            fontweight="bold",
            color=title_color,
        )
        ax.text(
            x + w / 2,
            y + h * 0.28,
            subtitle,
            ha="center",
            va="center",
            fontsize=7.6,
            color="#333333",
        )

    def draw_boundary(x, y, w, h, label, ec="#c62828", fc="#fff5f5"):
        tb = mpatches.FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.04,rounding_size=0.12",
            facecolor=fc,
            edgecolor=ec,
            linewidth=1.6,
            linestyle="--",
        )
        ax.add_patch(tb)
        ax.text(
            x + 0.12,
            y + h - 0.18,
            label,
            ha="left",
            va="center",
            fontsize=7.8,
            fontweight="bold",
            color=ec,
        )

    def arrow(x1, y1, x2, y2, label="", lx=None, ly=None, color="#1b2a4a"):
        ax.annotate(
            "",
            xy=(x2, y2),
            xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>", color=color, lw=1.4, shrinkA=2, shrinkB=2),
        )
        if label:
            mx = (x1 + x2) / 2 if lx is None else lx
            my = (y1 + y2) / 2 + 0.14 if ly is None else ly
            ax.text(
                mx,
                my,
                label,
                ha="center",
                va="center",
                fontsize=7.0,
                color="#1b2a4a",
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.88),
            )

    # External Input Sources (Left)
    draw_box(0.2, 4.15, 2.2, 1.1, "External AI Agent", "Untrusted Runtime\n(Input Source)", "#f3e5f5", "#6a1b9a", "#4a148c")
    draw_box(0.2, 1.15, 2.2, 1.1, "External Policy JSON", "data/gateway_policies.json\n(Config Source)", "#fff3e0", "#e65100", "#bf360c")

    # Trust Boundary 1 & 2 (Center-Left)
    draw_boundary(3.05, 3.8, 2.55, 1.8, "Trust Boundary 1 (TB-1: Untrusted Input)")
    draw_box(3.25, 4.05, 2.15, 1.15, "RequestValidator", "src/request_validator.py\nSchema, Type, Range Checks", "#ffffff", "#c62828")

    draw_boundary(3.05, 0.8, 2.55, 1.8, "Trust Boundary 2 (TB-2: External Policy)")
    draw_box(3.25, 1.05, 2.15, 1.15, "PolicyResolver", "src/policy_resolver.py\nValidation & Intersection", "#ffffff", "#c62828")

    # Trusted Zero Trust Core (Center-Right)
    draw_boundary(6.2, 0.55, 2.95, 5.15, "Trusted Zero Trust Core", ec="#1565c0", fc="#f0f6fc")
    draw_box(6.45, 3.8, 2.45, 1.25, "ZeroTrustGateway", "src/gateway.py\nPipeline Orchestrator", "#ffffff", "#1565c0")
    draw_box(6.45, 2.25, 2.45, 1.1, "TrustEngine (PDP)", "src/trust_engine.py (A1)\nHard-Deny & Score T", "#e8f5e9", "#2e7d32", "#1b5e20")
    draw_box(6.45, 0.8, 2.45, 1.05, "AuditLogger", "src/audit_logger.py\nJSONL Telemetry Writer", "#e3f2fd", "#1565c0")

    # Output Recipients (Right)
    draw_box(9.7, 3.9, 2.1, 1.1, "Enterprise API / PEP", "Enforcement Caller\n(Output Recipient)", "#e8f5e9", "#2e7d32", "#1b5e20")
    draw_box(9.7, 0.8, 2.1, 1.05, "Audit Log / SIEM", "JSONL Security Trail\n(Output Recipient)", "#eceff1", "#455a64", "#263238")

    # Data Flow Arrows
    arrow(2.4, 4.7, 3.25, 4.7, "raw_request\n(untrusted dict)", lx=2.82, ly=5.02)
    arrow(5.4, 4.55, 6.45, 4.55, "AccessRequest /\nValidationError", lx=5.92, ly=4.88)
    arrow(2.4, 1.65, 3.25, 1.65, "JSON rules", lx=2.82, ly=1.92)
    arrow(5.4, 1.8, 6.45, 4.15, "ResolvedPolicy\n(least-privilege)", lx=5.82, ly=2.85)
    arrow(7.35, 3.8, 7.35, 3.35, "req + policy", lx=6.88, ly=3.58)
    arrow(8.05, 3.35, 8.05, 3.8, "Decision", lx=8.52, ly=3.58)
    arrow(7.68, 3.8, 7.68, 1.85, "", color="#1565c0")
    ax.text(
        7.68,
        2.03,
        "audit event (all)",
        ha="center",
        va="center",
        fontsize=6.7,
        color="#1565c0",
        bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.9),
    )
    arrow(8.9, 4.45, 9.7, 4.45, "GatewayResponse", lx=9.3, ly=4.72)
    arrow(8.9, 1.32, 9.7, 1.32, "JSONL record", lx=9.3, ly=1.58)

    plt.tight_layout()
    fig.savefig(DIAGRAM_PATH, bbox_inches="tight")
    plt.close(fig)


def build_pdf() -> None:
    """Build the 6-section Practical Assignment 2 PDF report + Defense Appendix."""
    doc = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=A4,
        leftMargin=2.0 * cm,
        rightMargin=2.0 * cm,
        topMargin=1.9 * cm,
        bottomMargin=1.9 * cm,
        title="Practical Assignment 2 — Specification-Driven Software Development",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleA2",
        parent=styles["Title"],
        fontSize=19,
        leading=24,
        spaceAfter=10,
        textColor=colors.HexColor("#1b2a4a"),
    )
    subtitle_style = ParagraphStyle(
        "SubA2",
        parent=styles["Normal"],
        fontSize=11.5,
        leading=15,
        spaceAfter=16,
        textColor=colors.HexColor("#44546a"),
    )
    h1 = ParagraphStyle(
        "H1A2",
        parent=styles["Heading1"],
        fontSize=13.5,
        leading=17,
        spaceBefore=12,
        spaceAfter=5,
        textColor=colors.HexColor("#1b2a4a"),
    )
    h2 = ParagraphStyle(
        "H2A2",
        parent=styles["Heading2"],
        fontSize=11,
        leading=14,
        spaceBefore=8,
        spaceAfter=4,
        textColor=colors.HexColor("#2c4a70"),
    )
    body = ParagraphStyle("BodyA2", parent=styles["Normal"], fontSize=9.7, leading=13.5, spaceAfter=5)
    bullet = ParagraphStyle("BulletA2", parent=body, leftIndent=14, bulletIndent=6, spaceAfter=3.5)
    cell = ParagraphStyle("CellA2", parent=styles["Normal"], fontSize=8.3, leading=10.8)
    header_cell = ParagraphStyle("HCellA2", parent=cell, textColor=colors.white)

    def make_table(data: list[list[str]], col_widths: list[float]) -> Table:
        wrapped = [
            [Paragraph(f"<b>{c}</b>", header_cell) if r == 0 else Paragraph(c, cell) for c in row]
            for r, row in enumerate(data)
        ]
        tbl = Table(wrapped, colWidths=col_widths, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1b2a4a")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#c5cdd8")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f7fa")]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5.5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5.5),
                ]
            )
        )
        return tbl

    story = []

    # ---------------- TITLE PAGE ----------------
    story.append(Spacer(1, 1.4 * cm))
    story.append(
        Paragraph(
            "Practical Assignment 2:<br/>Specification-Driven Software Development",
            title_style,
        )
    )
    story.append(
        Paragraph(
            "Architecture Design, Threat Modeling, and Implementation of the Research Module:<br/>"
            "<b>ZeroTrustPolicyGateway</b> (Request Enforcement &amp; Multi-Policy Conflict Resolution)<br/>"
            "<i>Master's Thesis: Zero Trust Architecture for Secure Interaction of AI Agents with Enterprise Systems</i>",
            subtitle_style,
        )
    )
    story.append(
        make_table(
            [
                ["Parameter", "Details"],
                ["Course & Term", "AI-Assisted Software Development (Weeks 3–4, Individual Assignment)"],
                ["Research Module", "ZeroTrustPolicyGateway (PEP Intake, Policy Resolver, PDP Delegation, Audit)"],
                ["Environment", "Python 3.13.1, pytest 9.1.1, matplotlib, reportlab, Git"],
                ["Assignment 1 Baseline", "tag v2.0-final (commit b6bfec5) — 14/14 tests passing"],
                ["Assignment 2 Verification", "23/23 tests passing in 0.38s (14 A1 + 9 A2 acceptance & security checks)"],
            ],
            [5.0 * cm, 12.0 * cm],
        )
    )
    story.append(Spacer(1, 0.7 * cm))
    story.append(
        Paragraph(
            "<b>Executive Summary:</b> Continuing the Zero Trust AI-agent access control prototype from Practical "
            "Assignment 1, this assignment addresses three verified gaps discovered in the prototype: unused "
            "max_sensitivity constraints, order-dependent first-match policy lookup, and unlogged malformed external "
            "requests. Using specification-driven development and AI-assisted requirement clarification, we formulated "
            "8 testable acceptance criteria (AC-01 to AC-08), compared two architecture options in an Architecture "
            "Decision Record (ADR-001), selected a Layered Pipeline Architecture (Option B), mapped two explicit trust "
            "boundaries in a threat model (T-1 to T-4 with security controls SC-1 to SC-4), and verified full compliance "
            "through automated testing (23/23 passed, zero regressions).",
            body,
        )
    )
    story.append(PageBreak())

    # ---------------- SECTION 1 ----------------
    story.append(Paragraph("1. Project and Module Description", h1))
    story.append(
        Paragraph(
            "<b>Project Objective:</b> Design and validate a modular Zero Trust Architecture (NIST SP 800-207, NIST AI "
            "RMF, OWASP Top 10 for LLM Applications) governing autonomous AI agents interacting with enterprise APIs "
            "and sensitive data.",
            body,
        )
    )
    story.append(
        Paragraph(
            "<b>Observation from Practical Assignment 1:</b> Analysis of the Assignment 1 prototype (commit b6bfec5) "
            "and its experimental test results revealed three concrete engineering gaps:",
            body,
        )
    )
    obs = [
        "<b>Unused max_sensitivity cap:</b> PolicyRule defined max_sensitivity (e.g., POL-001 limits support_agent on crm_customers to 'medium'), yet evaluate_access() never enforced this ceiling. A support_agent requesting 'critical' data with high trust scores received RESTRICT instead of hard DENY.",
        "<b>Order-dependent policy lookup:</b> PolicyStore.find_policy() returned only the first matching policy rule. When two policies overlap on (agent_role, resource_id), reordering the JSON policy file changed the access decision.",
        "<b>Unlogged malformed external requests:</b> Assignment 1 Experiment A showed that untrusted inputs (e.g., identity_score=True, a bool masquerading as int) can bypass naive checks, and invalid requests raised ValueError without writing an audit event.",
    ]
    for item in obs:
        story.append(Paragraph(f"&bull; {item}", bullet))
    story.append(
        Paragraph(
            "<b>Module Purpose (ZeroTrustPolicyGateway):</b> Sit directly in front of the Assignment 1 PDP "
            "(evaluate_access) to enforce strict input validation at Trust Boundary 1, validate and resolve overlapping "
            "policies deterministically at Trust Boundary 2, enforce max_sensitivity, and guarantee JSONL audit logging "
            "for all valid and rejected requests.",
            body,
        )
    )

    # ---------------- SECTION 2 ----------------
    story.append(Paragraph("2. Specification and Acceptance Criteria", h1))
    story.append(Paragraph("2.1 Inputs, Outputs, and Requirements", h2))
    story.append(
        Paragraph(
            "<b>Inputs:</b> (1) raw_request: untrusted dict/JSON payload from an external AI agent runtime; "
            "(2) external JSON policy file (data/gateway_policies.json). "
            "<b>Outputs:</b> (1) GatewayResponse(decision, trust_score, token_ttl_seconds, matched_policy_ids, reasons, "
            "audit_logged); (2) persistent JSONL audit record via AuditLogger.",
            body,
        )
    )
    reqs = [
        "<b>FR-1 (Payload Validation):</b> Validate required fields, types (rejecting bool as int/float and NaN/inf), ranges, and enums; return fail-closed DENY ('INVALID_REQUEST') on failure.",
        "<b>FR-2 (Policy Schema Validation):</b> Strictly validate every external policy rule on load; raise PolicyValidationError rather than silently skipping broken records.",
        "<b>FR-3 (Multi-Policy Conflict Resolution):</b> Resolve all matching rules for (agent_role, resource_id) via Least-Privilege Intersection (intersection of allowed_actions, minimum max_sensitivity rank, sorted matched_policy_ids).",
        "<b>FR-4 (Sensitivity Cap Enforcement):</b> Enforce resource_sensitivity &lt;= effective max_sensitivity; deny violations with 'SENSITIVITY_EXCEEDED'.",
        "<b>FR-5 &amp; FR-6 (PDP Delegation &amp; Audit):</b> Delegate trust scoring to Assignment 1 evaluate_access() and guarantee audit logging on every request including INVALID_REQUEST.",
        "<b>NFR-1 / NFR-2 / NFR-3:</b> Deterministic order-independent reproducibility; fail-closed security on ambiguity/error; 100% backward compatibility with all 14 Assignment 1 tests.",
    ]
    for item in reqs:
        story.append(Paragraph(f"&bull; {item}", bullet))

    story.append(Paragraph("2.2 AI-Assisted Requirement Clarification (Stage 2)", h2))
    story.append(
        Paragraph(
            "<i>AI Prompt:</i> \"ZeroTrustPolicyGateway receives an untrusted request dict and policy list. Draft "
            "requirements say: (1) resolve matching policies, (2) enforce max_sensitivity, (3) reject invalid requests "
            "and log all attempts. Give concrete input examples where these could be interpreted differently.\"",
            body,
        )
    )
    story.append(
        make_table(
            [
                ["Original Draft Statement", "Ambiguity / Concrete Example", "Clarified Requirement"],
                [
                    "Resolve matching policies for the agent and resource.",
                    "POL-A allows ['read','write'] (high) while POL-B allows ['read'] (medium) for (devops_agent, ci_pipeline). First-match vs union vs intersection?",
                    "Use Least-Privilege Intersection: allowed_actions=['read'], max_sensitivity='medium', sorted matched_policy_ids=['POL-A','POL-B'].",
                ],
                [
                    "Enforce max_sensitivity.",
                    "Request has BOTH prompt_injection_detected=True AND resource_sensitivity='critical' > 'medium'. Which reason takes precedence?",
                    "Deterministic precedence: INVALID_REQUEST -> POLICY_NOT_FOUND -> EXPIRED_TOKEN -> PROMPT_INJECTION_DETECTED -> SENSITIVITY_EXCEEDED -> PRIVILEGE_ESCALATION.",
                ],
                [
                    "Reject invalid requests and log all access attempts.",
                    "If identity_score=True or agent_id is missing, should handle_request() raise an unhandled exception (skipping audit) or return DENY?",
                    "Catch RequestValidationError, write an INVALID_REQUEST JSONL audit entry (using 'unknown' for missing IDs), and return fail-closed DENY.",
                ],
            ],
            [3.8 * cm, 6.4 * cm, 6.8 * cm],
        )
    )
    story.append(PageBreak())

    story.append(Paragraph("2.3 Testable Acceptance Criteria (AC-01 to AC-08)", h2))
    story.append(
        make_table(
            [
                ["ID", "Category", "Input / Condition", "Expected Observable Result"],
                ["AC-01", "Normal", "Valid support_agent read on low crm_customers (T=92.0) against POL-001", "ALLOW, T=92.0, TTL=300, matched=['POL-001'], 1 audit entry"],
                ["AC-02", "A1 Gap Fix", "support_agent read on 'critical' crm_customers (POL-001 max='medium')", "DENY, T=0.0, TTL=0, 'SENSITIVITY_EXCEEDED', audit logged"],
                ["AC-03", "Conflict", "devops_agent requests 'write' on ci_pipeline with POL-A (r/w) & POL-B (r)", "DENY, 'PRIVILEGE_ESCALATION', matched=['POL-A','POL-B']"],
                ["AC-04", "NFR-1 Reprod.", "Same request with policy file in [POL-A, POL-B] vs [POL-B, POL-A] order", "Identical GatewayResponse (order-independent)"],
                ["AC-05", "Boundary", "resource_sensitivity == max_sensitivity ('medium') and T=75.0", "ALLOW, T=75.0, TTL=300"],
                ["AC-06", "Invalid (TB-1)", "raw_request has identity_score=True, NaN, or missing agent_id", "Fail-closed DENY, reasons[0]='INVALID_REQUEST', audit_logged=True"],
                ["AC-07", "Invalid (TB-2)", "Policy JSON omits allowed_actions or uses max_sensitivity='top_secret'", "PolicyResolver.from_json() raises PolicyValidationError"],
                ["AC-08", "Fail-Closed", "Valid request for unmatched (guest_agent, erp_ledger)", "DENY, matched=[], 'POLICY_NOT_FOUND', audit logged"],
            ],
            [1.4 * cm, 2.2 * cm, 6.7 * cm, 6.7 * cm],
        )
    )

    # ---------------- SECTION 3 ----------------
    story.append(Paragraph("3. Architecture Decision (ADR-001)", h1))
    story.append(
        Paragraph(
            "Two feasible architectures were evaluated for ZeroTrustPolicyGateway: <b>Option A (Monolithic Gateway)</b> "
            "— combining validation, policy loading/intersection, trust scoring, and audit logging in one class — versus "
            "<b>Option B (Layered Pipeline Architecture)</b> — separating RequestValidator (TB-1), PolicyResolver (TB-2), "
            "TrustEngine PDP (Assignment 1), and AuditLogger under a thin ZeroTrustGateway orchestrator.",
            body,
        )
    )
    story.append(
        make_table(
            [
                ["Comparison Criterion", "Option A: Monolithic Gateway", "Option B: Layered Pipeline (Selected)"],
                ["Independent verification of policy conflict rules", "Requires full gateway setup, request dicts, and audit files to test intersection.", "PolicyResolver can be unit-tested directly on small policy lists independent of PDP/IO."],
                ["Threat isolation at Trust Boundaries", "Untrusted input parsing shares state with scoring logic, increasing blast radius.", "Dedicated validators isolate TB-1 (RequestValidator) and TB-2 (PolicyResolver) before PDP."],
                ["Extensibility (Assignments 3–5 & Thesis)", "Adding HTTP/gRPC or YAML/OPA adapters requires editing the core scoring class.", "New input/policy adapters plug into Validator/Resolver without touching trust_engine.py."],
                ["Assignment 1 backward compatibility", "Risk of duplicating or diverging from evaluate_access().", "Reuses src/trust_engine.py and src/models.py unchanged (14/14 A1 tests intact)."],
                ["Implementation effort", "Lower boilerplate (1 file).", "Moderate: 5 focused files + explicit dataclasses (ResolvedPolicy, GatewayResponse)."],
            ],
            [4.0 * cm, 6.2 * cm, 6.8 * cm],
        )
    )
    story.append(Spacer(1, 0.25 * cm))
    story.append(
        Paragraph(
            "<b>Decision &amp; Consequences:</b> <b>Option B</b> was selected because enforcing two distinct trust "
            "boundaries and supporting future thesis extensions outweigh the modest boilerplate overhead. "
            "<i>Accepted limitation:</i> components execute synchronously in-process rather than as isolated network "
            "microservices. <i>Reversal condition:</i> Option A would be preferable only for a throwaway single-format "
            "CLI script with no extensibility or boundary-isolation requirements.",
            body,
        )
    )
    story.append(Spacer(1, 0.2 * cm))
    story.append(Image(str(DIAGRAM_PATH), width=16.8 * cm, height=8.7 * cm))
    story.append(PageBreak())

    # ---------------- SECTION 4 ----------------
    story.append(Paragraph("4. Threat Model", h1))
    story.append(
        Paragraph(
            "Using the architecture diagram's data flows and two trust boundaries (TB-1: Untrusted AI Agent Runtime; "
            "TB-2: External Policy Configuration), four concrete threats were identified and linked to affected "
            "components and verifiable security controls (SC-1 to SC-4). Security control SC-3 is retained for reuse "
            "in Practical Assignment 5.",
            body,
        )
    )
    story.append(
        make_table(
            [
                ["ID", "Threat", "Affected Component", "Possible Consequence", "Security Control & Verification"],
                [
                    "T-1",
                    "Type-confusion & malformed request injection (identity_score=True, NaN, missing fields)",
                    "TB-1 -> RequestValidator (src/request_validator.py)",
                    "Bypasses naive range checks (as seen in A1 Exp. A), crashes PDP, or grants unintended access.",
                    "SC-1: Strict type (not bool), math.isfinite(), range & enum validation; fail-closed DENY. Verified by test_ac06.",
                ],
                [
                    "T-2",
                    "Corrupted or incomplete external policy JSON (missing allowed_actions, unknown sensitivity)",
                    "TB-2 -> PolicyResolver (src/policy_resolver.py)",
                    "Silent skipping of rules leads to unintended privilege grants or silent denial of service.",
                    "SC-2: Strict schema validation in PolicyResolver.from_json(); raises PolicyValidationError. Verified by test_ac07.",
                ],
                [
                    "T-3",
                    "Privilege escalation via conflicting/reordered policies or max_sensitivity bypass",
                    "Core -> PolicyResolver & ZeroTrustGateway",
                    "First-match lookup lets permissive rules shadow restrictive rules; high-sensitivity data exposed.",
                    "SC-3: Deterministic Least-Privilege Intersection + sensitivity cap (SENSITIVITY_EXCEEDED). Verified by test_ac02, test_ac03, test_ac04.",
                ],
                [
                    "T-4",
                    "Audit log evasion via repeated malformed probing payloads",
                    "Core -> ZeroTrustGateway & AuditLogger",
                    "Attackers fuzz the gateway without leaving forensic traces in the SIEM/audit trail.",
                    "SC-4: Catch RequestValidationError and log INVALID_REQUEST via AuditLogger.log_invalid_request(). Verified by test_ac06.",
                ],
            ],
            [1.0 * cm, 3.6 * cm, 3.0 * cm, 3.7 * cm, 5.7 * cm],
        )
    )

    # ---------------- SECTION 5 ----------------
    story.append(Paragraph("5. Implementation and Verification", h1))
    story.append(Paragraph("5.1 Architecture-to-Code Mapping", h2))
    story.append(
        make_table(
            [
                ["Diagram Component", "Python Source File", "Key Classes / Functions"],
                ["RequestValidator (TB-1)", "src/request_validator.py", "RequestValidator.validate(), RequestValidationError"],
                ["PolicyResolver (TB-2)", "src/policy_resolver.py", "PolicyResolver.from_json(), resolve(), exceeds_sensitivity(), PolicyValidationError"],
                ["TrustEngine (PDP)", "src/trust_engine.py", "evaluate_access() (reused unchanged from Assignment 1)"],
                ["AuditLogger", "src/audit_logger.py", "log_decision(), log_invalid_request(), read_logs()"],
                ["ZeroTrustGateway", "src/gateway.py", "ZeroTrustGateway.handle_request(), GatewayResponse"],
            ],
            [3.8 * cm, 4.4 * cm, 8.8 * cm],
        )
    )

    story.append(Paragraph("5.2 Verification Results (pytest tests/ -v — 23/23 PASSED in 0.38s)", h2))
    story.append(
        make_table(
            [
                ["Check", "Test Function (tests/test_gateway_a2.py)", "Actual Observed Output", "Status"],
                ["AC-01", "test_ac01_valid_single_policy_allow", "ALLOW, T=92.0, TTL=300, matched=['POL-001'], 1 log", "PASS"],
                ["AC-02 / SC-3", "test_ac02_sensitivity_cap_violation", "DENY, T=0.0, TTL=0, ['SENSITIVITY_EXCEEDED'], 1 log", "PASS"],
                ["AC-03 / SC-3", "test_ac03_multi_policy_intersection", "DENY, ['PRIVILEGE_ESCALATION'], matched=['POL-A','POL-B']", "PASS"],
                ["AC-04 / NFR-1", "test_ac04_order_independent_reproducibility", "Exact equality across normal & reversed JSON order", "PASS"],
                ["AC-05", "test_ac05_boundary_sensitivity_match", "ALLOW, T=75.0, TTL=300 at exact medium boundary", "PASS"],
                ["AC-06 / SC-1,4", "test_ac06_malformed_and_type_confused_requests", "All 3 bad payloads -> DENY, INVALID_REQUEST, 3 logs", "PASS"],
                ["AC-07 / SC-2", "test_ac07_corrupted_policy_file_rejected", "PolicyValidationError raised for missing field & bad enum", "PASS"],
                ["AC-08", "test_ac08_missing_policy_default_deny", "DENY, matched=[], ['POLICY_NOT_FOUND'], 1 log", "PASS"],
                ["Precedence", "test_precedence_prompt_injection_before_sensitivity", "DENY with PROMPT_INJECTION_DETECTED before sensitivity", "PASS"],
                ["A1 Regression", "tests/test_dev.py + tests/test_eval.py (14 tests)", "14/14 Assignment 1 tests passed unchanged", "PASS"],
            ],
            [2.1 * cm, 6.2 * cm, 6.9 * cm, 1.8 * cm],
        )
    )
    story.append(Spacer(1, 0.2 * cm))
    story.append(
        Paragraph(
            "<b>Defects &amp; Reproduction:</b> No runtime defects were encountered during verification because all "
            "three key ambiguities (policy intersection, hard-deny precedence, and invalid-request audit logging) were "
            "resolved during Stage 2 before implementation. To reproduce: run <i>python -m pytest tests/ -v</i> and "
            "<i>python -m src.demo_gateway</i> (documented in README.md).",
            body,
        )
    )

    # ---------------- SECTION 6 ----------------
    story.append(Paragraph("6. Conclusions", h1))
    story.append(
        Paragraph(
            "All functional requirements (FR-1 to FR-6), non-functional requirements (NFR-1 to NFR-3), acceptance "
            "criteria (AC-01 to AC-08), and threat-model security controls (SC-1 to SC-4) were verified with "
            "<b>23/23 passing automated tests</b> and zero regressions on Practical Assignment 1. Separating untrusted "
            "intake (RequestValidator) and policy resolution (PolicyResolver) from the Assignment 1 PDP directly "
            "demonstrated how security and reproducibility requirements shape a clean layered architecture.",
            body,
        )
    )
    story.append(
        Paragraph(
            "<b>Remaining Limitations &amp; Next Steps:</b> (1) Policy files are loaded locally in-process rather than "
            "signed/fetched over mTLS from a central Policy Administration Point (PAP); (2) JSONL audit logs are "
            "append-only local files without cryptographic hash chaining; (3) anomaly_score and "
            "prompt_injection_detected are currently supplied as structured inputs rather than computed by live "
            "detectors. These limitations form the roadmap for Practical Assignments 3–5 and the Master's thesis.",
            body,
        )
    )
    story.append(PageBreak())

    # ---------------- APPENDIX: ORAL DEFENSE ----------------
    story.append(Paragraph("Appendix: Individual Defense Guide (7–10 Min) &amp; 7 Review Questions", h1))
    story.append(
        Paragraph(
            "<b>Live Defense Walkthrough:</b> Run <i>python -m src.demo_gateway</i> and <i>python -m pytest tests/test_gateway_a2.py -v</i>. "
            "Trace AC-02 (support_agent requesting 'critical' data) or AC-03 (devops_agent 'write' under conflicting POL-A/POL-B) "
            "from untrusted input -> TB-1 RequestValidator -> TB-2 PolicyResolver -> PDP -> AuditLogger.",
            body,
        )
    )
    review_qs = [
        ("1. How did the prototype test results help you define the module requirements?",
         "Assignment 1 revealed three real gaps: max_sensitivity was never enforced, PolicyStore used order-dependent first-match lookup, and Experiment A showed bool-as-int type confusion while invalid requests bypassed audit logging."),
        ("2. What is the difference between a requirement and an acceptance criterion? Give an example.",
         "A requirement states a general capability (e.g., FR-3: resolve overlapping policies via least-privilege intersection). An acceptance criterion defines a concrete, observable pass/fail check (e.g., AC-03: POL-A ['read','write'] + POL-B ['read'] must deny 'write' with 'PRIVILEGE_ESCALATION' and matched_policy_ids=['POL-A','POL-B'])."),
        ("3. Which concrete example helped you identify an ambiguity in a requirement?",
         "Two overlapping policies for (devops_agent, ci_pipeline) — POL-A allowing ['read','write'] (high) and POL-B allowing ['read'] (medium) — exposed the ambiguity between first-match, union, and intersection, leading to deterministic Least-Privilege Intersection."),
        ("4. Under what change in project conditions would the other architecture option become preferable?",
         "Option A (monolithic) would become preferable if the tool were a one-off CLI script with a single fixed policy format, no future assignments/thesis extensions, and no need to test boundary validators independently."),
        ("5. Where is a trust boundary in your module, and what data crosses it?",
         "TB-1 sits between the untrusted AI Agent Runtime and RequestValidator (crossed by raw_request dict); TB-2 sits between the external JSON policy file and PolicyResolver (crossed by unvalidated JSON policy rules)."),
        ("6. How can you verify that a security control works in the implemented module?",
         "By supplying adversarial inputs that trigger the threat and asserting the fail-closed response: e.g., test_ac06 sends identity_score=True and NaN (verifying SC-1 DENY + SC-4 audit log); test_ac07 supplies a corrupted policy JSON (verifying SC-2 PolicyValidationError)."),
        ("7. Which results demonstrate compliance with the specification, and what limitations did verification reveal?",
         "23/23 pytest checks pass in 0.38s (9 Assignment 2 checks covering AC-01..AC-08 + precedence, plus 14 Assignment 1 regression tests). Remaining limitations include local unsigned policy files, in-process execution, and synthetic anomaly/injection flags."),
    ]
    for q, ans in review_qs:
        story.append(Paragraph(f"<b>{q}</b><br/>{ans}", body))

    doc.build(story)


if __name__ == "__main__":
    generate_architecture_diagram()
    build_pdf()
    print(f"Generated diagram: {DIAGRAM_PATH}")
    print(f"Generated PDF:     {PDF_PATH}")
