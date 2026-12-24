
import logging
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    request,
    jsonify,
    current_app,
<<<<<<< HEAD
    send_file,
=======
>>>>>>> origin/master
)
from flask_login import login_required, current_user

from extensions import db
from models.booking import Booking
from routes.mpesa_utils import get_mpesa_client

from services.paypal_service import (
    create_order,
    capture_order,
    PayPalError,
)

<<<<<<< HEAD
from services.receipt_service import generate_payment_receipt

=======
>>>>>>> origin/master

payment_bp = Blueprint(
    "payment",
    __name__,
    url_prefix="/payment",
)

logger = logging.getLogger(__name__)


# --------------------------------------------------
# COMMON HELPERS
# --------------------------------------------------

def get_booking_or_deny(booking_id):
    """Retrieve a booking and verify ownership."""

    booking = Booking.query.get_or_404(booking_id)

    if booking.user_id != current_user.id:
        flash("Access denied.", "danger")
        return None

    return booking


def get_paypal_amount(booking):
    """Convert the booking amount from KES to PayPal currency."""

    try:
        kes_amount = Decimal(str(booking.total_price))
        exchange_rate = Decimal(
            str(current_app.config.get("KES_TO_USD_RATE", "0"))
        )

        if kes_amount <= 0 or exchange_rate <= 0:
            raise ValueError("Invalid booking amount or exchange rate.")

        return (kes_amount * exchange_rate).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(
            "The booking amount or currency conversion rate is invalid."
        ) from exc


def has_pending_payment(booking, method=None):
    """
<<<<<<< HEAD
    Check whether a genuine payment attempt is already pending.
=======
    A booking may default to pending before payment is initiated.

    Only consider it an existing payment attempt if it has both
    a payment method and a payment reference.
>>>>>>> origin/master
    """

    if booking.payment_status != "pending":
        return False

    if not booking.payment_id or not booking.payment_method:
        return False

    if method:
        return booking.payment_method.lower() == method.lower()

    return True


# --------------------------------------------------
# PAYMENT METHOD SELECTION
# --------------------------------------------------

@payment_bp.route("/select/<int:booking_id>")
@login_required
def select_payment_method(booking_id):

    booking = get_booking_or_deny(booking_id)

    if booking is None:
        return redirect(url_for("booking.dashboard"))

    if booking.payment_status == "paid":
        flash("This booking is already paid.", "info")
        return redirect(url_for("booking.dashboard"))

    return render_template(
        "payment_select.html",
        booking=booking,
    )


# --------------------------------------------------
# PROCESS PAYMENT
# --------------------------------------------------

@payment_bp.route("/process/<int:booking_id>", methods=["POST"])
@login_required
def process_payment(booking_id):

    booking = get_booking_or_deny(booking_id)

    if booking is None:
        return redirect(url_for("booking.dashboard"))

    if booking.payment_status == "paid":
        flash("This booking has already been paid.", "info")
        return redirect(url_for("booking.dashboard"))

<<<<<<< HEAD
    if booking.status != "pending":
        flash(
            "This booking is not eligible for payment.",
            "warning",
        )
        return redirect(url_for("booking.dashboard"))

=======
>>>>>>> origin/master
    payment_method = (
        request.form.get("payment_method") or ""
    ).strip().lower()

    if payment_method not in ("paypal", "stripe", "mpesa"):
        flash("Please select a valid payment method.", "danger")
        return redirect(
            url_for(
                "payment.select_payment_method",
                booking_id=booking.id,
            )
        )

<<<<<<< HEAD
=======
    # DIAGNOSTIC LOGGING
    # This helps identify the actual booking and database
    # being accessed when a payment is attempted.

>>>>>>> origin/master
    try:
        database_host = db.engine.url.host
        database_name = db.engine.url.database
    except Exception:
        database_host = "unknown"
        database_name = "unknown"

    logger.warning(
        "PAYMENT DEBUG | File: %s | Booking ID: %s | "
        "User ID: %s | Method: %s | Status: %s | "
        "Payment ID: %s | DB Host: %s | DB Name: %s",
        __file__,
        booking.id,
        booking.user_id,
<<<<<<< HEAD
        payment_method,
=======
        booking.payment_method,
>>>>>>> origin/master
        booking.payment_status,
        booking.payment_id,
        database_host,
        database_name,
    )

<<<<<<< HEAD
    if has_pending_payment(booking):

=======
    # Block only a genuine existing payment request.
    if has_pending_payment(booking):
