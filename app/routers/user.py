from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.security import check_hashed_password, create_access_token, hash_password

router = APIRouter(prefix="/users", tags=["users"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse(
        request,
        "register.html",
        {"error": None, "full_name": "", "email": "", "phone": ""},
    )


@router.post("/register", response_class=HTMLResponse)
def register_user(
    request: Request,
    full_name: str = Form(..., max_length=50),
    email: str = Form(..., max_length=50),
    phone: str = Form(..., max_length=50),
    password: str = Form(..., max_length=50),
    confirm_password: str = Form(..., max_length=50),
    # tg_id: str | None = Form(None),
    db: Session = Depends(get_db),
):
    full_name = full_name.strip()
    email = email.strip().lower()
    phone = phone.strip()


    if password != confirm_password:
        return templates.TemplateResponse(
            request,
            "register.html",
            {
                "error": "Passwords do not match",
                "full_name": full_name,
                "email": email,
                "phone": phone,
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        return templates.TemplateResponse(
            request,
            "register.html",
            {
                "error": "Email already exists",
                "full_name": full_name,
                "email": email,
                "phone": phone,
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    user = User(
        full_name=full_name,
        email=email,
        phone=phone,
        hashed_password=hash_password(password),
        # tg_id=parsed_tg_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/login", response_class=HTMLResponse)
async def login_get(
    request: Request,
    error: str | None = Query(None),
    notification: str | None = Query(None),
):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "error": error,
            "notification": notification,
        },
    )


@router.post("/login", response_class=HTMLResponse)
async def login_user(
    request: Request,
    db: Session = Depends(get_db),
    email: str = Form(..., max_length=100),
    password: str = Form(..., max_length=100),
):
    email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not check_hashed_password(password, str(user.hashed_password)):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": "Wrong email or password", "email": email},
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    token = create_access_token(int(user.id))
    params = urlencode({"notification": "Successfully logged in"})
    response = RedirectResponse(url=f"/orders?{params}", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        path="/",
        max_age=60 * 60 * 24,
    )
    return response


@router.get("/logout")
def logout_user():
    response = RedirectResponse(url="/users/login", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(key="access_token", path="/")
    return response