
from sqlalchemy.orm import Session

from app.database import engine
from app.models import User, Order, OrderItem, Dish
from app.order_simulator import advance_order_status


def run_tests():
    with Session(engine) as session:
        user = User(
            name="Simulator Test",
            email="simulator_test@example.com",
            password_hash="temporary_test_hash",
            city="Hyderabad",
            diet="veg",
            allergens=[],
            budget=500
        )
        session.add(user)
        session.commit()
        session.refresh(user)

        try:
            dish = session.query(Dish).first()

            if not dish:
                raise RuntimeError("No dishes found. Seed the database first.")

            order = Order(
                user_id=user.id,
                total_amount=100,
                status="PLACED",
                delivery_address="Hyderabad, Telangana"
            )
            session.add(order)
            session.commit()
            session.refresh(order)

            order_id = order.id

            print("1. Test order created:", order_id)

            expected_statuses = [
                "ACCEPTED",
                "PREPARING",
                "OUT_FOR_DELIVERY",
                "DELIVERED"
            ]

            for number, expected in enumerate(expected_statuses, start=2):
                result = advance_order_status(session, order_id)

                assert result["success"] is True, result
                assert result["status"] == expected, result

                print(f"{number}. Status advanced to {expected}: SUCCESS")

            final_result = advance_order_status(session, order_id)

            assert final_result["success"] is False
            assert "cannot advance" in final_result["error"].lower()

            print("6. Delivered order cannot advance: SUCCESS")

            missing_result = advance_order_status(session, -999999)

            assert missing_result["success"] is False
            assert missing_result["error"] == "Order not found"

            print("7. Missing order handled correctly: SUCCESS")

            print("\nALL ORDER SIMULATOR TESTS PASSED")

        finally:
            session.query(OrderItem).filter(
                OrderItem.order_id == order_id
            ).delete(synchronize_session=False)

            session.query(Order).filter(
                Order.id == order_id
            ).delete(synchronize_session=False)

            session.delete(user)
            session.commit()

            print("Temporary test data cleaned up.")


if __name__ == "__main__":
    run_tests()
