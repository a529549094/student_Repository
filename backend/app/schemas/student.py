# 学生写入与查询响应数据结构。
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class StudentBase(BaseModel):
    student_no: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1, max_length=50)
    math: Decimal = Field(ge=0, le=100, max_digits=5, decimal_places=2)
    english: Decimal = Field(ge=0, le=100, max_digits=5, decimal_places=2)
    chinese: Decimal = Field(ge=0, le=100, max_digits=5, decimal_places=2)


class StudentCreate(StudentBase):
    pass


class StudentUpdate(StudentBase):
    pass


class StudentResponse(StudentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    total_score: Decimal
    created_at: datetime
