from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select
from google import genai
from database import engine
from models import CodeChunk, ChatMessage
from auth import get_current_user
from embeddings import get_embedding, find_similar_chunks
import os
import time
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
router = APIRouter()

# def ask_gemini(prompt: str) -> str:
#     for attempt in range(3):
#         try:
#             response = client.models.generate_content(
#                 model="gemini-3.5-flash",
#                 contents=prompt
#             )
#             return response.text
#         except Exception as e:
#             if "503" in str(e) and attempt < 2:
#                 time.sleep(2 * (attempt + 1))  # wait 2s, then 4s
#                 continue
#             raise HTTPException(
#                 status_code=503,
#                 detail="The AI model is busy right now. Please try again in a minute."
#             )


MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.6-flash"]

def ask_gemini(prompt: str) -> str:
    last_error = None
    for model_name in MODELS:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt
                )
                return response.text
            except Exception as e:
                last_error = e
                print(f"{model_name} attempt {attempt + 1} failed: {e}")
                if "503" in str(e):
                    time.sleep(2)
                    continue
                break   # a different error: go to the next model

    if "503" in str(last_error):
        raise HTTPException(
            status_code=503,
            detail="The AI models are busy right now. Please try again in a minute."
        )
    raise HTTPException(status_code=500, detail=f"AI error: {last_error}")

class ChatRequest(BaseModel):
    question: str
    repo_id: int

@router.post("/chat")
def chat(chat_request: ChatRequest, current_user: str = Depends(get_current_user)):
    with Session(engine) as session:
        # Step 1: get all chunks for this repo
        chunks = session.exec(
            select(CodeChunk).where(CodeChunk.repo_id == chat_request.repo_id)
        ).all()

        if not chunks:
            raise HTTPException(status_code=404, detail="No chunks found for this repo")

        # Step 2: embed the question
        question_embedding = get_embedding(chat_request.question)

        # Step 3: find the most relevant chunks
        relevant_chunks = find_similar_chunks(question_embedding, chunks, top_k=5)

        if not relevant_chunks:
            raise HTTPException(status_code=404, detail="No relevant chunks found")

        # Step 4: build context from relevant chunks
        context = ""
        citations = []
        for chunk in relevant_chunks:
            context += f"\n\n--- File: {chunk.file_name} ---\n{chunk.content[:1000]}"
            citations.append(chunk.file_name)

        # Step 5: ask Gemini with context
        prompt = f"""You are a helpful assistant that explains code in simple, plain English.
Answer the question as if explaining to a beginner. Keep it short and simple — 3 to 5 sentences maximum.
Do not use bullet points or technical jargon. Just explain it in plain conversational English.
Always mention which file your answer comes from.

Context:
{context}

Question: {chat_request.question}

Answer:"""

        # response = client.models.generate_content(
        #     model="gemini-3.5-flash",
        #     contents=prompt
        # )

        # answer = response.text
        answer = ask_gemini(prompt)

        # Step 6: save to chat history
        chat_message = ChatMessage(
            question=chat_request.question,
            answer=answer,
            repo_id=chat_request.repo_id
        )
        session.add(chat_message)
        session.commit()

        return {
            "answer": answer,
            "citations": citations
        }

@router.post("/repos/{repo_id}/scan")
def scan_repo(repo_id: int, current_user: str = Depends(get_current_user)):
    with Session(engine) as session:
        chunks = session.exec(
            select(CodeChunk).where(CodeChunk.repo_id == repo_id)
        ).all()

        if not chunks:
            raise HTTPException(status_code=404, detail="No chunks found for this repo")

        # Build context from all chunks
        context = ""
        for chunk in chunks[:10]:  # limit to avoid token limits
            context += f"\n\n--- File: {chunk.file_name} ---\n{chunk.content[:500]}"

        prompt = f"""You are a senior software engineer doing a professional code review.
Review the following code and provide constructive feedback on:
1. Code quality issues
2. Missing input validation
3. Error handling gaps
4. Any hardcoded values that should be in environment variables
5. Authentication and authorization patterns
6. General best practices that could be improved

For each issue found, mention the file name.
Be specific and helpful, like a mentor reviewing a junior developer's code.

Code to review:
{context}

Code Review:"""

        # response = client.models.generate_content(
        #     model="gemini-3.5-flash",
        #     contents=prompt
        # )

        # return {
        #     "scan_result": response.text,
        #     "files_scanned": len(chunks[:10])
        # }

        scan_result = ask_gemini(prompt)

        return {
            "scan_result": scan_result,
            "files_scanned": len(chunks[:10])
        }