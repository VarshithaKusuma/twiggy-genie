
import traceback
import json
import os
import hmac
import re
from pathlib import Path
from app.seed import seed_database

from fastapi import (
    FastAPI,
    HTTPException,
    Depends,
    Header
)
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from fastapi.middleware.cors import CORSMiddleware

from app.eval_routes import router as eval_router
from app.database import engine, test_database_connection
from app.models import (
    Base,
    User,
    Restaurant,
    Dish,
    Cart,
    CartItem,
)
from app.schemas import (
    LoginRequest,
    SignupRequest,
    RestaurantSearchRequest,
    OrderPreviewRequest,
    AddToCartRequest,
)
from app.auth import (
    verify_password,
    hash_password,
    create_access_token,
)
from app.dependencies import get_current_user
from app.services import (
    get_restaurant_menu,
    search_restaurants,
    add_to_cart,
    preview_order,
    place_order,
    track_order,
    cancel_order,
    normalize_allergens,
)
from app.order_simulator import advance_order_status
from app.gemini_agent import run_agent


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering assistant",
    version="1.0.0"
)

@app.on_event("startup")
def create_database_tables():
    Base.metadata.create_all(bind=engine)
    seed_database()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://twiggy-genie-theta-taupe.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://twiggy-genie-theta-taupe.vercel.app",
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

chat_security = HTTPBearer()


# --------------------------------------------------
# REQUEST SCHEMAS
# --------------------------------------------------

class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=1)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class ProfileUpdateRequest(BaseModel):
    budget: float | None = Field(default=None, gt=0, le=100000)
    diet: str | None = None
    allergens: list[str] | None = None
    city: str | None = None
    address: str | None = None


# --------------------------------------------------
# ALLERGEN DETECTION
# --------------------------------------------------

def detect_explicit_allergens(message: str):
    """
    Detect allergens when the user explicitly mentions an allergy.
    """

    text = message.lower()

    if "allerg" not in text:
        return set()

    allergen_aliases = {
        "peanut": ["peanut", "peanuts"],
        "tree_nut": [
            "tree nut", "tree nuts", "almond",
            "cashew", "walnut", "pistachio"
        ],
        "milk": ["milk", "dairy"],
        "egg": ["egg", "eggs"],
        "soy": ["soy", "soya"],
        "wheat": ["wheat"],
        "gluten": ["gluten"],
        "shellfish": [
            "shellfish", "prawn", "prawns",
            "shrimp", "crab"
        ],
        "fish": ["fish"],
        "sesame": ["sesame", "sesame seeds"]
    }

    detected = set()

    for allergen, aliases in allergen_aliases.items():
        if any(alias in text for alias in aliases):
            detected.add(allergen)

    return detected


# --------------------------------------------------
# EXPLICIT BUDGET UPDATE DETECTION
# --------------------------------------------------

def extract_explicit_budget_update(message: str):
    """
    Detect explicit requests to change the saved budget.

    Supported examples:
    - Change my budget to 250.
    - Change my total budget to ₹250.
    - Set my overall budget to 500.
    - Update my budget to 1000 including delivery.
    - My total budget is ₹250.
    - My budget should be 300.
    """

    text = message.lower().replace(",", "")

    patterns = [
        r"\b(?:change|update|set)\s+(?:my\s+)?(?:(?:total|overall)\s+)?budget(?:\s+preference)?\s+(?:to|at|of)\s*(?:₹|rs\.?\s*)?([0-9]+(?:\.[0-9]+)?)\b",

        r"\b(?:change|update|set)\s+(?:my\s+)?budget\s+(?:to|at|of)\s*(?:₹|rs\.?\s*)?([0-9]+(?:\.[0-9]+)?)\b",

        r"\bmy\s+(?:(?:total|overall)\s+)?budget(?:\s+preference)?\s+(?:is|should\s+be|will\s+be)\s*(?:₹|rs\.?\s*)?([0-9]+(?:\.[0-9]+)?)\b",

        r"\bbudget\s*:\s*(?:₹|rs\.?\s*)?([0-9]+(?:\.[0-9]+)?)\b",
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE
        )

        if match:
            try:
                amount = float(match.group(1))

                if 0 < amount <= 100000:
                    return amount

            except (ValueError, TypeError):
                continue

    return None


# --------------------------------------------------
# DATASET LOADER
# --------------------------------------------------

