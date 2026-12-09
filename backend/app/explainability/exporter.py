import io
from typing import Dict, Any
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


def generate_pdf_report(report_data: Dict[str, Any]) -> bytes:
    """
    Renders a structured PDF evaluation report for a completed Mapan assessment
    using ReportLab (fulfilling PRD FR7 exportability).
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=40, bottomMargin=40, leftMargin=45, rightMargin=45)
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "MapanTitle", parent=styles["Title"], fontSize=18, textColor=colors.HexColor("#1E3A8A"), spaceAfter=6
    )
    heading_style = ParagraphStyle(
        "MapanHeading", parent=styles["Heading2"], fontSize=13, textColor=colors.HexColor("#312E81"), spaceBefore=12, spaceAfter=6
    )
    body_style = ParagraphStyle(
        "MapanBody", parent=styles["Normal"], fontSize=10, leading=14, spaceAfter=6
    )

    elements = []
    elements.append(Paragraph("Project Mapan: Occupational Fit Evaluation Report", title_style))
    demo = report_data.get("demographics", {})
    elements.append(Paragraph(
        f"<b>Candidate:</b> {report_data.get('candidate_name', 'Candidate')} &nbsp;&nbsp;|&nbsp;&nbsp; "
        f"<b>Age/Gender/Region:</b> {demo.get('age', 'N/A')} / {demo.get('gender', 'N/A')} / {demo.get('region', 'N/A')}<br/>"
        f"<b>Assessment ID:</b> {report_data.get('assessment_id', 'N/A')} &nbsp;&nbsp;|&nbsp;&nbsp; "
        f"<b>Domain:</b> {str(report_data.get('domain_variant', 'corporate')).title()} &nbsp;&nbsp;|&nbsp;&nbsp; "
        f"<b>Status:</b> {report_data.get('status', 'completed')}",
        body_style,
    ))
    elements.append(Paragraph(
        "<i>Decision-Support Notice: This report is decision-support evidence only and does not constitute an autonomous hire/no-hire decision.</i>",
        body_style,
    ))
    elements.append(Spacer(1, 8))

    # 1. Occupational Fit Scores
    elements.append(Paragraph("1. Occupational Fit Predictions (95% CI)", heading_style))
    fit_rows = [["Role", "Fit Score", "95% CI Band", "Low-Evidence Flags"]]
    for rf in report_data.get("role_fits", []):
        flags = ", ".join(rf.get("low_evidence_traits", [])) or "None"
        fit_rows.append([
            rf.get("role_title", ""),
            f"{rf.get('fit_score', 0.0):.1f}%",
            f"[{rf.get('ci_low', 0.0):.1f}% - {rf.get('ci_high', 0.0):.1f}%]",
            flags,
        ])
    fit_table = Table(fit_rows, colWidths=[165, 75, 130, 150])
    fit_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(fit_table)
    elements.append(Spacer(1, 8))

    for rf in report_data.get("role_fits", []):
        narrative = rf.get("explanation", {}).get("summary_narrative", "")
        if narrative:
            elements.append(Paragraph(f"<b>{rf.get('role_title')}:</b> {narrative}", body_style))

    # 2. Fused Trait Estimates (Model 7)
    elements.append(Paragraph("2. Fused Trait Estimates (Model 7)", heading_style))
    trait_rows = [["Big Five Trait", "Point Estimate", "Standard Error (±SE)"]]
    for trait, vals in report_data.get("traits", {}).items():
        trait_rows.append([
            trait,
            f"{vals.get('score', 0.0) * 100:.1f}%",
            f"±{vals.get('se', 0.0) * 100:.1f}%",
        ])
    trait_table = Table(trait_rows, colWidths=[220, 150, 150])
    trait_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#312E81")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(trait_table)
    elements.append(Spacer(1, 8))

    # 3. Fairness Audit Summary
    cohort = report_data.get("fairness_cohort_audit", {})
    elements.append(Paragraph("3. Standalone Fairness Audit Gate (Cohort Parity)", heading_style))
    passed_txt = "PASSED" if cohort.get("overall_fairness_passed", True) else "FLAGGED"
    elements.append(Paragraph(
        f"<b>Overall Cohort Fairness Status:</b> {passed_txt} "
        f"(Evaluated across {cohort.get('cohort_size', 1)} completed assessments)",
        body_style,
    ))
    fair_rows = [["Demographic Dimension", "Max Score Gap", "Threshold", "Status"]]
    for dim, stats in cohort.get("subgroup_breakdown", {}).items():
        fair_rows.append([
            dim.replace("_", " ").title(),
            f"{stats.get('max_score_gap', 0.0):.2f}%",
            f"≤ {stats.get('threshold', 5.0):.1f}%",
            "PASS" if stats.get("passed", True) else "FAIL",
        ])
    if len(fair_rows) > 1:
        fair_table = Table(fair_rows, colWidths=[180, 115, 115, 110])
        fair_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#065F46")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        elements.append(fair_table)

    doc.build(elements)
    buffer.seek(0)
    return buffer.read()
