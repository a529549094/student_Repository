# 教师 CRUD、分页筛选、排序及删除事务。
from __future__ import annotations

from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.teacher import Teacher


class TeacherRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, teacher_id: int) -> Teacher | None:
        return self.db.get(Teacher, teacher_id)

    def get_by_teacher_no(self, teacher_no: str) -> Teacher | None:
        statement = select(Teacher).where(Teacher.teacher_no == teacher_no)
        return self.db.scalar(statement)

    def list(
        self,
        page: int,
        page_size: int,
        keyword: str,
        sort_field: str,
        order: str,
    ) -> tuple[list[Teacher], int]:
        filters = []
        if keyword:
            pattern = f"%{keyword}%"
            filters.append(
                or_(
                    Teacher.name.like(pattern),
                    Teacher.teacher_no.like(pattern),
                )
            )

        total = self.db.scalar(
            select(func.count(Teacher.id)).where(*filters)
        ) or 0
        sort_column = getattr(Teacher, sort_field)
        order_by = sort_column.asc() if order == "asc" else sort_column.desc()
        statement = (
            select(Teacher)
            .where(*filters)
            .order_by(order_by)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(statement).all())
        return items, total

    def create(
        self,
        teacher_no: str,
        name: str,
        subject: str | None,
        phone: str | None,
    ) -> Teacher:
        teacher = Teacher(
            teacher_no=teacher_no,
            name=name,
            subject=subject,
            phone=phone,
        )
        self.db.add(teacher)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise
        self.db.refresh(teacher)
        return teacher

    def update(
        self,
        teacher: Teacher,
        teacher_no: str,
        name: str,
        subject: str | None,
        phone: str | None,
    ) -> Teacher:
        teacher.teacher_no = teacher_no
        teacher.name = name
        teacher.subject = subject
        teacher.phone = phone
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise
        self.db.refresh(teacher)
        return teacher

    def delete(self, teacher: Teacher) -> None:
        self.db.delete(teacher)
        self.db.commit()

    def batch_delete(self, ids: list[int]) -> int:
        result = self.db.execute(delete(Teacher).where(Teacher.id.in_(ids)))
        self.db.commit()
        return result.rowcount or 0
