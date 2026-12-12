# 用户注册、登录及唯一性业务处理。
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessException
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest


class AuthService:
    def __init__(self, db: Session) -> None:
        self.repository = UserRepository(db)

    def register(self, payload: RegisterRequest) -> User:
        if self.repository.get_by_username(payload.username) is not None:
            raise BusinessException(409, "用户名已存在")
        # bcrypt 最多处理 72 字节；中文密码还需按 UTF-8 字节数校验。
        if len(payload.password.encode("utf-8")) > 72:
            raise BusinessException(422, "密码的 UTF-8 编码长度不能超过 72 字节")

        password_hash = hash_password(payload.password)
        try:
            return self.repository.create(payload.username, password_hash)
        except IntegrityError:
            # 预检查后仍可能因并发注册发生唯一键冲突。
            raise BusinessException(409, "用户名已存在") from None

    def login(self, payload: LoginRequest) -> User:
        user = self.repository.get_by_username(payload.username)
        # 用户不存在与密码错误使用完全一致的提示，避免泄露账号是否存在。
        if user is None or not verify_password(payload.password, user.password):
            raise BusinessException(401, "用户名或密码错误")
        return user
