
import uuid
import json

from datetime import datetime, timedelta
from math import radians, sin, cos, sqrt, atan2
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    User,
    Restaurant,
    Dish,
    Cart,
    CartItem,
    Order,
    OrderItem,
    OrderConfirmation
)


# --------------------------------------------------
# 1. DISTANCE CALCULATION
# --------------------------------------------------

def calculate_distance_km(lat1, lng1, lat2, lng2):
    """Calculate distance between two geographic coordinates."""

    earth_radius = 6371

    lat1, lng1, lat2, lng2 = map(
        radians, [lat1, lng1, lat2, lng2]
    )

    dlat = lat2 - lat1
    dlng = lng2 - lng1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
    )

    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return earth_radius * c


# --------------------------------------------------
# 2. DELIVERY ETA CALCULATION
# --------------------------------------------------

def calculate_delivery_eta(
    restaurant: Restaurant,
    user_lat: Optional[float],
    user_lng: Optional[float],
    prep_minutes: int = 15
):
    """Calculate preparation time plus estimated travel time."""

    if user_lat is None or user_lng is None:
        return None

    distance = calculate_distance_km(
        restaurant.lat,
        restaurant.lng,
        user_lat,
        user_lng
    )

    travel_minutes = round((distance / 25) * 60)

    return prep_minutes + travel_minutes


# --------------------------------------------------
# 3. RESTAURANT SEARCH
# --------------------------------------------------

def search_restaurants(
    session: Session,
    city: str,
    cuisine: Optional[str] = None,
    veg_only: bool = False,
    max_price: Optional[float] = None,
    min_rating: Optional[float] = None,
    user_lat: Optional[float] = None,
    user_lng: Optional[float] = None,
    user: Optional[User] = None
):
    """Search restaurants using requested filters and user restrictions."""

    statement = select(Restaurant).where(
        Restaurant.city.ilike(city.strip()),
        Restaurant.is_open.is_(True)
    )

    if cuisine:
        statement = statement.where(
            Restaurant.cuisine.ilike(f"%{cuisine.strip()}%")
        )

    if min_rating is not None:
        statement = statement.where(
            Restaurant.rating >= min_rating
        )

    effective_max_price = max_price

    if user:
        if effective_max_price is None:
            effective_max_price = user.budget
        else:
            effective_max_price = min(
                effective_max_price,
                user.budget
            )

    # IMPORTANT:
    # Restaurant discovery must not automatically apply the
    # saved vegetarian preference. Genie needs to discover both
    # veg and non-veg menus and apply the requested food filter.
    # Cart and order operations still enforce the saved diet.
    effective_veg_only = veg_only

    restaurants = session.scalars(statement).all()
    results = []

    for restaurant in restaurants:

        dish_statement = select(Dish).where(
            Dish.restaurant_id == restaurant.id
        )

        if effective_veg_only:
            dish_statement = dish_statement.where(
                Dish.veg_type.ilike("veg")
            )

        dishes = session.scalars(dish_statement).all()

        if user:
            user_allergens = normalize_allergens(user.allergens)

            dishes = [
                dish for dish in dishes
                if not (
                    user_allergens
                    & normalize_allergens(dish.allergens)
                )
            ]

        if effective_max_price is not None:
            dishes = [
                dish for dish in dishes
                if dish.price <= effective_max_price
            ]

        if not dishes:
            continue

        lowest_price = min(dish.price for dish in dishes)
        prep_minutes = min(
            dish.prep_minutes or 15
            for dish in dishes
        )

        eta = calculate_delivery_eta(
            restaurant,
            user_lat,
            user_lng,
            prep_minutes
        )

        results.append({
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "rating": restaurant.rating,
            "is_open": restaurant.is_open,
            "price_band": restaurant.price_band,
            "lowest_dish_price": lowest_price,
            "delivery_eta_minutes": eta
        })

    return results


# --------------------------------------------------
# 4. RESTAURANT MENU
# --------------------------------------------------

