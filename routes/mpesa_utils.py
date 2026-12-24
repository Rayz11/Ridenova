
import re
import base64
import requests

from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
from requests.auth import HTTPBasicAuth
from flask import current_app


class MpesaAPI:
    """Safaricom Daraja M-Pesa Express integration."""

    def __init__(self):
        self.consumer_key = (
            current_app.config.get("MPESA_CONSUMER_KEY", "").strip()
        )
        self.consumer_secret = (
            current_app.config.get("MPESA_CONSUMER_SECRET", "").strip()
        )
        self.shortcode = str(
            current_app.config.get("MPESA_SHORTCODE", "")
        ).strip()
        self.passkey = str(
            current_app.config.get("MPESA_PASSKEY", "")
        ).strip()
        self.env = str(
            current_app.config.get("MPESA_ENV", "sandbox")
        ).strip().lower()

        self.callback_url = str(
            current_app.config.get("MPESA_CALLBACK_URL", "")
        ).strip()

        if self.env == "sandbox":
            base_url = "https://sandbox.safaricom.co.ke"
        elif self.env == "production":
            base_url = "https://api.safaricom.co.ke"
        else:
            raise ValueError("Invalid MPESA_ENV configuration")

        self.auth_url = f"{base_url}/oauth/v1/generate"
        self.initiate_url = (
            f"{base_url}/mpesa/stkpush/v1/processrequest"
        )
        self.query_url = (
            f"{base_url}/mpesa/stkpushquery/v1/query"
        )

    def get_timestamp(self):
        return datetime.now(
            ZoneInfo("Africa/Nairobi")
        ).strftime("%Y%m%d%H%M%S")

    def get_auth_token(self):
        if not self.consumer_key or not self.consumer_secret:
            return {"error": "Missing Daraja credentials"}

        try:
            response = requests.get(
                self.auth_url,
                params={"grant_type": "client_credentials"},
                auth=HTTPBasicAuth(
                    self.consumer_key,
                    self.consumer_secret
                ),
                timeout=30
            )

            try:
                result = response.json()
            except ValueError:
                result = {"response": response.text}

            if not response.ok:
                current_app.logger.error(
                    "Daraja OAuth rejected: HTTP %s - %s",
                    response.status_code,
                    result
                )
                return {"error": "Authentication failed"}

            token = result.get("access_token")

            if not token:
                return {"error": "No access token returned"}

            return token

        except requests.RequestException:
            current_app.logger.exception(
                "Daraja OAuth connection failed"
            )
            return {"error": "Could not connect to Safaricom"}

    def format_phone_number(self, phone):
        phone = re.sub(r"\D", "", str(phone))

        if phone.startswith("0") and len(phone) == 10:
            phone = "254" + phone[1:]
        elif phone.startswith("7") and len(phone) == 9:
            phone = "254" + phone
        elif phone.startswith("254") and len(phone) == 12:
            pass
        else:
            raise ValueError("Invalid Kenyan phone number")

        return phone

    def generate_password(self, timestamp):
        if not self.shortcode or not self.passkey:
            raise ValueError(
                "Missing shortcode or M-Pesa passkey"
            )

        raw = self.shortcode + self.passkey + timestamp

        return base64.b64encode(
            raw.encode("utf-8")
        ).decode("utf-8")

    def initiate_stk_push(
        self,
        phone_number,
        amount,
        reference,
        description
    ):
        try:
            if not self.callback_url.startswith("https://"):
                return {
                    "error": "A public HTTPS callback URL is required"
                }

            phone_number = self.format_phone_number(phone_number)

            amount = Decimal(str(amount))

            if (
                amount <= 0
                or amount != amount.to_integral_value()
            ):
                return {
                    "error": "Payment amount must be a positive whole number"
                }

            if not self.shortcode or not self.passkey:
                return {
                    "error": "Shortcode or passkey is missing"
                }

            token = self.get_auth_token()

            if not token or isinstance(token, dict):
                return {
                    "error": "Failed to obtain M-Pesa authentication token"
                }

            timestamp = self.get_timestamp()
            password = self.generate_password(timestamp)

            payload = {
                "BusinessShortCode": self.shortcode,
                "Password": password,
                "Timestamp": timestamp,
                "TransactionType": "CustomerPayBillOnline",
                "Amount": int(amount),
                "PartyA": phone_number,
                "PartyB": self.shortcode,
                "PhoneNumber": phone_number,
                "CallBackURL": self.callback_url,
                "AccountReference": str(reference)[:12],
                "TransactionDesc": str(description)[:13]
            }

            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            }

            response = requests.post(
                self.initiate_url,
                json=payload,
                headers=headers,
                timeout=30
            )

            try:
                result = response.json()
            except ValueError:
                result = {"response": response.text}

            # Safe diagnostic logging
            current_app.logger.info(
                "========== DARAJA STK DEBUG =========="
            )
            current_app.logger.info(
                "Endpoint: %s", self.initiate_url
            )
            current_app.logger.info(
                "HTTP Status: %s", response.status_code
            )
            current_app.logger.info(
                "Shortcode: %s", self.shortcode
            )
            current_app.logger.info(
                "Transaction Type: %s",
                payload["TransactionType"]
            )
            current_app.logger.info(
                "Amount: %s", payload["Amount"]
            )
            current_app.logger.info(
                "Phone: %s", phone_number
            )
            current_app.logger.info(
                "Timestamp: %s", timestamp
            )
            current_app.logger.info(
                "Callback configured: %s",
                bool(self.callback_url)
            )
            current_app.logger.info(
                "Safaricom response: %s", result
            )
            current_app.logger.info(
                "======================================"
            )

            if not response.ok:
                current_app.logger.error(
                    "STK Push rejected: HTTP %s - %s",
                    response.status_code,
                    result
                )

                return {
                    "error": "Safaricom rejected STK Push request",
                    "status_code": response.status_code,
                    "details": result
                }

            return result

        except requests.RequestException:
            current_app.logger.exception(
                "STK Push network error"
            )
            return {"error": "Could not connect to Safaricom"}

        except Exception as e:
            current_app.logger.exception(
                "STK Push processing error"
            )
            return {"error": str(e)}

    def query_stk_push(self, checkout_request_id):
        try:
            token = self.get_auth_token()

            if not token or isinstance(token, dict):
                return {"error": "Authentication failed"}

            timestamp = self.get_timestamp()
            password = self.generate_password(timestamp)

            payload = {
                "BusinessShortCode": self.shortcode,
                "Password": password,
                "Timestamp": timestamp,
                "CheckoutRequestID": checkout_request_id
            }

            response = requests.post(
                self.query_url,
                json=payload,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json"
                },
                timeout=30
            )

            try:
                result = response.json()
            except ValueError:
                result = {"response": response.text}

            if not response.ok:
                current_app.logger.error(
                    "STK query rejected: HTTP %s - %s",
                    response.status_code,
                    result
                )

                return {
                    "error": "Payment query failed",
                    "status_code": response.status_code,
                    "details": result
                }

            return result

        except Exception:
            current_app.logger.exception(
                "STK query error"
            )
            return {"error": "Could not query M-Pesa payment"}

    def validate_callback(self, callback_data):
        try:
            stk_callback = (
                callback_data.get("Body", {})
                .get("stkCallback", {})
            )

            if not stk_callback:
                return {"error": "Invalid callback format"}

            result_code = stk_callback.get("ResultCode")
            checkout_id = stk_callback.get("CheckoutRequestID")

            if result_code == 0:
                items = (
                    stk_callback.get("CallbackMetadata", {})
                    .get("Item", [])
                )

                details = {
                    item.get("Name"): item.get("Value")
                    for item in items
                }

                return {
                    "status": "success",
                    "checkout_request_id": checkout_id,
                    "transaction_details": {
                        "amount": details.get("Amount"),
                        "receipt": details.get("MpesaReceiptNumber"),
                        "phone": details.get("PhoneNumber"),
                        "timestamp": details.get("TransactionDate")
                    }
                }

            return {
                "status": "failed",
                "checkout_request_id": checkout_id,
                "result_code": result_code,
                "result_desc": stk_callback.get("ResultDesc")
            }

        except Exception:
            current_app.logger.exception(
                "Callback parsing error"
            )
            return {"error": "Callback parsing failed"}


def get_mpesa_client():
    return MpesaAPI()
