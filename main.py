from fastapi import FastAPI
from api.user_routes import router as user_router  # проверь путь к файлу
from api.routes import router as link_router
from api.routes import redirect_router

app = FastAPI(title="URL Shortener")

app.include_router(user_router)
app.include_router(link_router)
app.include_router(redirect_router)