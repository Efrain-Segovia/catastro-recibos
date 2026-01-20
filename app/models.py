import enum

from flask_login import UserMixin
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import JSONB

from .extensions import db


class UserRole(enum.Enum):
    ADMIN = "ADMIN"
    SUPERVISOR = "SUPERVISOR"
    CASHIER = "CASHIER"
    VIEWER = "VIEWER"


class ReceiptStatus(enum.Enum):
    DRAFT = "DRAFT"
    ISSUED = "ISSUED"
    CANCELLED = "CANCELLED"


class AuditAction(enum.Enum):
    CREATE_DRAFT = "CREATE_DRAFT"
    EMIT = "EMIT"
    REPRINT = "REPRINT"
    CANCEL = "CANCEL"


class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum(UserRole, name="user_role"), nullable=False)


class CashDesk(db.Model):
    __tablename__ = "cash_desks"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)


class Receipt(db.Model):
    __tablename__ = "receipts"

    id = db.Column(db.Integer, primary_key=True)
    receipt_number = db.Column(db.Integer, unique=True, nullable=True)
    place = db.Column(db.String(120), nullable=False)
    issue_datetime = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())
    payer_name = db.Column(db.String(200), nullable=False)
    payer_address = db.Column(db.String(255), nullable=False)
    procedure_reference = db.Column(db.String(200), nullable=False)
    concept_text = db.Column(db.Text, nullable=False)
    cadastral_value = db.Column(db.Numeric(12, 2), nullable=True)
    total = db.Column(db.Numeric(12, 2), nullable=False)
    total_in_words = db.Column(db.String(255), nullable=False)
    status = db.Column(db.Enum(ReceiptStatus, name="receipt_status"), nullable=False, default=ReceiptStatus.DRAFT)

    cash_desk_id = db.Column(db.Integer, db.ForeignKey("cash_desks.id"), nullable=False)
    prepared_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    authorized_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    received_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    issued_at = db.Column(db.DateTime(timezone=True), nullable=True)
    cancelled_at = db.Column(db.DateTime(timezone=True), nullable=True)
    cancel_reason = db.Column(db.String(255), nullable=True)
    pdf_path = db.Column(db.String(255), nullable=True)

    items = db.relationship("ReceiptItem", backref="receipt", cascade="all, delete-orphan")


class ReceiptItem(db.Model):
    __tablename__ = "receipt_items"

    id = db.Column(db.Integer, primary_key=True)
    receipt_id = db.Column(db.Integer, db.ForeignKey("receipts.id"), nullable=False)
    concept = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)


class AuditLog(db.Model):
    __tablename__ = "audit_log"

    id = db.Column(db.Integer, primary_key=True)
    action = db.Column(db.Enum(AuditAction, name="audit_action"), nullable=False)
    entity_type = db.Column(db.String(80), nullable=False)
    entity_id = db.Column(db.Integer, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    cash_desk_id = db.Column(db.Integer, db.ForeignKey("cash_desks.id"), nullable=True)
    timestamp = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())
    meta = db.Column(JSONB, nullable=True)
