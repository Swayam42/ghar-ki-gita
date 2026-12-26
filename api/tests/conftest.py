import os
import sys
from pathlib import Path

API_ROOT = Path(__file__).resolve().parents[1]
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

# Keep pytest from spending Sarvam credits even if a local .env has a key.
os.environ["SARVAM_API_KEY"] = ""

from app.config import get_settings
from app.rate_limit import reset as reset_rate_limit

get_settings.cache_clear()


def pytest_runtest_setup():
    reset_rate_limit()
