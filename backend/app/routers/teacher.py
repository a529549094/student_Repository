# 教师分页、CRUD 与批量删除接口。
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.response import APIJSONResponse, success_response
from app.database import get_db
from app.schemas.common import BatchDeleteRequest
from app.schemas.teacher import TeacherCreate, TeacherResponse, TeacherUpdate
from app.services.teacher import TeacherService


router = APIRouter(prefix="/teachers", tags=["教师管理"])


@router.get("")
def list_teachers(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    keyword: str = Query(""),
    sort_field: str = Query("id"),
    order: str = Query("desc"),
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    items, total = TeacherService(db).list_teachers(
        page=page,
        page_size=page_size,
        keyword=keyword,
        sort_field=sort_field,
        order=order,
    )
    return success_response(
        {
            "items": [
                TeacherResponse.model_validate(item).model_dump() for item in items
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.get("/{teacher_id}")
def get_teacher(
    teacher_id: int,
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    teacher = TeacherService(db).get_teacher(teacher_id)
    return success_response(TeacherResponse.model_validate(teacher).model_dump())


@router.post("")
def create_teacher(
    payload: TeacherCreate,
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    teacher = TeacherService(db).create_teacher(payload)
    return success_response(TeacherResponse.model_validate(teacher).model_dump())


@router.put("/{teacher_id}")
def update_teacher(
    teacher_id: int,
    payload: TeacherUpdate,
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    teacher = TeacherService(db).update_teacher(teacher_id, payload)
    return success_response(TeacherResponse.model_validate(teacher).model_dump())


@router.delete("/batch")
def batch_delete_teachers(
    payload: BatchDeleteRequest,
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    deleted_count = TeacherService(db).batch_delete_teachers(payload.ids)
    return success_response({"deleted_count": deleted_count})


@router.delete("/{teacher_id}")
def delete_teacher(
    teacher_id: int,
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    TeacherService(db).delete_teacher(teacher_id)
    return success_response()
