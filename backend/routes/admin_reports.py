"""
routes/admin_reports.py
Admin: daily sales report (screen, print and CSV download).
"""

import csv
import io
from datetime import date

from flask import Blueprint, Response, render_template, request

from models.report import ReportModel
from utils import admin_required, parse_date

admin_reports_bp = Blueprint("admin_reports", __name__, url_prefix="/admin/reports")


def _selected_day():
    day = parse_date(request.args.get("date"), date.today())
    return min(day, date.today())


@admin_reports_bp.route("/daily")
@admin_required
def daily():
    day = _selected_day()
    return render_template(
        "admin/report_daily.html",
        day=day, today=date.today(),
        summary=ReportModel.summary(day),
        hourly=ReportModel.hourly(day),
        top_items=ReportModel.top_items(day, 8),
        categories=ReportModel.by_category(day),
        payments=ReportModel.by_payment(day),
        series=ReportModel.series(7, day),
        orders=ReportModel.orders_for_day(day),
    )


def _safe_cell(value):
    """Stop spreadsheet apps from treating text as a formula."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


@admin_reports_bp.route("/daily/export")
@admin_required
def daily_export():
    day = _selected_day()
    summary = ReportModel.summary(day)
    buf = io.StringIO()
    out = csv.writer(buf)
    out.writerow(["Smart Canteen - Daily Sales Report", day.isoformat()])
    out.writerow(["Revenue (INR)", summary["revenue"], "Orders", summary["orders"],
                  "Items sold", summary["items_sold"], "Cancelled", summary["cancelled"]])
    out.writerow([])
    out.writerow(["Order", "Token", "Time", "Student", "Student ID", "Items", "Subtotal", "GST",
                  "Total", "Status", "Payment", "Payment status"])
    for o in ReportModel.orders_for_day(day):
        created_time = o["created_at"].strftime("%H:%M") if hasattr(o["created_at"], "strftime") else str(o["created_at"])[11:16]
        out.writerow([o["order_code"], o["token_no"], created_time,
                      _safe_cell(o["full_name"]), _safe_cell(o["student_id"]), _safe_cell(o["summary"]),
                      o["subtotal"], o["tax"], o["total"], o["status"], o["payment_method"],
                      o["payment_status"]])
    return Response(
        "\ufeff" + buf.getvalue(), mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=sales-{day.isoformat()}.csv"},
    )
