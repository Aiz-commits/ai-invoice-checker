"""Project settings. Values that the design fixes live here, not in the checks."""
import os

from dotenv import load_dotenv

load_dotenv()

# Moroccan VAT rates in percent (0 = exempt), by first year they apply. The 2024 reform moved the old
# 14 % and 7 % rates step by step to 20 % and 10 %, reached on 1 January 2026.
# Source (secondary, not the DGI text): https://upsilon-consulting.com/reforme-tva-maroc-2024-2026/
VAT_RATES_FROM: dict[int, tuple[int, ...]] = {
    0: (20, 14, 10, 7, 0),
    2024: (20, 16, 13, 12, 11, 10, 8, 0),
    2025: (20, 18, 15, 12, 10, 9, 0),
    2026: (20, 10, 0),
}


def vat_rates(year: int) -> tuple[int, ...]:
    """Rates in force in a given year."""
    return VAT_RATES_FROM[max(start for start in VAT_RATES_FROM if start <= year)]

# C5: invoices older than this many days get a warning.
MAX_AGE_DAYS = 730

# AI reader model. Checked against the live model list before the first real run.
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# Private mode: a local AI server on this computer (default: Magnitude, https://github.com/magnitudedev/magnitude).
LOCAL_AI_URL: str = os.getenv("LOCAL_AI_URL", "http://127.0.0.1:10100/inference/v1").rstrip("/")
LOCAL_AI_MODEL: str = os.getenv("LOCAL_AI_MODEL", "hf:unsloth/Qwen3.5-4B-MTP-GGUF/Qwen3.5-4B-UD-Q4_K_XL.gguf")
