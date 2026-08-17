from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlmodel import Session, select
from database import engine
from models import User
from auth import hash_password, verify_password, create_access_token

router = APIRouter()

class SignupRequest(BaseModel):
    username: str
    password: str

@router.post("/signup")
def signup(signup_data: SignupRequest):
    with Session(engine) as session:
        existing_user = session.exec(select(User).where(User.username == signup_data.username)).first()
        if existing_user:
            raise HTTPException(status_code=400, detail="Username already exists")
        hashed_password = hash_password(signup_data.password)
        new_user = User(username=signup_data.username, hashed_password=hashed_password)
        session.add(new_user)
        session.commit()
        session.refresh(new_user)
        return {"message": "User created successfully"}

@router.post("/login")
def login(login_data: OAuth2PasswordRequestForm = Depends()):
    with Session(engine) as session:
        user = session.exec(select(User).where(User.username == login_data.username)).first()
        if not user or not verify_password(login_data.password, user.hashed_password):
            raise HTTPException(status_code=401, detail="Invalid username or password")

        token = create_access_token({"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}
