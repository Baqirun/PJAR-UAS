import logging
import os
import uuid

from fastapi import APIRouter, Depends, Request, UploadFile, File, HTTPException, status
from fastapi.responses import RedirectResponse, FileResponse
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import File as FileModel, User
from .auth import require_user
from ..tpl import templates

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Files"])


@router.get("/dashboard")
def dashboard(request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    try:
        files = db.query(FileModel).filter(FileModel.user_id == user.id).order_by(FileModel.uploaded_at.desc()).all()
    except Exception as e:
        logger.error(f"Database error fetching files for user {user.id}: {e}")
        return templates.TemplateResponse(
            "500.html", {"request": request, "user": user, "detail": "Failed to load file list."},
            status_code=500,
        )

    return templates.TemplateResponse(
        "dashboard.html",
        {"request": request, "user": user, "files": files},
    )


@router.post("/upload")
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    if not file.filename:
        return templates.TemplateResponse(
            "dashboard.html",
            {"request": request, "user": user, "error": "No file selected", "files": db.query(FileModel).filter(FileModel.user_id == user.id).all()},
            status_code=400,
        )

    ext = os.path.splitext(file.filename)[1]
    stored_name = f"{uuid.uuid4().hex}{ext}"
    user_dir = os.path.join(settings.UPLOAD_DIR, str(user.id))
    os.makedirs(user_dir, exist_ok=True)
    file_path = os.path.join(user_dir, stored_name)

    try:
        content = await file.read()
        file_size = len(content)

        if file_size > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
            return templates.TemplateResponse(
                "dashboard.html",
                {"request": request, "user": user, "error": f"File too large (max {settings.MAX_UPLOAD_SIZE_MB}MB)", "files": db.query(FileModel).filter(FileModel.user_id == user.id).all()},
                status_code=400,
            )

        with open(file_path, "wb") as f:
            f.write(content)

        db_file = FileModel(
            stored_filename=stored_name,
            original_filename=file.filename,
            file_size=file_size,
            content_type=file.content_type,
            user_id=user.id,
        )
        db.add(db_file)
        db.commit()

        logger.info(f"User {user.id} uploaded: {file.filename} ({file_size} bytes)")
        return RedirectResponse(url="/dashboard", status_code=303)

    except Exception as e:
        logger.error(f"Upload error for user {user.id}: {e}")
        if os.path.exists(file_path):
            os.remove(file_path)
        db.rollback()
        return templates.TemplateResponse(
            "dashboard.html",
            {"request": request, "user": user, "error": "Failed to upload file", "files": db.query(FileModel).filter(FileModel.user_id == user.id).all()},
            status_code=500,
        )


@router.get("/download/{file_id}")
def download_file(
    file_id: int,
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    try:
        file_record = db.query(FileModel).filter(FileModel.id == file_id).first()
    except Exception as e:
        logger.error(f"Database error fetching file {file_id}: {e}")
        return templates.TemplateResponse(
            "500.html", {"request": request, "user": user, "detail": "Database error."},
            status_code=500,
        )

    if not file_record:
        return templates.TemplateResponse(
            "404.html", {"request": request, "user": user, "detail": "File not found."},
            status_code=404,
        )

    if file_record.user_id != user.id:
        return templates.TemplateResponse(
            "401.html", {"request": request, "user": user, "detail": "You do not have access to this file."},
            status_code=403,
        )

    file_path = os.path.join(settings.UPLOAD_DIR, str(user.id), file_record.stored_filename)

    if not os.path.exists(file_path):
        logger.error(f"File not found on disk: {file_path}")
        return templates.TemplateResponse(
            "404.html", {"request": request, "user": user, "detail": "File not found on storage."},
            status_code=404,
        )

    try:
        return FileResponse(
            path=file_path,
            filename=file_record.original_filename,
            media_type="application/octet-stream",
        )
    except Exception as e:
        logger.error(f"Error sending file {file_id}: {e}")
        return templates.TemplateResponse(
            "500.html", {"request": request, "user": user, "detail": "Error reading file from storage."},
            status_code=500,
        )


@router.post("/delete/{file_id}")
def delete_file(
    file_id: int,
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    try:
        file_record = db.query(FileModel).filter(FileModel.id == file_id).first()
    except Exception as e:
        logger.error(f"Database error fetching file {file_id}: {e}")
        return templates.TemplateResponse(
            "dashboard.html",
            {"request": request, "user": user, "error": "Database error.", "files": db.query(FileModel).filter(FileModel.user_id == user.id).all()},
            status_code=500,
        )

    if not file_record:
        return templates.TemplateResponse(
            "dashboard.html",
            {"request": request, "user": user, "error": "File not found.", "files": db.query(FileModel).filter(FileModel.user_id == user.id).all()},
            status_code=404,
        )

    if file_record.user_id != user.id:
        return templates.TemplateResponse(
            "dashboard.html",
            {"request": request, "user": user, "error": "You do not have access to this file.", "files": db.query(FileModel).filter(FileModel.user_id == user.id).all()},
            status_code=403,
        )

    file_path = os.path.join(settings.UPLOAD_DIR, str(user.id), file_record.stored_filename)

    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Deleted file from disk: {file_path}")
    except OSError as e:
        logger.error(f"Error deleting file from disk {file_path}: {e}")
        return templates.TemplateResponse(
            "dashboard.html",
            {"request": request, "user": user, "error": "Failed to delete file from storage.", "files": db.query(FileModel).filter(FileModel.user_id == user.id).all()},
            status_code=500,
        )

    try:
        db.delete(file_record)
        db.commit()
        logger.info(f"User {user.id} deleted file: {file_record.original_filename}")
    except Exception as e:
        db.rollback()
        logger.error(f"Database error deleting record {file_id}: {e}")
        return templates.TemplateResponse(
            "dashboard.html",
            {"request": request, "user": user, "error": "Failed to delete file record.", "files": db.query(FileModel).filter(FileModel.user_id == user.id).all()},
            status_code=500,
        )

    return RedirectResponse(url="/dashboard", status_code=303)
