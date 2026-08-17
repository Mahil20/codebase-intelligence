from fastapi import FastAPI
from sqlmodel import SQLModel
from database import engine
from contextlib import asynccontextmanager
from routers import auth as auth_router
from routers import repos as repos_router
from routers import chat as chat_router
from fastapi.middleware.cors import CORSMiddleware
from auth_oauth import router as oauth_router
from starlette.middleware.sessions import SessionMiddleware
from dotenv import load_dotenv
import os

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    SQLModel.metadata.create_all(engine)
    yield

app = FastAPI(lifespan=lifespan)

# SessionMiddleware MUST come before CORSMiddleware
app.add_middleware(SessionMiddleware, secret_key=os.getenv("SECRET_KEY"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(repos_router.router)
app.include_router(chat_router.router)
app.include_router(oauth_router)

@app.get("/")
def read_root():
    return {"message": "Welcome to the Codebase Intelligence API!"} 