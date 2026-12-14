"""Settings. Change here, or set an environment variable."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SQLITE_PATH = os.getenv("SQLITE_PATH", os.path.join(BASE_DIR, "chatbot.db"))   # created automatically
HOST = os.getenv("HOST", "127.0.0.1")        # 127.0.0.1 = only this computer. Use 0.0.0.0 to share on your network
PORT = int(os.getenv("PORT", "8000"))

# Set RESULTS_ENABLED=false to switch OFF the exam-result lookup completely.
RESULTS_ENABLED = os.getenv("RESULTS_ENABLED", "true").lower() == "true"

# Login brute-force protection: max wrong passwords per roll number + IP
LOGIN_MAX_FAILS = int(os.getenv("LOGIN_MAX_FAILS", "5"))
LOGIN_LOCK_SECONDS = int(os.getenv("LOGIN_LOCK_SECONDS", "300"))
