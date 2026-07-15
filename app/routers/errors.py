import logging
import os

from fastapi import Request
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..tpl import templates

logger = logging.getLogger(__name__)

TEMPLATE_MAP = {
    400: "400.html",
    401: "401.html",
    403: "401.html",
    404: "404.html",
    405: "400.html",
    413: "400.html",
    422: "400.html",
    429: "400.html",
}


async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    template_name = TEMPLATE_MAP.get(exc.status_code, "500.html")

    if not os.path.exists(f"app/templates/{template_name}"):
        template_name = "500.html"

    detail = exc.detail if hasattr(exc, "detail") else "An error occurred."

    return templates.TemplateResponse(
        template_name,
        {"request": request, "detail": str(detail)},
        status_code=exc.status_code,
    )


async def general_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled exception: {exc}")
    return templates.TemplateResponse(
        "500.html",
        {"request": request, "detail": "Internal server error. Please try again later."},
        status_code=500,
    )
