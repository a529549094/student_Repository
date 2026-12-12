# 应用配置，数据库连接地址优先读取环境变量。
import os


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://root:123456@127.0.0.1:3306/student_management?charset=utf8mb4",
)

API_PREFIX = "/api"
CORS_ORIGINS = [
    "http://127.0.0.1:5500",
    "http://localhost:5500",
    "http://127.0.0.1:5173",
    "http://localhost:5173",
]
