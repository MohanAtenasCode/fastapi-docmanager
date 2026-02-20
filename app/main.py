from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.database import engine, Base, SessionLocal
from app.models import user, document
from app.models.user import User
from app.core.security import hash_password
from app.routes import user_routes, document_routes
from app.core.exceptions import CustomException

app = FastAPI(title="Document Management API")

# Create tables


# ---- CREATE DEFAULT ADMIN ON STARTUP ----
@app.on_event("startup")
def create_admin():
    db: Session = SessionLocal()
    admin_email = "admin@example.com"

    existing_admin = db.query(User).filter(User.email == admin_email).first()

    if not existing_admin:
        admin_user = User(
            email=admin_email,
            hashed_password=hash_password("admin123"),
            role="admin"
        )
        db.add(admin_user)
        db.commit()
        print("✅ Default admin created: admin@example.com / admin123")

    db.close()
# ------------------------------------------


# Include routers
app.include_router(user_routes.router)
app.include_router(document_routes.router)


@app.get("/")
def root():
    return {"message": "Document Management API is running"}


@app.exception_handler(CustomException)
async def custom_exception_handler(request: Request, exc: CustomException):
    return JSONResponse(
        status_code=400,
        content={
            "success": False,
            "message": exc.message,
            "error_code": exc.error_code
        }
    )