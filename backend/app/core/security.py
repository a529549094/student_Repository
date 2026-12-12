# 使用 bcrypt 原生库完成密码哈希与校验，不依赖 passlib。
import bcrypt


def hash_password(password: str) -> str:
    """生成带随机盐的 bcrypt 哈希；init.sql 中 Admin@123 也采用相同算法。"""
    password_bytes = password.encode("utf-8")
    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """校验明文密码与数据库哈希，哈希格式异常时视为校验失败。"""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False
