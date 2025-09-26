import os
import sys
from dotenv import load_dotenv

# Allow running from project root and scripts dir
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, os.pardir))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

from app.db import get_mongo_db  # noqa: E402
from app.utils import hash_password  # noqa: E402


def main():
    db = get_mongo_db()
    users = db["users"]
    questions = db["questions"]

    # Demo user
    users.update_one(
        {"email": "student@example.com"},
        {"$setOnInsert": {
            "name": "Demo Student",
            "email": "student@example.com",
            "password": hash_password("password123"),
        }},
        upsert=True,
    )

    seed = [
        # Math basics
        {"exam_id": "exam_math_basics", "subject": "Math", "id": "Q1", "text": "2 + 2 = ?", "options": ["3", "4", "5", "6"], "answer": "4"},
        {"exam_id": "exam_math_basics", "subject": "Math", "id": "Q2", "text": "5 - 3 = ?", "options": ["1", "2", "3", "4"], "answer": "2"},
        # Science basics
        {"exam_id": "exam_science_basics", "subject": "Science", "id": "Q1", "text": "Water formula?", "options": ["H2O", "CO2", "O2", "NaCl"], "answer": "H2O"},
        {"exam_id": "exam_science_basics", "subject": "Science", "id": "Q2", "text": "Planet known as Red Planet?", "options": ["Venus", "Mars", "Jupiter", "Mercury"], "answer": "Mars"},
        # GK basics
        {"exam_id": "exam_gk_basics", "subject": "General Knowledge", "id": "Q1", "text": "Capital of France?", "options": ["Berlin", "Paris", "Rome", "Madrid"], "answer": "Paris"},
        {"exam_id": "exam_gk_basics", "subject": "General Knowledge", "id": "Q2", "text": "Largest ocean?", "options": ["Indian", "Pacific", "Atlantic", "Arctic"], "answer": "Pacific"},
    ]

    for q in seed:
        questions.update_one(
            {"exam_id": q["exam_id"], "id": q["id"]},
            {"$set": q},
            upsert=True,
        )

    print("Inserted/updated demo user and multiple exams with questions.")


if __name__ == "__main__":
    main()
