
import os
import re
import secrets
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path

from dotenv import load_dotenv
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    url_for,
    send_from_directory,
)
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect
from sqlalchemy.exc import SQLAlchemyError


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"

ENV_LOADED = load_dotenv(
    dotenv_path=ENV_FILE,
    override=False,
    encoding="utf-8-sig"
)

app = Flask(__name__)

_PLACEHOLDER_MARKERS = (
    "replace-with-",
    "your-16-char-",
    "<16-char"
)


def _is_placeholder(value):
    lowered = (value or "").strip().lower()
    return any(marker in lowered for marker in _PLACEHOLDER_MARKERS)


app.config["SECRET_KEY"] = (
    os.getenv("SECRET_KEY") or secrets.token_hex(32)
)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///portfolio.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

app.config["MAIL_SERVER"] = os.getenv(
    "MAIL_SERVER", "smtp.gmail.com"
).strip()

app.config["MAIL_PORT"] = int(
    os.getenv("MAIL_PORT", "587").strip() or "587"
)

app.config["MAIL_USE_TLS"] = os.getenv(
    "MAIL_USE_TLS", "true"
).strip().lower() in {"1", "true", "yes"}

app.config["MAIL_USE_SSL"] = os.getenv(
    "MAIL_USE_SSL", "false"
).strip().lower() in {"1", "true", "yes"}

app.config["MAIL_USERNAME"] = os.getenv(
    "MAIL_USERNAME", ""
).strip()

app.config["MAIL_PASSWORD"] = "".join(
    os.getenv("MAIL_PASSWORD", "").split()
)

app.config["CONTACT_RECIPIENT_EMAIL"] = os.getenv(
    "CONTACT_RECIPIENT_EMAIL",
    "Savitakhatal96@gmail.com"
).strip()

db = SQLAlchemy(app)


# --------------------------------------------------
# DATABASE MODEL
# --------------------------------------------------

class Contact(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(254), nullable=False)
    subject = db.Column(
        db.String(200),
        nullable=False,
        default=""
    )
    message = db.Column(db.Text, nullable=False)


def initialize_database():
    db.create_all()

    columns = inspect(db.engine).get_columns("contact")

    if "subject" not in {
        column["name"] for column in columns
    }:
        with db.engine.begin() as connection:
            connection.exec_driver_sql(
                "ALTER TABLE contact ADD COLUMN "
                "subject VARCHAR(200) NOT NULL DEFAULT ''"
            )


# --------------------------------------------------
# RESUME ROUTE - NEWLY ADDED
# --------------------------------------------------

@app.route("/resume")
def view_resume():
    resume_directory = BASE_DIR / "static"
    resume_file = resume_directory / "savita_resume_py.pdf"

    if not resume_file.is_file():
        app.logger.error(
            "Resume PDF not found: %s",
            resume_file
        )
        return "Resume PDF not found. Please check the static folder.", 404

    return send_from_directory(
        str(resume_directory),
        "savita_resume_py.pdf",
        mimetype="application/pdf",
        as_attachment=False
    )


# --------------------------------------------------
# EMAIL CONFIGURATION
# --------------------------------------------------

def get_missing_mail_settings():
    missing = []

    if not (app.config["MAIL_SERVER"] or "").strip():
        missing.append("MAIL_SERVER")

    if (
        not (app.config["MAIL_USERNAME"] or "").strip()
        or _is_placeholder(app.config["MAIL_USERNAME"])
    ):
        missing.append("MAIL_USERNAME")

    if (
        not (app.config["MAIL_PASSWORD"] or "").strip()
        or _is_placeholder(app.config["MAIL_PASSWORD"])
    ):
        missing.append("MAIL_PASSWORD")

    if not (
        app.config["CONTACT_RECIPIENT_EMAIL"] or ""
    ).strip():
        missing.append("CONTACT_RECIPIENT_EMAIL")

    return missing


def format_missing_mail_message(missing):
    location = str(ENV_FILE)
    action = "create" if not ENV_FILE.exists() else "update"

    return (
        f"Email sending is not configured yet "
        f"(missing: {', '.join(missing)}). "
        f"Please {action} {location} and set your Gmail address "
        "and 16-character Google App Password, "
        "then restart Flask."
    )


# --------------------------------------------------
# SEND CONTACT EMAIL
# --------------------------------------------------

