
import asyncio
import json
import uuid

from datetime import datetime, timedelta

from sqlalchemy import select, delete, update
from sqlalchemy.orm import Session

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from app.auth import hash_password, create_access_token
from app.database import engine
from app.models import (
    User,
    Dish,
    Restaurant,
    Cart,
    CartItem,
    Order,
    OrderItem,
    OrderConfirmation
)

MCP_URL = "http://127.0.0.1:8001/mcp"


def create_test_user():
    email = f"order_security_{uuid.uuid4().hex[:10]}@twiggy.local"

    with Session(engine) as session:
        user = User(
            name="Order Security Test",
            email=email,
            password_hash=hash_password("TestPassword123"),
            city="Hyderabad",
            address="Hyderabad, Telangana",
            diet="veg",
            allergens="",
            budget=10000
        )

        session.add(user)
        session.commit()
        session.refresh(user)

        user_id = user.id
        token = create_access_token({"sub": str(user_id)})

        return user_id, token


def find_test_dish():
    with Session(engine) as session:
        statement = (
            select(Dish)
            .join(Restaurant, Dish.restaurant_id == Restaurant.id)
            .where(
                Dish.veg_type.ilike("veg"),
                Restaurant.is_open.is_(True),
                Dish.price <= 1000
            )
            .limit(1)
        )

        dish = session.scalar(statement)

        if not dish:
            raise RuntimeError("No suitable test dish found.")

        return dish.id, dish.name


async def call_tool(tool_name, arguments, token):
    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with streamablehttp_client(
        MCP_URL,
        headers=headers
    ) as (read, write, _):

        async with ClientSession(read, write) as session:
            await session.initialize()

            result = await session.call_tool(
                tool_name,
                arguments
            )

            if result.isError:
                return {
                    "error": True,
                    "message": str(result.content)
                }

            if not result.content:
                return {}

            return json.loads(result.content[0].text)


def cleanup_test_data(user_ids):
    with Session(engine) as session:

        if not user_ids:
            return

        order_ids = session.scalars(
            select(Order.id).where(
                Order.user_id.in_(user_ids)
            )
        ).all()

        if order_ids:
            session.execute(
                delete(OrderItem).where(
                    OrderItem.order_id.in_(order_ids)
                )
            )

            session.execute(
                delete(Order).where(
                    Order.id.in_(order_ids)
                )
            )

        session.execute(
            delete(OrderConfirmation).where(
                OrderConfirmation.user_id.in_(user_ids)
            )
        )

        cart_ids = session.scalars(
            select(Cart.id).where(
                Cart.user_id.in_(user_ids)
            )
        ).all()

        if cart_ids:
            session.execute(
                delete(CartItem).where(
                    CartItem.cart_id.in_(cart_ids)
                )
            )

            session.execute(
                delete(Cart).where(
                    Cart.id.in_(cart_ids)
                )
            )

        session.execute(
            delete(User).where(
                User.id.in_(user_ids)
            )
        )

        session.commit()


async def main():
    user_ids = []

    try:
        print("Creating two temporary users...")

        user1_id, token1 = create_test_user()
        user_ids.append(user1_id)

        user2_id, token2 = create_test_user()
        user_ids.append(user2_id)

        print("1. Temporary users created: SUCCESS")

        dish_id, dish_name = find_test_dish()

        print("\nSelected test dish:", dish_name)

        print("\nAdding dish to User 1's cart...")

        add_result = await call_tool(
            "add_to_cart",
            {
                "dish_id": dish_id,
                "quantity": 1
            },
            token1
        )

        assert not add_result.get("error"), add_result

        print("2. Test dish added: SUCCESS")

        print("\nCreating order preview...")

        preview = await call_tool(
            "preview_order",
            {
                "delivery_address": "Hyderabad, Telangana",
                "confirm_large_order": False
            },
            token1
        )

        assert preview.get("confirmation_id"), preview

        confirmation_id = preview["confirmation_id"]

        print("3. Order preview created: SUCCESS")

        print("\nTesting invalid confirmation ID...")

        result = await call_tool(
            "place_order",
            {
                "confirmation_id": str(uuid.uuid4()),
                "user_confirmed": True
            },
            token1
        )

        assert result.get("error"), result

        print("4. Invalid confirmation rejected: SUCCESS")

        print("\nTesting another user's confirmation access...")

        result = await call_tool(
            "place_order",
            {
                "confirmation_id": confirmation_id,
                "user_confirmed": True
            },
            token2
        )

        assert result.get("error"), result

        print("5. Cross-user confirmation rejected: SUCCESS")

        print("\nExpiring the first confirmation...")

        with Session(engine) as session:
            session.execute(
                update(OrderConfirmation)
                .where(
                    OrderConfirmation.confirmation_id == confirmation_id
                )
                .values(
                    expires_at=datetime.utcnow() - timedelta(minutes=1)
                )
            )

            session.commit()

        result = await call_tool(
            "place_order",
            {
                "confirmation_id": confirmation_id,
                "user_confirmed": True
            },
            token1
        )

        assert result.get("error"), result

        print("6. Expired confirmation rejected: SUCCESS")

        print("\nCreating a fresh order preview...")

        fresh_preview = await call_tool(
            "preview_order",
            {
                "delivery_address": "Hyderabad, Telangana",
                "confirm_large_order": False
            },
            token1
        )

        assert fresh_preview.get("confirmation_id"), fresh_preview

        fresh_id = fresh_preview["confirmation_id"]

        print("7. Fresh confirmation created: SUCCESS")

        print("\nTesting missing explicit approval...")

        result = await call_tool(
            "place_order",
            {
                "confirmation_id": fresh_id,
                "user_confirmed": False
            },
            token1
        )

        assert result.get("error"), result

        print("8. Missing approval rejected: SUCCESS")

        print("\nTesting valid order confirmation...")

        result = await call_tool(
            "place_order",
            {
                "confirmation_id": fresh_id,
                "user_confirmed": True
            },
            token1
        )

        assert not result.get("error"), result
        assert result.get("order_id"), result
        assert result.get("status") == "PLACED", result

        print("9. Valid confirmed order placed: SUCCESS")

        print("\nTesting duplicate confirmation reuse...")

        duplicate = await call_tool(
            "place_order",
            {
                "confirmation_id": fresh_id,
                "user_confirmed": True
            },
            token1
        )

        assert duplicate.get("error"), duplicate

        print("10. Duplicate confirmation rejected: SUCCESS")

        print("\nALL MCP ORDER SECURITY TESTS PASSED")

    finally:
        print("\nCleaning temporary test records...")

        cleanup_test_data(user_ids)

        print("Temporary test records cleaned successfully.")


if __name__ == "__main__":
    asyncio.run(main())
