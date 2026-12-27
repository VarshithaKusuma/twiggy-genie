import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"

sys.path.insert(0, str(BACKEND_DIR))
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Base, Restaurant, Dish


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"


def load_json(filename):
    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def seed_restaurants(session):
    restaurants_data = load_json("restaurants.json")

    added = 0

    for item in restaurants_data:
        existing = session.get(Restaurant, item["id"])

        if existing:
            continue

        restaurant = Restaurant(
            id=item["id"],
            name=item["name"],
            city=item["city"],
            cuisine=item["cuisine"],
            description=item.get("description"),
            lat=item["lat"],
            lng=item["lng"],
            rating=item["rating"],
            open_hours=item["open_hours"],
            is_open=item["is_open"],
            price_band=item["price_band"],
        )

        session.add(restaurant)
        added += 1

    session.flush()
    print(f"Restaurants added: {added}")


def seed_dishes(session):
    dishes_data = load_json("dishes.json")

    added = 0

    for item in dishes_data:
        existing = session.get(Dish, item["id"])

        if existing:
            continue

        dish = Dish(
            id=item["id"],
            restaurant_id=item["restaurant_id"],
            name=item["name"],
            veg_type=item["veg_type"],
            jain_friendly=item["jain_friendly"],
            spice_level=item["spice_level"],
            allergens=json.dumps(item["allergens"]),
            price=item["price"],
            prep_minutes=item["prep_minutes"],
            rating=item["rating"],
        )

        session.add(dish)
        added += 1

    session.flush()
    print(f"Dishes added: {added}")


def seed_database():
    with Session(engine) as session:
        try:
            seed_restaurants(session)
            seed_dishes(session)

            session.commit()
            print("Twiggy Genie dataset imported successfully!")

        except Exception:
            session.rollback()
            raise


if __name__ == "__main__":
    seed_database()