def send_contact_email(name, sender_email, subject, message):

    missing = get_missing_mail_settings()

    if missing:
        raise ValueError(
            f"Contact email is not configured. "
            f"Missing: {', '.join(missing)}. "
            f"Check {ENV_FILE}."
        )

    username = app.config["MAIL_USERNAME"]
    password = app.config["MAIL_PASSWORD"]
    recipient = app.config["CONTACT_RECIPIENT_EMAIL"]
    server = app.config["MAIL_SERVER"]
    port = app.config["MAIL_PORT"]

    use_ssl = app.config["MAIL_USE_SSL"] or port == 465
    use_tls = app.config["MAIL_USE_TLS"] and not use_ssl

    email = EmailMessage()

    email["Subject"] = f"Contact form: {subject}"
    email["From"] = f"Portfolio Contact <{username}>"
    email["To"] = recipient
    email["Reply-To"] = sender_email

    email.set_content(
        f"New message from your portfolio contact form\n"
        f"------------------------------------------\n"
        f"Name: {name}\n"
        f"Email: {sender_email}\n"
        f"Subject: {subject}\n\n"
        f"Message:\n{message}\n"
    )

    tls_context = ssl.create_default_context()

    if use_ssl:
        smtp_client = smtplib.SMTP_SSL(
            server,
            port,
            timeout=15,
            context=tls_context
        )
    else:
        smtp_client = smtplib.SMTP(
            server,
            port,
            timeout=15
        )

    with smtp_client as smtp:
        smtp.ehlo()

        if use_tls:
            smtp.starttls(context=tls_context)
            smtp.ehlo()

        smtp.login(username, password)
        smtp.send_message(email)


# --------------------------------------------------
# GMAIL APP PASSWORD VALIDATION
# --------------------------------------------------

def _gmail_app_password_warning():

    server = (
        app.config["MAIL_SERVER"] or ""
    ).strip().lower()

    password = app.config["MAIL_PASSWORD"] or ""

    if (
        "gmail.com" not in server
        or not password
        or _is_placeholder(password)
    ):
        return None

    if (
        len(password) != 16
        or not (password.isascii() and password.isalpha())
    ):
        return (
            f"MAIL_PASSWORD has {len(password)} characters "
            "and does not look like a 16-letter Google App Password. "
            "Generate one at myaccount.google.com/apppasswords "
            "(with 2-Step Verification enabled)."
        )

    return None


# --------------------------------------------------
# EMAIL ERROR LOGGING
# --------------------------------------------------

def log_mail_error(exc):

    server = app.config["MAIL_SERVER"]
    port = app.config["MAIL_PORT"]
    username = app.config["MAIL_USERNAME"] or "<not set>"

    if isinstance(exc, ValueError):

        app.logger.error(
            "Contact email configuration error: %s",
            exc
        )

    elif isinstance(exc, smtplib.SMTPAuthenticationError):

        err_text = (
            exc.smtp_error.decode(errors="replace")
            if isinstance(exc.smtp_error, bytes)
            else str(exc.smtp_error)
        )

        app.logger.error(
            "SMTPAuthenticationError for %s on %s:%s "
            "(code=%s): %s. For Gmail, enable 2-Step "
            "Verification and use a 16-letter App Password.",
            username,
            server,
            port,
            exc.smtp_code,
            err_text,
        )

    elif isinstance(exc, smtplib.SMTPServerDisconnected):

        hint = _gmail_app_password_warning() or (
            "Check that MAIL_PASSWORD is a valid 16-letter "
            "Google App Password and that no firewall "
            "is interrupting SMTP."
        )

        app.logger.error(
            "SMTPServerDisconnected for %s on %s:%s: %s. %s",
            username,
            server,
            port,
            exc,
            hint,
        )

    elif isinstance(exc, smtplib.SMTPResponseException):

        err_text = (
            exc.smtp_error.decode(errors="replace")
            if isinstance(exc.smtp_error, bytes)
            else str(exc.smtp_error)
        )

        app.logger.error(
            "%s on %s:%s (code=%s): %s.",
            type(exc).__name__,
            server,
            port,
            exc.smtp_code,
            err_text,
        )

    elif isinstance(exc, ssl.SSLError):

        app.logger.error(
            "SSLError connecting to %s:%s: %s. "
            "Use port 587 with TLS or port 465 with SSL.",
            server,
            port,
            exc,
        )

    elif isinstance(exc, OSError):

        app.logger.error(
            "%s connecting to %s:%s: %s. "
            "Check internet, firewall and SMTP settings.",
            type(exc).__name__,
            server,
            port,
            exc,
        )

    else:

        app.logger.exception(
            "Unable to send contact form email (%s: %s).",
            type(exc).__name__,
            exc
        )


# --------------------------------------------------
# HOME PAGE AND CONTACT FORM
# --------------------------------------------------

