
import secrets

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import User
from app.auth import hash_password, create_access_token


router = APIRouter()


class EvalTokenRequest(BaseModel):
    diet: str = Field(default="veg")
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=2)
    budget: float = Field(default=500, gt=0)


@router.post("/api/eval/token")
def create_eval_token(request: EvalTokenRequest):

    allowed_diets = {
        "veg",
        "jain",
        "eggetarian",
        "nonveg"
    }

    diet = request.diet.strip().lower()

    if diet not in allowed_diets:
        raise HTTPException(
            status_code=400,
            detail="Invalid dietary preference"
        )

    email = f"eval_{secrets.token_hex(12)}@twiggy.local"
    password = secrets.token_urlsafe(32)

    with Session(engine) as session:

        user = User(
            name="Twiggy Evaluation User",
            email=email,
            password_hash=hash_password(password),
            city=request.city.strip(),
            address=None,
            diet=diet,
            allergens=",".join(
                sorted({
                    item.strip().lower()
                    for item in request.allergens
                    if item.strip()
                })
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
            "token": token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "city": user.city,
                "diet": user.diet,
                "allergens": request.allergens,
                "budget": user.budget
            }
        }
