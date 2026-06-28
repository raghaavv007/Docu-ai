from fastapi import APIRouter, UploadFile, File, HTTPException
from supabase import create_client
from services.document_processor import process_and_store_document
from config import SUPABASE_URL, SUPABASE_SERVICE_KEY

router = APIRouter(prefix="/documents", tags=["documents"])
supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

ALLOWED_TYPES = {"application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are supported.")

    file_type = "pdf" if file.content_type == "application/pdf" else "docx"
    file_bytes = await file.read()

    try:
        result = process_and_store_document(file_bytes, file.filename, file_type)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "message": "Document uploaded and processed successfully.",
        "document_id": result["document"]["id"],
        "filename": file.filename,
        "chunks_stored": result["chunks_stored"],
    }


@router.get("/")
async def list_documents():
    result = supabase.table("documents").select("id, name, file_type, size_bytes, created_at").order("created_at", desc=True).execute()
    return result.data


@router.delete("/{document_id}")
async def delete_document(document_id: str):
    supabase.table("documents").delete().eq("id", document_id).execute()
    return {"message": "Document deleted."}
