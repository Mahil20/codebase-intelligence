from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select
from database import engine
from models import Repository, CodeChunk, User
from auth import get_current_user
from github_fetcher import fetch_repo_files
from embeddings import get_embedding, find_similar_chunks
import json
import time

router = APIRouter()

class RepoRequest(BaseModel):
    url: str

@router.post("/repos")
def add_repo(repo_request: RepoRequest, current_user: str = Depends(get_current_user)):
    with Session(engine) as session:
        # Normalize URL — remove trailing .git if present
        clean_url = repo_request.url.rstrip("/").removesuffix(".git")
        # Get the current user
        user = session.exec(select(User).where(User.username == current_user)).first()

        # Check if THIS user already added this repo
        existing = session.exec(
            select(Repository).where(
                Repository.url == repo_request.url,
                Repository.owner_id == user.id
            )
        ).first()

        if existing:
            return {
                "message": "Repo already added",
                "repo_id": existing.id,
                "files_fetched": 0,
                "already_exists": True
            }

        # Save the repo record
        new_repo = Repository(url=repo_request.url, owner_id=user.id)
        session.add(new_repo)
        session.commit()
        session.refresh(new_repo)

        # Fetch files from GitHub
        try:
            files = fetch_repo_files(repo_request.url)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

        # Save each file as a CodeChunk
        for file in files:
            chunk = CodeChunk(
                file_name=file["file_name"],
                content=file["content"],
                repo_id=new_repo.id
            )
            session.add(chunk)

        session.commit()

        return {
            "message": "Repo added successfully",
            "repo_id": new_repo.id,
            "files_fetched": len(files)
        }


@router.post("/repos/{repo_id}/embed")
def embed_repo(repo_id: int, current_user: str = Depends(get_current_user)):
    with Session(engine) as session:
        chunks = session.exec(select(CodeChunk).where(CodeChunk.repo_id == repo_id)).all()
        
        if not chunks:
            raise HTTPException(status_code=404, detail="No chunks found for this repo")
        
        embedded_count = 0
        for chunk in chunks:
            if chunk.embedding:
                continue
            
            try:
                embedding = get_embedding(chunk.content[:2000])
                chunk.embedding = json.dumps(embedding)
                session.add(chunk)
                embedded_count += 1
                time.sleep(0.5)
            except Exception as e:
                print(f"EMBED ERROR for {chunk.file_name}: {type(e).__name__}: {e}")
                continue
        
        session.commit()
        return {
            "message": "Embedding complete",
            "embedded": embedded_count,
            "total_chunks": len(chunks)
        }   


@router.post("/repos/{repo_id}/refresh")
def refresh_repo(repo_id: int, current_user: str = Depends(get_current_user)):
    with Session(engine) as session:
        # Verify repo belongs to current user
        user = session.exec(select(User).where(User.username == current_user)).first()
        repo = session.exec(select(Repository).where(
            Repository.id == repo_id,
            Repository.owner_id == user.id
        )).first()

        if not repo:
            raise HTTPException(status_code=404, detail="Repo not found")

        # Delete old chunks
        old_chunks = session.exec(select(CodeChunk).where(CodeChunk.repo_id == repo_id)).all()
        for chunk in old_chunks:
            session.delete(chunk)
        session.commit()

        # Re-fetch files from GitHub
        try:
            files = fetch_repo_files(repo.url)
        except Exception as e:
            print(f"REFRESH ERROR: {type(e).__name__}: {e}")
            raise HTTPException(status_code=400, detail=str(e))

        # Save new chunks
        for file in files:
            chunk = CodeChunk(
                file_name=file["file_name"],
                content=file["content"],
                repo_id=repo_id
            )
            session.add(chunk)
        session.commit()

        return {
            "message": "Repo refreshed successfully",
            "files_fetched": len(files)
        }