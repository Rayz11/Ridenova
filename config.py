
from datetime import timedelta
from pathlib import Path
from urllib.parse import quote_plus
import os

from dotenv import load_dotenv


# ==================================================
# PROJECT CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

# Load local .env when available.
# Existing system/deployment environment variables take priority.
load_dotenv(BASE_DIR / ".env", override=False)


def get_env(name, default=""):
    """Read and clean an environment variable."""
    return os.getenv(name, default).strip()


# ==================================================
# DATABASE CONFIGURATION
# ==================================================

def get_database_url():
    """Support local XAMPP MySQL and Neon PostgreSQL."""

    is_render = bool(get_env("RENDER"))
    default_mode = "neon" if is_render else "mysql"

    database_mode = get_env(
        "DATABASE_MODE",
        default_mode
    ).lower()

    database_url = get_env("DATABASE_URL")

    # ----------------------------------------------
    # LOCAL XAMPP MYSQL
    # ----------------------------------------------

    if database_mode in ("mysql", "xampp"):

        if is_render:
            raise RuntimeError(
                "XAMPP MySQL cannot be used on Render. "
                "Set DATABASE_MODE=neon and configure DATABASE_URL."
            )

        host = get_env("MYSQL_HOST", "localhost")
        port = get_env("MYSQL_PORT", "3306")
        user = get_env("MYSQL_USER", "root")
        password = get_env("MYSQL_PASSWORD")
        database = get_env(
            "MYSQL_DB",
            "car_rental_system"
        )

        return (
            f"mysql+pymysql://{quote_plus(user)}:"
            f"{quote_plus(password)}@{host}:{port}/{database}"
            "?charset=utf8mb4"
        )

    # ----------------------------------------------
    # NEON POSTGRESQL
    # ----------------------------------------------

    if database_mode in ("neon", "postgres", "postgresql"):

        if not database_url:
            raise RuntimeError(
                "DATABASE_URL is missing. "
                "Configure your Neon PostgreSQL connection "
                "in your deployment environment."
            )

        if database_url.startswith("postgres://"):
            database_url = database_url.replace(
                "postgres://",
                "postgresql+psycopg://",
                1
            )

        elif database_url.startswith("postgresql://"):
            database_url = database_url.replace(
                "postgresql://",
                "postgresql+psycopg://",
                1
            )

        elif not database_url.startswith(
            "postgresql+psycopg://"
        ):
            raise RuntimeError(
                "Invalid PostgreSQL DATABASE_URL."
            )

        return database_url

    raise RuntimeError(
        "Invalid DATABASE_MODE. Use mysql or neon."
    )


# ==================================================
# FLASK CONFIGURATION
# ==================================================

class Config:

    # ----------------------------------------------
    # APPLICATION SECURITY
    # ----------------------------------------------

    SECRET_KEY = get_env(
        "SECRET_KEY",
        "change-this-secret-in-production"
    )

    # ----------------------------------------------
    # DATABASE
    # ----------------------------------------------

    DATABASE_MODE = get_env(
        "DATABASE_MODE",
        "neon" if get_env("RENDER") else "mysql"
    ).lower()

    SQLALCHEMY_DATABASE_URI = get_database_url()

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False

    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }

    # MySQL settings
    MYSQL_HOST = get_env("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(get_env("MYSQL_PORT", "3306"))
    MYSQL_USER = get_env("MYSQL_USER", "root")
    MYSQL_PASSWORD = get_env("MYSQL_PASSWORD")
    MYSQL_DB = get_env(
        "MYSQL_DB",
        "car_rental_system"
    )

    # ----------------------------------------------
    # SESSION
    # ----------------------------------------------

    PERMANENT_SESSION_LIFETIME = timedelta(days=1)

    SESSION_COOKIE_SECURE = (
        get_env("SESSION_COOKIE_SECURE", "false").lower()
        == "true"
    )

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # ----------------------------------------------
    # UPLOADS
    # ----------------------------------------------

    MAX_CONTENT_LENGTH = 10 * 1024 * 1024

    UPLOAD_FOLDER = os.path.join(
        str(BASE_DIR),
        "static",
        "uploads"
    )

    ALLOWED_EXTENSIONS = {
        "jpg",
        "jpeg",
        "png",
        "gif",
    }

    # ----------------------------------------------
    # EMAIL - GMAIL SMTP
    # ----------------------------------------------

    MAIL_SERVER = get_env(
        "MAIL_SERVER",
        "smtp.gmail.com"
    )

    MAIL_PORT = int(get_env("MAIL_PORT", "587"))

    MAIL_USE_TLS = True
    MAIL_USE_SSL = False

    MAIL_USERNAME = get_env("MAIL_USERNAME")
    MAIL_PASSWORD = get_env("MAIL_PASSWORD")

    MAIL_SENDER_NAME = get_env(
        "MAIL_SENDER_NAME",
        "RideNova Car Rental"
    )

    MAIL_DEFAULT_SENDER = (
        MAIL_SENDER_NAME,
        get_env("MAIL_DEFAULT_SENDER", MAIL_USERNAME)
    )

    # ----------------------------------------------
    # CURRENCY
    # ----------------------------------------------

    CURRENCY = "KES"
    CURRENCY_SYMBOL = "KES"
    CURRENCY_LOCALE = "en_KE"

    # ----------------------------------------------
    # M-PESA DARAJA
    # ----------------------------------------------

    MPESA_ENV = get_env(
        "MPESA_ENV",
        "sandbox"
    ).lower()

    MPESA_CONSUMER_KEY = get_env(
        "MPESA_CONSUMER_KEY"
    )

    MPESA_CONSUMER_SECRET = get_env(
        "MPESA_CONSUMER_SECRET"
    )

    MPESA_SHORTCODE = get_env(
        "MPESA_SHORTCODE",
        "174379"
    )

    MPESA_PASSKEY = get_env(
        "MPESA_PASSKEY"
    )

    MPESA_CALLBACK_URL = get_env(
        "MPESA_CALLBACK_URL"
    )

    MPESA_CONFIRMATION_URL = get_env(
        "MPESA_CONFIRMATION_URL"
    )

    # ----------------------------------------------
    # PAYPAL
    # ----------------------------------------------

    PAYPAL_MODE = get_env(
        "PAYPAL_MODE",
        "sandbox"
    ).lower()

    PAYPAL_CLIENT_ID = get_env(
        "PAYPAL_CLIENT_ID"
    )

    PAYPAL_CLIENT_SECRET = get_env(
        "PAYPAL_CLIENT_SECRET"
    )

    PAYPAL_CURRENCY = get_env(
        "PAYPAL_CURRENCY",
        "USD"
    ).upper()

    KES_TO_USD_RATE = get_env(
        "KES_TO_USD_RATE",
        "0.0077"
    )

    if PAYPAL_MODE not in ("sandbox", "live"):
        raise ValueError(
            "PAYPAL_MODE must be either sandbox or live."
        )

    PAYPAL_BASE_URL = (
        "https://api-m.sandbox.paypal.com"
        if PAYPAL_MODE == "sandbox"
        else "https://api-m.paypal.com"
    )

    PAYPAL_RETURN_URL = get_env(
        "PAYPAL_RETURN_URL"
    )

    PAYPAL_CANCEL_URL = get_env(
        "PAYPAL_CANCEL_URL"
    )

    # ----------------------------------------------
    # STRIPE - OPTIONAL
    # ----------------------------------------------

    STRIPE_PUBLIC_KEY = get_env(
        "STRIPE_PUBLIC_KEY"
    )

    STRIPE_SECRET_KEY = get_env(
        "STRIPE_SECRET_KEY"
    )