>>>>>>> origin/master
        logger.warning(
            "PAYMENT BLOCKED | Booking: %s | "
            "Existing method: %s | Payment ID: %s",
            booking.id,
            booking.payment_method,
            booking.payment_id,
        )

        flash(
            "A payment request is already pending. "
            "Please check its status before trying another payment.",
            "warning",
        )

        return redirect(url_for("booking.dashboard"))

    if payment_method == "paypal":
        return process_paypal_payment(booking)

    if payment_method == "stripe":
        return process_stripe_payment(booking)

    if payment_method == "mpesa":
        return process_mpesa_payment(booking)

    return redirect(url_for("booking.dashboard"))


# --------------------------------------------------
# PAYPAL
# --------------------------------------------------

def process_paypal_payment(booking):

    try:
        required_settings = (
            "PAYPAL_CLIENT_ID",
            "PAYPAL_CLIENT_SECRET",
            "PAYPAL_BASE_URL",
            "PAYPAL_CURRENCY",
        )

        missing_settings = [
            setting
            for setting in required_settings
            if not current_app.config.get(setting)
        ]

        if missing_settings:
            raise PayPalError(
                "PayPal is not fully configured. "
                "Please check your application configuration."
            )

        amount_usd = get_paypal_amount(booking)

        current_app.config["PAYPAL_RETURN_URL"] = url_for(
            "payment.paypal_return",
            _external=True,
        )

        current_app.config["PAYPAL_CANCEL_URL"] = url_for(
            "payment.paypal_cancel",
            _external=True,
        )

        response = create_order(
            booking,
            amount_usd,
        )

        order_id = response.get("id")

        if not order_id:
            raise PayPalError(
                "PayPal did not return a valid order ID."
            )

        approval_url = None

        for link in response.get("links", []):
            if link.get("rel") in ("approve", "payer-action"):
                approval_url = link.get("href")
                break

        if not approval_url:
            raise PayPalError(
                "PayPal did not return a customer approval link."
            )

        booking.payment_method = "paypal"
        booking.payment_id = order_id
<<<<<<< HEAD
        booking.payment_receipt = None
=======
>>>>>>> origin/master
        booking.payment_status = "pending"

        db.session.commit()

        logger.info(
            "PayPal order created for booking %s: %s",
            booking.id,
            order_id,
        )

        return redirect(approval_url)

    except (PayPalError, ValueError) as exc:

        db.session.rollback()

        logger.exception(
            "PayPal order creation failed for booking %s",
            booking.id,
        )

        flash(str(exc), "danger")

        return redirect(
            url_for(
                "payment.select_payment_method",
                booking_id=booking.id,
            )
        )

    except Exception:

        db.session.rollback()

        logger.exception(
            "Unexpected PayPal error for booking %s",
            booking.id,
        )

        flash(
            "An unexpected PayPal error occurred. Please try again.",
            "danger",
        )

        return redirect(
            url_for(
                "payment.select_payment_method",
                booking_id=booking.id,
            )
        )


@payment_bp.route("/paypal/return")
@login_required
def paypal_return():

    order_id = (request.args.get("token") or "").strip()

    if not order_id:
        flash("PayPal did not return a valid order reference.", "danger")
        return redirect(url_for("booking.dashboard"))

    booking = Booking.query.filter_by(
        payment_id=order_id,
        payment_method="paypal",
    ).first()

    if not booking:
        flash(
            "The PayPal order could not be matched to a booking.",
            "danger",
        )
        return redirect(url_for("booking.dashboard"))

    if booking.user_id != current_user.id:
        flash("Access denied.", "danger")
        return redirect(url_for("booking.dashboard"))

    if booking.payment_status == "paid":
        flash("This booking has already been paid.", "success")
        return redirect(url_for("booking.dashboard"))

    try:
        response = capture_order(order_id)

        if response.get("status") != "COMPLETED":
            raise PayPalError(
                "PayPal has not confirmed that the payment is completed."
            )

        purchase_units = response.get("purchase_units", [])

        if not purchase_units:
            raise PayPalError(
                "PayPal returned an incomplete payment response."
            )

        purchase_unit = purchase_units[0]

        if purchase_unit.get("reference_id") != str(booking.id):
            raise PayPalError(
                "The PayPal order does not match this booking."
            )

        if purchase_unit.get("custom_id") != str(booking.user_id):
            raise PayPalError(
                "The PayPal order does not match the booking owner."
            )

        payments = purchase_unit.get("payments", {})
        captures = payments.get("captures", [])

        if not captures:
            raise PayPalError(
                "PayPal did not return a payment capture."
            )

        capture = captures[0]

        if capture.get("status") != "COMPLETED":
            raise PayPalError(
                "PayPal has not confirmed the payment capture."
            )

        capture_amount = capture.get("amount", {})
        expected_currency = current_app.config.get("PAYPAL_CURRENCY")

        if capture_amount.get("currency_code") != expected_currency:
            raise PayPalError(
                "The PayPal payment currency does not match."
            )

        expected_amount = get_paypal_amount(booking)

        try:
            actual_amount = Decimal(
                str(capture_amount.get("value"))
            )
        except (InvalidOperation, TypeError, ValueError):
            raise PayPalError(
                "PayPal returned an invalid captured amount."
            )

        if actual_amount != expected_amount:
            raise PayPalError(
                "The PayPal payment amount does not match the booking."
            )

        capture_id = capture.get("id")

        if not capture_id:
            raise PayPalError(
                "PayPal did not return a valid capture reference."
            )

        booking.payment_status = "paid"
        booking.status = "approved"
        booking.payment_id = capture_id
<<<<<<< HEAD
        booking.payment_receipt = str(capture_id)
=======
>>>>>>> origin/master

        db.session.commit()

        logger.info(
            "PayPal payment confirmed for booking %s. Capture: %s",
            booking.id,
            capture_id,
        )

        flash(
            "Your PayPal payment was successful. "
            "Your booking has been confirmed.",
            "success",
        )

        return redirect(url_for("booking.dashboard"))

    except (PayPalError, ValueError) as exc:

        db.session.rollback()

        logger.exception(
            "PayPal payment verification failed for booking %s",
            booking.id,
        )

        flash(
            "PayPal payment could not be confirmed: " + str(exc),
            "warning",
        )

        return redirect(url_for("booking.dashboard"))

    except Exception:

        db.session.rollback()

        logger.exception(
            "Unexpected PayPal capture error for booking %s",
            booking.id,
        )

        flash(
            "We could not verify your PayPal payment. "
            "Please check your booking status before retrying.",
            "danger",
        )

        return redirect(url_for("booking.dashboard"))


@payment_bp.route("/paypal/cancel")
@login_required
def paypal_cancel():

    order_id = (request.args.get("token") or "").strip()

    if order_id:
        booking = Booking.query.filter_by(
            payment_id=order_id,
            payment_method="paypal",
        ).first()

        if booking and booking.user_id == current_user.id:
            if booking.payment_status != "paid":
                booking.payment_status = "failed"
                booking.payment_id = None
<<<<<<< HEAD
                booking.payment_receipt = None
=======
>>>>>>> origin/master

                try:
                    db.session.commit()
                except Exception:
                    db.session.rollback()
                    logger.exception(
                        "Could not update cancelled PayPal booking %s",
                        booking.id,
                    )

    flash(
<<<<<<< HEAD
        "PayPal checkout was cancelled. "
        "You can select a payment method again.",
=======
        "PayPal checkout was cancelled. You can select a payment method again.",
>>>>>>> origin/master
        "info",
    )

    return redirect(url_for("booking.dashboard"))


# --------------------------------------------------
# STRIPE
# --------------------------------------------------

def process_stripe_payment(booking):

    flash(
        "Stripe integration is not yet configured.",
        "warning",
    )

    return redirect(
        url_for(
            "payment.select_payment_method",
            booking_id=booking.id,
        )
    )


# --------------------------------------------------
# M-PESA STK PUSH
# --------------------------------------------------

def process_mpesa_payment(booking):

    try:
        if has_pending_payment(booking, method="mpesa"):
            flash(
                "An M-Pesa payment request is already pending. "
<<<<<<< HEAD
                "Please check its status.",
=======
                "Please check your payment status.",
>>>>>>> origin/master
                "info",
            )
            return redirect(url_for("booking.dashboard"))

        phone_number = getattr(current_user, "phone", None)

        if not phone_number:
            flash(
                "Please update your phone number before using M-Pesa.",
                "danger",
            )
            return redirect(
                url_for(
                    "payment.select_payment_method",
                    booking_id=booking.id,
                )
            )

        amount = Decimal(str(booking.total_price))

        if amount <= 0 or amount != amount.to_integral_value():
            flash(
                "Invalid booking payment amount. "
                "M-Pesa payments must use a whole KES amount.",
                "danger",
            )
            return redirect(
                url_for(
                    "payment.select_payment_method",
                    booking_id=booking.id,
                )
            )

        mpesa = get_mpesa_client()

        response = mpesa.initiate_stk_push(
            phone_number=phone_number,
            amount=int(amount),
            reference=f"BOOKING_{booking.id}",
            description="RideNova Car Rental",
        )

        if response.get("error"):

            logger.error(
                "M-Pesa initiation failed for booking %s: %s",
                booking.id,
                response,
            )

            booking.payment_method = None
            booking.payment_status = "failed"
            booking.payment_id = None
<<<<<<< HEAD
            booking.payment_receipt = None
=======
>>>>>>> origin/master

            db.session.commit()

            flash(
                "M-Pesa request failed. Please check the payment "
                "configuration and try again.",
                "danger",
            )

            return redirect(
                url_for(
                    "payment.select_payment_method",
                    booking_id=booking.id,
                )
            )

        checkout_request_id = response.get("CheckoutRequestID")

        if not checkout_request_id:

            logger.error(
                "Missing CheckoutRequestID for booking %s: %s",
                booking.id,
                response,
            )

            flash(
<<<<<<< HEAD
                "Safaricom did not return a valid payment request ID.",
=======
                "Safaricom did not return a payment request ID.",
>>>>>>> origin/master
                "danger",
            )

            return redirect(
                url_for(
                    "payment.select_payment_method",
                    booking_id=booking.id,
                )
            )

        booking.payment_method = "mpesa"
        booking.payment_id = checkout_request_id
<<<<<<< HEAD
        booking.payment_receipt = None
=======
>>>>>>> origin/master
        booking.payment_status = "pending"

        db.session.commit()

        flash(
            "M-Pesa STK Push sent. Enter your PIN on your phone "
            "to complete the payment.",
            "success",
        )

        return redirect(url_for("booking.dashboard"))

    except (InvalidOperation, ValueError) as exc:

        db.session.rollback()

        logger.exception(
            "Invalid M-Pesa payment data for booking %s",
            booking.id,
        )

        flash(str(exc), "danger")

        return redirect(
            url_for(
                "payment.select_payment_method",
                booking_id=booking.id,
            )
        )

    except Exception:

        db.session.rollback()

        logger.exception(
            "M-Pesa payment processing error for booking %s",
            booking.id,
        )

        flash(
            "An unexpected M-Pesa payment error occurred. "
            "Please try again.",
            "danger",
        )

        return redirect(
            url_for(
                "payment.select_payment_method",
                booking_id=booking.id,
            )
        )


# --------------------------------------------------
# PAYPAL WEBHOOK
# --------------------------------------------------

@payment_bp.route("/webhook/paypal", methods=["POST"])
def paypal_webhook():

    return jsonify({
        "status": "received",
        "message": "PayPal webhook endpoint is awaiting verification setup.",
    }), 200


# --------------------------------------------------
# STRIPE WEBHOOK
# --------------------------------------------------

@payment_bp.route("/webhook/stripe", methods=["POST"])
def stripe_webhook():

    return jsonify({
        "status": "ok",
    }), 200


# --------------------------------------------------
# M-PESA CALLBACK
# --------------------------------------------------

@payment_bp.route("/webhook/mpesa", methods=["POST"])
def mpesa_webhook():

    try:
        callback_data = request.get_json(silent=True)

        if not callback_data:
            logger.error("Empty M-Pesa callback received")

            return jsonify({
                "ResultCode": 1,
                "ResultDesc": "Invalid callback",
            }), 400

        mpesa = get_mpesa_client()
<<<<<<< HEAD
=======

>>>>>>> origin/master
        result = mpesa.validate_callback(callback_data)

        logger.info(
            "M-Pesa callback received: %s",
            result,
        )

        checkout_request_id = result.get("checkout_request_id")

        if not checkout_request_id:
            logger.error("Callback missing CheckoutRequestID")

            return jsonify({
                "ResultCode": 0,
                "ResultDesc": "Callback received",
            }), 200

        booking = Booking.query.filter_by(
            payment_id=checkout_request_id,
            payment_method="mpesa",
        ).first()

        if not booking:
            logger.warning(
                "No booking found for CheckoutRequestID: %s",
                checkout_request_id,
            )

            return jsonify({
                "ResultCode": 0,
                "ResultDesc": "Callback received",
            }), 200

        if booking.payment_status == "paid":
            return jsonify({
                "ResultCode": 0,
                "ResultDesc": "Payment already processed",
            }), 200

        if result.get("status") == "success":

            details = result.get("transaction_details", {})

            received_amount = details.get("amount")
            receipt = details.get("receipt")
            received_phone = details.get("phone")

            if received_amount is None or not receipt:
                logger.error(
                    "Missing transaction amount or receipt for booking %s",
                    booking.id,
                )

                return jsonify({
                    "ResultCode": 0,
                    "ResultDesc": "Callback received",
                }), 200

            try:
                expected_amount = Decimal(str(booking.total_price))
                actual_amount = Decimal(str(received_amount))

