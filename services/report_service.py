"""Report generation service producing ReportLab PDFs, JSON bundles, and Pandas CSV exports."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle

from comparator.comparison_engine import ComparisonEngine
from config import Config
from migration.migration_preview import MigrationPreview
from models.comparison_model import ComparisonModel
from models.report_model import ReportModel
from models.risk_model import RiskModel
from models.schema_model import SchemaModel
from utils.date_utils import format_display_date, timestamp_slug, utc_now_iso
from utils.file_handler import save_text_artifact

# Brand palette for PDF reports (Forest Emerald + Charcoal Ink + Warm Stone — zero blue)
BRAND_FOREST = colors.HexColor("#1B6B4E")
BRAND_INK = colors.HexColor("#1C1D1A")
BRAND_MUTED = colors.HexColor("#57534E")
BRAND_PAPER = colors.HexColor("#F6F5F1")
BRAND_BORDER = colors.HexColor("#D6D2C8")
RISK_COLORS = {
    "CRITICAL": colors.HexColor("#B42318"),
    "HIGH": colors.HexColor("#C2410C"),
    "MEDIUM": colors.HexColor("#B45309"),
    "LOW": colors.HexColor("#1B6B4E"),
}


class ReportService:
    """Generates PDF, JSON, and CSV schema risk reports."""

    def __init__(self) -> None:
        self.comparison_engine = ComparisonEngine()
        self.migration_preview = MigrationPreview()

    def generate_pdf_report(self, comparison_id: int, output_dir: Path | None = None) -> int:
        """Build a multi-section ReportLab PDF audit report for a comparison and persist metadata."""
        comp = ComparisonModel.get_by_id(comparison_id)
        if not comp:
            raise ValueError("Comparison not found.")
        risk = RiskModel.get_by_comparison(comparison_id) or {}
        changes = ComparisonModel.list_changes(comparison_id)
        base = SchemaModel.get_by_id(comp["base_schema_id"])
        target = SchemaModel.get_by_id(comp["target_schema_id"])

        preview = (
            self.migration_preview.build_preview(
                base["normalized"], target["normalized"], comp["diff_summary"], dialect=comp["dialect"]
            )
            if base and target
            else {"forward_sql": "", "rollback_sql": ""}
        )

        target_dir = Path(output_dir or Config.GENERATED_REPORTS_FOLDER)
        target_dir.mkdir(parents=True, exist_ok=True)
        stamp = timestamp_slug()
        file_name = f"schemaguard_report_cmp{comparison_id}_{stamp}.pdf"
        file_path = (target_dir / file_name).resolve()

        self._render_pdf_file(file_path, comp, risk, changes, preview)

        summary = {
            "risk_score": comp["overall_risk_score"],
            "risk_level": comp["risk_level"],
            "total_changes": comp["total_changes"],
            "breaking_count": risk.get("breaking_changes_count", 0),
            "data_loss_count": risk.get("data_loss_risks_count", 0),
        }
        report_title = f"Risk Audit: {comp['comparison_title']}"
        report_id = ReportModel.create(
            comparison_id=comparison_id,
            report_title=report_title,
            report_format="pdf",
            file_name=file_name,
            file_path=str(file_path),
            summary=summary,
        )
        ReportModel.log_history(
            action_type="REPORT_GENERATED",
            title=f"Generated PDF report '{file_name}'",
            project_id=comp["project_id"],
            comparison_id=comparison_id,
            risk_level=comp["risk_level"],
            risk_score=comp["overall_risk_score"],
            details={"report_id": report_id, "format": "pdf"},
        )
        return report_id

    def export_comparison_csv(self, comparison_id: int) -> str:
        """Export comparison diff items as CSV using Pandas."""
        comp = ComparisonModel.get_by_id(comparison_id)
        if not comp:
            raise ValueError("Comparison not found.")
        df = self.comparison_engine.build_changes_dataframe(comp["diff_summary"])
        return df.to_csv(index=False)

    def export_comparison_json(self, comparison_id: int) -> str:
        """Export complete comparison + risk JSON bundle."""
        comp = ComparisonModel.get_by_id(comparison_id)
        if not comp:
            raise ValueError("Comparison not found.")
        risk = RiskModel.get_by_comparison(comparison_id) or {}
        payload = {
            "comparison": {
                "id": comp["id"],
                "title": comp["comparison_title"],
                "project": comp["project_name"],
                "base_version": comp["base_version"],
                "target_version": comp["target_version"],
                "dialect": comp["dialect"],
                "risk_score": comp["overall_risk_score"],
                "risk_level": comp["risk_level"],
                "created_at": comp["created_at"],
            },
            "diff_summary": comp["diff_summary"],
            "risk_assessment": {
                "breaking_changes": risk.get("breaking_changes", []),
                "data_loss_risks": risk.get("data_loss_risks", []),
                "compatibility": risk.get("compatibility", {}),
                "recommendations": risk.get("recommendations", []),
            },
        }
        return json.dumps(payload, indent=2)

    def _render_pdf_file(
        self,
        file_path: Path,
        comp: dict[str, Any],
        risk: dict[str, Any],
        changes: list[dict[str, Any]],
        preview: dict[str, Any],
    ) -> None:
        doc = SimpleDocTemplate(
            str(file_path),
            pagesize=letter,
            leftMargin=0.65 * inch,
            rightMargin=0.65 * inch,
            topMargin=0.65 * inch,
            bottomMargin=0.65 * inch,
            title=f"SchemaGuard Report - {comp['comparison_title']}",
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "SGTitle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=18,
            textColor=BRAND_INK,
            spaceAfter=4,
        )
        subtitle_style = ParagraphStyle(
            "SGSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            textColor=BRAND_MUTED,
            spaceAfter=14,
        )
        section_style = ParagraphStyle(
            "SGSection",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            textColor=BRAND_FOREST,
            spaceBefore=12,
            spaceAfter=6,
        )
        body_style = ParagraphStyle(
            "SGBody",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=13,
            textColor=BRAND_INK,
        )
        code_style = ParagraphStyle(
            "SGCode",
            parent=styles["Code"],
            fontName="Courier",
            fontSize=7.5,
            leading=10,
            backColor=BRAND_PAPER,
            textColor=BRAND_INK,
            borderPadding=6,
        )

        story: list[Any] = []
        story.append(Paragraph("SchemaGuard · Database Migration Risk Report", title_style))
        story.append(
            Paragraph(
                f"Project: <b>{comp['project_name']}</b> &nbsp;|&nbsp; "
                f"Comparison: <b>{comp['base_version']} → {comp['target_version']}</b> &nbsp;|&nbsp; "
                f"Dialect: <b>{comp['dialect'].upper()}</b> &nbsp;|&nbsp; "
                f"Generated: {format_display_date(utc_now_iso())}",
                subtitle_style,
            )
        )

        risk_level = comp.get("risk_level", "LOW")
        risk_color = RISK_COLORS.get(risk_level, BRAND_FOREST)
        summary_data = [
            ["Risk Level", "Risk Score", "Total Changes", "Breaking Changes", "Data Loss Risks", "Backward Compatible"],
            [
                risk_level,
                f"{comp.get('overall_risk_score', 0)} / 100",
                str(comp.get("total_changes", 0)),
                str(risk.get("breaking_changes_count", 0)),
                str(risk.get("data_loss_risks_count", 0)),
                "Yes" if comp.get("backward_compatible") else "No",
            ],
        ]
        summary_tbl = Table(summary_data, colWidths=[1.05 * inch, 1.0 * inch, 1.05 * inch, 1.2 * inch, 1.1 * inch, 1.3 * inch])
        summary_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), BRAND_INK),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("BACKGROUND", (0, 1), (-1, 1), BRAND_PAPER),
                    ("TEXTCOLOR", (0, 1), (0, 1), risk_color),
                    ("FONTNAME", (0, 1), (1, 1), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, BRAND_BORDER),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(summary_tbl)
        story.append(Spacer(1, 10))

        # Detected Schema Changes
        story.append(Paragraph("Detected Schema Changes", section_style))
        if changes:
            diff_rows = [["Table", "Element", "Change Type", "Severity", "Before → After"]]
            for ch in changes[:40]:
                diff_rows.append(
                    [
                        Paragraph(ch["table_name"], body_style),
                        Paragraph(ch["element_name"], body_style),
                        Paragraph(ch["change_type"], body_style),
                        Paragraph(ch["severity"], body_style),
                        Paragraph(f"{ch['before_value']} → {ch['after_value']}", body_style),
                    ]
                )
            diff_tbl = Table(diff_rows, colWidths=[1.1 * inch, 1.15 * inch, 1.35 * inch, 0.85 * inch, 2.25 * inch])
            diff_tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), BRAND_FOREST),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("GRID", (0, 0), (-1, -1), 0.4, BRAND_BORDER),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BRAND_PAPER]),
                        ("TOPPADDING", (0, 0), (-1, -1), 4),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            story.append(diff_tbl)
        else:
            story.append(Paragraph("No structural changes detected between these schema versions.", body_style))

        # Recommendations
        recs = risk.get("recommendations", [])
        story.append(Paragraph("Recommended Mitigations", section_style))
        if recs:
            for rec in recs[:10]:
                story.append(
                    Paragraph(
                        f"<b>[{rec.get('priority', 'MEDIUM')}] {rec.get('title', '')}</b> — {rec.get('recommendation', '')}",
                        body_style,
                    )
                )
                story.append(Spacer(1, 4))
        else:
            story.append(Paragraph("No high-priority mitigations required.", body_style))

        # Proposed SQL Preview
        story.append(Paragraph("Proposed Forward Migration SQL (Preview Only)", section_style))
        fwd_sql = (preview.get("forward_sql") or "-- No statements").strip()
        story.append(Preformatted(fwd_sql[:3500], code_style))

        story.append(Spacer(1, 8))
        story.append(
            Paragraph(
                "<i>Disclaimer: Static analysis findings are illustrative. Validate against live row counts, "
                "application queries, and database engine lock characteristics before applying migrations.</i>",
                subtitle_style,
            )
        )
        doc.build(story)
