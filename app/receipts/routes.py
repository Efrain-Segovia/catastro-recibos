import os
from datetime import datetime

from flask import Blueprint, current_app, jsonify, request, send_file
from flask_login import current_user, login_required
from sqlalchemy import text

from ..extensions import db
from ..models import AuditAction, AuditLog, CashDesk, Receipt, ReceiptItem, ReceiptStatus, UserRole
from ..pdf import generate_receipt_pdf
from ..utils import ensure_cashier, require_roles

receipts_bp = Blueprint("receipts", __name__)


def _audit(action, receipt):
    log = AuditLog(
        action=action,
        entity_type="receipt",
        entity_id=receipt.id,
        user_id=current_user.id,
        cash_desk_id=receipt.cash_desk_id,
    )
    db.session.add(log)


def _receipt_to_dict(receipt):
    return {
        "id": receipt.id,
        "receipt_number": receipt.receipt_number,
        "place": receipt.place,
        "issue_datetime": receipt.issue_datetime.isoformat() if receipt.issue_datetime else None,
        "payer_name": receipt.payer_name,
        "payer_address": receipt.payer_address,
        "procedure_reference": receipt.procedure_reference,
        "concept_text": receipt.concept_text,
        "cadastral_value": str(receipt.cadastral_value) if receipt.cadastral_value is not None else None,
        "total": str(receipt.total),
        "total_in_words": receipt.total_in_words,
        "status": receipt.status.value,
        "cash_desk_id": receipt.cash_desk_id,
        "prepared_by": receipt.prepared_by,
        "authorized_by": receipt.authorized_by,
        "received_by": receipt.received_by,
        "issued_at": receipt.issued_at.isoformat() if receipt.issued_at else None,
        "cancelled_at": receipt.cancelled_at.isoformat() if receipt.cancelled_at else None,
        "cancel_reason": receipt.cancel_reason,
        "pdf_path": receipt.pdf_path,
        "items": [
            {"id": item.id, "concept": item.concept, "amount": str(item.amount), "sort_order": item.sort_order}
            for item in receipt.items
        ],
    }


@receipts_bp.post("/api/receipts")
@login_required
@ensure_cashier()
def create_receipt():
    payload = request.get_json() or {}
    items_payload = payload.get("items", [])

    if not items_payload:
        return jsonify({"error": "items required"}), 400

    required_fields = [
        "place",
        "payer_name",
        "payer_address",
        "procedure_reference",
        "concept_text",
        "total",
        "total_in_words",
    ]
    missing = [field for field in required_fields if not payload.get(field)]
    if missing:
        return jsonify({"error": "missing fields", "fields": missing}), 400

    cash_desk_id = payload.get("cash_desk_id")
    if not cash_desk_id or not CashDesk.query.get(cash_desk_id):
        return jsonify({"error": "valid cash_desk_id required"}), 400

    receipt = Receipt(
        place=payload.get("place", ""),
        payer_name=payload.get("payer_name", ""),
        payer_address=payload.get("payer_address", ""),
        procedure_reference=payload.get("procedure_reference", ""),
        concept_text=payload.get("concept_text", ""),
        cadastral_value=payload.get("cadastral_value"),
        total=payload.get("total"),
        total_in_words=payload.get("total_in_words", ""),
        status=ReceiptStatus.DRAFT,
        cash_desk_id=cash_desk_id,
        prepared_by=current_user.id,
        authorized_by=payload.get("authorized_by"),
    )

    for index, item in enumerate(items_payload):
        receipt.items.append(
            ReceiptItem(
                concept=item.get("concept", ""),
                amount=item.get("amount"),
                sort_order=item.get("sort_order", index),
            )
        )

    db.session.add(receipt)
    db.session.flush()
    _audit(AuditAction.CREATE_DRAFT, receipt)
    db.session.commit()

    return jsonify(_receipt_to_dict(receipt)), 201


@receipts_bp.post("/api/receipts/<int:receipt_id>/issue")
@login_required
@ensure_cashier()
def issue_receipt(receipt_id):
    receipt = Receipt.query.filter_by(id=receipt_id).with_for_update().first()
    if not receipt:
        return jsonify({"error": "not found"}), 404
    if receipt.status != ReceiptStatus.DRAFT:
        return jsonify({"error": "receipt not in draft"}), 400

    next_number = db.session.execute(text("SELECT nextval('receipt_number_seq')")).scalar()
    receipt.receipt_number = int(next_number)
    receipt.status = ReceiptStatus.ISSUED
    receipt.received_by = current_user.id
    receipt.issued_at = datetime.utcnow()

    pdf_dir = current_app.config["RECEIPTS_PDF_DIR"]
    date_path = receipt.issued_at.strftime("%Y/%m/%d")
    output_path = os.path.join(pdf_dir, date_path, f"{receipt.receipt_number}.pdf")
    generate_receipt_pdf(receipt, receipt.items, output_path)
    receipt.pdf_path = output_path

    _audit(AuditAction.EMIT, receipt)
    db.session.commit()

    return jsonify(_receipt_to_dict(receipt))


@receipts_bp.get("/api/receipts/<int:receipt_id>")
@login_required
def get_receipt(receipt_id):
    receipt = Receipt.query.get_or_404(receipt_id)
    return jsonify(_receipt_to_dict(receipt))


@receipts_bp.get("/api/receipts/<int:receipt_id>/pdf")
@login_required
def get_receipt_pdf(receipt_id):
    receipt = Receipt.query.get_or_404(receipt_id)
    if not receipt.pdf_path or not os.path.exists(receipt.pdf_path):
        return jsonify({"error": "pdf not found"}), 404
    return send_file(receipt.pdf_path, mimetype="application/pdf", as_attachment=True)


@receipts_bp.post("/api/receipts/<int:receipt_id>/cancel")
@login_required
@require_roles(UserRole.SUPERVISOR, UserRole.ADMIN)
def cancel_receipt(receipt_id):
    receipt = Receipt.query.get_or_404(receipt_id)
    if receipt.status != ReceiptStatus.ISSUED:
        return jsonify({"error": "receipt not issued"}), 400

    payload = request.get_json() or {}
    reason = payload.get("reason")
    if not reason:
        return jsonify({"error": "reason required"}), 400

    receipt.status = ReceiptStatus.CANCELLED
    receipt.cancel_reason = reason
    receipt.cancelled_at = datetime.utcnow()

    _audit(AuditAction.CANCEL, receipt)
    db.session.commit()

    return jsonify(_receipt_to_dict(receipt))


@receipts_bp.post("/api/receipts/<int:receipt_id>/reprint")
@login_required
@ensure_cashier()
def reprint_receipt(receipt_id):
    receipt = Receipt.query.get_or_404(receipt_id)
    if receipt.status != ReceiptStatus.ISSUED:
        return jsonify({"error": "receipt not issued"}), 400

    pdf_dir = current_app.config["RECEIPTS_PDF_DIR"]
    date_path = receipt.issued_at.strftime("%Y/%m/%d") if receipt.issued_at else datetime.utcnow().strftime("%Y/%m/%d")
    output_path = os.path.join(pdf_dir, date_path, f"{receipt.receipt_number}.pdf")
    generate_receipt_pdf(receipt, receipt.items, output_path)
    receipt.pdf_path = output_path

    _audit(AuditAction.REPRINT, receipt)
    db.session.commit()

    return jsonify({"message": "reprinted", "pdf_path": receipt.pdf_path})
