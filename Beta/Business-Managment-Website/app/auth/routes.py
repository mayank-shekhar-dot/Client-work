import secrets
import re
from datetime import datetime, timedelta, timezone

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_mail import Message
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.auth.form import LoginForm, ResendOtpForm, SignupForm, VerifyOtpForm
from app.auth.models import PendingSignup, User
from app.extensions import db, mail
from app.tax import GST_STATES, validate_gstin

auth = Blueprint("auth", __name__)


def _now():
    return datetime.now(timezone.utc)


def _as_utc(value):
    """Normalise SQLite's naive datetimes and PostgreSQL's aware datetimes."""
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def _send_otp_email(email, otp):
    if current_app.config["OTP_DEBUG_MODE"]:
        return

    if not current_app.config.get("MAIL_SERVER") or not current_app.config.get("MAIL_DEFAULT_SENDER"):
        raise RuntimeError("Email delivery is not configured. Set MAIL_SERVER and MAIL_DEFAULT_SENDER.")

    message = Message(
        subject="Your BizNivo verification code",
        recipients=[email],
        body=(
            f"Your BizNivo verification code is: {otp}\n\n"
            f"It expires in {current_app.config['OTP_EXPIRY_MINUTES']} minutes. "
            "Do not share this code with anyone."
        ),
    )
    mail.send(message)


def _pending_signup():
    pending_id = session.get("pending_signup_id")
    return db.session.get(PendingSignup, pending_id) if pending_id else None

@auth.route("/register/", methods=["GET", "POST"])
def sign_up_page():
    form = SignupForm()

    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if db.session.scalar(db.select(User.id).where(User.email == email)):
            form.email.errors.append("An account with this email already exists.")
        else:
            otp = f"{secrets.randbelow(1_000_000):06d}"
            now = _now()
            pending = db.session.scalar(db.select(PendingSignup).where(PendingSignup.email == email))
            if pending is None:
                pending = PendingSignup(email=email)
                db.session.add(pending)

            pending.name = form.name.data.strip()
            pending.password_hash = generate_password_hash(form.password.data)
            pending.otp_hash = generate_password_hash(otp)
            pending.expires_at = now + timedelta(minutes=current_app.config["OTP_EXPIRY_MINUTES"])
            pending.last_sent_at = now
            pending.attempts = 0

            try:
                _send_otp_email(email, otp)
                db.session.commit()
            except Exception:
                db.session.rollback()
                current_app.logger.exception("Could not send signup verification email")
                flash("We could not send a verification code. Check the email settings and try again.", "error")
            else:
                session.clear()
                session["pending_signup_id"] = pending.id
                flash("We sent a 6-digit verification code to your email.", "success")
                if current_app.config["OTP_DEBUG_MODE"]:
                    flash(f"Testing only — your verification code is: {otp}", "success")
                return redirect(url_for("auth.verify_email_page"))

    return render_template("signup.html", form=form)


@auth.route("/verify-email/", methods=["GET", "POST"])
def verify_email_page():
    pending = _pending_signup()
    if pending is None:
        flash("Start by creating an account.", "error")
        return redirect(url_for("auth.sign_up_page"))

    if _as_utc(pending.expires_at) < _now():
        db.session.delete(pending)
        db.session.commit()
        session.pop("pending_signup_id", None)
        flash("That verification code expired. Please sign up again.", "error")
        return redirect(url_for("auth.sign_up_page"))

    form = VerifyOtpForm()
    resend_form = ResendOtpForm()
    if form.validate_on_submit():
        otp = form.otp.data.strip()
        if not otp.isdigit():
            form.otp.errors.append("The verification code must contain only digits.")
        elif pending.attempts >= current_app.config["OTP_MAX_ATTEMPTS"]:
            db.session.delete(pending)
            db.session.commit()
            session.pop("pending_signup_id", None)
            flash("Too many incorrect attempts. Please sign up again.", "error")
            return redirect(url_for("auth.sign_up_page"))
        elif not check_password_hash(pending.otp_hash, otp):
            pending.attempts += 1
            if pending.attempts >= current_app.config["OTP_MAX_ATTEMPTS"]:
                db.session.delete(pending)
                db.session.commit()
                session.pop("pending_signup_id", None)
                flash("Too many incorrect attempts. Please sign up again.", "error")
                return redirect(url_for("auth.sign_up_page"))
            db.session.commit()
            form.otp.errors.append("That verification code is incorrect.")
        else:
            user = User(name=pending.name, email=pending.email, password_hash=pending.password_hash)
            try:
                db.session.add(user)
                db.session.delete(pending)
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                form.otp.errors.append("An account with this email already exists. Please log in.")
            else:
                session.clear()
                session["user_id"] = user.id
                flash("Email verified. Welcome to BizNivo!", "success")
                return redirect(url_for("dashboard.dashboard_page"))

    return render_template("verify_email.html", form=form, resend_form=resend_form, email=pending.email)


