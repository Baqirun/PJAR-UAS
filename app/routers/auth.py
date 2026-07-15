import logging

from fastapi import APIRouter, Depends, Form, Request, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from ..auth import hash_password, verify_password, create_jwt, decode_jwt, generate_token
from ..config import settings
from ..database import get_db
from ..email_service import send_verification_email
from ..models import User
from ..tpl import templates

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Authentication"])


def _get_user(request: Request, db: Session) -> User | None:
    token = request.cookies.get("access_token")
    if not token:
        return None
    payload = decode_jwt(token)
    if payload is None:
        return None
    user_id = payload.get("user_id")
    if user_id is None:
        return None
    try:
        return db.query(User).filter(User.id == user_id).first()
    except Exception:
        return None


def require_user(request: Request, db: Session = Depends(get_db)) -> User:
    user = _get_user(request, db)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please login first")
    return user


@router.get("/")
def index(request: Request, db: Session = Depends(get_db)):
    user = _get_user(request, db)
    return templates.TemplateResponse("index.html", {"request": request, "user": user})


@router.get("/register")
def register_page(request: Request, db: Session = Depends(get_db)):
    if _get_user(request, db):
        return RedirectResponse(url="/dashboard", status_code=303)
    return templates.TemplateResponse("register.html", {"request": request})


@router.post("/register")
def register(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db),
):
    if password != confirm_password:
        return templates.TemplateResponse(
            "register.html", {"request": request, "error": "Passwords do not match"}, status_code=400
        )
    if len(password) < 6:
        return templates.TemplateResponse(
            "register.html", {"request": request, "error": "Password must be at least 6 characters"}, status_code=400
        )

    try:
        existing = db.query(User).filter(
            (User.username == username) | (User.email == email)
        ).first()
        if existing:
            return templates.TemplateResponse(
                "register.html", {"request": request, "error": "Username or email already exists"}, status_code=400
            )

        verification_token = generate_token()
        user = User(
            username=username,
            email=email,
            hashed_password=hash_password(password),
            verification_token=verification_token,
            is_verified=False,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        send_verification_email(email, verification_token)

        return templates.TemplateResponse(
            "verify_sent.html",
            {"request": request, "email": email},
        )

    except Exception as e:
        db.rollback()
        logger.error(f"Registration error: {e}")
        return templates.TemplateResponse(
            "register.html", {"request": request, "error": "An error occurred during registration"}, status_code=500
        )


@router.get("/verify/{token}")
def verify_email(token: str, request: Request, db: Session = Depends(get_db)):
    try:
        user = db.query(User).filter(User.verification_token == token).first()
        if not user:
            return templates.TemplateResponse(
                "verified.html", {"request": request, "success": False, "message": "Invalid or expired verification link."}, status_code=400
            )

        user.is_verified = True
        user.verification_token = None
        db.commit()

        return templates.TemplateResponse(
            "verified.html", {"request": request, "success": True, "message": "Email verified successfully! You can now login."}
        )

    except Exception as e:
        db.rollback()
        logger.error(f"Verification error: {e}")
        return templates.TemplateResponse(
            "verified.html", {"request": request, "success": False, "message": "An error occurred during verification."}, status_code=500
        )


@router.get("/login")
def login_page(request: Request, db: Session = Depends(get_db)):
    if _get_user(request, db):
        return RedirectResponse(url="/dashboard", status_code=303)
    return templates.TemplateResponse("login.html", {"request": request})


@router.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    try:
        user = db.query(User).filter(User.username == username).first()
        if not user or not verify_password(password, user.hashed_password):
            return templates.TemplateResponse(
                "login.html", {"request": request, "error": "Invalid username or password"}, status_code=401
            )

        if not user.is_verified:
            return templates.TemplateResponse(
                "login.html", {"request": request, "error": "Please verify your email before logging in"}, status_code=401
            )

        jwt_token = create_jwt({"user_id": user.id, "username": user.username})
        response = RedirectResponse(url="/dashboard", status_code=303)
        response.set_cookie(
            key="access_token",
            value=jwt_token,
            httponly=True,
            max_age=settings.JWT_EXPIRY_HOURS * 3600,
            samesite="lax",
        )
        return response

    except Exception as e:
        logger.error(f"Login error: {e}")
        return templates.TemplateResponse(
            "login.html", {"request": request, "error": "An error occurred during login"}, status_code=500
        )


@router.get("/logout")
def logout():
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("access_token")
    return response