<<<<<<< HEAD
            except (InvalidOperation, ValueError, TypeError):
=======
            except (InvalidOperation, ValueError):
>>>>>>> origin/master

                logger.error(
                    "Invalid callback amount for booking %s",
                    booking.id,
                )

                return jsonify({
                    "ResultCode": 0,
                    "ResultDesc": "Callback received",
                }), 200

            if actual_amount != expected_amount:
                logger.error(
<<<<<<< HEAD
                    "Payment amount mismatch for booking %s. "
                    "Expected: %s, received: %s",
                    booking.id,
                    expected_amount,
                    actual_amount,
=======
                    "Payment amount mismatch for booking %s",
                    booking.id,
>>>>>>> origin/master
                )

                return jsonify({
                    "ResultCode": 0,
                    "ResultDesc": "Callback received",
                }), 200

<<<<<<< HEAD
            # Save the actual Safaricom receipt number.
            # Keep payment_id as the CheckoutRequestID.
            booking.payment_receipt = str(receipt).strip()
=======
>>>>>>> origin/master
            booking.payment_status = "paid"
            booking.status = "approved"

            db.session.commit()

            logger.info(
                "M-Pesa payment confirmed for booking %s. "
                "Receipt: %s, Phone: %s",
                booking.id,
<<<<<<< HEAD
                booking.payment_receipt,
=======
                receipt,
>>>>>>> origin/master
                received_phone,
            )

        elif result.get("status") == "failed":

            booking.payment_status = "failed"

            db.session.commit()

            logger.warning(
                "M-Pesa payment failed for booking %s: %s",
                booking.id,
                result.get("result_desc"),
            )

        else:
            logger.warning(
                "Unrecognized M-Pesa callback: %s",
                result,
            )

        return jsonify({
            "ResultCode": 0,
            "ResultDesc": "Success",
        }), 200

    except Exception:

        db.session.rollback()

        logger.exception("Error processing M-Pesa callback")

        return jsonify({
            "ResultCode": 1,
            "ResultDesc": "Callback processing error",
        }), 500


# --------------------------------------------------
# CHECK M-PESA PAYMENT STATUS
# --------------------------------------------------

@payment_bp.route("/check-payment/<int:booking_id>")
@login_required
def check_mpesa_payment(booking_id):

    booking = get_booking_or_deny(booking_id)

    if booking is None:
        return jsonify({
            "error": "Access denied",
        }), 403

    if booking.payment_method != "mpesa":
        return jsonify({
            "error": "Not an M-Pesa payment",
        }), 400

    if not booking.payment_id:
        return jsonify({
            "status": booking.payment_status,
            "message": "Payment not initiated",
        }), 200

    try:
        mpesa = get_mpesa_client()

        response = mpesa.query_stk_push(
            booking.payment_id
        )

        return jsonify({
            "status": booking.payment_status,
            "payment_id": booking.payment_id,
<<<<<<< HEAD
            "payment_receipt": booking.payment_receipt,
=======
>>>>>>> origin/master
            "response": response,
        }), 200

    except Exception:

        logger.exception(
            "Payment status query failed for booking %s",
            booking.id,
        )

        return jsonify({
            "error": "Could not check payment status",
        }), 500
<<<<<<< HEAD


# --------------------------------------------------
# DOWNLOAD PAYMENT RECEIPT
# --------------------------------------------------

@payment_bp.route("/receipt/<int:booking_id>")
@login_required
def download_receipt(booking_id):
    """
    Generate and download a PDF receipt for a successfully paid booking.

    Access is restricted to the owner of the booking. Unpaid bookings
    cannot receive a payment receipt.
    """

    booking = get_booking_or_deny(booking_id)

    if booking is None:
        return redirect(url_for("booking.dashboard"))

    if booking.payment_status != "paid":
        flash(
            "A receipt is available only after payment has been confirmed.",
            "warning",
        )
        return redirect(url_for("booking.dashboard"))

    try:
        pdf_buffer = generate_payment_receipt(booking)

        filename = f"RideNova_Receipt_RN-{booking.id:06d}.pdf"

        return send_file(
            pdf_buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=filename,
            max_age=0,
        )

    except ValueError as exc:
        logger.warning(
            "Receipt unavailable for booking %s: %s",
            booking.id,
            exc,
        )
        flash(str(exc), "warning")
        return redirect(url_for("booking.dashboard"))

    except Exception:
        logger.exception(
            "Could not generate payment receipt for booking %s",
            booking.id,
        )
        flash(
            "We could not generate your receipt right now. Please try again later.",
            "danger",
        )
        return redirect(url_for("booking.dashboard"))
=======
>>>>>>> origin/master
