from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services.rag import query_documents

router = APIRouter(prefix="/query", tags=["query"])


class QueryRequest(BaseModel):
    question: str
    match_count: int = 5


@router.post("/")
async def query(request: QueryRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        result = query_documents(request.question, request.match_count)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return result
