# 多模块共用的请求数据结构。
from pydantic import BaseModel, Field, PositiveInt


class BatchDeleteRequest(BaseModel):
    # 至少提供一个正整数 ID，空数组会由 Pydantic 返回 422。
    ids: list[PositiveInt] = Field(min_length=1)