def get_restaurant_menu(
    session: Session,
    restaurant_id: str,
    user: Optional[User] = None
):
    """
    Get a restaurant menu for discovery.

    Saved allergen and budget restrictions are applied.
    Saved diet is enforced separately during cart and order validation.
    """

    restaurant = session.get(Restaurant, restaurant_id)

    if not restaurant:
        return None

    dishes = session.scalars(
        select(Dish).where(
            Dish.restaurant_id == restaurant_id
        )
    ).all()

    if user:
        user_allergens = normalize_allergens(user.allergens)

        dishes = [
            dish for dish in dishes
            if (
                dish.price <= user.budget
                and not (
                    user_allergens
                    & normalize_allergens(dish.allergens)
                )
            )
        ]

    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "city": restaurant.city,
        "cuisine": restaurant.cuisine,
        "is_open": restaurant.is_open,
        "menu": [
            {
                "id": dish.id,
                "restaurant_id": dish.restaurant_id,
                "name": dish.name,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "spice_level": dish.spice_level,
                "allergens": dish.allergens,
                "price": dish.price,
                "prep_minutes": dish.prep_minutes,
                "rating": dish.rating
            }
            for dish in dishes
        ],
        "menu_count": len(dishes),
        "profile_filters_applied": user is not None
    }


# --------------------------------------------------
# 5. ALLERGEN NORMALIZATION
# --------------------------------------------------

def normalize_allergens(value):
    """Convert allergen information into a normalized set."""

    if not value:
        return set()

    if isinstance(value, list):
        items = value
    else:
        try:
            items = json.loads(value)

            if not isinstance(items, list):
                items = [items]

        except (ValueError, TypeError):
            items = value.split(",")

    return {
        str(item).strip().lower()
        for item in items
        if str(item).strip()
    }


# --------------------------------------------------
# 6. DIETARY VALIDATION
# --------------------------------------------------

def validate_dish_for_user(user: User, dish: Dish):
    """Validate saved dietary and allergen restrictions."""

    diet = (user.diet or "").strip().lower()
    veg_type = (dish.veg_type or "").strip().lower()

    allowed_diets = {
        "veg",
        "nonveg",
        "jain",
        "eggetarian"
    }

    if diet not in allowed_diets:
        return "Unsupported dietary preference"

    if diet == "veg" and veg_type != "veg":
        return "This dish does not match your vegetarian preference"

    if diet == "nonveg" and veg_type != "nonveg":
        return "This dish does not match your non-vegetarian preference"

    if diet == "jain":
        if veg_type != "veg" or not dish.jain_friendly:
            return "This dish does not match your Jain preference"

    if diet == "eggetarian" and veg_type not in ("veg", "egg"):
        return "This dish does not match your eggetarian preference"

    user_allergens = normalize_allergens(user.allergens)
    dish_allergens = normalize_allergens(dish.allergens)

    if user_allergens.intersection(dish_allergens):
        return "This dish contains an allergen in your profile"

    return None


# --------------------------------------------------
# 7. ADD TO CART
# --------------------------------------------------

