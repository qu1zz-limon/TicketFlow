import logging
import traceback
from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import Base, engine, get_db
from app.models.user import User
from app.routers import order as order_router
from app.routers import user as user_router
from app.security import decode_access_token

Base.metadata.create_all(bind=engine)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s | %(filename)s - %(message)s",
    handlers=[
        logging.FileHandler("project_logger.log", mode="a", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

logger = logging.getLogger(__name__)
templates = Jinja2Templates(directory="app/templates")
app = FastAPI()

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(user_router.router)
app.include_router(order_router.router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    tb_text = traceback.format_exc()
    logger.error("Unhandled error on %s %s:\n%s", request.method, request.url.path, tb_text)
    return PlainTextResponse(tb_text, status_code=500)


def get_current_user(request: Request, db: Session):
    token = request.cookies.get("access_token")
    if not token:
        logging.info("home_page: no access_token cookie")
        return None
    user_id = decode_access_token(token)
    logging.info("home_page: decoded user_id=%s", user_id)
    if not user_id:
        return None
    user = db.scalar(select(User).where(User.id == user_id))
    logging.info(
        "home_page: db user=%s role=%s",
        user.id if user else None,
        user.role if user else None,
    )
    return user


@app.get("/", response_class=HTMLResponse)
def home_page(request: Request, db: Session = Depends(get_db)):
    current_user = get_current_user(request, db)
    return templates.TemplateResponse(
        request,
        "home.html",
        {"current_user": current_user},
    )