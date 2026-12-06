import os
import traceback
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.order import Order, OrderStatus
from app.models.user import User
from app.tg_Service.telegram_notify import notify_ticket_status_changes

router = APIRouter(prefix="/orders", tags=["orders"])
templates = Jinja2Templates(directory="app/templates")

UPLOAD_DIR = "app/static/uploads"


@router.get("", response_class=HTMLResponse)
@router.get("/", response_class=HTMLResponse)
def list_orders(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user),
):
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)

    if current_user.role == "client":
        return RedirectResponse(url="/orders/my", status_code=303)

    if current_user.role not in ("master"):
        return RedirectResponse(url="/", status_code=303)

    orders = db.query(Order).order_by(Order.id.desc()).all()

    return templates.TemplateResponse(
        request=request,
        name="all_orders.html",
        context={
            "orders": orders,
            "current_user": current_user,
            "title": "All Orders",
        },
    )


@router.get("/my", response_class=HTMLResponse)
def my_orders(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user),
):
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)

    orders = (
        db.query(Order)
        .filter(Order.client_id == current_user.id)
        .order_by(Order.client_order_number.desc(), Order.id.desc())
        .all()
    )

    return templates.TemplateResponse(
        request=request,
        name="my_orders.html",
        context={
            "orders": orders,
            "current_user": current_user,
            "title": "My Orders",
        },
    )


@router.get("/create", response_class=HTMLResponse)
def create_order_page(
    request: Request,
    current_user: User | None = Depends(get_current_user),
):
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="create_order.html",
        context={
            "title_value": "",
            "description": "",
            "current_user": current_user,
        },
    )


@router.post("/create", response_model=None)
async def create_order(
    request: Request,
    title: str = Form(...),
    description: str = Form(...),
    photo: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user),
):
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)

    owner_id = current_user.id
    last_num = (
        db.query(func.max(Order.client_order_number))
        .filter(Order.client_id == owner_id)
        .scalar()
    )
    next_num = (last_num or 0) + 1

    photo_path = None
    if photo and photo.filename:
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        ext = os.path.splitext(photo.filename)[1]
        filename = f"{uuid.uuid4().hex}{ext}"
        file_location = os.path.join(UPLOAD_DIR, filename)
        content = await photo.read()
        with open(file_location, "wb") as f:
            f.write(content)
        photo_path = f"/static/uploads/{filename}"

    new_order = Order(
        client_id=owner_id,
        master_id=None,
        client_order_number=next_num,
        title=title.strip(),
        description=description.strip(),
        photo_path=photo_path,
        status=OrderStatus.PENDING,
    )
    db.add(new_order)
    db.commit()
    db.refresh(new_order)

    return RedirectResponse(url=f"/orders/{new_order.id}", status_code=303)


@router.get("/{order_id}", response_class=HTMLResponse)
def order_detail(
    order_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user),
):
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)

    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        return RedirectResponse(
            url="/orders/my" if current_user.role == "client" else "/orders",
            status_code=303,
        )

    if current_user.role == "client" and order.client_id != current_user.id:
        return RedirectResponse(url="/orders/my", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="detail_order.html",
        context={
            "order": order,
            "current_user": current_user,
        },
    )


@router.post("/{order_id}/update")
async def update_order(
    order_id: int,
    request: Request,
    status: str = Form(""),
    note: str = Form(""),
    resolution_note: str = Form(""),
    resolution_summary: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user),
):
    try:
        if not current_user:
            return RedirectResponse(url="/users/login", status_code=303)

        if current_user.role not in ("master", "admin"):
            return RedirectResponse(url="/", status_code=303)

        order = db.query(Order).filter(Order.id == order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")

        if status:
            try:
                order.status = OrderStatus(status)
            except ValueError:
                order.status = status

        raw_note = note or resolution_note or resolution_summary or ""
        cleaned_note = raw_note.strip() or None

        if hasattr(order, "resolution_summary"):
            order.resolution_summary = cleaned_note
        elif hasattr(order, "resolution_note"):
            order.resolution_note = cleaned_note
        elif hasattr(order, "master_note"):
            order.master_note = cleaned_note

        if hasattr(order, "master_id") and order.master_id is None:
            order.master_id = current_user.id

        db.commit()
        db.refresh(order)

        client = getattr(order, "client", None)
        if not client and getattr(order, "client_id", None) is not None:
            client = db.query(User).filter(User.id == order.client_id).first()

        target_tg_id = (
            getattr(client, "tg_id", None) or getattr(client, "telegram_id", None)
            if client
            else None
        )

        if target_tg_id:
            try:
                await notify_ticket_status_changes(
                    tg_id=int(target_tg_id),
                    order_id=order.id,
                    order_title=order.title,
                    new_status=(
                        order.status.value
                        if hasattr(order.status, "value")
                        else str(order.status)
                    ),
                    master_name=current_user.full_name,
                    master_note=cleaned_note,
                )
            except Exception as tg_exc:
                print(f"[Telegram notify skipped/failed]: {tg_exc}")

        return RedirectResponse(url=f"/orders/{order_id}", status_code=303)

    except Exception:
        tb_text = traceback.format_exc()
        print(tb_text)
        return PlainTextResponse(tb_text, status_code=500)