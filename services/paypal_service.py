
import logging

import requests
from flask import current_app


logger = logging.getLogger(__name__)


class PayPalError(Exception):
    """Raised when a PayPal API operation fails."""
    pass


def get_paypal_base_url():
    """Get the configured PayPal Sandbox or Live API URL."""

    base_url = current_app.config.get("PAYPAL_BASE_URL")

    if not base_url:
        raise PayPalError("PayPal API URL is not configured.")

    return base_url.rstrip("/")


def get_access_token():
    """Authenticate with PayPal and return an access token."""

    client_id = current_app.config.get("PAYPAL_CLIENT_ID")
    client_secret = current_app.config.get("PAYPAL_CLIENT_SECRET")

    if not client_id or not client_secret:
        raise PayPalError("PayPal credentials are not configured.")

    try:
        response = requests.post(
            f"{get_paypal_base_url()}/v1/oauth2/token",
            auth=(client_id, client_secret),
            headers={
                "Accept": "application/json",
                "Accept-Language": "en_US",
            },
            data={
                "grant_type": "client_credentials",
            },
            timeout=20,
        )

        response.raise_for_status()

        data = response.json()
        access_token = data.get("access_token")

        if not access_token:
            raise PayPalError(
                "PayPal did not return an access token."
            )

        return access_token

    except requests.RequestException as exc:

        error_details = ""

        if exc.response is not None:
            error_details = exc.response.text[:1000]

        logger.error(
            "PayPal authentication failed: %s",
            error_details or str(exc),
        )

        raise PayPalError(
            "Could not authenticate with PayPal. "
            "Check your Sandbox credentials."
        ) from exc


def paypal_request(method, endpoint, payload=None):
    """Send an authenticated request to the PayPal REST API."""

    token = get_access_token()

    try:
        response = requests.request(
            method=method,
            url=f"{get_paypal_base_url()}{endpoint}",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            json=payload,
            timeout=30,
        )

        response.raise_for_status()

        if not response.content:
            return {}

        return response.json()

    except requests.RequestException as exc:

        error_details = ""

        if exc.response is not None:
            error_details = exc.response.text[:1000]

        logger.error(
            "PayPal API request failed (%s %s): %s",
            method,
            endpoint,
            error_details or str(exc),
        )

        raise PayPalError(
            "PayPal could not process the request. "
            "Please try again."
        ) from exc

    except ValueError as exc:

        logger.exception(
            "Invalid JSON response from PayPal."
        )

        raise PayPalError(
            "PayPal returned an invalid response."
        ) from exc


def create_order(booking, amount_usd):
    """
    Create a PayPal checkout order.

    amount_usd must already be converted from the booking's KES amount.
    """

    currency = current_app.config.get(
        "PAYPAL_CURRENCY",
        "USD",
    )

    return_url = current_app.config.get(
        "PAYPAL_RETURN_URL"
    )

    cancel_url = current_app.config.get(
        "PAYPAL_CANCEL_URL"
    )

    if not return_url or not cancel_url:
        raise PayPalError(
            "PayPal return and cancel URLs are not configured."
        )

    if amount_usd <= 0:
        raise PayPalError(
            "The PayPal payment amount must be greater than zero."
        )

    payload = {
        "intent": "CAPTURE",
        "purchase_units": [
            {
                "reference_id": str(booking.id),
                "custom_id": str(booking.user_id),
                "description": (
                    f"RideNova car rental booking #{booking.id}"
                ),
                "amount": {
                    "currency_code": currency,
                    "value": format(amount_usd, ".2f"),
                },
            }
        ],
        "payment_source": {
            "paypal": {
                "experience_context": {
                    "brand_name": "RideNova",
                    "shipping_preference": "NO_SHIPPING",
                    "user_action": "PAY_NOW",
                    "return_url": return_url,
                    "cancel_url": cancel_url,
                }
            }
        },
    }

    return paypal_request(
        "POST",
        "/v2/checkout/orders",
        payload,
    )


def capture_order(order_id):
    """Capture an approved PayPal checkout order."""

    if not order_id:
        raise PayPalError(
            "A valid PayPal order ID is required."
        )

    return paypal_request(
        "POST",
        f"/v2/checkout/orders/{order_id}/capture",
        {},
    )
