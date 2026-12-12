# ORM 模型统一导出入口。
from app.models.student import Student
from app.models.teacher import Teacher
from app.models.user import User

__all__ = ["User", "Student", "Teacher"]
