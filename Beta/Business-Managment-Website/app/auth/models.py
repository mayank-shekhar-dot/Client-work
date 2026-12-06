from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    business_name = db.Column(db.String(160), nullable=True)
    business_address = db.Column(db.String(255), nullable=True)
    business_city = db.Column(db.String(100), nullable=True)
    business_state = db.Column(db.String(100), nullable=True)
    business_pincode = db.Column(db.String(12), nullable=True)
    phone_primary = db.Column(db.String(32), nullable=True)
    phone_secondary = db.Column(db.String(32), nullable=True)
    phone_tertiary = db.Column(db.String(32), nullable=True)
    gst_registered = db.Column(db.Boolean, nullable=False, default=False)
    gstin = db.Column(db.String(15), nullable=True)
    gst_legal_name = db.Column(db.String(160), nullable=True)
    gst_trade_name = db.Column(db.String(160), nullable=True)
    gst_registered_address = db.Column(db.String(255), nullable=True)
    gst_state = db.Column(db.String(100), nullable=True)
    gst_state_code = db.Column(db.String(2), nullable=True)
    gst_registration_type = db.Column(db.String(40), nullable=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class PendingSignup(db.Model):
    """A signup held until the owner proves control of its email address."""

    __tablename__ = "pending_signups"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    otp_hash = db.Column(db.String(255), nullable=False)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    last_sent_at = db.Column(db.DateTime(timezone=True), nullable=False)
    attempts = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
