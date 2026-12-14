# 教师分页、CRUD 与批量删除接口。
from fastapi import APIRouter, Depends, File, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.core.response import APIJSONResponse, success_response
from app.database import get_db
from app.schemas.common import BatchDeleteRequest
from app.schemas.teacher import TeacherCreate, TeacherResponse, TeacherUpdate
from app.services.data_transfer import (
    create_export_response,
    create_template_response,
    parse_import_upload,
    validate_export_format,
)
from app.services.teacher import TEACHER_IMPORT_FIELDS, TeacherService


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


@router.get("/import/template")
def download_teacher_import_template() -> Response:
    return create_template_response("老师", TEACHER_IMPORT_FIELDS)


@router.post("/import")
async def import_teachers(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> APIJSONResponse:
    rows = await parse_import_upload(file, TEACHER_IMPORT_FIELDS)
    return success_response(TeacherService(db).import_teachers(rows))


@router.get("/export")
def export_teachers(
    file_format: str = Query("xlsx", alias="format"),
    keyword: str = Query(""),
    sort_field: str = Query("id"),
    order: str = Query("desc"),
    db: Session = Depends(get_db),
) -> Response:
    validate_export_format(file_format)
    items = TeacherService(db).get_export_teachers(keyword, sort_field, order)
    rows = [
        [
            item.id,
            item.teacher_no,
            item.name,
            item.subject,
            item.phone,
            item.created_at,
        ]
        for item in items
    ]
    return create_export_response(
        "老师列表",
        ["ID", "教师编号", "姓名", "科目", "联系电话", "创建时间"],
        rows,
        file_format,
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