def add_to_cart(
    session: Session,
    user_id: int,
    dish_id: str,
    quantity: int
):
    """Add a dish after dietary, allergen and budget validation."""

    if quantity < 1 or quantity > 20:
        return {"error": "Quantity must be between 1 and 20"}

    user = session.get(User, user_id)

    if not user:
        return {"error": "User not found"}

    dish = session.get(Dish, dish_id)

    if not dish:
        return {"error": "Dish not found"}

    restaurant = session.get(Restaurant, dish.restaurant_id)

    if not restaurant or not restaurant.is_open:
        return {"error": "Restaurant is closed"}

    validation_error = validate_dish_for_user(user, dish)

    if validation_error:
        return {"error": validation_error}

    cart = session.scalar(
        select(Cart).where(Cart.user_id == user_id)
    )

    cart_item = None

    if cart:
        cart_item = session.scalar(
            select(CartItem).where(
                CartItem.cart_id == cart.id,
                CartItem.dish_id == dish_id
            )
        )

    existing_quantity = cart_item.quantity if cart_item else 0
    new_quantity = existing_quantity + quantity

    if new_quantity > 20:
        return {"error": "Maximum quantity of 20 per dish exceeded"}

    current_total = 0

    if cart:
        existing_items = session.execute(
            select(CartItem, Dish)
            .join(Dish, CartItem.dish_id == Dish.id)
            .where(CartItem.cart_id == cart.id)
        ).all()

        current_total = sum(
            item_dish.price * item.quantity
            for item, item_dish in existing_items
        )

    new_total = current_total + dish.price * quantity

    if new_total > user.budget:
        return {
            "error": "Adding this dish exceeds your cart budget",
            "budget": user.budget,
            "current_total": round(current_total, 2),
            "requested_total": round(new_total, 2)
        }

    if not cart:
        cart = Cart(user_id=user_id)
        session.add(cart)
        session.flush()

    if cart_item:
        cart_item.quantity = new_quantity
    else:
        cart_item = CartItem(
            cart_id=cart.id,
            dish_id=dish_id,
            quantity=quantity
        )
        session.add(cart_item)

    session.commit()
    session.refresh(cart_item)

    return {
        "message": "Dish added to cart successfully",
        "cart_id": cart.id,
        "dish_id": dish.id,
        "dish_name": dish.name,
        "restaurant_name": restaurant.name,
        "quantity": cart_item.quantity,
        "unit_price": dish.price,
        "item_total": round(dish.price * cart_item.quantity, 2),
        "cart_total": round(new_total, 2),
        "budget": user.budget
    }


# --------------------------------------------------
# 8. ORDER PREVIEW
# --------------------------------------------------

def preview_order(
    session: Session,
    user_id: int,
    delivery_address: str,
    confirm_large_order: bool = False
):
    """Create an expiring order confirmation."""

    DELIVERY_FEE = 30.0

    user = session.get(User, user_id)

    if not user:
        return {"error": "User not found"}

    if not delivery_address or len(delivery_address.strip()) < 5:
        return {"error": "A valid delivery address is required"}

    cart = session.scalar(
        select(Cart).where(Cart.user_id == user_id)
    )

    if not cart:
        return {"error": "Your cart is empty"}

    items = session.execute(
        select(CartItem, Dish, Restaurant)
        .join(Dish, CartItem.dish_id == Dish.id)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .where(CartItem.cart_id == cart.id)
    ).all()

    if not items:
        return {"error": "Your cart is empty"}

    preview_items = []
    subtotal = 0
    prep_times = []

    for cart_item, dish, restaurant in items:

        if not restaurant.is_open:
            return {
                "error": f"{restaurant.name} is currently closed"
            }

        validation_error = validate_dish_for_user(user, dish)

        if validation_error:
            return {
                "error": f"{dish.name}: {validation_error}"
            }

        item_subtotal = dish.price * cart_item.quantity
        subtotal += item_subtotal

        prep_times.append(dish.prep_minutes or 15)

        preview_items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "restaurant": restaurant.name,
            "quantity": cart_item.quantity,
            "unit_price": float(dish.price),
            "subtotal": round(item_subtotal, 2)
        })

    subtotal = round(subtotal, 2)
    delivery_fee = DELIVERY_FEE
    final_total = round(subtotal + delivery_fee, 2)

    if final_total > user.budget:
        return {
            "error": "Your cart including delivery fee exceeds your current budget",
            "budget": user.budget,
            "subtotal": subtotal,
            "delivery_fee": delivery_fee,
            "total_amount": final_total
        }

    if final_total > 2000 and not confirm_large_order:
        return {
            "error": "Your order exceeds ₹2,000. Please confirm before proceeding.",
            "requires_large_order_confirmation": True,
            "subtotal": subtotal,
            "delivery_fee": delivery_fee,
            "total_amount": final_total
        }

    estimated_eta = max(prep_times) + 20

    confirmation_id = str(uuid.uuid4())

    confirmation = OrderConfirmation(
        confirmation_id=confirmation_id,
        user_id=user_id,
        cart_snapshot=json.dumps(preview_items),
        total_amount=final_total,
        delivery_address=delivery_address.strip(),
        expires_at=datetime.utcnow() + timedelta(minutes=10),
        is_used=False
    )

    session.add(confirmation)
    session.commit()

    return {
        "confirmation_id": confirmation_id,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "total_amount": final_total,
        "currency": "INR",
        "estimated_delivery_minutes": estimated_eta,
        "expires_in_seconds": 600,
        "items": preview_items,
        "delivery_address": delivery_address.strip(),
        "message": (
            "Order preview created. No order has been placed. "
            "Please confirm before placing your order."
        )
    }


