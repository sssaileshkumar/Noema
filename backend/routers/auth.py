import sqlite3

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from auth import create_access_token, password_hash
from database import get_db
from schemas import UserForm

router = APIRouter()


@router.post("/register")
def register(data: UserForm, db: sqlite3.Connection = Depends(get_db)):
    existing_user = db.execute(
        "SELECT id FROM users WHERE username = ?",
        (data.username,)
    ).fetchone()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Username already taken"
        )

    hashed_password = password_hash.hash(data.password)

    try:
        cursor = db.execute(
            "INSERT INTO users (username, password) VALUES (?, ?) RETURNING username",
            (data.username, hashed_password)
        )
        new_user = cursor.fetchone()
        db.commit()

        return {
            "message": "User registered successfully",
            "username": new_user["username"]
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Registration failed"
        )


@router.post("/login")
def login(data: OAuth2PasswordRequestForm = Depends(), db: sqlite3.Connection = Depends(get_db)):
    user = db.execute(
        "SELECT id, username, password FROM users WHERE username = ?",
        (data.username,)
    ).fetchone()

    if not user or not password_hash.verify(data.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    access_token = create_access_token(user["username"])

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }
