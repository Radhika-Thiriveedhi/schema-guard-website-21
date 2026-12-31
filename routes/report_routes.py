"""Report generation, preview, PDF download, and CSV/JSON export routes."""
from __future__ import annotations

from pathlib import Path

from flask import Blueprint, Response, current_app, flash, redirect, render_template, send_file, url_for

from config import Config
from models.comparison_model import ComparisonModel
from models.report_model import ReportModel
from models.risk_model import RiskModel
from services.report_service import ReportService

report_bp = Blueprint("reports", __name__)
report_service = ReportService()


@report_bp.route("/reports")
def list_reports():
    """List generated reports and allow generating new PDF/CSV/JSON exports."""
    reports = ReportModel.list_all()
    comparisons = ComparisonModel.list_all()
    return render_template("reports/reports.html", reports=reports, comparisons=comparisons)


@report_bp.route("/reports/generate/<int:comparison_id>", methods=["POST"])
def generate_report(comparison_id: int):
    """Generate a new ReportLab PDF audit report for the given comparison."""
    try:
        report_id = report_service.generate_pdf_report(
            comparison_id=comparison_id,
            output_dir=Path(current_app.config.get("GENERATED_REPORTS_FOLDER", Config.GENERATED_REPORTS_FOLDER)),
        )
        flash("PDF risk audit report generated.", "success")
        return redirect(url_for("reports.report_preview", report_id=report_id))
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("reports.list_reports"))


@report_bp.route("/reports/<int:report_id>/preview")
def report_preview(report_id: int):
    """Render HTML print/preview view for a generated report."""
    report = ReportModel.get_by_id(report_id)
    if not report:
        return render_template("errors/404.html"), 404
    comp = ComparisonModel.get_by_id(report["comparison_id"])
    changes = ComparisonModel.list_changes(report["comparison_id"])
    risk = RiskModel.get_by_comparison(report["comparison_id"]) or {}
    return render_template(
        "reports/report_preview.html",
        report=report,
        comparison=comp,
        changes=changes,
        risk=risk,
    )


@report_bp.route("/reports/<int:report_id>/download")
def download_report(report_id: int):
    """Serve the generated PDF report file."""
    report = ReportModel.get_by_id(report_id)
    if not report:
        return render_template("errors/404.html"), 404
    file_path = Path(report["file_path"])
    if not file_path.exists():
        # Regenerate seamlessly if artifact was cleaned up
        new_id = report_service.generate_pdf_report(
            report["comparison_id"],
            output_dir=Path(current_app.config.get("GENERATED_REPORTS_FOLDER", Config.GENERATED_REPORTS_FOLDER)),
        )
        report = ReportModel.get_by_id(new_id)
        file_path = Path(report["file_path"])
    return send_file(file_path, as_attachment=True, download_name=report["file_name"])


@report_bp.route("/reports/export/<int:comparison_id>/<fmt>")
def export_comparison(comparison_id: int, fmt: str):
    """Export comparison diff results as CSV (via Pandas) or JSON."""
    try:
        if fmt == "csv":
            csv_text = report_service.export_comparison_csv(comparison_id)
            return Response(
                csv_text,
                mimetype="text/csv",
                headers={"Content-Disposition": f"attachment; filename=comparison_{comparison_id}_diff.csv"},
            )
        if fmt == "json":
            json_text = report_service.export_comparison_json(comparison_id)
            return Response(
                json_text,
                mimetype="application/json",
                headers={"Content-Disposition": f"attachment; filename=comparison_{comparison_id}_report.json"},
            )
    except ValueError:
        return render_template("errors/404.html"), 404
    return redirect(url_for("reports.list_reports"))