# --------------------------------------------------
# 9. PLACE ORDER
# --------------------------------------------------

def place_order(
    session: Session,
    user_id: int,
    confirmation_id: str
):
    """Place an order using a valid, unused confirmation."""

    DELIVERY_FEE = 30.0

    if not confirmation_id:
        return {"error": "A valid confirmation ID is required"}

    try:
        confirmation = session.scalar(
            select(OrderConfirmation)
            .where(
                OrderConfirmation.confirmation_id == confirmation_id,
                OrderConfirmation.user_id == user_id
            )
            .with_for_update()
        )

        if not confirmation:
            return {
                "error": (
                    "Invalid confirmation ID or confirmation "
                    "does not belong to this user"
                )
            }

        if confirmation.is_used:
            return {
                "error": "This confirmation ID has already been used"
            }

        if confirmation.expires_at <= datetime.utcnow():
            return {
                "error": (
                    "This confirmation has expired. "
                    "Please preview your order again."
                )
            }

        user = session.get(User, user_id)

        if not user:
            return {"error": "User not found"}

        try:
            snapshot = json.loads(confirmation.cart_snapshot)
        except (ValueError, TypeError):
            return {"error": "Invalid order confirmation data"}

        if not isinstance(snapshot, list) or not snapshot:
            return {"error": "The confirmed order contains no items"}

        cart = session.scalar(
            select(Cart).where(Cart.user_id == user_id)
        )

        if not cart:
            return {"error": "Your cart is no longer available"}

        current_items = session.execute(
            select(CartItem, Dish, Restaurant)
            .join(Dish, CartItem.dish_id == Dish.id)
            .join(Restaurant, Dish.restaurant_id == Restaurant.id)
            .where(CartItem.cart_id == cart.id)
        ).all()

        current_snapshot = []

        for cart_item, dish, restaurant in current_items:

            if not restaurant.is_open:
                return {
                    "error": f"{restaurant.name} is currently closed"
                }

            validation_error = validate_dish_for_user(user, dish)

            if validation_error:
                return {
                    "error": f"{dish.name}: {validation_error}"
                }

            current_snapshot.append({
                "dish_id": dish.id,
                "quantity": cart_item.quantity,
                "unit_price": dish.price
            })

        confirmed_snapshot = [
            {
                "dish_id": item.get("dish_id"),
                "quantity": item.get("quantity"),
                "unit_price": item.get("unit_price")
            }
            for item in snapshot
        ]

        if sorted(
            current_snapshot,
            key=lambda x: x["dish_id"]
        ) != sorted(
            confirmed_snapshot,
            key=lambda x: x["dish_id"]
        ):
            return {
                "error": (
                    "Your cart has changed since the preview. "
                    "Please preview the order again."
                )
            }

        if not current_snapshot:
            return {"error": "Your cart is empty"}

        subtotal = round(
            sum(
                item["unit_price"] * item["quantity"]
                for item in confirmed_snapshot
            ),
            2
        )

        final_total = round(subtotal + DELIVERY_FEE, 2)

        if round(confirmation.total_amount, 2) != final_total:
            return {
                "error": (
                    "The confirmed order total does not match "
                    "the cart and delivery fee"
                )
            }

        if final_total > 2000:
            return {"error": "Your order exceeds ₹2,000"}

        if final_total > user.budget:
            return {
                "error": "Your order exceeds your current budget"
            }

        order = Order(
            user_id=user_id,
            total_amount=final_total,
            status="PLACED",
            delivery_address=confirmation.delivery_address
        )

        session.add(order)
        session.flush()

        for item in confirmed_snapshot:
            order_item = OrderItem(
                order_id=order.id,
                dish_id=item["dish_id"],
                quantity=item["quantity"],
                price_at_order=item["unit_price"]
            )
            session.add(order_item)

        confirmation.is_used = True

        for cart_item, dish, restaurant in current_items:
            session.delete(cart_item)

        session.commit()
        session.refresh(order)

        return {
            "message": "Order placed successfully",
            "order_id": order.id,
            "status": order.status,
            "subtotal": subtotal,
            "delivery_fee": DELIVERY_FEE,
            "total_amount": final_total,
            "delivery_address": order.delivery_address,
            "items": snapshot,
            "created_at": (
                order.created_at.isoformat()
                if order.created_at else None
            )
        }

    except Exception:
        session.rollback()
        raise