def load_json(filename: str):
    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset file not found: {filename}"
        )

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


# --------------------------------------------------
# HOME AND HEALTH
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie!",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Twiggy Genie"
    }


@app.get("/health/database")
def database_health():
    try:
        connected = test_database_connection()

        return {
            "database": "PostgreSQL",
            "status": "connected" if connected else "failed"
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Database connection failed"
        )


# --------------------------------------------------
# DATASET AND DATABASE STATISTICS
# --------------------------------------------------

@app.get("/api/catalog/stats")
def catalog_stats():
    try:
        restaurants = load_json("restaurants.json")
        dishes = load_json("dishes.json")
        intents = load_json("intents.json")

        return {
            "restaurants_count": len(restaurants),
            "dishes_count": len(dishes),
            "intents_count": len(intents),
            "dataset_status": "loaded"
        }

    except (FileNotFoundError, json.JSONDecodeError) as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@app.get("/api/database/stats")
def database_stats():
    with Session(engine) as session:
        restaurant_count = session.scalar(
            select(func.count()).select_from(Restaurant)
        )

        dish_count = session.scalar(
            select(func.count()).select_from(Dish)
        )

        return {
            "restaurants": restaurant_count,
            "dishes": dish_count,
            "status": "verified"
        }


# --------------------------------------------------
# RESTAURANT SEARCH AND MENU
# --------------------------------------------------

@app.post("/api/restaurants/search")
def restaurant_search(request: RestaurantSearchRequest):
    with Session(engine) as session:
        return search_restaurants(
            session=session,
            city=request.city,
            cuisine=request.cuisine,
            veg_only=request.veg_only,
            max_price=request.max_price,
            min_rating=request.min_rating,
            user_lat=request.user_lat,
            user_lng=request.user_lng,
        )


@app.get("/api/restaurants/{restaurant_id}/menu")
def restaurant_menu(restaurant_id: str):
    with Session(engine) as session:
        result = get_restaurant_menu(
            session,
            restaurant_id
        )

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Restaurant not found"
            )

        return result


# --------------------------------------------------
# USER SIGNUP
# --------------------------------------------------

@app.post("/api/auth/signup")
def signup(request: SignupRequest):

    allowed_diets = [
        "veg",
        "nonveg",
        "jain",
        "eggetarian"
    ]

    if request.diet.lower() not in allowed_diets:
        raise HTTPException(
            status_code=400,
            detail="Invalid dietary preference"
        )

    with Session(engine) as session:

        existing_user = session.scalar(
            select(User).where(
                User.email == request.email.lower()
            )
        )

        if existing_user:
            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )

        user = User(
            name=request.name,
            email=request.email.lower(),
            password_hash=hash_password(request.password),
            city=request.city,
            address=request.address,
            diet=request.diet.lower(),
            allergens=",".join(
                item.strip().lower()
                for item in request.allergens
            ),
            budget=request.budget
        )

        session.add(user)
        session.commit()
        session.refresh(user)

        token = create_access_token({
            "sub": str(user.id)
        })

        return {
            "message": "Signup successful",
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "city": user.city,
                "diet": user.diet,
                "budget": user.budget
            }
        }


# --------------------------------------------------
# USER LOGIN
# --------------------------------------------------

@app.post("/api/auth/login")
def login(request: LoginRequest):

    with Session(engine) as session:

        user = session.scalar(
            select(User).where(
                User.email == request.email.lower()
            )
        )

        if not user or not verify_password(
            request.password,
            user.password_hash
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        token = create_access_token({
            "sub": str(user.id)
        })

        return {
            "message": "Login successful",
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "city": user.city,
                "diet": user.diet,
                "budget": user.budget
            }
        }


# --------------------------------------------------
# CURRENT USER PROFILE
# --------------------------------------------------

@app.get("/api/auth/me")
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "city": current_user.city,
        "address": current_user.address,
        "diet": current_user.diet,
        "allergens": sorted(
            normalize_allergens(current_user.allergens)
        ),
        "budget": current_user.budget
    }


