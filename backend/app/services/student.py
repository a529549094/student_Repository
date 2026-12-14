# 学生唯一性、排序白名单与总分计算业务。
from decimal import Decimal

from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessException
from app.models.student import Student
from app.repositories.student import StudentRepository
from app.schemas.student import StudentBase, StudentCreate, StudentUpdate
from app.services.data_transfer import (
    MAX_EXPORT_ROWS,
    ImportField,
    validate_export_total,
    validation_row_error,
)

STUDENT_IMPORT_FIELDS = (
    ImportField("student_no", "学号", "最长 20 个字符，不可与已有学号重复", "S2026001"),
    ImportField("name", "姓名", "最长 50 个字符，不能只填写空格", "张三"),
    ImportField("math", "数学", "0 至 100 之间的数字，最多保留两位小数", "90"),
    ImportField("english", "英语", "0 至 100 之间的数字，最多保留两位小数", "85.5"),
    ImportField("chinese", "语文", "0 至 100 之间的数字，最多保留两位小数", "88"),
)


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

    def import_students(
        self,
        rows: list[tuple[int, dict[str, str]]],
    ) -> dict:
        success_count = 0
        errors = []
        seen_student_nos = set()
        for row_number, raw_values in rows:
            try:
                payload = StudentCreate.model_validate(raw_values)
            except ValidationError as exc:
                errors.append(validation_row_error(row_number, exc, STUDENT_IMPORT_FIELDS))
                continue

            if payload.student_no in seen_student_nos:
                errors.append({"row": row_number, "field": "学号", "reason": "文件内学号重复"})
                continue
            seen_student_nos.add(payload.student_no)

            try:
                self.create_student(payload)
                success_count += 1
            except BusinessException as exc:
                errors.append({"row": row_number, "field": "学号", "reason": exc.message})

        return {
            "success_count": success_count,
            "failure_count": len(errors),
            "errors": errors,
        }

    def get_export_students(
        self,
        keyword: str,
        sort_field: str,
        order: str,
    ) -> list[Student]:
        self._validate_sort(sort_field, order)
        items, total = self.repository.list(
            1,
            MAX_EXPORT_ROWS + 1,
            keyword,
            sort_field,
            order,
        )
        validate_export_total(total, "学生")
        return items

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
