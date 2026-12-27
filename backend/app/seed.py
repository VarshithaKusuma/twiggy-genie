
import json
from pathlib import Path

from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert

from app.database import engine
from app.models import Restaurant, Dish


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"


def load_json(filename):
    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def seed_database():
    restaurants_data = load_json("restaurants.json")
    dishes_data = load_json("dishes.json")

    restaurant_rows = [
        {
            "id": item["id"],
            "name": item["name"],
            "city": item["city"],
            "cuisine": item["cuisine"],
            "description": item.get("description"),
            "lat": item["lat"],
            "lng": item["lng"],
            "rating": item["rating"],
            "open_hours": item["open_hours"],
            "is_open": item["is_open"],
            "price_band": item["price_band"],
        }
        for item in restaurants_data
    ]

    dish_rows = [
        {
            "id": item["id"],
            "restaurant_id": item["restaurant_id"],
            "name": item["name"],
            "veg_type": item["veg_type"],
            "jain_friendly": item["jain_friendly"],
            "spice_level": item["spice_level"],
            "allergens": json.dumps(item["allergens"]),
            "price": item["price"],
            "prep_minutes": item["prep_minutes"],
            "rating": item["rating"],
        }
        for item in dishes_data
    ]

    with Session(engine) as session:
        try:
            if restaurant_rows:
                statement = insert(Restaurant).values(restaurant_rows)
                session.execute(
                    statement.on_conflict_do_nothing(
                        index_elements=["id"]
                    )
                )

            if dish_rows:
                statement = insert(Dish).values(dish_rows)
                session.execute(
                    statement.on_conflict_do_nothing(
                        index_elements=["id"]
                    )
                )

            session.commit()

            print(f"Restaurants processed: {len(restaurant_rows)}")
            print(f"Dishes processed: {len(dish_rows)}")
            print("Twiggy Genie dataset imported successfully!")

        except Exception:
            session.rollback()
            raise


if __name__ == "__main__":
    seed_database()
