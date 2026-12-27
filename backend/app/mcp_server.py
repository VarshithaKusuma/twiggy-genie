
from contextvars import ContextVar
from typing import Optional

import jwt
from mcp.server.fastmcp import FastMCP
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import decode_access_token
from app.database import engine
from app.models import User, Cart, CartItem, Dish, Restaurant
from app.services import (
    search_restaurants as search_restaurants_service,
    get_restaurant_menu,
    add_to_cart as add_to_cart_service,
    preview_order as preview_order_service,
    place_order as place_order_service,
    track_order as track_order_service,
    cancel_order as cancel_order_service,
)


# --------------------------------------------------
# 1. MCP SERVER
# --------------------------------------------------

mcp = FastMCP(
    "Twiggy Genie",
    instructions=(
        "You are Twiggy Genie, a food ordering assistant. "
        "Respect the authenticated user's dietary preferences, "
        "allergens and budget. Never place an order without "
        "a valid preview and explicit user confirmation. "
        "For a named restaurant request, call search_restaurants "
        "with restaurant_name containing the requested name. "
        "Use the returned restaurant ID when calling get_menu. "
        "Do not invent restaurant names or IDs. "
        "When the user explicitly asks to clear or empty their cart, "
        "call view_cart with clear=True. "
        "Never claim the cart was cleared unless the tool confirms it. "
        "When the user only asks to view their cart, call view_cart "
        "with clear=False. "
        "For order previews, always use the authenticated user's "
        "saved delivery address. Never invent or replace the address. "
        "Display the exact delivery address returned by preview_order."
    ),
    stateless_http=True,
    json_response=True
)


# --------------------------------------------------
# 2. AUTHENTICATION
# --------------------------------------------------

current_bearer_token = ContextVar(
    "current_bearer_token",
    default=None
)


class BearerAuthMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))

        authorization = headers.get(
            b"authorization", b""
        ).decode("utf-8")

        token = None

        if authorization.lower().startswith("bearer "):
            token = authorization[7:].strip()

        context_token = current_bearer_token.set(token)

        try:
            await self.app(scope, receive, send)

        finally:
            current_bearer_token.reset(context_token)


def get_authenticated_user():

    token = current_bearer_token.get()

    if not token:
        raise ValueError(
            "Authentication required. Send Authorization: Bearer <token>."
        )

    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub"))

    except (jwt.InvalidTokenError, TypeError, ValueError):
        raise ValueError("Invalid or expired authentication token.")

    with Session(engine) as session:

        user = session.get(User, user_id)

        if not user:
            raise ValueError("Authenticated user does not exist.")

        session.expunge(user)

        return user


# --------------------------------------------------
# 3. SEARCH RESTAURANTS
# --------------------------------------------------

@mcp.tool(name="search_restaurants")
def search_restaurants(
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    veg_only: bool = False,
    max_price: Optional[float] = None,
    min_rating: Optional[float] = None,
    user_lat: Optional[float] = None,
    user_lng: Optional[float] = None,
    restaurant_name: Optional[str] = None
) -> dict:

    """
    Search restaurants.

    For a specific restaurant, use restaurant_name.
    The returned ID must be passed to get_menu.
    """

    user = get_authenticated_user()

    with Session(engine) as session:

        db_user = session.get(User, user.id)

        if not db_user:
            return {
                "error": "Authenticated user does not exist."
            }

        # Direct restaurant name search

        if restaurant_name:

            search_term = restaurant_name.strip()

            if not search_term:
                return {
                    "error": "Restaurant name cannot be empty.",
                    "restaurants": [],
                    "count": 0
                }

            statement = select(Restaurant).where(
                Restaurant.name.ilike(f"%{search_term}%")
            )

            selected_city = city or db_user.city

            if selected_city:
                statement = statement.where(
                    Restaurant.city.ilike(selected_city.strip())
                )

            matching_restaurants = session.scalars(
                statement
            ).all()

            results = []

            for restaurant in matching_restaurants:

                results.append({
                    "id": restaurant.id,
                    "name": restaurant.name,
                    "city": restaurant.city,
                    "cuisine": restaurant.cuisine,
                    "rating": restaurant.rating,
                    "is_open": restaurant.is_open,
                    "price_band": restaurant.price_band
                })

            return {
                "restaurants": results,
                "count": len(results),
                "search_type": "restaurant_name"
            }

        # General filtered restaurant search

        results = search_restaurants_service(
            session=session,
            city=city or db_user.city,
            cuisine=cuisine,
            veg_only=veg_only,
            max_price=max_price,
            min_rating=min_rating,
            user_lat=user_lat,
            user_lng=user_lng,
            user=db_user
        )

        return {
            "restaurants": results,
            "count": len(results),
            "search_type": "filtered_search"
        }


# --------------------------------------------------
# 4. GET MENU
# --------------------------------------------------

@mcp.tool(name="get_menu")
def get_menu(restaurant_id: str) -> dict:

    """Get a menu filtered using the authenticated user's food preferences."""

    user = get_authenticated_user()

    with Session(engine) as session:

        db_user = session.get(User, user.id)

        if not db_user:
            return {
                "error": "Authenticated user does not exist."
            }

        result = get_restaurant_menu(
            session=session,
            restaurant_id=restaurant_id,
            user=db_user
        )

        if not result:
            return {
                "error": "Restaurant not found"
            }

        return result


# --------------------------------------------------
# 5. ADD TO CART
# --------------------------------------------------

