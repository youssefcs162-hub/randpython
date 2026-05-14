from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from core.database import get_db
from core.security import get_current_user
from schemas.user import Token, UserCreate, UserLogin, UserOut
from services.auth_service import login_user, register_user

router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])


@router.post("/register", response_model=Token, status_code=201)
def register(data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user. Role can be admin, doctor, or patient."""
    return register_user(db, data)


@router.post("/login", response_model=Token)
def login(data: UserLogin, db: Session = Depends(get_db)):
    """Login with email + password, returns JWT token."""
    return login_user(db, data)


@router.post("/token", response_model=Token, include_in_schema=False)
def token_compat(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """OAuth2 password flow compatibility endpoint."""
    from schemas.user import UserLogin

    return login_user(db, UserLogin(email=form_data.username, password=form_data.password))


@router.get("/me", response_model=UserOut)
def me(current_user=Depends(get_current_user)):
    """Return the currently authenticated user's profile."""
    return current_user
