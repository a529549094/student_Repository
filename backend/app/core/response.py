# 统一成功、错误响应结构及 Decimal 等类型的 JSON 序列化。
import json
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


class APIJSONResponse(JSONResponse):
    """确保 Decimal 输出为 JSON 数字，日期时间输出为 ISO 字符串。"""

    def render(self, content: Any) -> bytes:
        encoded = jsonable_encoder(
            content,
            custom_encoder={
                Decimal: float,
                datetime: lambda value: value.isoformat(),
                date: lambda value: value.isoformat(),
            },
        )
        return json.dumps(
            encoded,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        ).encode("utf-8")


def success_response(data: Any = None) -> APIJSONResponse:
    return APIJSONResponse(
        status_code=200,
        content={
            "code": 200,
            "message": "success",
            "data": {} if data is None else data,
        },
    )


def error_response(
    status_code: int,
    message: str,
    data: Any = None,
    headers: dict[str, str] | None = None,
) -> APIJSONResponse:
    return APIJSONResponse(
        status_code=status_code,
        content={
            "code": status_code,
            "message": message,
            "data": {} if data is None else data,
        },
        headers=headers,
    )
