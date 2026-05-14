from fastapi import HTTPException
from loguru import logger
from sqlalchemy.orm import Session

from core.security import create_access_token, hash_password, verify_password
from models.user import User
from schemas.user import Token, UserCreate, UserLogin, UserOut


def register_user(db: Session, data: UserCreate) -> Token:
    existing = db.query(User).filter(User.email == data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        name=data.name,
        email=data.email,
        password=hash_password(data.password),
        role=data.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info(f"[AUTH] New user registered: {user.email} role={user.role}")

    token = create_access_token({"sub": str(user.id), "role": user.role.value})
    return Token(access_token=token, user=UserOut.model_validate(user))


def login_user(db: Session, data: UserLogin) -> Token:
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.password):
        logger.warning(f"[AUTH] Failed login attempt for {data.email}")
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": str(user.id), "role": user.role.value})
    logger.info(f"[AUTH] User logged in: {user.email}")
    return Token(access_token=token, user=UserOut.model_validate(user))
