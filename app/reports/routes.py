from datetime import datetime

from flask import Blueprint, jsonify, request
from flask_login import login_required
from sqlalchemy import func

from ..extensions import db
from ..models import Receipt, ReceiptStatus
from ..utils import ensure_cashier

reports_bp = Blueprint("reports", __name__)


@reports_bp.get("/api/reports/daily-cut")
@login_required
@ensure_cashier()
def daily_cut():
    date_str = request.args.get("date")
    cash_desk_id = request.args.get("cash_desk_id", type=int)

    if not date_str:
        return jsonify({"error": "date required"}), 400

    try:
        date_obj = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"error": "invalid date format"}), 400

    query = (
        db.session.query(
            Receipt.cash_desk_id,
            Receipt.received_by,
            func.count(Receipt.id).label("count"),
            func.sum(Receipt.total).label("total"),
        )
        .filter(func.date(Receipt.issued_at) == date_obj)
        .filter(Receipt.status == ReceiptStatus.ISSUED)
        .group_by(Receipt.cash_desk_id, Receipt.received_by)
    )

    if cash_desk_id:
        query = query.filter(Receipt.cash_desk_id == cash_desk_id)

    results = [
        {
            "cash_desk_id": row.cash_desk_id,
            "received_by": row.received_by,
            "count": row.count,
            "total": str(row.total or 0),
        }
        for row in query.all()
    ]

    cancelled_query = (
        db.session.query(func.count(Receipt.id))
        .filter(func.date(Receipt.cancelled_at) == date_obj)
        .filter(Receipt.status == ReceiptStatus.CANCELLED)
    )
    if cash_desk_id:
        cancelled_query = cancelled_query.filter(Receipt.cash_desk_id == cash_desk_id)

    cancelled_count = cancelled_query.scalar() or 0

    return jsonify({"date": date_str, "results": results, "cancelled_count": cancelled_count})
