# 学生及单科成绩、总分 ORM 模型。
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Student(Base):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    student_no: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    math: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    english: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    chinese: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    total_score: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
