# 学生分页、统计、CRUD 与批量删除接口。
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.response import APIJSONResponse, success_response
from app.database import get_db
from app.schemas.common import BatchDeleteRequest
from app.schemas.student import StudentCreate, StudentResponse, StudentUpdate
from app.services.student import StudentService


router = APIRouter(prefix="/students", tags=["学生管理"])


@router.get("")
def list_students(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    keyword: str = Query(""),
    sort_field: str = Query("id"),
    order: str = Query("desc"),
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    items, total = StudentService(db).list_students(
        page=page,
        page_size=page_size,
        keyword=keyword,
        sort_field=sort_field,
        order=order,
    )
    return success_response(
        {
            "items": [
                StudentResponse.model_validate(item).model_dump() for item in items
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


# 固定路径必须声明在 /{student_id} 前，避免被动态路由匹配。
@router.get("/stats")
def get_student_stats(db: Session = Depends(get_db)) -> APIJSONResponse:
    return success_response(StudentService(db).get_stats())


@router.get("/{student_id}")
def get_student(
    student_id: int,
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    student = StudentService(db).get_student(student_id)
    return success_response(StudentResponse.model_validate(student).model_dump())


@router.post("")
def create_student(
    payload: StudentCreate,
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    student = StudentService(db).create_student(payload)
    return success_response(StudentResponse.model_validate(student).model_dump())


@router.put("/{student_id}")
def update_student(
    student_id: int,
    payload: StudentUpdate,
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    student = StudentService(db).update_student(student_id, payload)
    return success_response(StudentResponse.model_validate(student).model_dump())


@router.delete("/batch")
def batch_delete_students(
    payload: BatchDeleteRequest,
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    deleted_count = StudentService(db).batch_delete_students(payload.ids)
    return success_response({"deleted_count": deleted_count})


@router.delete("/{student_id}")
def delete_student(
    student_id: int,
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    StudentService(db).delete_student(student_id)
    return success_response()