@auth.route("/verify-email/resend/", methods=["POST"])
def resend_verification_otp():
    form = ResendOtpForm()
    pending = _pending_signup()
    if pending is None or not form.validate_on_submit():
        flash("Start by creating an account.", "error")
        return redirect(url_for("auth.sign_up_page"))

    now = _now()
    cooldown = timedelta(seconds=current_app.config["OTP_RESEND_COOLDOWN_SECONDS"])
    next_send_at = _as_utc(pending.last_sent_at) + cooldown
    if next_send_at > now:
        seconds = int((next_send_at - now).total_seconds()) + 1
        flash(f"Please wait {seconds} seconds before requesting another code.", "error")
        return redirect(url_for("auth.verify_email_page"))

    otp = f"{secrets.randbelow(1_000_000):06d}"
    pending.otp_hash = generate_password_hash(otp)
    pending.expires_at = now + timedelta(minutes=current_app.config["OTP_EXPIRY_MINUTES"])
    pending.last_sent_at = now
    pending.attempts = 0
    try:
        _send_otp_email(pending.email, otp)
        db.session.commit()
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not resend signup verification email")
        flash("We could not send a verification code. Please try again.", "error")
    else:
        flash("A new verification code has been sent.", "success")
        if current_app.config["OTP_DEBUG_MODE"]:
            flash(f"Testing only — your new verification code is: {otp}", "success")
    return redirect(url_for("auth.verify_email_page"))


@auth.route("/login/", methods=["GET", "POST"])
def login_page():
    existing_user_id = session.get("user_id")
    if existing_user_id:
        if db.session.get(User, existing_user_id) is not None:
            return redirect(url_for("dashboard.dashboard_page"))
        session.clear()

    form = LoginForm()
    if form.validate_on_submit():
        user = db.session.scalar(
            db.select(User).where(User.email == form.email.data.strip().lower())
        )

        if user is None or not user.check_password(form.password.data):
            form.password.errors.append("Email or password is incorrect.")
        else:
            session.clear()
            session.permanent = form.remember_me.data
            session["user_id"] = user.id
            flash("Welcome back!", "success")
            return redirect(url_for("dashboard.dashboard_page"))

    return render_template("login.html", form=form)


@auth.route("/logout/", methods=["POST"])
def logout_page():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login_page"))


@auth.route("/account/", methods=["GET", "POST"])
def account_page():
    user_id = session.get("user_id")
    user = db.session.get(User, user_id) if user_id else None
    if user is None:
        session.clear()
        flash("Please log in to view your account.", "error")
        return redirect(url_for("auth.login_page"))
    if request.method == "POST":
        user.business_name = request.form.get("business_name", "").strip() or None
        user.business_address = request.form.get("business_address", "").strip() or None
        user.business_city = request.form.get("business_city", "").strip() or None
        user.business_state = request.form.get("business_state", "").strip() or None
        user.business_pincode = request.form.get("business_pincode", "").strip() or None
        user.phone_primary = request.form.get("phone_primary", "").strip() or None
        user.phone_secondary = request.form.get("phone_secondary", "").strip() or None
        user.phone_tertiary = request.form.get("phone_tertiary", "").strip() or None
        registered = request.form.get("gst_registered") == "yes"
        user.gst_registered = registered
        if registered:
            gstin = request.form.get("gstin", "").strip().upper()
            state_code = request.form.get("gst_state_code", "").strip()
            gstin_error = validate_gstin(gstin, state_code)
            if gstin_error:
                flash(gstin_error, "error")
                return render_template("account.html", user=user)
            user.gstin = gstin
            user.gst_legal_name = request.form.get("gst_legal_name", "").strip() or None
            user.gst_trade_name = request.form.get("gst_trade_name", "").strip() or None
            user.gst_registered_address = request.form.get("gst_registered_address", "").strip() or None
            user.gst_state = request.form.get("gst_state", "").strip() or None
            user.gst_state_code = state_code or None
            user.gst_registration_type = request.form.get("gst_registration_type", "").strip() or None
            if not all((user.gst_legal_name, user.gst_registered_address, user.gst_state, user.gst_state_code, user.gst_registration_type)):
                flash("Complete all required GST information before enabling GST invoices.", "error")
                return render_template("account.html", user=user)
        else:
            user.gstin = None
        db.session.commit()
        flash("Business and invoicing settings saved.", "success")
        return redirect(url_for("auth.account_page"))
    return render_template("account.html", user=user, gst_states=GST_STATES)
