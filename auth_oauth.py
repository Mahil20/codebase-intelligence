from fastapi import APIRouter, Request
from sqlmodel import Session, select
from database import engine
from models import User
from oauth import oauth
from auth import create_access_token
from fastapi.responses import RedirectResponse

router = APIRouter()


@router.get("/auth/google/login")
async def google_login(request: Request):
    redirect_uri = request.url_for("google_callback")
    return await oauth.google.authorize_redirect(request, redirect_uri)


@router.get("/auth/google/callback")
async def google_callback(request: Request):
    token = await oauth.google.authorize_access_token(request)
    user_info = token["userinfo"]

    google_id = user_info["sub"]
    email = user_info["email"]

    with Session(engine) as session:
        statement = select(User).where(User.provider_id == google_id)
        user = session.exec(statement).first()

        if not user:
            user = User(
                username=email,
                auth_provider="google",
                provider_id=google_id,
                hashed_password=None,
            )
            session.add(user)
            session.commit()
            session.refresh(user)

    jwt_token = create_access_token({"sub": user.username})
    return RedirectResponse(url=f"http://localhost:3000?token={jwt_token}")