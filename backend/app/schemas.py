
from pydantic import BaseModel, Field
from typing import Optional


class RestaurantSearchRequest(BaseModel):
    city: str = Field(min_length=1)
    cuisine: Optional[str] = None
    veg_only: bool = False
    max_price: Optional[float] = Field(default=None, gt=0)
    min_rating: Optional[float] = Field(default=None, ge=0, le=5)
    user_lat: Optional[float] = Field(default=None, ge=-90, le=90)
    user_lng: Optional[float] = Field(default=None, ge=-180, le=180)


class RestaurantResponse(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    rating: float
    is_open: bool
    price_band: str
    delivery_eta_minutes: Optional[int] = None
class DishResponse(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: str
    allergens: str
    price: float
    prep_minutes: int
    rating: float
    
class AddToCartRequest(BaseModel):
    dish_id: str = Field(min_length=1)
    quantity: int = Field(default=1, gt=0, le=20)

class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=150)
    password: str = Field(min_length=8)
    city: str = Field(default="Hyderabad")
    address: Optional[str] = None
    diet: str = Field(default="veg")
    allergens: list[str] = Field(default_factory=list)
    budget: float = Field(default=500, gt=0)
    
class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=150)
    password: str = Field(min_length=8)
    
class OrderPreviewRequest(BaseModel):
    delivery_address: str = Field(min_length=5, max_length=500)


class OrderPreviewResponse(BaseModel):
    confirmation_id: str
    total_amount: float
    expires_in_seconds: int
    items: list[dict]
    delivery_address: str
    
class OrderPreviewRequest(BaseModel):
    delivery_address: str = Field(min_length=5, max_length=500)
    confirm_large_order: bool = False