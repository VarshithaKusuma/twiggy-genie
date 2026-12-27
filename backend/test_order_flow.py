
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import (
    User,
    Dish,
    Restaurant,
    Cart,
    CartItem,
    Order,
    OrderConfirmation,
)
from app.services import (
    add_to_cart,
    preview_order,
    place_order,
)


def run_test():

    test_email = f"order-test-{uuid.uuid4().hex[:10]}@example.com"
    user_id = None

    with Session(engine) as session:

        try:
            # 1. Create temporary test user
            user = User(
                name="Order Flow Test",
                email=test_email,
                password_hash="test-only",
                city="Hyderabad",
                address="Hyderabad, Telangana",
                diet="veg",
                allergens="",
                budget=100000
            )

            session.add(user)
            session.commit()
            session.refresh(user)

            user_id = user.id
            print("1. Test user created:", user_id)

            # 2. Find an available vegetarian dish
            dish = session.scalar(
                select(Dish)
                .join(Restaurant, Dish.restaurant_id == Restaurant.id)
                .where(
                    Restaurant.is_open.is_(True),
                    Restaurant.city.ilike("Hyderabad"),
                    Dish.veg_type.ilike("veg")
                )
                .order_by(Dish.price.asc())
            )

            if not dish:
                raise Exception("No suitable vegetarian dish found")

            print("2. Test dish:", dish.name)

            # 3. Add dish to cart
            result = add_to_cart(
                session=session,
                user_id=user_id,
                dish_id=dish.id,
                quantity=1
            )

            if "error" in result:
                raise Exception(result["error"])

            print("3. Add to cart: SUCCESS")
            print("   Cart total:", result["cart_total"])

            # 4. Generate order preview
            preview = preview_order(
                session=session,
                user_id=user_id,
                delivery_address="Hyderabad, Telangana",
                confirm_large_order=False
            )

            if "error" in preview:
                raise Exception(preview["error"])

            confirmation_id = preview["confirmation_id"]

            print("4. Order preview: SUCCESS")
            print("   Total:", preview["total_amount"])
            print("   Confirmation ID generated: YES")

            # 5. Place order
            placed = place_order(
                session=session,
                user_id=user_id,
                confirmation_id=confirmation_id
            )

            if "error" in placed:
                raise Exception(placed["error"])

            print("5. Place order: SUCCESS")
            print("   Order ID:", placed["order_id"])
            print("   Status:", placed["status"])

            # 6. Verify cart is empty
            cart = session.scalar(
                select(Cart).where(Cart.user_id == user_id)
            )

            remaining_items = []

            if cart:
                remaining_items = session.scalars(
                    select(CartItem).where(
                        CartItem.cart_id == cart.id
                    )
                ).all()

            if remaining_items:
                raise Exception("Cart was not cleared")

            print("6. Cart cleared: SUCCESS")

            # 7. Verify confirmation cannot be reused
            duplicate = place_order(
                session=session,
                user_id=user_id,
                confirmation_id=confirmation_id
            )

            if "error" not in duplicate:
                raise Exception("Confirmation ID reuse was not blocked")

            print("7. Duplicate confirmation blocked: SUCCESS")

            print("\nALL ORDER FLOW TESTS PASSED")

        finally:
            # Clean up temporary test records
            if user_id is not None:

                test_user = session.get(User, user_id)

                if test_user:

                    confirmations = session.scalars(
                        select(OrderConfirmation).where(
                            OrderConfirmation.user_id == user_id
                        )
                    ).all()

                    for confirmation in confirmations:
                        session.delete(confirmation)

                    cart = session.scalar(
                        select(Cart).where(Cart.user_id == user_id)
                    )

                    if cart:
                        for item in list(cart.items):
                            session.delete(item)

                        session.delete(cart)

                    orders = session.scalars(
                        select(Order).where(Order.user_id == user_id)
                    ).all()

                    for order in orders:
                        session.delete(order)

                    session.delete(test_user)
                    session.commit()

                    print("Temporary test data cleaned up.")


if __name__ == "__main__":
    run_test()
