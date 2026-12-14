# 学生分页、统计、CRUD 与批量删除接口。
from fastapi import APIRouter, Depends, File, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.core.response import APIJSONResponse, success_response
from app.database import get_db
from app.schemas.common import BatchDeleteRequest
from app.schemas.student import StudentCreate, StudentResponse, StudentUpdate
from app.services.data_transfer import (
    create_export_response,
    create_template_response,
    parse_import_upload,
    validate_export_format,
)
from app.services.student import STUDENT_IMPORT_FIELDS, StudentService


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
@router.get("/import/template")
def download_student_import_template() -> Response:
    return create_template_response("学生", STUDENT_IMPORT_FIELDS)


@router.post("/import")
async def import_students(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    rows = await parse_import_upload(file, STUDENT_IMPORT_FIELDS)
    return success_response(StudentService(db).import_students(rows))


@router.get("/export")
def export_students(
    file_format: str = Query("xlsx", alias="format"),
    keyword: str = Query(""),
    sort_field: str = Query("id"),
    order: str = Query("desc"),
    db: Session = Depends(get_db),
) -> Response:
    validate_export_format(file_format)
    items = StudentService(db).get_export_students(keyword, sort_field, order)
    rows = [
        [
            item.id,
            item.student_no,
            item.name,
            item.math,
            item.english,
            item.chinese,
            item.total_score,
            item.created_at,
        ]
        for item in items
    ]
    return create_export_response(
        "学生列表",
        ["ID", "学号", "姓名", "数学", "英语", "语文", "总分", "创建时间"],
        rows,
        file_format,
    )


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
