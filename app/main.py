"""
main.py — сборка FastAPI-приложения:
- инициализация БД (создаём таблицы),
- подключение API-роутов,
- простая главная страница (Jinja) для красоты,
- CORS открыт для удобства тестирования из Postman/браузера.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request

from app.api import router as api_router

from fastapi import FastAPI, Request, Form, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.db import init_db, get_db
from app import models

app = FastAPI(title="MiniStore", version="1.0.0")

# Разрешаем CORS везде — удобно для обучения
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

# Простая папка с шаблонами
templates = Jinja2Templates(directory="app/ui/templates")

# Подключаем API
app.include_router(api_router, prefix="")

# (необязательно) можно подключить статику, если появится js/css
app.mount("/static", StaticFiles(directory="app/ui"), name="static")

@app.on_event("startup")
def _on_startup():
    init_db()

# Главная страница (красивый экран, но функционал весь в API)
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("home.html", {"request": request, "title": "MiniStore — простой API"})


"""
main.py — сборка FastAPI-приложения + простые Jinja-страницы.
Теперь есть:
- GET /contact — показать форму,
- POST /contact — принять форму и сохранить в БД,
- GET /users — показать список всех заявок.
"""
from fastapi import FastAPI, Request, Form, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.db import init_db, get_db
from app.api import router as api_router
from app import models

app = FastAPI(title="MiniStore", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

templates = Jinja2Templates(directory="app/ui/templates")

app.include_router(api_router, prefix="")
app.mount("/static", StaticFiles(directory="app/ui"), name="static")

@app.on_event("startup")
def _on_startup():
    init_db()

# ---- Главная ----
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    # На главной будут ссылки на /contact и /users (см. шаблон home.html)
    return templates.TemplateResponse("home.html", {"request": request, "title": "MiniStore — простой API"})

# ---- Форма обратной связи ----
@app.get("/contact", response_class=HTMLResponse)
def contact_page(request: Request):
    """Показать форму обратной связи."""
    return templates.TemplateResponse("contact.html", {"request": request, "title": "Контакты"})

@app.post("/contact")
def contact_submit(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    message: str = Form(...),
    db: Session = Depends(get_db),
):
    """Принять форму, сохранить в БД и редирект на список пользователей."""
    entry = models.UserEntry(name=name.strip(), email=email.strip(), message=message.strip())
    db.add(entry)
    db.commit()
    return RedirectResponse(url="/users?saved=1", status_code=303)

# ---- Страница «Пользователи» (список заявок) ----
@app.get("/users", response_class=HTMLResponse)
def users_page(request: Request, db: Session = Depends(get_db)):
    """Вывести все заявки из таблицы user_entries."""
    entries = db.query(models.UserEntry).order_by(models.UserEntry.id.desc()).all()
    return templates.TemplateResponse(
        "users.html",
        {"request": request, "title": "Пользователи", "entries": entries}
    )
