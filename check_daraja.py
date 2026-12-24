
import os
from pathlib import Path
import requests
from requests.auth import HTTPBasicAuth
from dotenv import load_dotenv

# Locate .env beside this script
project_root = Path(__file__).resolve().parent
env_file = project_root / ".env"

print("Project directory:", project_root)
print(".env exists:", env_file.exists())

if not env_file.exists():
    raise FileNotFoundError(
        f".env file not found at {env_file}"
    )

load_dotenv(dotenv_path=env_file, override=True)

environment = os.getenv("MPESA_ENV", "").strip()
key = os.getenv("MPESA_CONSUMER_KEY", "").strip()
secret = os.getenv("MPESA_CONSUMER_SECRET", "").strip()

print("Environment:", environment)
print("Consumer key loaded:", bool(key))
print("Consumer secret loaded:", bool(secret))

if not key or not secret:
    raise ValueError("Daraja credentials are missing from .env")

if environment != "sandbox":
    raise ValueError("Expected sandbox environment")

url = "https://sandbox.safaricom.co.ke/oauth/v1/generate"

response = requests.get(
    url,
    params={"grant_type": "client_credentials"},
    auth=HTTPBasicAuth(key, secret),
    timeout=30
)

print("HTTP Status:", response.status_code)
print("Response:", response.text)

if response.ok:
    print("SUCCESS: Daraja authentication working!")
