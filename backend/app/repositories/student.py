# 学生 CRUD、分页筛选、排序及统计 SQL。
from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import and_, case, delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.student import Student


class StudentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, student_id: int) -> Student | None:
        return self.db.get(Student, student_id)

    def get_by_student_no(self, student_no: str) -> Student | None:
        statement = select(Student).where(Student.student_no == student_no)
        return self.db.scalar(statement)

    def list(
        self,
        page: int,
        page_size: int,
        keyword: str,
        sort_field: str,
        order: str,
    ) -> tuple[list[Student], int]:
        filters = []
        if keyword:
            pattern = f"%{keyword}%"
            filters.append(
                or_(
                    Student.name.like(pattern),
                    Student.student_no.like(pattern),
                )
            )

        total = self.db.scalar(
            select(func.count(Student.id)).where(*filters)
        ) or 0
        sort_column = getattr(Student, sort_field)
        order_by = sort_column.asc() if order == "asc" else sort_column.desc()
        statement = (
            select(Student)
            .where(*filters)
            .order_by(order_by)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(statement).all())
        return items, total

    def create(
        self,
        student_no: str,
        name: str,
        math: Decimal,
        english: Decimal,
        chinese: Decimal,
        total_score: Decimal,
    ) -> Student:
        student = Student(
            student_no=student_no,
            name=name,
            math=math,
            english=english,
            chinese=chinese,
            total_score=total_score,
        )
        self.db.add(student)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise
        self.db.refresh(student)
        return student

    def update(
        self,
        student: Student,
        student_no: str,
        name: str,
        math: Decimal,
        english: Decimal,
        chinese: Decimal,
        total_score: Decimal,
    ) -> Student:
        student.student_no = student_no
        student.name = name
        student.math = math
        student.english = english
        student.chinese = chinese
        student.total_score = total_score
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise
        self.db.refresh(student)
        return student

    def delete(self, student: Student) -> None:
        self.db.delete(student)
        self.db.commit()

    def batch_delete(self, ids: list[int]) -> int:
        result = self.db.execute(delete(Student).where(Student.id.in_(ids)))
        self.db.commit()
        return result.rowcount or 0

    def get_stats(self) -> dict[str, Any]:
        # 三科平均分等于三个单科平均值的平均；极值在每行三科中取最大或最小。
        average_score = (
            func.avg(Student.math)
            + func.avg(Student.english)
            + func.avg(Student.chinese)
        ) / 3
        highest_score = func.max(
            func.greatest(Student.math, Student.english, Student.chinese)
        )
        lowest_score = func.min(
            func.least(Student.math, Student.english, Student.chinese)
        )
        passed = case(
            (
                and_(
                    Student.math >= 60,
                    Student.english >= 60,
                    Student.chinese >= 60,
                ),
                1,
            ),
            else_=0,
        )
        statement = select(
            average_score.label("average_score"),
            highest_score.label("highest_score"),
            lowest_score.label("lowest_score"),
            func.coalesce(func.sum(passed), 0).label("pass_count"),
            func.count(Student.id).label("total_students"),
        )
        row = self.db.execute(statement).one()
        # 平均值由多个 DECIMAL 相除得到，统一保留两位小数，避免浮点尾差外露。
        return {
            "average_score": round(float(row.average_score), 2) if row.average_score is not None else 0,
            "highest_score": float(row.highest_score) if row.highest_score is not None else 0,
            "lowest_score": float(row.lowest_score) if row.lowest_score is not None else 0,
            "pass_count": int(row.pass_count),
            "total_students": int(row.total_students),
        }
