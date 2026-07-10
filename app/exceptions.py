from datetime import datetime
from typing import Any, Dict
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

def create_error_response(
    error_code: str,
    message: str,
    **kwargs
) -> Dict[str, Any]:
    return {
        "error_code": error_code,
        "message": message,
        "timestamp": datetime.utcnow().isoformat(),
        **kwargs
    }


def human_message_from_pydantic_error(msg: str) -> str:
    m = (msg or "").strip()
    if not m:
        return "Invalid value"
    lm = m.lower()
    if lm.startswith("value error,"):
        rest = m.split(",", 1)[1].strip()
        return rest or m
    return m

class APIException(HTTPException):
    def __init__(
        self,
        status_code: int,
        error_code: str,
        message: str,
        **kwargs
    ):
        detail = create_error_response(
            error_code=error_code,
            message=message,
            **kwargs
        )
        super().__init__(status_code=status_code, detail=detail)

async def api_exception_handler(_: Request, exc: APIException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, dict) else {"message": str(exc.detail)}
    return JSONResponse(status_code=exc.status_code, content=detail)