# --------------------------------------------------
# 10. TRACK ORDER
# --------------------------------------------------

def track_order(
    session: Session,
    user_id: int,
    order_id: int
):
    """Retrieve an order only if it belongs to the authenticated user."""

    order = session.scalar(
        select(Order).where(
            Order.id == order_id,
            Order.user_id == user_id
        )
    )

    if not order:
        return {
            "error": "Order not found"
        }

    order_items = session.execute(
        select(OrderItem, Dish)
        .join(Dish, OrderItem.dish_id == Dish.id)
        .where(OrderItem.order_id == order.id)
    ).all()

    items = []

    for order_item, dish in order_items:
        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": order_item.quantity,
            "unit_price": float(order_item.price_at_order),
            "subtotal": round(
                float(order_item.price_at_order) * order_item.quantity,
                2
            )
        })

    return {
        "order_id": order.id,
        "status": order.status,
        "total_amount": float(order.total_amount),
        "delivery_address": order.delivery_address,
        "items": items,
        "created_at": (
            order.created_at.isoformat()
            if order.created_at else None
        ),
        "message": (
            f"Your order is currently "
            f"{order.status.lower().replace('_', ' ')}."
        )
    }


# --------------------------------------------------
# 11. CANCEL ORDER
# --------------------------------------------------

def cancel_order(
    session: Session,
    user_id: int,
    order_id: int
):
    """Cancel an order only while its status allows cancellation."""

    try:
        order = session.scalar(
            select(Order)
            .where(
                Order.id == order_id,
                Order.user_id == user_id
            )
            .with_for_update()
        )

        if not order:
            return {
                "error": "Order not found"
            }

        current_status = (order.status or "").upper()

        cancellable_statuses = {
            "PLACED",
            "ACCEPTED"
        }

        if current_status == "CANCELLED":
            return {
                "error": "This order has already been cancelled",
                "order_id": order.id,
                "status": order.status
            }

        if current_status not in cancellable_statuses:
            return {
                "error": "This order can no longer be cancelled",
                "order_id": order.id,
                "current_status": order.status,
                "allowed_statuses": list(cancellable_statuses)
            }

        order.status = "CANCELLED"

        session.commit()
        session.refresh(order)

        return {
            "message": "Order cancelled successfully",
            "order_id": order.id,
            "status": order.status,
            "total_amount": float(order.total_amount),
            "cancelled_at": datetime.utcnow().isoformat()
        }

    except Exception:
        session.rollback()
        raise
