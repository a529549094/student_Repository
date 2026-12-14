# Excel/CSV 导入解析、校验错误格式化、模板及导出文件生成。
from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import quote

import xlrd
from fastapi import Response, UploadFile
from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from pydantic import ValidationError

from app.core.exceptions import BusinessException

MAX_IMPORT_FILE_SIZE = 5 * 1024 * 1024
MAX_IMPORT_ROWS = 1000
MAX_EXPORT_ROWS = 10000
SUPPORTED_IMPORT_EXTENSIONS = frozenset({".xlsx", ".xls", ".csv"})
SUPPORTED_EXPORT_FORMATS = frozenset({"xlsx", "csv"})


@dataclass(frozen=True)
class ImportField:
    key: str
    label: str
    description: str
    example: str
    required: bool = True


def _normalize_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _read_csv(content: bytes) -> list[tuple[int, list[Any]]]:
    text = None
    for encoding in ("utf-8-sig", "gb18030"):
        try:
            text = content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise BusinessException(400, "CSV 编码无法识别，请使用 UTF-8 或 GB18030 编码")

    reader = csv.reader(io.StringIO(text))
    rows = []
    try:
        for values in reader:
            rows.append((reader.line_num, values))
    except csv.Error:
        raise BusinessException(400, "CSV 文件格式错误，请检查引号、分隔符后重试") from None
    return rows


def _read_xlsx(content: bytes) -> list[tuple[int, list[Any]]]:
    workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    try:
        worksheet = workbook["导入数据"] if "导入数据" in workbook.sheetnames else workbook.active
        return [
            (row_number, list(values))
            for row_number, values in enumerate(worksheet.iter_rows(values_only=True), start=1)
        ]
    finally:
        workbook.close()


def _read_xls(content: bytes) -> list[tuple[int, list[Any]]]:
    workbook = xlrd.open_workbook(file_contents=content)
    if workbook.nsheets == 0:
        return []
    worksheet = workbook.sheet_by_index(0)
    return [
        (row_index + 1, worksheet.row_values(row_index))
        for row_index in range(worksheet.nrows)
    ]


def _rows_to_import(
    rows: Iterable[tuple[int, list[Any]]],
    fields: tuple[ImportField, ...],
) -> list[tuple[int, dict[str, str]]]:
    iterator = iter(rows)
    try:
        _, raw_headers = next(iterator)
    except StopIteration:
        raise BusinessException(400, "文件数据为空，请填写数据后重新上传") from None

    headers = [_normalize_cell(value) for value in raw_headers]
    if not any(headers):
        raise BusinessException(400, "文件数据为空，请使用下载的模板填写")

    expected_labels = {field.label for field in fields}
    duplicated = [label for label in expected_labels if headers.count(label) > 1]
    if duplicated:
        raise BusinessException(400, f"表头存在重复列：{'、'.join(duplicated)}")

    column_indexes = {
        field.label: headers.index(field.label)
        for field in fields
        if field.label in headers
    }
    missing = [
        field.label
        for field in fields
        if field.required and field.label not in column_indexes
    ]
    if missing:
        raise BusinessException(400, f"文件缺少必填列：{'、'.join(missing)}，请使用下载的模板")

    result = []
    for row_number, raw_values in iterator:
        values = {}
        for field in fields:
            column_index = column_indexes.get(field.label)
            raw_value = (
                raw_values[column_index]
                if column_index is not None and column_index < len(raw_values)
                else None
            )
            values[field.key] = _normalize_cell(raw_value)
        if not any(values.values()):
            continue
        result.append((row_number, values))
        if len(result) > MAX_IMPORT_ROWS:
            raise BusinessException(
                400,
                f"单次最多导入 {MAX_IMPORT_ROWS} 条数据，请拆分文件后分批导入",
            )

    if not result:
        raise BusinessException(400, "文件中没有可导入的数据，请填写数据后重新上传")
    return result


async def parse_import_upload(
    upload: UploadFile,
    fields: tuple[ImportField, ...],
) -> list[tuple[int, dict[str, str]]]:
    extension = Path(upload.filename or "").suffix.lower()
    if extension not in SUPPORTED_IMPORT_EXTENSIONS:
        raise BusinessException(400, "文件格式不支持，请上传 .xlsx、.xls 或 .csv 文件")

    content = await upload.read(MAX_IMPORT_FILE_SIZE + 1)
    await upload.close()
    if not content:
        raise BusinessException(400, "上传文件为空，请选择包含数据的文件")
    if len(content) > MAX_IMPORT_FILE_SIZE:
        raise BusinessException(400, "文件大小不能超过 5MB，请拆分文件后分批导入")

    try:
        if extension == ".csv":
            rows = _read_csv(content)
        elif extension == ".xlsx":
            rows = _read_xlsx(content)
        else:
            rows = _read_xls(content)
        return _rows_to_import(rows, fields)
    except BusinessException:
        raise
    except Exception:
        raise BusinessException(
            400,
            "文件无法解析或内容与格式不匹配，请检查文件后重试",
        ) from None


