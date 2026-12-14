from fastapi import FastAPI
from api.routes.users import router as user_router
from api.routes.links import router as link_router, redirect_router

app = FastAPI(title="URL Shortener")

app.include_router(user_router)
app.include_router(link_router)
app.include_router(redirect_router)