from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from app.dependencies.db import get_db
from app.dependencies.auth import get_current_user
from app.models.document import Document
from app.schemas.document import DocumentResponse
from app.utils.file_utils import validate_file, save_file
from app.dependencies.auth import admin_only
from fastapi import BackgroundTasks
from fastapi.responses import FileResponse
from typing import Optional
from datetime import datetime
import os

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentResponse)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    validate_file(file)

    file_path = save_file(file)

    new_doc = Document(
        filename=file.filename,
        file_path=file_path,
        uploaded_by=current_user.id
    )

    db.add(new_doc)
    db.commit()
    db.refresh(new_doc)

    return new_doc

@router.put("/approve/{document_id}")
def approve_document(
    document_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin = Depends(admin_only)
):
    document = db.query(Document).filter(Document.id == document_id).first()

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    document.status = "approved"
    db.commit()

    # Background task (simulate email/logging)
    background_tasks.add_task(log_approval, document.id)

    return {"message": "Document approved"}


@router.put("/reject/{document_id}")
def reject_document(
    document_id: int,
    db: Session = Depends(get_db),
    admin = Depends(admin_only)
):
    document = db.query(Document).filter(Document.id == document_id).first()

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    document.status = "rejected"
    db.commit()

    return {"message": "Document rejected"}

def log_approval(document_id: int):
    print(f"Document {document_id} was approved (background task)")


@router.get("/public/{document_id}")
def public_document(document_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    if document.status != "approved":
        raise HTTPException(status_code=403, detail="Document not approved")

    if not os.path.exists(document.file_path):
        raise HTTPException(status_code=404, detail="File not found on server")

    return FileResponse(
        document.file_path,
        media_type="application/octet-stream",
        filename=document.filename
    )

@router.get("/my-documents", response_model=list[DocumentResponse])
def get_my_documents(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    documents = db.query(Document).filter(
        Document.uploaded_by == current_user.id
    ).all()

    return documents

@router.get("/admin", response_model=list[DocumentResponse])
def admin_list_documents(
    status: Optional[str] = None,
    search: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    page: int = 1,
    limit: int = 10,
    db: Session = Depends(get_db),
    admin = Depends(admin_only)
):
    query = db.query(Document)

    # Filter by status
    if status:
        query = query.filter(Document.status == status)

    # Search by filename
    if search:
        query = query.filter(Document.filename.ilike(f"%{search}%"))

    # Filter by date range
    if start_date:
        query = query.filter(Document.created_at >= start_date)

    if end_date:
        query = query.filter(Document.created_at <= end_date)

    # Pagination
    offset = (page - 1) * limit
    documents = query.offset(offset).limit(limit).all()

    return documents