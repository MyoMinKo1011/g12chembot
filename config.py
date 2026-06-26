import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")

_admin_ids = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = (
    [int(uid.strip()) for uid in _admin_ids.split(",") if uid.strip()]
    if _admin_ids
    else []
)

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

VOLUME_DATA_DIR = os.getenv("VOLUME_DATA_DIR", os.path.join(PROJECT_ROOT, "data"))
DB_PATH = os.path.join(VOLUME_DATA_DIR, "chemistry.db")
QUESTIONS_PATH = os.path.join(VOLUME_DATA_DIR, "chemistry.json")
BUNDLED_QUESTIONS = os.path.join(PROJECT_ROOT, "questions", "chemistry.json")

QUESTIONS_PER_SESSION = 10
FUZZY_THRESHOLD = 0.8
