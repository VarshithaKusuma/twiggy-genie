
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import User, Dish, Order, OrderItem
from app.services import track_order, cancel_order


def run_tests():

    suffix = uuid.uuid4().hex[:10]
    user_a_id = None
    user_b_id = None
    created_order_ids = []

    with Session(engine) as session:

        try:
            # 1. Create two temporary users
            user_a = User(
                name="Tracking Test A",
                email=f"tracking-a-{suffix}@example.com",
                password_hash="test-only",
                city="Hyderabad",
                address="Hyderabad",
                diet="veg",
                allergens="",
                budget=100000
            )

            user_b = User(
                name="Tracking Test B",
                email=f"tracking-b-{suffix}@example.com",
                password_hash="test-only",
                city="Hyderabad",
                address="Hyderabad",
                diet="veg",
                allergens="",
                budget=100000
            )

            session.add_all([user_a, user_b])
            session.commit()

            user_a_id = user_a.id
            user_b_id = user_b.id

            print("1. Temporary users created: SUCCESS")

            # 2. Find a dish for test order items
            dish = session.scalar(
                select(Dish).order_by(Dish.price.asc())
            )

            if not dish:
                raise Exception("No dish available for testing")

            # 3. Create three orders with different statuses
            order_placed = Order(
                user_id=user_a_id,
                total_amount=dish.price,
                status="PLACED",
                delivery_address="Hyderabad, Telangana"
            )

            order_preparing = Order(
                user_id=user_a_id,
                total_amount=dish.price,
                status="PREPARING",
                delivery_address="Hyderabad, Telangana"
            )

            order_accepted = Order(
                user_id=user_a_id,
                total_amount=dish.price,
                status="ACCEPTED",
                delivery_address="Hyderabad, Telangana"
            )

            session.add_all([
                order_placed,
                order_preparing,
                order_accepted
            ])

            session.flush()

            created_order_ids = [
                order_placed.id,
                order_preparing.id,
                order_accepted.id
            ]

            for order in [
                order_placed,
                order_preparing,
                order_accepted
            ]:
                session.add(
                    OrderItem(
                        order_id=order.id,
                        dish_id=dish.id,
                        quantity=1,
                        price_at_order=dish.price
                    )
                )

            session.commit()

            print("2. Test orders created: SUCCESS")

            # 4. Track an order belonging to User A
            tracking = track_order(
                session,
                user_a_id,
                order_placed.id
            )

            if tracking.get("error"):
                raise Exception(tracking["error"])

            if tracking["status"] != "PLACED":
                raise Exception("Incorrect order status")

            print("3. Track own order: SUCCESS")
            print("   Order ID:", tracking["order_id"])
            print("   Status:", tracking["status"])

            # 5. Ensure User B cannot track User A's order
            unauthorized_tracking = track_order(
                session,
                user_b_id,
                order_placed.id
            )

            if "error" not in unauthorized_tracking:
                raise Exception("Another user's order was exposed")

            print("4. Other-user tracking blocked: SUCCESS")

            # 6. Cancel an order in PLACED status
            cancellation = cancel_order(
                session,
                user_a_id,
                order_placed.id
            )

            if cancellation.get("error"):
                raise Exception(cancellation["error"])

            if cancellation["status"] != "CANCELLED":
                raise Exception("Order was not cancelled")

            print("5. Cancel PLACED order: SUCCESS")

            # 7. Verify cancelled status through tracking
            cancelled_tracking = track_order(
                session,
                user_a_id,
                order_placed.id
            )

            if cancelled_tracking["status"] != "CANCELLED":
                raise Exception("Cancelled status was not saved")

            print("6. Track cancelled order: SUCCESS")

            # 8. Ensure PREPARING order cannot be cancelled
            blocked = cancel_order(
                session,
                user_a_id,
                order_preparing.id
            )

            if "error" not in blocked:
                raise Exception("PREPARING order cancellation was allowed")

            print("7. PREPARING order cancellation blocked: SUCCESS")

            # 9. Ensure ACCEPTED order can be cancelled
            accepted_cancel = cancel_order(
                session,
                user_a_id,
                order_accepted.id
            )

            if accepted_cancel.get("error"):
                raise Exception(accepted_cancel["error"])

            if accepted_cancel["status"] != "CANCELLED":
                raise Exception("ACCEPTED order was not cancelled")

            print("8. Cancel ACCEPTED order: SUCCESS")

            # 10. Ensure an already-cancelled order cannot be cancelled again
            repeated = cancel_order(
                session,
                user_a_id,
                order_placed.id
            )

            if "error" not in repeated:
                raise Exception("Repeated cancellation was not blocked")

            print("9. Repeated cancellation blocked: SUCCESS")

            # 11. Verify API endpoints are registered
            from app.main import app

            routes = {
                (method, route.path)
                for route in app.routes
                for method in getattr(route, "methods", set())
            }

            required_routes = {
                ("GET", "/api/orders/{order_id}"),
                ("POST", "/api/orders/{order_id}/cancel")
            }

            if not required_routes.issubset(routes):
                raise Exception("One or more order API routes are missing")

            print("10. API routes registered: SUCCESS")

            print("\nALL TRACKING AND CANCELLATION TESTS PASSED")

        finally:
            # Clean up test data
            if created_order_ids:
                session.execute(
                    OrderItem.__table__.delete().where(
                        OrderItem.order_id.in_(created_order_ids)
                    )
                )

                session.execute(
                    Order.__table__.delete().where(
                        Order.id.in_(created_order_ids)
                    )
                )

            if user_a_id is not None:
                session.execute(
                    User.__table__.delete().where(
                        User.id == user_a_id
                    )
                )

            if user_b_id is not None:
                session.execute(
                    User.__table__.delete().where(
                        User.id == user_b_id
                    )
                )

            session.commit()
            print("Temporary test data cleaned up.")


if __name__ == "__main__":
    run_tests()
