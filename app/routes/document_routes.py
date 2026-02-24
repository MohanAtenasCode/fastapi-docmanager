from fastapi import APIRouter, Depends, UploadFile, File, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
import os

from app.dependencies.db import get_db
from app.dependencies.auth import get_current_user, admin_only
from app.models.document import Document
from app.models.user import User
from app.schemas.document import DocumentResponse
from app.utils.file_utils import validate_file, save_file
from app.utils.email_utils import send_approval_email
from app.core.exceptions import CustomException


router = APIRouter(prefix="/documents", tags=["Documents"])


# -------------------- UPLOAD DOCUMENT --------------------
@router.post("/upload", response_model=DocumentResponse)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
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


# -------------------- APPROVE DOCUMENT (ADMIN) --------------------
@router.put("/approve/{document_id}")
def approve_document(
    document_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin=Depends(admin_only)
):
    document = db.query(Document).filter(Document.id == document_id).first()

    if not document:
        raise CustomException("Document not found", "DOC_404")

    if document.status == "approved":
        raise CustomException("Document already approved", "DOC_ALREADY_APPROVED")

    document.status = "approved"
    db.commit()

    # Fetch document owner
    owner = db.query(User).filter(User.id == document.uploaded_by).first()

    if owner:
        background_tasks.add_task(
            send_approval_email,
            owner.email,
            document.id
        )

    return {"message": "Document approved successfully"}


# -------------------- REJECT DOCUMENT (ADMIN) --------------------
@router.put("/reject/{document_id}")
def reject_document(
    document_id: int,
    db: Session = Depends(get_db),
    admin=Depends(admin_only)
):
    document = db.query(Document).filter(Document.id == document_id).first()

    if not document:
        raise CustomException("Document not found", "DOC_404")

    if document.status == "rejected":
        raise CustomException("Document already rejected", "DOC_ALREADY_REJECTED")

    document.status = "rejected"
    db.commit()

    return {"message": "Document rejected successfully"}


# -------------------- PUBLIC ACCESS (ONLY APPROVED) --------------------
@router.get("/public/{document_id}")
def public_document(document_id: int, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()

    if not document:
        raise CustomException("Document not found", "DOC_404")

    if document.status != "approved":
        raise CustomException("Document not approved", "DOC_NOT_APPROVED")

    if not os.path.exists(document.file_path):
        raise CustomException("File not found on server", "FILE_404")

    return FileResponse(
        document.file_path,
        media_type="application/octet-stream",
        filename=document.filename
    )


# -------------------- USER: VIEW OWN DOCUMENTS --------------------
@router.get("/my-documents", response_model=list[DocumentResponse])
def get_my_documents(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    documents = db.query(Document).filter(
        Document.uploaded_by == current_user.id
    ).all()

    return documents


# -------------------- ADMIN FILTER + PAGINATION --------------------
@router.get("/admin", response_model=list[DocumentResponse])
def admin_list_documents(
    status: Optional[str] = None,
    search: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    page: int = 1,
    limit: int = 10,
    db: Session = Depends(get_db),
    admin=Depends(admin_only)
):
    query = db.query(Document)

    if status:
        query = query.filter(Document.status == status)

    if search:
        query = query.filter(Document.filename.ilike(f"%{search}%"))

    if start_date:
        query = query.filter(Document.created_at >= start_date)

    if end_date:
        query = query.filter(Document.created_at <= end_date)

    offset = (page - 1) * limit
    documents = query.offset(offset).limit(limit).all()

    return documents