from datetime import UTC, datetime

from fastapi import APIRouter, Request, Response

from app.api.dependencies import DB, Identity
from app.schemas.auth import Credentials, TokenResponse, UserResponse
from app.services import auth as service

router = APIRouter(prefix="/auth", tags=["Authentication"])


def rate_limit(request: Request):
    service.limiter.check(request.client.host if request.client else "unknown")


@router.post("/register", response_model=UserResponse, status_code=201)
def register(data: Credentials, request: Request, db: DB):
    rate_limit(request)
    return service.register(db, data)


@router.post("/login", response_model=TokenResponse)
def login(data: Credentials, request: Request, db: DB):
    rate_limit(request)
    return service.login(db, data)


@router.get("/me", response_model=UserResponse)
def me(identity: Identity):
    return identity[0]


@router.post("/logout", status_code=204)
def logout(identity: Identity, db: DB):
    identity[1].revoked_at = datetime.now(UTC)
    db.commit()
    return Response(status_code=204)
