from typing import Optional
from sqlmodel import SQLModel, Field

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)

    # Now optional — only local signups have this
    hashed_password: Optional[str] = None

    # "local", "google", or "github"
    auth_provider: str = Field(default="local")

    # Google/GitHub's permanent unique id for this account. None for local users.
    provider_id: Optional[str] = Field(default=None, index=True)

class Repository(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    url: str
    owner_id: Optional[int] = Field(default=None, foreign_key="user.id")

class CodeChunk(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    file_name: str
    content: str
    embedding: Optional[str] = None  # stored as JSON text
    repo_id: Optional[int] = Field(default=None, foreign_key="repository.id")

class ChatMessage(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    question: str
    answer: str
    repo_id: Optional[int] = Field(default=None, foreign_key="repository.id")
    