@app.put("/api/auth/me")
def update_my_profile(
    request: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user)
):
    allowed_diets = {
        "veg",
        "nonveg",
        "jain",
        "eggetarian"
    }

    if (
        request.diet is not None
        and request.diet.lower() not in allowed_diets
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid dietary preference"
        )

    with Session(engine) as session:
        user = session.get(User, current_user.id)

        if not user:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        supplied = request.model_fields_set

        if "budget" in supplied and request.budget is not None:
            user.budget = request.budget

        if "diet" in supplied and request.diet is not None:
            user.diet = request.diet.lower()

        if "allergens" in supplied and request.allergens is not None:
            cleaned = {
                item.strip().lower()
                for item in request.allergens
                if item.strip()
            }
            user.allergens = ",".join(sorted(cleaned))

        if "city" in supplied and request.city is not None:
            user.city = request.city.strip()

        if "address" in supplied and request.address is not None:
            user.address = request.address.strip()

        session.commit()
        session.refresh(user)

        return {
            "message": "Profile updated successfully",
            "id": user.id,
            "city": user.city,
            "address": user.address,
            "diet": user.diet,
            "allergens": sorted(
                normalize_allergens(user.allergens)
            ),
            "budget": user.budget
        }


# --------------------------------------------------
# ADD ITEM TO CART
# --------------------------------------------------

@app.post("/api/cart/items")
def add_cart_item(
    request: AddToCartRequest,
    current_user: User = Depends(get_current_user)
):
    with Session(engine) as session:

        result = add_to_cart(
            session=session,
            user_id=current_user.id,
            dish_id=request.dish_id,
            quantity=request.quantity
        )

        if isinstance(result, dict) and "error" in result:
            raise HTTPException(
                status_code=400,
                detail=result["error"]
            )

        return result


# --------------------------------------------------
# VIEW CART
# --------------------------------------------------

@app.get("/api/cart")
def view_cart(
    current_user: User = Depends(get_current_user)
):
    with Session(engine) as session:

        cart = session.scalar(
            select(Cart).where(
                Cart.user_id == current_user.id
            )
        )

        if not cart:
            return {
                "items": [],
                "total_amount": 0,
                "message": "Your cart is empty"
            }

        rows = session.execute(
            select(CartItem, Dish, Restaurant)
            .join(Dish, CartItem.dish_id == Dish.id)
            .join(Restaurant, Dish.restaurant_id == Restaurant.id)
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
                "restaurant_id": restaurant.id,
                "restaurant_name": restaurant.name,
                "quantity": cart_item.quantity,
                "unit_price": dish.price,
                "subtotal": round(subtotal, 2)
            })

        return {
            "cart_id": cart.id,
            "items": items,
            "total_amount": round(total, 2),
            "budget": current_user.budget
        }


# --------------------------------------------------
# ORDER PREVIEW
# --------------------------------------------------

@app.post("/api/orders/preview")
def create_order_preview(
    request: OrderPreviewRequest,
    current_user: User = Depends(get_current_user)
):
    with Session(engine) as session:

        result = preview_order(
            session=session,
            user_id=current_user.id,
            delivery_address=request.delivery_address,
            confirm_large_order=request.confirm_large_order
        )

        if "error" in result:
            if not result.get("requires_large_order_confirmation"):
                raise HTTPException(
                    status_code=400,
                    detail=result["error"]
                )

        return result


# --------------------------------------------------
# PLACE ORDER
# --------------------------------------------------

@app.post("/api/orders/place")
def create_order(
    request: PlaceOrderRequest,
    current_user: User = Depends(get_current_user)
):
    with Session(engine) as session:

        result = place_order(
            session=session,
            user_id=current_user.id,
            confirmation_id=request.confirmation_id
        )

        if "error" in result:
            raise HTTPException(
                status_code=400,
                detail=result["error"]
            )

        return result


# --------------------------------------------------
# TRACK ORDER
# --------------------------------------------------

@app.get("/api/orders/{order_id}")
def get_order_tracking(
    order_id: int,
    current_user: User = Depends(get_current_user)
):
    with Session(engine) as session:

        result = track_order(
            session=session,
            user_id=current_user.id,
            order_id=order_id
        )

        if "error" in result:
            raise HTTPException(
                status_code=404,
                detail=result["error"]
            )

        return result


# --------------------------------------------------
# CANCEL ORDER
# --------------------------------------------------

