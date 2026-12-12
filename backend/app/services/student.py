# 学生唯一性、排序白名单与总分计算业务。
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessException
from app.models.student import Student
from app.repositories.student import StudentRepository
from app.schemas.student import StudentBase, StudentCreate, StudentUpdate


class StudentService:
    SORT_FIELDS = frozenset(
        {
            "id",
            "student_no",
            "name",
            "math",
            "english",
            "chinese",
            "total_score",
            "created_at",
        }
    )

    def __init__(self, db: Session) -> None:
        self.repository = StudentRepository(db)

    @classmethod
    def _validate_sort(cls, sort_field: str, order: str) -> None:
        if sort_field not in cls.SORT_FIELDS:
            raise BusinessException(400, "不支持的学生排序字段")
        if order not in {"asc", "desc"}:
            raise BusinessException(400, "排序方向仅支持 asc 或 desc")

    @staticmethod
    def _calculate_total(payload: StudentBase) -> Decimal:
        return payload.math + payload.english + payload.chinese

    def list_students(
        self,
        page: int,
        page_size: int,
        keyword: str,
        sort_field: str,
        order: str,
    ) -> tuple[list[Student], int]:
        self._validate_sort(sort_field, order)
        return self.repository.list(page, page_size, keyword, sort_field, order)

    def get_student(self, student_id: int) -> Student:
        student = self.repository.get_by_id(student_id)
        if student is None:
            raise BusinessException(404, "学生不存在")
        return student

    def create_student(self, payload: StudentCreate) -> Student:
        if self.repository.get_by_student_no(payload.student_no) is not None:
            raise BusinessException(409, "学号已存在")

        try:
            return self.repository.create(
                student_no=payload.student_no,
                name=payload.name,
                math=payload.math,
                english=payload.english,
                chinese=payload.chinese,
                total_score=self._calculate_total(payload),
            )
        except IntegrityError:
            raise BusinessException(409, "学号已存在") from None

    def update_student(self, student_id: int, payload: StudentUpdate) -> Student:
        student = self.get_student(student_id)
        same_no_student = self.repository.get_by_student_no(payload.student_no)
        if same_no_student is not None and same_no_student.id != student_id:
            raise BusinessException(409, "学号已存在")

        try:
            return self.repository.update(
                student=student,
                student_no=payload.student_no,
                name=payload.name,
                math=payload.math,
                english=payload.english,
                chinese=payload.chinese,
                total_score=self._calculate_total(payload),
            )
        except IntegrityError:
            raise BusinessException(409, "学号已存在") from None

    def delete_student(self, student_id: int) -> None:
        student = self.get_student(student_id)
        self.repository.delete(student)

    def batch_delete_students(self, ids: list[int]) -> int:
        # 去除重复 ID，使返回数量准确对应实际删除的记录数。
        return self.repository.batch_delete(list(dict.fromkeys(ids)))

    def get_stats(self) -> dict:
        return self.repository.get_stats()