def _validation_message(error: dict[str, Any]) -> str:
    error_type = error.get("type", "")
    context = error.get("ctx", {})
    if error_type in {"missing", "string_too_short"}:
        return "必填字段不能为空或仅包含空格"
    if error_type == "string_too_long":
        return f"长度不能超过 {context.get('max_length')} 个字符"
    if error_type in {
        "decimal_parsing",
        "decimal_type",
        "float_parsing",
        "int_parsing",
        "string_type",
    }:
        return "数据格式不正确，成绩必须为数字" if error_type != "string_type" else "数据格式不正确"
    if error_type in {"greater_than_equal", "greater_than"}:
        return f"不能小于 {context.get('ge', context.get('gt'))}"
    if error_type in {"less_than_equal", "less_than"}:
        return f"不能大于 {context.get('le', context.get('lt'))}"
    if error_type == "decimal_max_places":
        return "最多保留两位小数"
    if error_type in {"decimal_max_digits", "decimal_whole_digits"}:
        return "数字位数超出限制，成绩不能超过 100 且最多保留两位小数"
    return "数据格式不正确"


def validation_row_error(
    row_number: int,
    exc: ValidationError,
    fields: tuple[ImportField, ...],
) -> dict[str, Any]:
    labels = {field.key: field.label for field in fields}
    field_names = []
    messages = []
    for error in exc.errors():
        key = str(error.get("loc", [""])[0])
        field_name = labels.get(key, key or "数据")
        if field_name not in field_names:
            field_names.append(field_name)
        messages.append(f"{field_name}{_validation_message(error)}")
    return {
        "row": row_number,
        "field": "、".join(field_names) or "数据",
        "reason": "；".join(messages) or "数据校验失败",
    }


def validate_export_format(file_format: str) -> None:
    if file_format not in SUPPORTED_EXPORT_FORMATS:
        raise BusinessException(400, "导出格式仅支持 xlsx 或 csv")


def validate_export_total(total: int, module_name: str) -> None:
    if total == 0:
        raise BusinessException(400, f"当前条件下没有可导出的{module_name}数据")
    if total > MAX_EXPORT_ROWS:
        raise BusinessException(
            400,
            f"当前条件下共有 {total} 条数据，超过单次导出上限 {MAX_EXPORT_ROWS} 条，请调整筛选条件后分批导出",
        )


def _style_header(worksheet) -> None:
    fill = PatternFill("solid", fgColor="F1F5F9")
    for cell in worksheet[1]:
        cell.font = Font(color="1E293B", bold=True)
        cell.fill = fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
    worksheet.freeze_panes = "A2"
    worksheet.row_dimensions[1].height = 24


def _set_column_widths(worksheet) -> None:
    for column in worksheet.columns:
        letter = column[0].column_letter
        width = max(len(str(cell.value or "")) for cell in column) + 3
        worksheet.column_dimensions[letter].width = min(max(width, 12), 32)


def _workbook_content(workbook: Workbook) -> bytes:
    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()


def create_template_response(
    module_name: str,
    fields: tuple[ImportField, ...],
) -> Response:
    workbook = Workbook()
    data_sheet = workbook.active
    data_sheet.title = "导入数据"
    data_sheet.append([field.label for field in fields])
    _style_header(data_sheet)
    for index, field in enumerate(fields, start=1):
        cell = data_sheet.cell(row=1, column=index)
        cell.comment = Comment(
            f"{'必填' if field.required else '选填'}：{field.description}",
            "系统",
        )
    _set_column_widths(data_sheet)

    example_sheet = workbook.create_sheet("填写示例")
    example_sheet.append([field.label for field in fields])
    example_sheet.append([field.example for field in fields])
    _style_header(example_sheet)
    _set_column_widths(example_sheet)

    instruction_sheet = workbook.create_sheet("字段说明")
    instruction_sheet.append(["字段", "是否必填", "字段说明", "示例"])
    for field in fields:
        instruction_sheet.append([
            field.label,
            "必填" if field.required else "选填",
            field.description,
            field.example,
        ])
    _style_header(instruction_sheet)
    instruction_sheet.column_dimensions["A"].width = 18
    instruction_sheet.column_dimensions["B"].width = 12
    instruction_sheet.column_dimensions["C"].width = 62
    instruction_sheet.column_dimensions["D"].width = 24
    for row in instruction_sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    filename = f"{module_name}导入模板.xlsx"
    return _file_response(
        filename,
        _workbook_content(workbook),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


def _export_value(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return f"'{value}"
    return value


def create_export_response(
    module_name: str,
    headers: list[str],
    rows: list[list[Any]],
    file_format: str,
) -> Response:
    validate_export_format(file_format)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{module_name}_{timestamp}.{file_format}"

    if file_format == "csv":
        output = io.StringIO()
        writer = csv.writer(output, lineterminator="\r\n")
        writer.writerow(headers)
        writer.writerows([_export_value(value) for value in row] for row in rows)
        return _file_response(
            filename,
            ("\ufeff" + output.getvalue()).encode("utf-8"),
            "text/csv; charset=utf-8",
        )

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "导出数据"
    worksheet.append(headers)
    for row in rows:
        worksheet.append([_export_value(value) for value in row])
    _style_header(worksheet)
    worksheet.auto_filter.ref = worksheet.dimensions
    _set_column_widths(worksheet)
    return _file_response(
        filename,
        _workbook_content(workbook),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


def _file_response(filename: str, content: bytes, media_type: str) -> Response:
    extension = Path(filename).suffix
    ascii_filename = f"download_{datetime.now().strftime('%Y%m%d_%H%M%S')}{extension}"
    disposition = (
        f'attachment; filename="{ascii_filename}"; '
        f"filename*=UTF-8''{quote(filename)}"
    )
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": disposition},
    )