@app.post("/api/orders/{order_id}/cancel")
def cancel_customer_order(
    order_id: int,
    current_user: User = Depends(get_current_user)
):
    with Session(engine) as session:

        result = cancel_order(
            session=session,
            user_id=current_user.id,
            order_id=order_id
        )

        if "error" in result:
            if result["error"] == "Order not found":
                raise HTTPException(
                    status_code=404,
                    detail=result["error"]
                )

            raise HTTPException(
                status_code=400,
                detail=result["error"]
            )

        return result


# --------------------------------------------------
# INTERNAL ORDER STATUS SIMULATOR
# --------------------------------------------------

@app.post("/api/simulator/orders/{order_id}/advance")
def simulate_order_progress(
    order_id: int,
    x_simulator_key: str = Header(
        default="",
        alias="X-Simulator-Key"
    )
):
    expected_key = os.getenv("SIMULATOR_API_KEY")

    if not expected_key:
        raise HTTPException(
            status_code=503,
            detail="Simulator is not configured"
        )

    if not hmac.compare_digest(
        x_simulator_key,
        expected_key
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid simulator key"
        )

    with Session(engine) as session:

        result = advance_order_status(
            session=session,
            order_id=order_id
        )

        if not result.get("success"):
            if result.get("error") == "Order not found":
                raise HTTPException(
                    status_code=404,
                    detail=result["error"]
                )

            raise HTTPException(
                status_code=400,
                detail=result.get(
                    "error",
                    "Unable to advance order"
                )
            )

        return result


# --------------------------------------------------
# EVALUATION ROUTES
# --------------------------------------------------

app.include_router(eval_router)


# --------------------------------------------------
# GEMINI AI CHAT
# --------------------------------------------------

@app.post("/api/chat")
async def chat_with_genie(
    request: ChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(chat_security),
    current_user: User = Depends(get_current_user)
):
    try:
        # Detect explicit allergy updates.
        detected_allergens = detect_explicit_allergens(
            request.message
        )

        # Detect explicit saved-budget updates.
        requested_budget = extract_explicit_budget_update(
            request.message
        )

        # --------------------------------------------------
        # SAVE EXPLICIT PROFILE CHANGES
        # --------------------------------------------------

        if detected_allergens or requested_budget is not None:

            with Session(engine) as session:

                db_user = session.get(
                    User,
                    current_user.id
                )

                if not db_user:
                    raise HTTPException(
                        status_code=404,
                        detail="User profile not found"
                    )

                # Preserve existing allergies.
                if detected_allergens:

                    existing_allergens = normalize_allergens(
                        db_user.allergens
                    )

                    updated_allergens = (
                        existing_allergens | detected_allergens
                    )

                    db_user.allergens = ",".join(
                        sorted(updated_allergens)
                    )

                # Save the explicitly requested budget.
                if requested_budget is not None:
                    db_user.budget = requested_budget

                session.commit()
                session.refresh(db_user)

                updated_profile = {
                    "id": db_user.id,
                    "name": db_user.name,
                    "city": db_user.city,
                    "diet": db_user.diet,
                    "allergens": sorted(
                        normalize_allergens(db_user.allergens)
                    ),
                    "budget": db_user.budget
                }

                # Return immediately for a budget update.
                # Do not send this request to Gemini.
                if requested_budget is not None:

                    return {
                        "success": True,
                        "user": db_user.name,
                        "response": (
                            f"Your total budget has been updated "
                            f"successfully to ₹{db_user.budget:.2f}. "
                            f"This is your saved budget preference."
                        ),
                        "message": (
                            f"Your budget is now ₹{db_user.budget:.2f}."
                        ),
                        "profile_updated": True,
                        "profile": updated_profile
                    }

        # --------------------------------------------------
        # NORMAL GEMINI CHAT
        # --------------------------------------------------

        result = await run_agent(
            message=request.message,
            user_token=credentials.credentials,
            user_budget=current_user.budget
        )

        return {
            "success": True,
            "user": current_user.name,
            **result
        }

    except HTTPException:
        raise

    except Exception as error:

        print("\n========== GEMINI CHAT ERROR ==========")
        traceback.print_exception(error)

        if isinstance(error, BaseExceptionGroup):

            for index, sub_error in enumerate(
                error.exceptions,
                start=1
            ):
                print(
                    f"\n========== INNER ERROR {index} =========="
                )

                traceback.print_exception(sub_error)

        print("\n========================================\n")

        raise HTTPException(
            status_code=500,
            detail="Unable to process your message. Please try again."
        )
