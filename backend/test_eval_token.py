
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.main import app
from app.database import engine
from app.models import User


client = TestClient(app)


def run_test():
    email = None

    try:
        response = client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanuts"],
                "city": "Hyderabad",
                "budget": 500
            }
        )

        assert response.status_code == 200, response.text

        data = response.json()

        assert "token" in data
        assert data["token"]
        assert data["token_type"] == "bearer"

        print("1. Evaluation token created: SUCCESS")

        user_data = data["user"]
        email = None

        user_id = user_data["id"]

        with Session(engine) as session:
            user = session.get(User, user_id)

            assert user is not None
            assert user.city == "Hyderabad"
            assert user.diet == "veg"
            assert "peanuts" in user.allergens
            assert float(user.budget) == 500

            email = user.email

        print("2. Evaluation user profile saved: SUCCESS")

        profile_response = client.get(
            "/api/auth/me",
            headers={
                "Authorization": f"Bearer {data['token']}"
            }
        )

        assert profile_response.status_code == 200, profile_response.text

        profile = profile_response.json()

        assert profile["city"] == "Hyderabad"
        assert profile["diet"] == "veg"
        assert "peanuts" in profile["allergens"]

        print("3. Evaluation token authenticates successfully: SUCCESS")

        invalid_response = client.post(
            "/api/eval/token",
            json={
                "diet": "invalid",
                "allergens": [],
                "city": "Hyderabad",
                "budget": 500
            }
        )

        assert invalid_response.status_code == 400

        print("4. Invalid diet rejected: SUCCESS")

        print("\nALL EVALUATION TOKEN TESTS PASSED")

    finally:
        if email:
            with Session(engine) as session:
                user = session.scalar(
                    select(User).where(User.email == email)
                )

                if user:
                    session.delete(user)
                    session.commit()

            print("Temporary evaluation user cleaned up.")


if __name__ == "__main__":
    run_test()
