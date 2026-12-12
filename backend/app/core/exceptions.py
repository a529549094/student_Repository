# 可由全局异常处理器转换为统一响应的业务异常。


class BusinessException(Exception):
    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
