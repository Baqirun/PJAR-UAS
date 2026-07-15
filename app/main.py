import logging

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from .database import Base, engine
from .routers import auth, files, errors

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

description = """
PJCloud - Personal File Cloud Drive

A monolithic file cloud storage application with:
- User registration & login
- Email verification
- File upload, download & delete
- Data isolation between users
"""


def create_app() -> FastAPI:
    app = FastAPI(
        title="PJCloud",
        description=description,
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
    )

    try:
        Base.metadata.create_all(bind=engine)
        logging.getLogger(__name__).info("Database tables created successfully")
    except Exception as e:
        logging.getLogger(__name__).error(f"Failed to create database tables: {e}")
        raise

    try:
        app.mount("/static", StaticFiles(directory="static"), name="static")
    except Exception:
        logging.getLogger(__name__).warning("Static directory not found, skipping mount")

    app.include_router(auth.router)
    app.include_router(files.router)

    app.add_exception_handler(StarletteHTTPException, errors.http_exception_handler)
    app.add_exception_handler(Exception, errors.general_exception_handler)

    return app


app = create_app()


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
