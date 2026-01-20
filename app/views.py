from flask import Blueprint, render_template
from flask_login import login_required

from .models import Receipt

views_bp = Blueprint("views", __name__)


@views_bp.get("/")
@login_required
def index():
    receipts = Receipt.query.order_by(Receipt.id.desc()).limit(20).all()
    return render_template("index.html", receipts=receipts)


@views_bp.get("/receipts/<int:receipt_id>")
@login_required
def receipt_detail(receipt_id):
    receipt = Receipt.query.get_or_404(receipt_id)
    return render_template("receipt_detail.html", receipt=receipt)


@views_bp.get("/health")
def health():
    return {"status": "ok"}
