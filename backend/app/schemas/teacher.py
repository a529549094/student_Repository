# 教师写入与查询响应数据结构。
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TeacherBase(BaseModel):
    teacher_no: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1, max_length=50)
    subject: str | None = Field(default=None, max_length=50)
    phone: str | None = Field(default=None, max_length=20)


class TeacherCreate(TeacherBase):
    pass


class TeacherUpdate(TeacherBase):
    pass


class TeacherResponse(TeacherBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