@app.route("/", methods=["GET", "POST"])
def home():

    if request.method == "POST":

        form_data = {
            "name": request.form.get("name", "").strip(),
            "email": request.form.get("email", "").strip(),
            "subject": request.form.get("subject", "").strip(),
            "message": request.form.get("message", "").strip(),
        }

        errors = []

        # Name validation
        if (
            not form_data["name"]
            or len(form_data["name"]) > 100
            or "\r" in form_data["name"]
            or "\n" in form_data["name"]
        ):
            errors.append(
                "Enter your name (up to 100 characters)."
            )

        # Email validation
        if (
            not form_data["email"]
            or len(form_data["email"]) > 254
            or "\r" in form_data["email"]
            or "\n" in form_data["email"]
            or not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                form_data["email"]
            )
        ):
            errors.append("Enter a valid email address.")

        # Subject validation
        if (
            not form_data["subject"]
            or len(form_data["subject"]) > 200
            or "\r" in form_data["subject"]
            or "\n" in form_data["subject"]
        ):
            errors.append(
                "Enter a subject (up to 200 characters)."
            )

        # Message validation
        if (
            not form_data["message"]
            or len(form_data["message"]) > 10000
        ):
            errors.append(
                "Enter a message (up to 10,000 characters)."
            )

        if errors:

            for error in errors:
                flash(error, "error")

            return render_template(
                "index.html",
                form_data=form_data
            ), 400

        # Save contact information
        try:

            contact = Contact(**form_data)

            db.session.add(contact)
            db.session.commit()

        except SQLAlchemyError:

            db.session.rollback()

            app.logger.exception(
                "Unable to save contact form submission."
            )

            flash(
                "We couldn't process your message. Please try again.",
                "error"
            )

            return render_template(
                "index.html",
                form_data=form_data
            ), 500

        # Check email settings
        missing = get_missing_mail_settings()

        if missing:

            app.logger.error(
                "Contact email is not configured. Missing: %s "
                "(env_file=%s, exists=%s).",
                ", ".join(missing),
                ENV_FILE,
                ENV_FILE.exists(),
            )

            flash(
                "Your message was saved, but email delivery "
                "is not configured yet. Please check your "
                "project .env file.",
                "error"
            )

            return render_template(
                "index.html",
                form_data=form_data
            ), 503

        # Send email
        try:

            send_contact_email(
                name=form_data["name"],
                sender_email=form_data["email"],
                subject=form_data["subject"],
                message=form_data["message"],
            )

        except ValueError as exc:

            log_mail_error(exc)

            flash(
                "Email delivery is not configured properly. "
                "Check the Flask terminal.",
                "error"
            )

            return render_template(
                "index.html",
                form_data=form_data
            ), 503

        except (
            smtplib.SMTPException,
            ssl.SSLError,
            OSError
        ) as exc:

            log_mail_error(exc)

            flash(
                "Your message could not be sent due to an "
                "email server error. Please try again later.",
                "error"
            )

            return render_template(
                "index.html",
                form_data=form_data
            ), 502

        flash(
            "Your message has been sent successfully.",
            "success"
        )

        return redirect(url_for("home") + "#contact")

    return render_template(
        "index.html",
        form_data={}
    )


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

with app.app_context():
    initialize_database()


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    print(
        f"[INFO] .env path: {ENV_FILE} "
        f"(found={ENV_FILE.exists()}, loaded={ENV_LOADED})"
    )

    print(
        "[INFO] SMTP config status: "
        f"MAIL_SERVER={'SET' if app.config['MAIL_SERVER'] else 'MISSING'}, "
        f"MAIL_PORT={app.config['MAIL_PORT']}, "
        f"MAIL_USE_TLS={app.config['MAIL_USE_TLS']}, "
        f"MAIL_USE_SSL={app.config['MAIL_USE_SSL']}, "
        f"MAIL_USERNAME={'SET' if app.config['MAIL_USERNAME'] and not _is_placeholder(app.config['MAIL_USERNAME']) else 'MISSING'}, "
        f"MAIL_PASSWORD={'SET' if app.config['MAIL_PASSWORD'] and not _is_placeholder(app.config['MAIL_PASSWORD']) else 'MISSING'}, "
        f"CONTACT_RECIPIENT_EMAIL={'SET' if app.config['CONTACT_RECIPIENT_EMAIL'] else 'MISSING'}"
    )

    missing = get_missing_mail_settings()

    if missing:

        print(
            f"[WARNING] {format_missing_mail_message(missing)}"
        )

    else:

        pw_warning = _gmail_app_password_warning()

        if pw_warning:
            print(f"[WARNING] {pw_warning}")

        print(
            f"[INFO] Contact email ready via "
            f"{app.config['MAIL_SERVER']}:{app.config['MAIL_PORT']} "
            f"-> {app.config['CONTACT_RECIPIENT_EMAIL']}"
        )

    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true"
    )
