
import logging
from threading import Thread

from flask import current_app, url_for
from flask_mail import Message as MailMessage

from extensions import db, mail
from models.notification import Notification
from models.user import User

logger = logging.getLogger(__name__)


def send_async_email(app, msg):
    """Send an email outside the booking request."""
    with app.app_context():
        try:
            mail.send(msg)
            logger.info(
                "Notification email sent to %s",
                msg.recipients
            )
        except Exception:
            logger.exception(
                "Could not send notification email to %s",
                msg.recipients
            )


def send_email_notification(recipient, subject, body):
    """Queue an email in a background thread."""

    username = current_app.config.get("MAIL_USERNAME")
    password = current_app.config.get("MAIL_PASSWORD")

    if not username or not password:
        logger.info(
            "Email skipped: SMTP credentials are not configured."
        )
        return False

    try:
        msg = MailMessage(
            subject=subject,
            recipients=[recipient],
            body=body,
            sender=(
                current_app.config.get("MAIL_DEFAULT_SENDER")
                or username
            ),
        )

        app = current_app._get_current_object()

        thread = Thread(
            target=send_async_email,
            args=(app, msg),
            daemon=True
        )

        thread.start()

        return True

    except Exception:
        logger.exception(
            "Could not queue email to %s",
            recipient
        )
        return False


def create_notification(
    user,
    title,
    message,
    category="general",
    endpoint=None,
    endpoint_values=None,
    email_subject=None,
    email_body=None
):
    """Save an in-app notification and optionally queue an email."""

    if user is None:
        return None

    link = None

    if endpoint:
        try:
            link = url_for(
                endpoint,
                **(endpoint_values or {})
            )
        except Exception:
            logger.exception(
                "Could not build notification link for endpoint %s",
                endpoint
            )

    notification = Notification(
        user_id=user.id,
        title=title,
        message=message,
        category=category,
        link=link,
    )

    try:
        db.session.add(notification)
        db.session.commit()

    except Exception:
        db.session.rollback()

        logger.exception(
            "Could not save notification for user %s",
            user.id
        )

        return None

    if email_subject and user.email:
        send_email_notification(
            user.email,
            email_subject,
            email_body or message
        )

    return notification


def notify_admins(
    title,
    message,
    category="admin",
    email_subject=None,
    email_body=None
):
    """Notify all administrator accounts."""

    admins = User.query.filter_by(role="admin").all()

    results = []

    for admin in admins:
        results.append(
            create_notification(
                admin,
                title,
                message,
                category=category,
                email_subject=email_subject,
                email_body=email_body
            )
        )

    return results


def notify_booking_customer(
    booking,
    title,
    message,
    category="booking",
    email_subject=None,
    email_body=None
):
    """Notify the customer associated with a booking."""

    return create_notification(
        booking.user,
        title,
        message,
        category=category,
        endpoint="booking.dashboard",
        email_subject=email_subject,
        email_body=email_body
    )
