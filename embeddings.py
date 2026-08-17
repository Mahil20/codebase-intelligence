from google import genai
from google.genai import types
import numpy as np
import json
from dotenv import load_dotenv
import os

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def get_embedding(text: str) -> list:
    result = client.models.embed_content(
        model="gemini-embedding-001",
        contents=text
    )
    return result.embeddings[0].values

def cosine_similarity(vec1: list, vec2: list) -> float:
    a = np.array(vec1)
    b = np.array(vec2)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

def find_similar_chunks(question_embedding: list, chunks: list, top_k: int = 5) -> list:
    scored = []
    for chunk in chunks:
        if not chunk.embedding:
            continue
        chunk_embedding = json.loads(chunk.embedding)
        score = cosine_similarity(question_embedding, chunk_embedding)
        scored.append((score, chunk))
    
    scored.sort(key=lambda x: x[0], reverse=True)
    return [chunk for score, chunk in scored[:top_k]]