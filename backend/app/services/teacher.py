# 教师唯一性与排序白名单业务。
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessException
from app.models.teacher import Teacher
from app.repositories.teacher import TeacherRepository
from app.schemas.teacher import TeacherCreate, TeacherUpdate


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
