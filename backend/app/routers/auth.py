# 用户注册与登录接口，仅负责参数接收和统一响应。
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.response import APIJSONResponse, success_response
from app.database import get_db
from app.schemas.auth import LoginRequest, RegisterRequest, UserResponse
from app.services.auth import AuthService


router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register")
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    user = AuthService(db).register(payload)
    data = UserResponse.model_validate(user).model_dump()
    return success_response(data)


@router.post("/login")
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    user = AuthService(db).login(payload)
    data = UserResponse.model_validate(user).model_dump()
    return success_response(data)
