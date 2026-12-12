import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import (
    auth,
    ai,
    delivery,
    health,
    menu,
    orders,
    owner,
    restaurants,
    reviews,
)
from app.core.config import settings

logger = logging.getLogger(__name__)

fastapi_app = FastAPI(
    title="QuickBite API",
    description="Authentication, restaurant, menu, order, review, and payment services for QuickBite.",
    version="0.2.0",
)

fastapi_app.include_router(health.router)
fastapi_app.include_router(auth.router)
fastapi_app.include_router(ai.router)
fastapi_app.include_router(restaurants.router)
fastapi_app.include_router(menu.router)
fastapi_app.include_router(orders.router)
fastapi_app.include_router(owner.router)
fastapi_app.include_router(owner.restaurant_router)
fastapi_app.include_router(delivery.router)
fastapi_app.include_router(reviews.router)


@fastapi_app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"details": exc.detail},
        headers=exc.headers,
    )


@fastapi_app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
):
    errors = [
        {
            "loc": error.get("loc"),
            "msg": error.get("msg"),
            "type": error.get("type"),
        }
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"details": "Request validation failed", "errors": errors},
    )


@fastapi_app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception(
        "Unhandled API error while handling %s %s",
        request.method,
        request.url.path,
    )
    return JSONResponse(
        status_code=500,
        content={"details": "Internal server error"},
    )


# Wrap the complete FastAPI application so CORS headers are also present on
# responses produced by Starlette's outer server-error middleware.
app = CORSMiddleware(
    app=fastapi_app,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
# Keep dependency overrides accessible through TestClient's client.app.
app.dependency_overrides = fastapi_app.dependency_overrides
