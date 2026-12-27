
import asyncio
import json
import uuid

from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from app.auth import hash_password, create_access_token
from app.database import engine
from app.models import User, Dish, Restaurant, Cart, CartItem


MCP_URL = "http://127.0.0.1:8001/mcp"


def create_test_user(budget):
    email = f"mcp_test_{uuid.uuid4().hex[:10]}@twiggy.local"

    with Session(engine) as session:
        user = User(
            name="MCP Security Test",
            email=email,
            password_hash=hash_password("TestPassword123"),
            city="Hyderabad",
            address="Hyderabad, Telangana",
            diet="veg",
            allergens="",
            budget=budget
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
                Dish.price <= 5000
            )
            .limit(1)
        )

        dish = session.scalar(statement)

        if not dish:
            raise RuntimeError("No suitable vegetarian dish found.")

        return dish.id, dish.name


async def call_tool(tool_name, arguments, token=None):
    headers = {}

    if token:
        headers["Authorization"] = f"Bearer {token}"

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


async def main():
    user_ids = []

    try:
        print("Creating two temporary users...")

        user1_id, token1 = create_test_user(10000)
        user_ids.append(user1_id)

        user2_id, token2 = create_test_user(12000)
        user_ids.append(user2_id)

        print("1. Temporary users created: SUCCESS")

        dish_id, dish_name = find_test_dish()

        print("\nSelected test dish:", dish_name)

        print("\nAdding dish to User 1's cart through MCP...")

        add_result = await call_tool(
            "add_to_cart",
            {"dish_id": dish_id, "quantity": 1},
            token1
        )

        assert not add_result.get("error"), add_result

        print("2. User 1 added dish through MCP: SUCCESS")

        print("\nChecking User 1's cart...")

        cart1 = await call_tool("view_cart", {}, token1)

        assert not cart1.get("error"), cart1

        assert any(
            item["dish_id"] == dish_id
            for item in cart1.get("items", [])
        )

        print("3. User 1 can see their own cart: SUCCESS")

        print("\nChecking User 2's cart...")

        cart2 = await call_tool("view_cart", {}, token2)

        assert not cart2.get("error"), cart2

        assert not any(
            item["dish_id"] == dish_id
            for item in cart2.get("items", [])
        )

        print("4. User 2 cannot see User 1's cart: SUCCESS")

        print("\nTesting missing authentication...")

        result = await call_tool("view_cart", {})

        assert result.get("error") is True

        print("5. Missing authentication rejected: SUCCESS")

        print("\nTesting invalid authentication...")

        result = await call_tool(
            "view_cart",
            {},
            "invalid.test.token"
        )

        assert result.get("error") is True

        print("6. Invalid authentication rejected: SUCCESS")

        print("\nALL MCP CART ISOLATION TESTS PASSED")

    finally:
        print("\nCleaning temporary test records...")

        with Session(engine) as session:

            if user_ids:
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

        print("Temporary test records cleaned successfully.")


if __name__ == "__main__":
    asyncio.run(main())
