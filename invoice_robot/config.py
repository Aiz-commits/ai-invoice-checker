"""Project settings. Values that the design fixes live here, not in the checks."""
import os

from dotenv import load_dotenv

load_dotenv()

# Moroccan VAT rates in percent (0 = exempt). A setting, not hard-coded in checks.
VAT_RATES: tuple[int, ...] = (20, 14, 10, 7, 0)

# C5: invoices older than this many days get a warning.
MAX_AGE_DAYS = 730

# AI reader model. Checked against the live model list before the first real run.
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