@mcp.tool(name="add_to_cart")
def add_to_cart(
    dish_id: str,
    quantity: int = 1
) -> dict:

    """Add a dish after dietary, allergen and budget validation."""

    user = get_authenticated_user()

    with Session(engine) as session:

        return add_to_cart_service(
            session=session,
            user_id=user.id,
            dish_id=dish_id,
            quantity=quantity
        )


# --------------------------------------------------
# 6. VIEW CART / CLEAR CART
# --------------------------------------------------

@mcp.tool(name="view_cart")
def view_cart(clear: bool = False) -> dict:

    """
    View the authenticated user's cart.

    Use clear=True only when the user explicitly requests
    that their cart be emptied.
    """

    user = get_authenticated_user()

    with Session(engine) as session:

        cart = session.scalar(
            select(Cart).where(Cart.user_id == user.id)
        )

        if not cart:
            return {
                "items": [],
                "total_amount": 0,
                "budget": user.budget,
                "message": "Your cart is already empty"
            }

        if clear is True:

            cart_items = session.scalars(
                select(CartItem).where(
                    CartItem.cart_id == cart.id
                )
            ).all()

            for item in cart_items:
                session.delete(item)

            session.commit()

            remaining_items = session.scalars(
                select(CartItem).where(
                    CartItem.cart_id == cart.id
                )
            ).all()

            if remaining_items:
                return {
                    "error": "Unable to clear the cart completely."
                }

            return {
                "cart_id": cart.id,
                "items": [],
                "total_amount": 0,
                "budget": user.budget,
                "message": "Cart cleared successfully"
            }

        rows = session.execute(
            select(CartItem, Dish, Restaurant)
            .join(Dish, CartItem.dish_id == Dish.id)
            .join(
                Restaurant,
                Dish.restaurant_id == Restaurant.id
            )
            .where(CartItem.cart_id == cart.id)
        ).all()

        items = []
        total = 0

        for cart_item, dish, restaurant in rows:

            subtotal = dish.price * cart_item.quantity
            total += subtotal

            items.append({
                "dish_id": dish.id,
                "dish_name": dish.name,
                "restaurant_name": restaurant.name,
                "quantity": cart_item.quantity,
                "unit_price": dish.price,
                "subtotal": round(subtotal, 2)
            })

        return {
            "cart_id": cart.id,
            "items": items,
            "total_amount": round(total, 2),
            "budget": user.budget,
            "message": (
                "Your cart is empty"
                if not items
                else "Cart retrieved successfully"
            )
        }


# --------------------------------------------------
# 7. PREVIEW ORDER
# --------------------------------------------------

@mcp.tool(name="preview_order")
def preview_order(
    delivery_address: Optional[str] = None,
    confirm_large_order: bool = False
) -> dict:

    """
    Preview the authenticated user's order.

    Always retrieve the saved delivery address from the database.
    Never invent or substitute a delivery address.
    """

    user = get_authenticated_user()

    with Session(engine) as session:

        # Retrieve the latest authenticated user profile.
        db_user = session.get(User, user.id)

        if not db_user:
            return {
                "error": "Authenticated user does not exist."
            }

        # Always use the saved address from the profile.
        saved_address = (
            db_user.address.strip()
            if db_user.address
            else ""
        )

        if not saved_address:

            return {
                "error": (
                    "No delivery address is saved in your profile. "
                    "Please save your delivery address before "
                    "previewing the order."
                )
            }

        # Pass the actual saved address to the service.
        result = preview_order_service(
            session=session,
            user_id=db_user.id,
            delivery_address=saved_address,
            confirm_large_order=confirm_large_order
        )

        # Return the exact saved address alongside the preview.
        if isinstance(result, dict) and not result.get("error"):
            result["delivery_address"] = saved_address

        return result


# --------------------------------------------------
# 8. PLACE ORDER
# --------------------------------------------------

@mcp.tool(name="place_order")
def place_order(
    confirmation_id: str,
    user_confirmed: bool
) -> dict:

    """Place an order only after explicit user approval."""

    if user_confirmed is not True:
        return {
            "error": (
                "Explicit user confirmation is required "
                "before placing an order."
            )
        }

    user = get_authenticated_user()

    with Session(engine) as session:

        return place_order_service(
            session=session,
            user_id=user.id,
            confirmation_id=confirmation_id
        )


# --------------------------------------------------
# 9. TRACK ORDER
# --------------------------------------------------

@mcp.tool(name="track_order")
def track_order(order_id: int) -> dict:

    """Track an order belonging to the authenticated user."""

    user = get_authenticated_user()

    with Session(engine) as session:

        return track_order_service(
            session=session,
            user_id=user.id,
            order_id=order_id
        )


# --------------------------------------------------
# 10. CANCEL ORDER
# --------------------------------------------------

@mcp.tool(name="cancel_order")
def cancel_order(order_id: int) -> dict:

    """Cancel the authenticated user's order if permitted."""

    user = get_authenticated_user()

    with Session(engine) as session:

        return cancel_order_service(
            session=session,
            user_id=user.id,
            order_id=order_id
        )


# --------------------------------------------------
# 11. STREAMABLE HTTP APPLICATION
# --------------------------------------------------

mcp_http_app = mcp.streamable_http_app()

app = BearerAuthMiddleware(mcp_http_app)


# --------------------------------------------------
# 12. LOCAL DEVELOPMENT SERVER
# --------------------------------------------------

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001
    )
