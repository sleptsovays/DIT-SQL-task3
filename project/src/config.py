from pathlib import Path
from dotenv import load_dotenv
import os

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"
SQL_DIR = PROJECT_ROOT / "sql"

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://etl_user:etl_password@localhost:5432/etl_db",
)

VALID_CURRENCIES = {"RUB", "USD", "EUR"}
VALID_ORDER_STATUSES = {"completed", "processing", "cancelled"}
VALID_PAYMENT_METHODS = {"card", "paypal", "bank_transfer"}
VALID_EVENT_TYPES = {"view", "click", "purchase", "login", "logout"}
