# 教师唯一性与排序白名单业务。
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessException
from app.models.teacher import Teacher
from app.repositories.teacher import TeacherRepository
from app.schemas.teacher import TeacherCreate, TeacherUpdate
from app.services.data_transfer import (
    MAX_EXPORT_ROWS,
    ImportField,
    validate_export_total,
    validation_row_error,
)

TEACHER_IMPORT_FIELDS = (
    ImportField("teacher_no", "教师编号", "最长 20 个字符，不可与已有教师编号重复", "T2026001"),
    ImportField("name", "姓名", "最长 50 个字符，不能只填写空格", "李老师"),
    ImportField("subject", "任教学科", "选填，最长 50 个字符", "数学", required=False),
    ImportField("phone", "联系电话", "选填，最长 20 个字符；含前导 0 时请使用文本格式", "13800138000", required=False),
)


class TeacherService:
    SORT_FIELDS = frozenset(
        {"id", "teacher_no", "name", "subject", "phone", "created_at"}
    )

    def __init__(self, db: Session) -> None:
        self.repository = TeacherRepository(db)

    @classmethod
    def _validate_sort(cls, sort_field: str, order: str) -> None:
        if sort_field not in cls.SORT_FIELDS:
            raise BusinessException(400, "不支持的教师排序字段")
        if order not in {"asc", "desc"}:
            raise BusinessException(400, "排序方向仅支持 asc 或 desc")

    def list_teachers(
        self,
        page: int,
        page_size: int,
        keyword: str,
        sort_field: str,
        order: str,
    ) -> tuple[list[Teacher], int]:
        self._validate_sort(sort_field, order)
        return self.repository.list(page, page_size, keyword, sort_field, order)

    def import_teachers(
        self,
        rows: list[tuple[int, dict[str, str]]],
    ) -> dict:
        success_count = 0
        errors = []
        seen_teacher_nos = set()
        for row_number, raw_values in rows:
            raw_values["subject"] = raw_values["subject"] or None
            raw_values["phone"] = raw_values["phone"] or None
            try:
                payload = TeacherCreate.model_validate(raw_values)
            except ValidationError as exc:
                errors.append(validation_row_error(row_number, exc, TEACHER_IMPORT_FIELDS))
                continue

            if payload.teacher_no in seen_teacher_nos:
                errors.append({"row": row_number, "field": "教师编号", "reason": "文件内教师编号重复"})
                continue
            seen_teacher_nos.add(payload.teacher_no)

            try:
                self.create_teacher(payload)
                success_count += 1
            except BusinessException as exc:
                errors.append({"row": row_number, "field": "教师编号", "reason": exc.message})

        return {
            "success_count": success_count,
            "failure_count": len(errors),
            "errors": errors,
        }

    def get_export_teachers(
        self,
        keyword: str,
        sort_field: str,
        order: str,
    ) -> list[Teacher]:
        self._validate_sort(sort_field, order)
        items, total = self.repository.list(
            1,
            MAX_EXPORT_ROWS + 1,
            keyword,
            sort_field,
            order,
        )
        validate_export_total(total, "老师")
        return items

    def get_teacher(self, teacher_id: int) -> Teacher:
        teacher = self.repository.get_by_id(teacher_id)
        if teacher is None:
            raise BusinessException(404, "教师不存在")
        return teacher

    def create_teacher(self, payload: TeacherCreate) -> Teacher:
        if self.repository.get_by_teacher_no(payload.teacher_no) is not None:
            raise BusinessException(409, "教师编号已存在")

        try:
            return self.repository.create(
                teacher_no=payload.teacher_no,
                name=payload.name,
                subject=payload.subject,
                phone=payload.phone,
            )
        except IntegrityError:
            raise BusinessException(409, "教师编号已存在") from None

    def update_teacher(self, teacher_id: int, payload: TeacherUpdate) -> Teacher:
        teacher = self.get_teacher(teacher_id)
        same_no_teacher = self.repository.get_by_teacher_no(payload.teacher_no)
        if same_no_teacher is not None and same_no_teacher.id != teacher_id:
            raise BusinessException(409, "教师编号已存在")

        try:
            return self.repository.update(
                teacher=teacher,
                teacher_no=payload.teacher_no,
                name=payload.name,
                subject=payload.subject,
                phone=payload.phone,
            )
        except IntegrityError:
            raise BusinessException(409, "教师编号已存在") from None

    def delete_teacher(self, teacher_id: int) -> None:
        teacher = self.get_teacher(teacher_id)
        self.repository.delete(teacher)

    def batch_delete_teachers(self, ids: list[int]) -> int:
        return self.repository.batch_delete(list(dict.fromkeys(ids)))
