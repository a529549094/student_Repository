# FastAPI 应用入口：注册路由、CORS 与全局统一异常处理。
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import API_PREFIX, CORS_ORIGINS
from app.core.exceptions import BusinessException
from app.core.response import APIJSONResponse, error_response
from app.routers import auth, student, teacher


logger = logging.getLogger(__name__)

app = FastAPI(
    title="学生成绩管理系统后端",
    default_response_class=APIJSONResponse,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(student.router, prefix=API_PREFIX)
app.include_router(teacher.router, prefix=API_PREFIX)


@app.exception_handler(BusinessException)
async def handle_business_exception(
    request: Request,
    exc: BusinessException,
) -> APIJSONResponse:
    return error_response(exc.status_code, exc.message)


@app.exception_handler(StarletteHTTPException)
async def handle_http_exception(
    request: Request,
    exc: StarletteHTTPException,
) -> APIJSONResponse:
    message = exc.detail if isinstance(exc.detail, str) else "请求失败"
    return error_response(exc.status_code, message, headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def handle_validation_exception(
    request: Request,
    exc: RequestValidationError,
) -> APIJSONResponse:
    return error_response(
        422,
        "请求参数校验失败",
        data={"errors": exc.errors()},
    )


@app.exception_handler(Exception)
async def handle_unexpected_exception(
    request: Request,
    exc: Exception,
) -> APIJSONResponse:
    logger.exception("未捕获的服务器异常", exc_info=exc)
    return error_response(500, "服务器内部错误")
