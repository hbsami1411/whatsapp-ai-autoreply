import os
import sys
from pathlib import Path

# Make the project root importable and keep tests credential-free.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("VERIFY_TOKEN", "test-verify-token")
os.environ.setdefault("WHATSAPP_TOKEN", "")
os.environ.setdefault("PHONE_NUMBER_ID", "")
os.environ.setdefault("OPENAI_API_KEY", "")
os.environ.setdefault("META_APP_SECRET", "")
os.environ.setdefault("COOLDOWN_SECONDS", "0")
